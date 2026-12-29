#!/usr/bin/env python3
"""Reproducible macOS PTY and Bloodtty app benchmark harness.

Measures:
  * macOS PTY round-trip latency using a raw pty pair and /bin/cat echo
  * macOS PTY sustained input throughput into a draining helper process
  * Bloodtty GUI command-stream throughput through its real PTY path
  * Bloodtty GUI idle RSS and open-FD stability after a command marker appears

Raw samples and percentiles are written as JSON.  These are host-local
measurements, not a cross-terminal claim.
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import pty
import select
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import tty


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def percentile(ordered, p):
    if not ordered:
        return None
    if len(ordered) == 1:
        return ordered[0]
    k = (len(ordered) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(ordered) - 1)
    if f == c:
        return ordered[f]
    return ordered[f] + (ordered[c] - ordered[f]) * (k - f)


def dist(values, digits=4):
    if not values:
        return {}
    ordered = sorted(values)
    out = {
        "n": len(values),
        "min": round(ordered[0], digits),
        "p50": round(percentile(ordered, 50), digits),
        "p95": round(percentile(ordered, 95), digits),
        "p99": round(percentile(ordered, 99), digits),
        "max": round(ordered[-1], digits),
        "mean": round(statistics.mean(values), digits),
    }
    if len(values) > 1:
        out["stdev"] = round(statistics.stdev(values), digits)
    return out


def isolated_env(home, work):
    tmp = os.path.join(work, "tmp")
    os.makedirs(tmp, exist_ok=True)
    env = {
        k: v for k, v in os.environ.items()
        if not k.startswith(("BLOODTTY_", "XDG_", "GHOSTTY_"))
    }
    env["HOME"] = home
    env["TMPDIR"] = tmp
    env["XDG_CONFIG_HOME"] = os.path.join(home, ".config")
    env["XDG_CACHE_HOME"] = os.path.join(home, ".cache")
    env["XDG_STATE_HOME"] = os.path.join(home, ".local", "state")
    env.setdefault("PATH", "/usr/bin:/bin:/usr/sbin:/sbin")
    env.setdefault("LANG", "C")
    return env


def open_raw_pty():
    master, slave = pty.openpty()
    tty.setraw(slave)
    return master, slave


def read_exact(fd, n, timeout=5.0):
    chunks = []
    got = 0
    deadline = time.monotonic() + timeout
    while got < n:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError(f"pty read timeout after {got}/{n} bytes")
        r, _, _ = select.select([fd], [], [], left)
        if not r:
            raise TimeoutError(f"pty read timeout after {got}/{n} bytes")
        data = os.read(fd, n - got)
        if not data:
            raise EOFError("pty closed while reading")
        chunks.append(data)
        got += len(data)
    return b"".join(chunks)


def measure_pty_roundtrip(runs, warmup=20):
    master, slave = open_raw_pty()
    proc = subprocess.Popen(
        ["/bin/cat"], stdin=slave, stdout=slave, stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    os.close(slave)
    payload = b"roundtrip-0123456789\n"
    try:
        for _ in range(warmup):
            os.write(master, payload)
            assert read_exact(master, len(payload)) == payload
        samples_us = []
        for _ in range(runs):
            t0 = time.perf_counter_ns()
            os.write(master, payload)
            got = read_exact(master, len(payload))
            elapsed_ns = time.perf_counter_ns() - t0
            assert got == payload
            samples_us.append(elapsed_ns / 1000.0)
        return {
            "payload_bytes": len(payload),
            "runs": runs,
            "warmup_runs": warmup,
            "latency_us": dist(samples_us, 2),
            "raw_latency_us": [round(v, 2) for v in samples_us],
        }
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=1.0)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            os.close(master)
        except OSError:
            pass


def measure_pty_throughput(runs, total_mib):
    total = int(total_mib * 1024 * 1024)
    results = []
    for _ in range(runs):
        work = tempfile.mkdtemp(prefix="bt-pty-throughput-")
        ready = os.path.join(work, "ready")
        done = os.path.join(work, "done")
        child_code = (
            "import os,sys\n"
            "ready,done,total=sys.argv[1],sys.argv[2],int(sys.argv[3])\n"
            "with open(ready,'wb') as f: f.write(b'R')\n"
            "n=0\n"
            "while n<total:\n"
            "    d=os.read(0, min(65536, total-n))\n"
            "    if not d: break\n"
            "    n+=len(d)\n"
            "with open(done,'wb') as f: f.write(str(n).encode())\n"
        )
        master, slave = open_raw_pty()
        proc = subprocess.Popen(
            [sys.executable, "-c", child_code, ready, done, str(total)],
            stdin=slave, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            close_fds=True,
        )
        os.close(slave)
        try:
            deadline = time.monotonic() + 10.0
            while not os.path.exists(ready):
                if time.monotonic() > deadline:
                    raise TimeoutError("pty throughput helper did not become ready")
                time.sleep(0.005)
            chunk = b"A" * 65536
            sent = 0
            t0 = time.perf_counter_ns()
            while sent < total:
                want = min(len(chunk), total - sent)
                _, w, _ = select.select([], [master], [], 5.0)
                if not w:
                    raise TimeoutError("pty write timeout")
                try:
                    n = os.write(master, chunk[:want])
                except InterruptedError:
                    continue
                if n <= 0:
                    raise RuntimeError("pty write returned zero")
                sent += n
            deadline = time.monotonic() + 15.0
            while not os.path.exists(done):
                if time.monotonic() > deadline:
                    raise TimeoutError("pty throughput helper did not finish")
                time.sleep(0.005)
            elapsed_s = (time.perf_counter_ns() - t0) / 1e9
            with open(done) as f:
                consumed = int(f.read().strip() or "0")
            if consumed != total:
                raise RuntimeError(f"pty throughput helper consumed {consumed}/{total}")
            results.append((total / (1024.0 * 1024.0)) / max(elapsed_s, 1e-9))
        finally:
            try:
                proc.terminate()
                proc.wait(timeout=1.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            try:
                os.close(master)
            except OSError:
                pass
            shutil.rmtree(work, ignore_errors=True)
    return {
        "bytes_per_run": total,
        "runs": runs,
        "throughput_mib_s": dist(results, 3),
        "raw_throughput_mib_s": [round(v, 3) for v in results],
    }


def kill_tree(p, script_path):
    try:
        os.killpg(p.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        p.wait(timeout=1.0)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            p.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            pass
    try:
        subprocess.run(["pkill", "-f", script_path], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=2)
    except Exception:
        pass


def make_payload(path, target_bytes):
    line = 0
    written = 0
    block = []
    with open(path, "wb") as f:
        while written < target_bytes:
            s = (f"pty line {line:07d} " + "abcdefghijklmnopqrstuvwxyz0123456789" * 2 + "\r\n").encode()
            block.append(s)
            written += len(s)
            line += 1
            if len(block) >= 256:
                f.write(b"".join(block))
                block.clear()
        if block:
            f.write(b"".join(block))
    return os.path.getsize(path)


def make_runner(work, name, payload_path, marker_path):
    script = os.path.join(work, f"runner-{name}.sh")
    lines = ["#!/bin/sh"]
    if payload_path:
        lines.append(f'/bin/cat "{payload_path}"')
    lines.append(f': > "{marker_path}"')
    lines.append("/bin/sleep 30")
    with open(script, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(script, 0o755)
    return script


def make_stream_runner(work, name, payload_path, start_marker, end_marker):
    script = os.path.join(work, f"stream-{name}.sh")
    lines = [
        "#!/bin/sh",
        f': > "{start_marker}"',
        f'/bin/cat "{payload_path}"',
        f': > "{end_marker}"',
        "/bin/sleep 30",
    ]
    with open(script, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(script, 0o755)
    return script


def wait_for_file(path, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if os.path.exists(path):
            return True
        time.sleep(0.0005)
    return False


def launch_bloodtty(gui, script, marker, work, timeout=20.0):
    home = tempfile.mkdtemp(prefix="bt-pty-app-home-", dir=work)
    env = isolated_env(home, work)
    cfg = os.path.join(home, "config")
    with open(cfg, "w") as f:
        f.write('shell-integration = "detect"\n')
        f.write('auto-update = "off"\n')
    argv = [gui, "--config", cfg, "--cols", "80", "--rows", "24", "--cmd", script]
    t0 = time.perf_counter_ns()
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, env=env, start_new_session=True)
    deadline = t0 + int(timeout * 1e9)
    ok = False
    while time.perf_counter_ns() < deadline:
        if os.path.exists(marker):
            ok = True
            break
        if p.poll() is not None:
            break
        time.sleep(0.004)
    elapsed_ms = (time.perf_counter_ns() - t0) / 1e6
    return p, ok, elapsed_ms


def sample_process(pid):
    rss = None
    fds = None
    try:
        rss = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(pid)],
                                          stderr=subprocess.DEVNULL).strip()) * 1024
    except Exception:
        pass
    try:
        out = subprocess.check_output(
            ["/usr/sbin/lsof", "-a", "-nP", "-p", str(pid), "-d", "0-4096", "-Fn"],
            stderr=subprocess.DEVNULL, timeout=2.0,
        ).decode("utf-8", "replace")
        fds = sum(1 for line in out.splitlines() if line.startswith("f"))
    except Exception:
        pass
    return rss, fds


def measure_app(gui, work, runs, payload_mib, idle_samples, sample_interval):
    payload_path = os.path.join(work, "app-payload.txt")
    payload_bytes = make_payload(payload_path, int(payload_mib * 1024 * 1024))
    empty_path = os.path.join(work, "app-empty.txt")
    open(empty_path, "wb").close()

    # Warm the binary and caches before measurements.
    warm_marker = os.path.join(work, "app-warm-marker")
    warm_script = make_runner(work, "app-warm", empty_path, warm_marker)
    wp, wok, _ = launch_bloodtty(gui, warm_script, warm_marker, work)
    kill_tree(wp, warm_script)
    if not wok:
        raise RuntimeError("Bloodtty warmup marker timeout")

    baseline_vals = []
    stream_launch_vals = []
    stream_rss = []
    throughputs = []
    for i in range(runs):
        emarker = os.path.join(work, f"app-empty-marker-{i}")
        escript = make_runner(work, f"app-empty-{i}", empty_path, emarker)
        ep, eok, ems = launch_bloodtty(gui, escript, emarker, work)
        kill_tree(ep, escript)
        if not eok:
            raise RuntimeError("Bloodtty empty command marker timeout")
        baseline_vals.append(ems)

        start_marker = os.path.join(work, f"app-stream-start-{i}")
        end_marker = os.path.join(work, f"app-stream-end-{i}")
        script = make_stream_runner(work, f"app-stream-{i}", payload_path, start_marker, end_marker)
        home = tempfile.mkdtemp(prefix="bt-pty-stream-home-", dir=work)
        env = isolated_env(home, work)
        cfg = os.path.join(home, "config")
        with open(cfg, "w") as f:
            f.write('shell-integration = "detect"\n')
            f.write('auto-update = "off"\n')
        argv = [gui, "--config", cfg, "--cols", "80", "--rows", "24", "--cmd", script]
        t_launch = time.perf_counter_ns()
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, env=env, start_new_session=True)
        if not wait_for_file(start_marker, 20.0):
            kill_tree(p, script)
            raise RuntimeError("Bloodtty stream start marker timeout")
        t0 = time.perf_counter_ns()
        launch_ms = (t0 - t_launch) / 1e6
        if not wait_for_file(end_marker, 20.0):
            kill_tree(p, script)
            raise RuntimeError("Bloodtty stream end marker timeout")
        t1 = time.perf_counter_ns()
        try:
            stream_rss.append(int(subprocess.check_output(
                ["ps", "-o", "rss=", "-p", str(p.pid)],
                stderr=subprocess.DEVNULL).strip()) * 1024)
        except Exception:
            pass
        kill_tree(p, script)
        elapsed_s = (t1 - t0) / 1e9
        stream_launch_vals.append(launch_ms)
        throughputs.append((payload_bytes / (1024.0 * 1024.0)) / max(elapsed_s, 1e-9))
    baseline_p50 = percentile(sorted(baseline_vals), 50)
    stream_p50 = percentile(sorted(stream_launch_vals), 50)

    # Idle process memory and open-FD stability after the command marker appears.
    stability_runs = []
    for i in range(min(runs, 3)):
        marker = os.path.join(work, f"app-idle-marker-{i}")
        script = make_runner(work, f"app-idle-{i}", empty_path, marker)
        p, ok, _ = launch_bloodtty(gui, script, marker, work)
        if not ok:
            kill_tree(p, script)
            raise RuntimeError("Bloodtty idle marker timeout")
        time.sleep(0.5)
        samples = []
        for _ in range(idle_samples):
            ts = time.monotonic()
            rss, fds = sample_process(p.pid)
            samples.append({
                "t_s": round(ts, 3),
                "rss_bytes": rss,
                "open_fds": fds,
            })
            time.sleep(sample_interval)
        kill_tree(p, script)
        rss_vals = [s["rss_bytes"] for s in samples if s["rss_bytes"] is not None]
        fd_vals = [s["open_fds"] for s in samples if s["open_fds"] is not None]
        stability_runs.append({
            "samples": samples,
            "rss_start_bytes": rss_vals[0] if rss_vals else None,
            "rss_end_bytes": rss_vals[-1] if rss_vals else None,
            "rss_max_bytes": max(rss_vals) if rss_vals else None,
            "rss_growth_bytes": (rss_vals[-1] - rss_vals[0]) if len(rss_vals) >= 2 else None,
            "fd_start": fd_vals[0] if fd_vals else None,
            "fd_end": fd_vals[-1] if fd_vals else None,
            "fd_max": max(fd_vals) if fd_vals else None,
            "fd_growth": (fd_vals[-1] - fd_vals[0]) if len(fd_vals) >= 2 else None,
        })

    return {
        "payload_bytes": payload_bytes,
        "baseline_empty_launch_ms": dist(baseline_vals),
        "stream_start_launch_ms": dist(stream_launch_vals),
        "stream_throughput_mib_s": dist(throughputs, 3),
        "rss_at_stream_end_bytes": dist(stream_rss, 0),
        "raw_baseline_launch_ms": [round(v, 4) for v in baseline_vals],
        "raw_stream_start_launch_ms": [round(v, 4) for v in stream_launch_vals],
        "raw_throughput_mib_s": [round(v, 3) for v in throughputs],
        "idle_stability": stability_runs,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bloodtty-gui", required=True)
    ap.add_argument("--json", default="target/bench/pty.json")
    ap.add_argument("--latency-runs", type=int, default=300)
    ap.add_argument("--pty-throughput-runs", type=int, default=3)
    ap.add_argument("--pty-throughput-mib", type=float, default=32.0)
    ap.add_argument("--app-runs", type=int, default=3)
    ap.add_argument("--app-payload-mib", type=float, default=4.0)
    ap.add_argument("--idle-samples", type=int, default=8)
    ap.add_argument("--sample-interval", type=float, default=0.25)
    ap.add_argument("--skip-app", action="store_true")
    args = ap.parse_args()

    gui = os.path.abspath(args.bloodtty_gui)
    if not os.path.isfile(gui):
        raise SystemExit(f"bench_pty: GUI binary not found: {gui}")

    work = tempfile.mkdtemp(prefix="bt-pty-bench-")
    try:
        result = {
            "schema": 1,
            "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "host": {
                "platform": platform.platform(),
                "machine": platform.machine(),
                "cpu": subprocess.check_output(
                    ["sysctl", "-n", "machdep.cpu.brand_string"]).decode().strip(),
                "cores": int(subprocess.check_output(
                    ["sysctl", "-n", "hw.ncpu"]).decode().strip()),
                "memory_bytes": int(subprocess.check_output(
                    ["sysctl", "-n", "hw.memsize"]).decode().strip()),
                "macos": subprocess.check_output(
                    ["sw_vers", "-productVersion"]).decode().strip(),
                "loadavg": list(os.getloadavg()),
            },
            "binary": {
                "path": gui,
                "bytes": os.path.getsize(gui),
                "sha256": sha256_file(gui),
            },
            "settings": {
                "latency_runs": args.latency_runs,
                "pty_throughput_runs": args.pty_throughput_runs,
                "pty_throughput_mib": args.pty_throughput_mib,
                "app_runs": args.app_runs,
                "app_payload_mib": args.app_payload_mib,
                "idle_samples": args.idle_samples,
                "sample_interval_s": args.sample_interval,
                "skip_app": args.skip_app,
            },
            "pty": {
                "roundtrip": measure_pty_roundtrip(args.latency_runs),
                "throughput": measure_pty_throughput(
                    args.pty_throughput_runs, args.pty_throughput_mib),
            },
        }
        if not args.skip_app:
            result["app"] = measure_app(
                gui, work, args.app_runs, args.app_payload_mib,
                args.idle_samples, args.sample_interval)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    out_path = args.json
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"saved {out_path}")


if __name__ == "__main__":
    main()
