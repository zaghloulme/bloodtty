#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BLOOD_BIN="${BLOOD:-blood}"
if ! command -v "$BLOOD_BIN" >/dev/null 2>&1 && [[ -x "$HOME/.blood/bin/blood" ]]; then
  BLOOD_BIN="$HOME/.blood/bin/blood"
fi
if ! command -v "$BLOOD_BIN" >/dev/null 2>&1; then
  echo "embed-smoke: blood compiler not found; install Blood or set BLOOD=/path/to/blood" >&2
  exit 127
fi

WORK="$ROOT/target/embed-smoke"
mkdir -p "$WORK"
(
  cd "$ROOT/embed"
  "$BLOOD_BIN" build --emit=cdylib --emit-header "$WORK/bloodtty_embed.h" \
    -o "$WORK/libbloodtty_embed.dylib" >/dev/null
)
clang -O2 -Wall -Wextra -o "$WORK/c_driver" \
  "$ROOT/embed/examples/c_driver.c" -I"$WORK" \
  "$WORK/libbloodtty_embed.dylib" -Wl,-rpath,"$WORK"
"$WORK/c_driver"

clang -O2 -Wall -Wextra -o "$WORK/minimal" \
  "$ROOT/embed/examples/minimal.c" -I"$WORK" \
  "$WORK/libbloodtty_embed.dylib" -Wl,-rpath,"$WORK"
"$WORK/minimal" | grep -q "hello from embedded Bloodtty"
