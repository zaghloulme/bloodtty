#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/bench.sh [OPTIONS] <bloodtty-cli> [bloodtty-gui]

Measure CLI and headless GUI latency, peak RSS, binary size and output checksums.
Run it on a fresh release build before and after a change.

Options:
  --json             print the result JSON instead of text
  --save PATH        write the result JSON to PATH
  --compare PATH     compare against a prior JSON and fail on regressions
  --check PATH       alias for --compare
  --threshold PCT    allowed regression percent for --compare (default: 5)
  --runs N           repetitions per measurement (default: 15)
  -h, --help         print this help
EOF
}

RUNS=15
THRESHOLD=5
JSON_ONLY=0
SAVE_PATH=""
COMPARE_PATH=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --json) JSON_ONLY=1; shift ;;
    --save)
      [[ $# -ge 2 ]] || { printf 'bench.sh: --save requires a path\n' >&2; exit 2; }
      SAVE_PATH="$2"; shift 2 ;;
    --compare|--check)
      [[ $# -ge 2 ]] || { printf 'bench.sh: %s requires a path\n' "$1" >&2; exit 2; }
      COMPARE_PATH="$2"; shift 2 ;;
    --threshold)
      [[ $# -ge 2 ]] || { printf 'bench.sh: --threshold requires a percent\n' >&2; exit 2; }
      THRESHOLD="$2"; shift 2 ;;
    --runs)
      [[ $# -ge 2 ]] || { printf 'bench.sh: --runs requires a count\n' >&2; exit 2; }
      RUNS="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    --) shift; break ;;
    -*) printf 'bench.sh: unknown option: %s\n' "$1" >&2; usage >&2; exit 2 ;;
    *) break ;;
  esac
done

if [[ $# -lt 1 ]]; then
  usage >&2
  exit 2
fi

CLI="$1"
GUI="${2:-}"
[[ -x "$CLI" ]] || { printf 'bench.sh: CLI binary not executable: %s\n' "$CLI" >&2; exit 1; }
if [[ -n "$GUI" && ! -x "$GUI" ]]; then
  printf 'bench.sh: GUI binary not executable: %s\n' "$GUI" >&2
  exit 1
fi
[[ "$RUNS" =~ ^[0-9]+$ && "$RUNS" -ge 1 ]] || { printf 'bench.sh: invalid --runs: %s\n' "$RUNS" >&2; exit 2; }

CLI="$CLI" GUI="$GUI" RUNS="$RUNS" THRESHOLD="$THRESHOLD" JSON_ONLY="$JSON_ONLY" \
SAVE_PATH="$SAVE_PATH" COMPARE_PATH="$COMPARE_PATH" python3 - <<'PY'
import datetime
import hashlib
import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

cli = os.environ["CLI"]
gui = os.environ.get("GUI", "")
runs = int(os.environ["RUNS"])
threshold = float(os.environ["THRESHOLD"])
json_only = os.environ.get("JSON_ONLY", "0") == "1"
save_path = os.environ.get("SAVE_PATH", "")
compare_path = os.environ.get("COMPARE_PATH", "")

DEVNULL = subprocess.DEVNULL
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def eprint(*args):
    print(*args, file=sys.stderr)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def isolated_env(home, tmpdir):
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("BLOODTTY_", "XDG_"))
    }
    env["HOME"] = home
    env["TMPDIR"] = tmpdir
    env.setdefault("PATH", "/usr/bin:/bin:/usr/sbin:/sbin")
    env.setdefault("LANG", "C")
    return env


def one_run(cmd, env):
    """Run cmd once; return (elapsed_ms, exit_code, max_rss_bytes)."""
    stdin = DEVNULL
    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdin=stdin, stdout=DEVNULL, stderr=DEVNULL, env=env)
    _, status, ru = os.wait4(proc.pid, 0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    code = os.waitstatus_to_exitcode(status)
    proc.returncode = code
    max_rss_bytes = ru.ru_maxrss
    if sys.platform != "darwin":
        max_rss_bytes *= 1024
    return elapsed_ms, code, max_rss_bytes


def capture_output(cmd, env):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    return proc.returncode, proc.stdout, proc.stderr


def stats(sample):
    ordered = sorted(sample)
    n = len(ordered)
    p95_index = max(0, min(n - 1, int(0.95 * n) - 1))
    return {
        "n": n,
        "min": ordered[0],
        "max": ordered[-1],
        "median": ordered[n // 2] if n % 2 == 1 else statistics.median(ordered),
        "p95": ordered[p95_index],
    }


def measure(cmd, env, reps, verify_output=False, warmup=1):
    for _ in range(warmup):
        _, code, _ = one_run(cmd, env)
        if code != 0:
            raise RuntimeError(f"warmup failed ({code}): {' '.join(cmd)}")
    times = []
    rss = []
    for _ in range(reps):
        elapsed, code, max_rss = one_run(cmd, env)
        if code != 0:
            raise RuntimeError(f"command failed ({code}): {' '.join(cmd)}")
        times.append(elapsed)
        rss.append(max_rss)
    result = {
        "runs": reps,
        "median_ms": round(stats(times)["median"], 3),
        "p95_ms": round(stats(times)["p95"], 3),
        "min_ms": round(stats(times)["min"], 3),
        "max_ms": round(stats(times)["max"], 3),
        "max_rss_bytes": max(rss),
        "median_rss_bytes": int(statistics.median(rss)),
    }
    if verify_output:
        code, out, err = capture_output(cmd, env)
        if code != 0:
            raise RuntimeError(f"output capture failed ({code}): {' '.join(cmd)}: {err[:200]!r}")
        result["stdout_bytes"] = len(out)
        result["stdout_sha256"] = hashlib.sha256(out).hexdigest()
    return result


def measure_headless(gui_bin, args, env, reps):
    timings = []
    rss = []
    png_sizes = []
    ok = True
    with tempfile.TemporaryDirectory(prefix="bloodtty-bench-out-") as outdir:
        shot = os.path.join(outdir, "shot.png")
        cmd = [gui_bin] + args + ["--screenshot", shot]
        for i in range(reps + 1):
            if os.path.exists(shot):
                os.remove(shot)
            elapsed, code, max_rss = one_run(cmd, env)
            if code != 0 or not os.path.exists(shot):
                ok = False
                break
            with open(shot, "rb") as f:
                head = f.read(8)
            if head != PNG_SIGNATURE:
                ok = False
                break
            if i == 0:
                continue
            png_sizes.append(os.path.getsize(shot))
            timings.append(elapsed)
            rss.append(max_rss)
    if not ok or not timings:
        raise RuntimeError(f"headless render failed: {' '.join(args)}")
    return {
        "runs": reps,
        "median_ms": round(stats(timings)["median"], 3),
        "p95_ms": round(stats(timings)["p95"], 3),
        "min_ms": round(stats(timings)["min"], 3),
        "max_ms": round(stats(timings)["max"], 3),
        "max_rss_bytes": max(rss),
        "median_rss_bytes": int(statistics.median(rss)),
        "png_bytes": int(statistics.median(png_sizes)),
        "png_ok": True,
    }


def run_bench():
    work = tempfile.mkdtemp(prefix="bloodtty-bench-")
    try:
        home = os.path.join(work, "home")
        tmp = os.path.join(work, "tmp")
        os.makedirs(home)
        os.makedirs(tmp)
        env = isolated_env(home, tmp)

        result = {
            "schema": 1,
            "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "platform": {
                "system": platform.system(),
                "release": platform.release(),
                "machine": platform.machine(),
            },
            "binaries": {
                "cli": {
                    "path": os.path.abspath(cli),
                    "bytes": os.path.getsize(cli),
                    "sha256": sha256_file(cli),
                }
            },
            "cli": {},
            "headless": {},
        }
        if gui:
            result["binaries"]["gui"] = {
                "path": os.path.abspath(gui),
                "bytes": os.path.getsize(gui),
                "sha256": sha256_file(gui),
            }

        cli_cases = [
            ("version", ["+version"]),
            ("show_config_default", ["+show-config", "--default"]),
            ("list_actions", ["+list-actions"]),
            ("list_keybinds_default", ["+list-keybinds", "--default"]),
        ]
        for name, args in cli_cases:
            result["cli"][name] = measure([cli] + args, env, runs, verify_output=True)

        # Cold theme listing: a fresh HOME per run so the theme-list cache is absent.
        cold_times = []
        cold_rss = []
        for i in range(min(3, runs)):
            cold_home = os.path.join(work, f"cold-home-{i}")
            os.makedirs(cold_home)
            cold_env = isolated_env(cold_home, tmp)
            elapsed, code, max_rss = one_run([cli, "+list-themes"], cold_env)
            if code != 0:
                raise RuntimeError("+list-themes cold run failed")
            cold_times.append(elapsed)
            cold_rss.append(max_rss)
        result["cli"]["list_themes_cold"] = {
            "runs": len(cold_times),
            "median_ms": round(stats(cold_times)["median"], 3),
            "p95_ms": round(stats(cold_times)["p95"], 3),
            "min_ms": round(stats(cold_times)["min"], 3),
            "max_ms": round(stats(cold_times)["max"], 3),
            "max_rss_bytes": max(cold_rss),
            "median_rss_bytes": int(statistics.median(cold_rss)),
        }
        # Warm theme listing: same HOME, cache created by the first run.
        warm_home = os.path.join(work, "warm-home")
        os.makedirs(warm_home)
        warm_env = isolated_env(warm_home, tmp)
        warm = measure([cli, "+list-themes"], warm_env, runs, verify_output=True)
        result["cli"]["list_themes_warm"] = warm

        if gui:
            demo_modes = ["terminal", "settings", "palette", "splits"]
            for mode in demo_modes:
                result["headless"][f"demo_{mode}"] = measure_headless(
                    gui,
                    ["--demo", "--headless-mode", mode],
                    env,
                    min(runs, 10),
                )
            result["headless"]["cmd_true"] = measure_headless(
                gui,
                ["--cmd", "true"],
                env,
                min(runs, 10),
            )
        return result
    finally:
        shutil.rmtree(work, ignore_errors=True)


def iter_gate_metrics(obj, prefix=""):
    """Yield (path, baseline_value, current_value, kind) for comparable leaves."""
    if isinstance(obj, dict):
        if "median_ms" in obj and "p95_ms" in obj:
            path = prefix or "metric"
            yield (f"{path}.median_ms", "median_ms", obj.get("median_ms"))
            yield (f"{path}.p95_ms", "p95_ms", obj.get("p95_ms"))
            if "max_rss_bytes" in obj:
                yield (f"{path}.max_rss_bytes", "max_rss_bytes", obj.get("max_rss_bytes"))
            return
        for k, v in obj.items():
            yield from iter_gate_metrics(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(obj, dict) is False and isinstance(obj, (int, float)) and prefix.endswith(".bytes"):
        yield (prefix, "bytes", obj)


def compare(baseline, current):
    failures = []
    improvements = []
    missing = []
    base_flat = {p: v for p, _, v in iter_gate_metrics(baseline)}
    cur_flat = {p: v for p, _, v in iter_gate_metrics(current)}
    for path, cur in sorted(cur_flat.items()):
        if path not in base_flat:
            continue
        base = base_flat[path]
        if base is None or cur is None:
            continue
        if base == 0:
            continue
        if cur > base:
            pct = (cur - base) / base * 100.0
            if pct > threshold:
                failures.append((path, base, cur, pct))
            else:
                improvements.append((path, base, cur, pct))
        elif cur < base:
            improvements.append((path, base, cur, (cur - base) / base * 100.0))
    for path in sorted(base_flat):
        if path not in cur_flat:
            missing.append(path)
    return failures, improvements, missing


def print_human(result):
    def mib(n):
        return n / (1024.0 * 1024.0)
    for label, info in result["binaries"].items():
        print(f"{label}_binary_mib={mib(info['bytes']):.2f}")
    for group in ("cli", "headless"):
        for name, info in result.get(group, {}).items():
            extras = ""
            if "stdout_bytes" in info:
                extras += f" stdout_bytes={info['stdout_bytes']}"
            if "png_bytes" in info:
                extras += f" png_bytes={info['png_bytes']}"
            print(
                f"{group}.{name} median_ms={info['median_ms']:.3f} "
                f"p95_ms={info['p95_ms']:.3f} max_rss_mib={mib(info['max_rss_bytes']):.2f} "
                f"runs={info['runs']}{extras}"
            )


def main():
    try:
        result = run_bench()
    except Exception as exc:
        eprint(f"bench.sh: {exc}")
        sys.exit(1)

    if save_path:
        with open(save_path, "w") as f:
            json.dump(result, f, indent=2, sort_keys=True)
            f.write("\n")

    exit_code = 0
    if compare_path:
        try:
            with open(compare_path) as f:
                baseline = json.load(f)
        except Exception as exc:
            eprint(f"bench.sh: cannot read baseline {compare_path}: {exc}")
            sys.exit(2)
        failures, changes, missing = compare(baseline, result)
        if failures:
            exit_code = 1
            eprint(f"bench.sh: {len(failures)} regression(s) exceed {threshold:.1f}%:")
            for path, base, cur, pct in failures:
                eprint(f"  {path}: {base} -> {cur} (+{pct:.1f}%)")
        else:
            eprint(f"bench.sh: PASS against {compare_path} (threshold {threshold:.1f}%)")
        for path, base, cur, pct in changes:
            if pct != 0:
                eprint(f"  changed {path}: {base} -> {cur} ({pct:+.1f}%)")
        for path in missing:
            eprint(f"  missing in run: {path}")

    if json_only:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print_human(result)
    sys.exit(exit_code)


main()
PY
