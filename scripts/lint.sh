#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BLOOD_BIN="${BLOOD:-blood}"
if ! command -v "$BLOOD_BIN" >/dev/null 2>&1 && [[ -x "$HOME/.blood/bin/blood" ]]; then
  BLOOD_BIN="$HOME/.blood/bin/blood"
fi
if ! command -v "$BLOOD_BIN" >/dev/null 2>&1; then
  echo "lint: blood compiler not found; install Blood or set BLOOD=/path/to/blood" >&2
  exit 127
fi

cd "$ROOT"

"$BLOOD_BIN" check
"$BLOOD_BIN" lint bloodtty core cli
"$BLOOD_BIN" test
"$ROOT/scripts/version.sh" --check
