#!/usr/bin/env bash
set -euo pipefail
args=()
link_strip=0
for a in "$@"; do
  if [[ "$a" == "-Wl,-dead_strip" ]]; then
    link_strip=1
  fi
done
for a in "$@"; do
  if [[ "$a" == "-O3" ]]; then
    args+=("-Oz")
  else
    args+=("$a")
  fi
done
if [[ "$link_strip" == "1" ]]; then
  args+=("-Wl,-no_compact_unwind")
fi
if [[ -n "${BLOODTTY_REAL_CLANG:-}" ]]; then
  exec "$BLOODTTY_REAL_CLANG" "${args[@]}"
fi
if [[ -x /usr/bin/clang ]]; then
  exec /usr/bin/clang "${args[@]}"
fi
exec xcrun clang "${args[@]}"
