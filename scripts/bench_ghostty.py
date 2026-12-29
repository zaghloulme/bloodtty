#!/usr/bin/env python3
"""Reproducible Bloodtty vs Ghostty benchmark harness.

Measures CLI latency (fresh and warm isolated HOME), headless screenshot
latency for Bloodtty, and GUI launch / terminal-output workloads for both
terminals with identical runner scripts and payloads.  Raw samples and
percentiles (p50/p95/p99) are written to JSON so claims can be audited.

This is not a renderer-quality or scientific display benchmark: both apps run
on the same host with isolated config/HOME directories and matched grid size,
but their native font/renderer stacks differ.
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time

PLAIN = b""
ANSI = b""
UTF8 = b""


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


def dist(values):
    if not values:
        return {}
    ordered = sorted(values)
    out = {
        "n": len(values),
        "min": round(ordered[0], 4),
        "p50": round(percentile(ordered, 50), 4),
        "p95": round(percentile(ordered, 95), 4),
        "p99": round(percentile(ordered, 99), 4),
        "max": round(ordered[-1], 4),
        "mean": round(statistics.mean(values), 4),
    }
    if len(values) > 1:
        out["stdev"] = round(statistics.stdev(values), 4)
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


def one_exec(argv, env, timeout=10.0):
    stdin = subprocess.DEVNULL
    t0 = time.perf_counter_ns()
    p = subprocess.Popen(argv, stdin=stdin, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, env=env)
    try:
        _, status, ru = os.wait4(p.pid, 0)
    except ChildProcessError:
        rc = p.wait()
        status = 0
        ru = None
    elapsed_ms = (time.perf_counter_ns() - t0) / 1e6
    p.returncode = 0
    if ru is None:
        return elapsed_ms, rc, 0
    code = os.waitstatus_to_exitcode(status)
    rss = ru.ru_maxrss
    return elapsed_ms, code, rss


def measure_cli(command, runs, work, extra_env=None):
    homes_root = os.path.join(work, "cli")
    os.makedirs(homes_root, exist_ok=True)
    cold_values, cold_rss = [], []
    warm_values, warm_rss = [], []
    # Warm-cache: one reused isolated HOME.
    warm_home = os.path.join(homes_root, "warm")
    os.makedirs(warm_home, exist_ok=True)
    warm_env = isolated_env(warm_home, work)
    for i in range(runs):
        fresh_home = os.path.join(homes_root, f"cold-{command['name']}-{i}")
        os.makedirs(fresh_home, exist_ok=True)
        e = isolated_env(fresh_home, work)
        ms, code, rss = one_exec(command["argv"], e)
        if code != 0:
            raise RuntimeError(f"cold command failed ({code}): {command['argv']}")
        cold_values.append(ms)
        cold_rss.append(rss)
        ms, code, rss = one_exec(command["argv"], warm_env)
        if code != 0:
            raise RuntimeError(f"warm command failed ({code}): {command['argv']}")
        warm_values.append(ms)
        warm_rss.append(rss)
    return {
        "argv": command["argv"],
        "cold_cache": {"wall_ms": dist(cold_values), "maxrss_bytes": dist(cold_rss), "raw_wall_ms": [round(v, 4) for v in cold_values]},
        "warm_cache": {"wall_ms": dist(warm_values), "maxrss_bytes": dist(warm_rss), "raw_wall_ms": [round(v, 4) for v in warm_values]},
    }


def measure_headless(gui, args, runs, work):
    vals, rsss, pngs = [], [], []
    outdir = tempfile.mkdtemp(prefix="bt-shot-", dir=work)
    for i in range(runs):
        home = os.path.join(work, f"headless-home-{i}")
        os.makedirs(home, exist_ok=True)
        env = isolated_env(home, work)
        shot = os.path.join(outdir, "shot.png")
        if os.path.exists(shot):
            os.remove(shot)
        cmd = [gui] + args + ["--screenshot", shot]
        ms, code, rss = one_exec(cmd, env, timeout=30)
        if code != 0 or not os.path.exists(shot):
            raise RuntimeError(f"headless failed ({code}): {cmd}")
        with open(shot, "rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n":
                raise RuntimeError("headless output is not a PNG")
        vals.append(ms)
        rsss.append(rss)
        pngs.append(os.path.getsize(shot))
    return {"runs": runs, "wall_ms": dist(vals), "maxrss_bytes": dist(rsss), "png_bytes": dist(pngs),
            "raw_wall_ms": [round(v, 4) for v in vals]}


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
    # Runner script itself may be in another process group.
    try:
        subprocess.run(["pkill", "-f", script_path], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=2)
    except Exception:
        pass


def launch_marker(app, script, marker, work, timeout=15.0):
    home = tempfile.mkdtemp(prefix=f"gui-home-{app['name']}-", dir=work)
    env = isolated_env(home, work)
    cfg = os.path.join(home, "config")
    if app["name"] == "ghostty":
        with open(cfg, "w") as f:
            f.write("window-width = 80\nwindow-height = 24\n")
            f.write(f"command = {script}\n")
        argv = [app["gui"], f"--config-file={cfg}", "--config-default-files=false"]
    else:
        # Bloodtty uses --cmd and explicit grid; config file isolates user state.
        with open(cfg, "w") as f:
            f.write('shell-integration = "detect"\n')
            f.write('auto-update = "off"\n')
        argv = [app["gui"], "--config", cfg, "--cols", "80", "--rows", "24", "--cmd", script]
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
    rss = None
    if ok:
        try:
            rss = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(p.pid)]).strip()) * 1024
        except Exception:
            pass
    kill_tree(p, script)
    if os.path.exists(marker):
        try: os.remove(marker)
        except OSError: pass
    return ok, elapsed_ms, rss


def make_runner(work, name, payload_path, marker_path, release_delay=0.0):
    script = os.path.join(work, f"runner-{name}.sh")
    lines = ["#!/bin/sh"]
    if payload_path:
        lines.append(f'/bin/cat "{payload_path}"')
    if release_delay:
        lines.append(f"/bin/sleep {release_delay}")
    lines.append(f': > "{marker_path}"')
    lines.append("/bin/sleep 30")
    with open(script, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(script, 0o755)
    return script


def make_payload(path, kind, target_bytes=8 * 1024 * 1024):
    with open(path, "wb") as f:
        written = 0
        line_no = 0
        block = []
        while written < target_bytes:
            if kind == "plain":
                s = (f"plain line {line_no:07d} " + "abcdefghijklmnopqrstuvwxyz0123456789" * 2 + "\r\n").encode()
            elif kind == "ansi":
                s = (f"\x1b[38;5;{line_no % 256}m\x1b[1m\x1b[4mansi {line_no:07d} " + "color text payload 0123456789" * 2 + "\x1b[0m\r\n").encode()
            elif kind == "utf8":
                s = (f"utf8 {line_no:07d} café 你好 👍🏽 e\u0301 " + "αβγδεζηθ" * 3 + "\r\n").encode("utf-8")
            else:
                s = (f"scroll {line_no:07d} " + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" * 3 + "\r\n").encode()
            block.append(s)
            written += len(s)
            line_no += 1
            if len(block) >= 256:
                f.write(b"".join(block)); block.clear()
        if block:
            f.write(b"".join(block))
    return os.path.getsize(path)


def measure_gui(apps, work, launch_runs, throughput_runs, idle_runs):
    payload_dir = os.path.join(work, "payloads")
    os.makedirs(payload_dir, exist_ok=True)
    payloads = {}
    for kind in ("plain", "ansi", "utf8", "scrollback"):
        p = os.path.join(payload_dir, f"{kind}.txt")
        payloads[kind] = {"path": p, "bytes": make_payload(p, kind)}
    empty_payload = os.path.join(payload_dir, "empty.txt")
    open(empty_payload, "wb").close()
    payloads["empty"] = {"path": empty_payload, "bytes": 0}

    out = {"launch": {}, "throughput": {}, "idle": {}}

    # Launch + idle: marker is created immediately by a sleeping runner.
    for app in apps:
        launch_vals, launch_rss = [], []
        idle_rss, idle_samples = [], []
        for i in range(launch_runs):
            marker = os.path.join(work, f"marker-launch-{app['name']}-{i}")
            script = make_runner(work, f"launch-{app['name']}-{i}", None, marker, 0.0)
            ok, ms, rss = launch_marker(app, script, marker, work)
            if not ok:
                raise RuntimeError(f"GUI launch marker timeout: {app['name']} {script}")
            launch_vals.append(ms)
            if rss is not None:
                launch_rss.append(rss)
        out["launch"][app["name"]] = {
            "wall_to_command_ms": dist(launch_vals),
            "raw_wall_ms": [round(v, 4) for v in launch_vals],
            "rss_at_marker_bytes": dist(launch_rss),
        }
        # Dedicated idle sampling; launch_marker normally cleans up immediately.
        # direct measurement using the same command path and a 1.0s settle.
        for i in range(idle_runs):
            marker = os.path.join(work, f"marker-idle2-{app['name']}-{i}")
            script = make_runner(work, f"idle2-{app['name']}-{i}", None, marker, 0.0)
            home = tempfile.mkdtemp(prefix=f"idle-home-{app['name']}-", dir=work)
            env = isolated_env(home, work)
            cfg = os.path.join(home, "config")
            if app["name"] == "ghostty":
                with open(cfg, "w") as f:
                    f.write("window-width = 80\nwindow-height = 24\n")
                    f.write(f"command = {script}\n")
                argv = [app["gui"], f"--config-file={cfg}", "--config-default-files=false"]
            else:
                with open(cfg, "w") as f:
                    f.write('shell-integration = "detect"\n')
                    f.write('auto-update = "off"\n')
                argv = [app["gui"], "--config", cfg, "--cols", "80", "--rows", "24", "--cmd", script]
            p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, env=env, start_new_session=True)
            t0 = time.perf_counter()
            while not os.path.exists(marker) and time.perf_counter() - t0 < 12:
                time.sleep(0.01)
            if os.path.exists(marker):
                time.sleep(1.0)
                try:
                    rss = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(p.pid)]).strip()) * 1024
                    idle_rss.append(rss)
                except Exception:
                    pass
            kill_tree(p, script)
            if os.path.exists(marker):
                try: os.remove(marker)
                except OSError: pass
        out["idle"][app["name"]] = {"rss_after_1s_bytes": dist(idle_rss), "raw_rss_bytes": idle_rss}

    # Throughput: empty baseline and payloads use the same runner and fixed delay.
    delay = 0.25
    baselines = {}
    for app in apps:
        vals = []
        for i in range(throughput_runs):
            marker = os.path.join(work, f"marker-empty-{app['name']}-{i}")
            script = make_runner(work, f"empty-{app['name']}-{i}", None, marker, delay)
            ok, ms, _ = launch_marker(app, script, marker, work, timeout=20.0)
            if not ok:
                raise RuntimeError(f"empty throughput marker timeout: {app['name']}")
            vals.append(ms)
        baselines[app["name"]] = dist(vals)
    for kind in ("plain", "ansi", "utf8", "scrollback"):
        out["throughput"][kind] = {}
        for app in apps:
            vals, rsss = [], []
            payload = payloads[kind]["path"]
            for i in range(throughput_runs):
                marker = os.path.join(work, f"marker-{kind}-{app['name']}-{i}")
                script = make_runner(work, f"{kind}-{app['name']}-{i}", payload, marker, delay)
                ok, ms, rss = launch_marker(app, script, marker, work, timeout=20.0)
                if not ok:
                    raise RuntimeError(f"throughput marker timeout: {app['name']} {kind}")
                vals.append(ms)
                if rss is not None:
                    rsss.append(rss)
            baseline_ms = baselines[app["name"]]["p50"]
            delta_ms = max(0.001, percentile(sorted(vals), 50) - baseline_ms)
            mib = payloads[kind]["bytes"] / (1024.0 * 1024.0)
            out["throughput"][kind][app["name"]] = {
                "payload_bytes": payloads[kind]["bytes"],
                "marker_ms": dist(vals),
                "raw_marker_ms": [round(v, 4) for v in vals],
                "baseline_marker_p50_ms": baseline_ms,
                "delta_p50_ms": round(delta_ms, 4),
                "throughput_mib_s_from_p50_delta": round(mib / (delta_ms / 1000.0), 3),
                "rss_at_marker_bytes": dist(rsss),
            }
    out["payloads"] = payloads
    out["baseline_marker_ms"] = baselines
    out["runner_delay_s"] = delay
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bloodtty-cli", required=True)
    ap.add_argument("--bloodtty-gui", required=True)
    ap.add_argument("--ghostty", default="/Applications/Ghostty.app/Contents/MacOS/ghostty")
    ap.add_argument("--json", default="target/bench/current.json")
    ap.add_argument("--cli-runs", type=int, default=30)
    ap.add_argument("--launch-runs", type=int, default=5)
    ap.add_argument("--throughput-runs", type=int, default=7)
    ap.add_argument("--idle-runs", type=int, default=3)
    ap.add_argument("--skip-gui", action="store_true")
    args = ap.parse_args()

    work = tempfile.mkdtemp(prefix="btbench-")
    result = {
        "schema": 2,
        "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "host": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu": subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"]).decode().strip(),
            "cores": int(subprocess.check_output(["sysctl", "-n", "hw.ncpu"]).decode().strip()),
            "memory_bytes": int(subprocess.check_output(["sysctl", "-n", "hw.memsize"]).decode().strip()),
            "macos": subprocess.check_output(["sw_vers", "-productVersion"]).decode().strip(),
            "loadavg": list(os.getloadavg()),
        },
        "binaries": {
            "bloodtty_cli": {"path": os.path.abspath(args.bloodtty_cli), "bytes": os.path.getsize(args.bloodtty_cli), "sha256": sha256_file(args.bloodtty_cli)},
            "bloodtty_gui": {"path": os.path.abspath(args.bloodtty_gui), "bytes": os.path.getsize(args.bloodtty_gui), "sha256": sha256_file(args.bloodtty_gui)},
            "ghostty": {"path": os.path.abspath(args.ghostty), "bytes": os.path.getsize(args.ghostty), "sha256": sha256_file(args.ghostty)},
        },
        "versions": {
            "bloodtty": subprocess.check_output([args.bloodtty_cli, "+version"]).decode().strip(),
            "ghostty": subprocess.check_output([args.ghostty, "+version"]).decode().splitlines()[0],
        },
        "settings": {"cli_runs": args.cli_runs, "launch_runs": args.launch_runs, "throughput_runs": args.throughput_runs, "idle_runs": args.idle_runs, "skip_gui": args.skip_gui},
    }
    try:
        cli_apps = [
            {"name": "ghostty", "exe": args.ghostty},
            {"name": "bloodtty", "exe": args.bloodtty_cli},
        ]
        commands = [
            ("version", "+version", []),
            ("show_config_default", "+show-config", ["--default"]),
            ("list_themes_plain", "+list-themes", []),
            ("list_keybinds_default", "+list-keybinds", ["--default"]),
        ]
        result["cli"] = {}
        for cmd_name, sub, extra in commands:
            entry = {}
            for app in cli_apps:
                entry[app["name"]] = measure_cli(
                    {"name": app["name"], "argv": [app["exe"], sub] + extra},
                    args.cli_runs, work,
                )
            result["cli"][cmd_name] = entry
        result["headless_bloodtty"] = {
            "demo_terminal": measure_headless(args.bloodtty_gui, ["--demo", "--headless-mode", "terminal"], min(args.launch_runs, 10), work),
            "cmd_true": measure_headless(args.bloodtty_gui, ["--cmd", "true"], min(args.launch_runs, 10), work),
        }
        if not args.skip_gui:
            apps = [
                {"name": "ghostty", "gui": args.ghostty},
                {"name": "bloodtty", "gui": args.bloodtty_gui},
            ]
            result["gui"] = measure_gui(apps, work, args.launch_runs, args.throughput_runs, args.idle_runs)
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
