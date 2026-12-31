#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="${BLOODSHOT_REPO:-$HOME/Projects/bloodshot}"

[[ -d "$REPO/src/examples/flagship" ]] || {
  printf 'render-launch-film.sh: Bloodshot checkout not found at %s (set BLOODSHOT_REPO)\n' "$REPO" >&2
  exit 1
}
command -v ffmpeg >/dev/null 2>&1 || {
  printf 'render-launch-film.sh: ffmpeg is required for delivery encoding\n' >&2
  exit 1
}

mkdir -p "$REPO/assets/bloodtty"
cp "$ROOT/video/bloodtty.blood" "$REPO/src/examples/flagship/bloodtty.blood"
cp "$ROOT/assets/logo/bloodtty-logo-dark.png" "$REPO/assets/bloodtty/logo-dark.png"
cp "$ROOT/assets/logo/bloodtty-icon-rounded-clean.png" "$REPO/assets/bloodtty/icon.png"
cp "$ROOT/assets/screenshots/truecolor.png" "$REPO/assets/bloodtty/truecolor.png"
cp "$ROOT/assets/screenshots/graphics.png" "$REPO/assets/bloodtty/graphics.png"
cp "$ROOT/assets/screenshots/splits.png" "$REPO/assets/bloodtty/splits.png"
cp "$ROOT/assets/screenshots/palette.png" "$REPO/assets/bloodtty/palette.png"

cd "$REPO"
./scripts/bloodshot build bloodtty
mkdir -p target
BLOODSHOT_DENOISE=oidn ./target/bloodtty --render target/bloodtty-film.mp4 --no-verify

ffmpeg -y -loglevel error -i target/bloodtty-film.mp4 \
  -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -movflags +faststart -c:a copy \
  "$ROOT/assets/video/bloodtty-launch.mp4"
ffmpeg -y -loglevel error -ss 37.5 -i "$ROOT/assets/video/bloodtty-launch.mp4" \
  -frames:v 1 -update 1 "$ROOT/assets/video/bloodtty-launch-poster.png"

ls -lh "$ROOT/assets/video/bloodtty-launch.mp4" "$ROOT/assets/video/bloodtty-launch-poster.png"
