#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  printf 'usage: scripts/bench.sh <bloodtty-cli> [bloodtty-gui]\n' >&2
  exit 2
fi

CLI="$1"
GUI="${2:-}"
[[ -x "$CLI" ]] || { printf 'bench.sh: CLI binary not executable: %s\n' "$CLI" >&2; exit 1; }
if [[ -n "$GUI" && ! -x "$GUI" ]]; then
  printf 'bench.sh: GUI binary not executable: %s\n' "$GUI" >&2
  exit 1
fi

CLI="$CLI" GUI="$GUI" python3 - <<'PY'
import os, statistics, subprocess, sys, tempfile, time

cli = os.environ["CLI"]
gui = os.environ.get("GUI", "")

def timed(cmd, runs):
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        times.append((time.perf_counter() - t0) * 1000.0)
    times.sort()
    return statistics.median(times), times[int(len(times) * 0.95) - 1]

def mib(path):
    return os.path.getsize(path) / (1024.0 * 1024.0)

cli_med, cli_p95 = timed([cli, "+version"], 25)
print(f"cli_binary_mib={mib(cli):.2f}")
print(f"cli_version_median_ms={cli_med:.2f}")
print(f"cli_version_p95_ms={cli_p95:.2f}")

if gui:
    print(f"gui_binary_mib={mib(gui):.2f}")
    with tempfile.TemporaryDirectory(prefix="bloodtty-bench-") as td:
        shot = os.path.join(td, "shot.png")
        med, p95 = timed([gui, "--demo", "--headless-mode", "terminal", "--screenshot", shot], 5)
        print(f"headless_render_median_ms={med:.1f}")
        print(f"headless_render_p95_ms={p95:.1f}")
PY
