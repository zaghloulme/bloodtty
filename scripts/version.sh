#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-show}"

case "$MODE" in
  show|check|--check|sync|--sync) ;;
  -h|--help)
    cat <<'EOF'
usage: scripts/version.sh [show|check|sync]

Read the Bloodtty version from package.blood and keep generated/manifest copies in sync.

  show    print the version from package.blood (default)
  check   fail if any version surface disagrees with package.blood
  sync    rewrite the version surfaces from package.blood
EOF
    exit 0
    ;;
  *)
    printf 'version.sh: unknown mode: %s\n' "$MODE" >&2
    exit 2
    ;;
esac

python3 - "$ROOT" "$MODE" <<'PY'
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
mode = sys.argv[2]
if mode.startswith("--"):
    mode = mode[2:]

pkg_text = (root / "package.blood").read_text()
m = re.search(r'^\s*version:\s*"([^"]+)"', pkg_text, re.M)
if not m:
    sys.stderr.write("version.sh: package.blood has no version field\n")
    sys.exit(1)
version = m.group(1)

SURFACES = [
    ("core/package.blood", r'(version:\s*")[^"]+(")', 1),
    ("cli/package.blood", r'(version:\s*")[^"]+(")', 1),
    ("embed/package.blood", r'(version:\s*")[^"]+(")', 1),
    ("core/args.blood", r'(pub const VERSION_TRIPLE: str = ")[^"]+(")', 1),
    ("core/args.blood", r'(pub const VERSION: str = "bloodtty )[^"]+(")', 1),
    ("embed/terminal.blood", r'(pub const VERSION: str = ")[^"]+(")', 1),
    (".github/ISSUE_TEMPLATE/bug_report.yml", r'(placeholder: "Bloodtty \(bloodtty\) )[^"]+(")', 1),
]

errors = []
for rel, pattern, count in SURFACES:
    path = root / rel
    text = path.read_text()
    regex = re.compile(pattern)
    found = len(regex.findall(text))
    if found != count:
        errors.append(f"{rel}: expected {count} version slot(s) for {pattern!r}, found {found}")
        continue
    updated = regex.sub(lambda mo: mo.group(1) + version + mo.group(2), text)
    if mode == "check":
        if updated != text:
            errors.append(f"{rel}: version does not match package.blood ({version})")
    elif mode == "sync":
        if updated != text:
            path.write_text(updated)

if mode == "show":
    print(version)
elif errors:
    for err in errors:
        sys.stderr.write(f"version.sh: {err}\n")
    sys.exit(1)
elif mode == "check":
    print(f"version {version}: all surfaces in sync")
PY
