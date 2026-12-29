#!/usr/bin/env python3
"""End-to-end AppKit/PTY smoke test for Bloodtty XTWINOPS window support.

Launches the real Bloodtty GUI binary with a temporary valid TOML config and a
Python command running inside its PTY.  The command sends XTWINOPS queries and
window operations, reads terminal replies from its own stdin, and writes them
to a marker file.  The harness then checks geometry/state responses and that
iconify/deiconify and move operations reached the AppKit window host.
"""
import argparse
import ast
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time

QUERY_SCRIPT = r'''#!/usr/bin/env python3
import os, select, sys, time, tty

out_path, marker_path = sys.argv[1], sys.argv[2]
fd = 0
try:
    tty.setraw(fd)
except Exception:
    pass

def write_query(seq, expect_replies=1, timeout=2.0):
    os.write(1, seq)
    buf = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        r, _, _ = select.select([fd], [], [], 0.05)
        if not r:
            continue
        try:
            d = os.read(fd, 4096)
        except OSError:
            break
        if not d:
            break
        buf += d
        if buf.count(b"t") >= expect_replies and b"\x1b[" in buf:
            time.sleep(0.02)
            r2, _, _ = select.select([fd], [], [], 0.02)
            if r2:
                try:
                    buf += os.read(fd, 4096)
                except OSError:
                    pass
            break
    return buf

def one(seq, timeout=2.0):
    return write_query(seq, 1, timeout).decode("latin-1", "replace")

def send(seq):
    os.write(1, seq)

def settle(seconds=0.25):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        r, _, _ = select.select([fd], [], [], 0.02)
        if r:
            try:
                os.read(fd, 4096)
            except OSError:
                pass

results = {}
for name, seq in [
    ("state", b"\x1b[11t"),
    ("position", b"\x1b[13t"),
    ("size_px", b"\x1b[14t"),
    ("screen_px", b"\x1b[15t"),
    ("char_px", b"\x1b[16t"),
    ("text_chars", b"\x1b[18t"),
    ("display_chars", b"\x1b[19t"),
]:
    results[name] = one(seq)

send(b"\x1b[3;140;160t")
settle(0.3)
results["position_after_move"] = one(b"\x1b[13t")

send(b"\x1b[2t")
settle(0.5)
results["state_after_iconify"] = one(b"\x1b[11t")
send(b"\x1b[1t")
settle(0.5)
results["state_after_deiconify"] = one(b"\x1b[11t")

with open(out_path, "w") as f:
    for k, v in results.items():
        f.write(f"{k}={v!r}\n")
with open(marker_path, "w") as f:
    f.write("done\n")
time.sleep(5)
'''

CSI_T_RE = re.compile(r"\x1b\[([0-9;]+)t")


def last_params(value):
    matches = CSI_T_RE.findall(value)
    if not matches:
        return None
    return [int(x) for x in matches[-1].split(";")]


def wait_file(path, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if os.path.exists(path):
            return True
        time.sleep(0.02)
    return False


def kill_tree(p, work):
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
        subprocess.run(["pkill", "-f", work], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=2)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bloodtty-gui", required=True)
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    gui = os.path.abspath(args.bloodtty_gui)
    if not os.path.isfile(gui):
        raise SystemExit(f"macos-window-smoke: missing GUI binary: {gui}")

    work = tempfile.mkdtemp(prefix="bloodtty-window-smoke-")
    result = {"binary": gui, "ok": False, "checks": {}, "raw": {}}
    try:
        home = os.path.join(work, "home")
        os.makedirs(home)
        cfg = os.path.join(home, "config.toml")
        with open(cfg, "w") as f:
            f.write('shell-integration = "none"\n')
            f.write('auto-update = "off"\n')
        script = os.path.join(work, "query.py")
        with open(script, "w") as f:
            f.write(QUERY_SCRIPT)
        os.chmod(script, 0o755)
        out_path = os.path.join(work, "replies.txt")
        marker = os.path.join(work, "done")
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("BLOODTTY_", "XDG_"))}
        env["HOME"] = home
        env["TMPDIR"] = os.path.join(work, "tmp")
        os.makedirs(env["TMPDIR"], exist_ok=True)
        env.setdefault("PATH", "/usr/bin:/bin:/usr/sbin:/sbin")
        argv = [gui, "--config", cfg, "--cols", "80", "--rows", "25",
                "--cmd", f"{script} {out_path} {marker}"]
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=env, start_new_session=True)
        if not wait_file(marker, 25.0):
            raise RuntimeError("XTWINOPS query script did not finish")
        kill_tree(p, work)
        raw = {}
        with open(out_path) as f:
            for line in f:
                if "=" in line:
                    k, v = line.rstrip("\n").split("=", 1)
                    raw[k] = eval(v, {"__builtins__": {}}, {})  # latin-1 repr
        result["raw"] = raw
        parsed = {}
        for k in ("state", "position", "size_px", "screen_px", "char_px",
                  "text_chars", "display_chars", "position_after_move",
                  "state_after_iconify", "state_after_deiconify"):
            if k in raw:
                parsed[k] = last_params(raw[k])
        result["parsed"] = parsed

        def check(name, cond):
            result["checks"][name] = bool(cond)

        check("state_normal", parsed.get("state") == [1])
        pos = parsed.get("position")
        check("position", pos is not None and len(pos) >= 3 and pos[0] == 3)
        size_px = parsed.get("size_px")
        check("size_px", size_px is not None and len(size_px) >= 3
              and size_px[0] == 4 and size_px[1] > 0 and size_px[2] > 0)
        screen_px = parsed.get("screen_px")
        check("screen_px", screen_px is not None and len(screen_px) >= 3
              and screen_px[0] == 5 and screen_px[1] > 0 and screen_px[2] > 0)
        char_px = parsed.get("char_px")
        check("char_px", char_px is not None and len(char_px) >= 3
              and char_px[0] == 6 and char_px[1] > 0 and char_px[2] > 0)
        text_chars = parsed.get("text_chars")
        check("text_chars", text_chars is not None and len(text_chars) >= 3
              and text_chars[0] == 8 and text_chars[1] > 0 and text_chars[2] > 0)
        disp_chars = parsed.get("display_chars")
        check("display_chars", disp_chars is not None and len(disp_chars) >= 3
              and disp_chars[0] == 9 and disp_chars[1] > 0 and disp_chars[2] > 0)
        moved = parsed.get("position_after_move")
        check("move_applied", moved is not None and len(moved) >= 3
              and abs(moved[1] - 140) <= 8 and abs(moved[2] - 160) <= 8)
        check("iconified_state", parsed.get("state_after_iconify") == [2])
        check("deiconified_state", parsed.get("state_after_deiconify") == [1])
        result["ok"] = all(result["checks"].values())
    except Exception as exc:
        result["error"] = str(exc)
        result["ok"] = False
    finally:
        shutil.rmtree(work, ignore_errors=True)

    if args.json:
        with open(args.json, "w") as f:
            json.dump(result, f, indent=2, sort_keys=True)
            f.write("\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
