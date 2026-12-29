#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BLOOD_BIN="${BLOOD:-blood}"
if ! command -v "$BLOOD_BIN" >/dev/null 2>&1 && [[ -x "$HOME/.blood/bin/blood" ]]; then
  BLOOD_BIN="$HOME/.blood/bin/blood"
fi
if ! command -v "$BLOOD_BIN" >/dev/null 2>&1; then
  echo "esctest: blood compiler not found; install Blood or set BLOOD=/path/to/blood" >&2
  exit 127
fi

ESCTEST_REPO="https://github.com/ThomasDickey/esctest2"
ESCTEST_COMMIT="82893b9fcf97cedc5c856d70dc2fbfde8a3bc6bb"
WORK="$ROOT/target/esctest"
SUITE="$WORK/esctest2"
mkdir -p "$WORK"

if [[ ! -f "$SUITE/esctest/esctest.py" ]]; then
  echo "esctest: fetching pinned esctest2 ($ESCTEST_COMMIT)" >&2
  rm -rf "$SUITE"
  mkdir -p "$SUITE"
  curl -fsSL "$ESCTEST_REPO/archive/$ESCTEST_COMMIT.tar.gz" \
    | tar xz -C "$SUITE" --strip-components=1
fi

(
  cd "$ROOT/embed"
  "$BLOOD_BIN" build --emit=cdylib --emit-header "$WORK/bloodtty_embed.h" \
    -o "$WORK/libbloodtty_embed.dylib" >/dev/null
)

if [[ ! -x "$WORK/esctest-runner" || "$ROOT/scripts/esctest_runner.c" -nt "$WORK/esctest-runner" \
      || "$WORK/bloodtty_embed.h" -nt "$WORK/esctest-runner" ]]; then
  clang -O2 -Wall -Wextra -o "$WORK/esctest-runner" \
    "$ROOT/scripts/esctest_runner.c" \
    -I"$WORK" "$WORK/libbloodtty_embed.dylib" \
    -Wl,-rpath,"$WORK"
fi

ESCTEST_DIR="$SUITE/esctest" ESCTEST_LOG="$WORK/esctest.log" \
  "$WORK/esctest-runner" "$@"
