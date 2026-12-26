#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SITE="$ROOT/site"
PUB="$SITE/public"

rm -rf "$PUB/brand" "$PUB/screenshots" "$PUB/media" "$PUB/press"
mkdir -p "$PUB/brand" "$PUB/screenshots" "$PUB/media" "$PUB/press"

cp -f "$ROOT"/assets/logo/* "$PUB/brand/"
cp -f "$ROOT/assets/screenshots/demo.png" "$PUB/screenshots/demo.png"
cp -f "$ROOT/assets/screenshots/splits.png" "$PUB/screenshots/splits.png"
cp -f "$ROOT/assets/screenshots/settings.png" "$PUB/screenshots/settings.png"
cp -f "$ROOT/assets/screenshots/palette.png" "$PUB/screenshots/command-palette.png"
cp -f "$ROOT/scripts/install.sh" "$PUB/install.sh"
cp -f "$ROOT/scripts/uninstall.sh" "$PUB/uninstall.sh"
chmod 0755 "$PUB/install.sh" "$PUB/uninstall.sh"
if [[ -f "$ROOT/press/media/bloodtty-demo.mp4" ]]; then
  cp -f "$ROOT/press/media/bloodtty-demo.mp4" "$PUB/media/bloodtty-demo.mp4"
fi
if [[ -f "$ROOT/press/media/poster.png" ]]; then
  cp -f "$ROOT/press/media/poster.png" "$PUB/media/poster.png"
fi

TMP="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-press.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
shopt -s nullglob
for f in "$ROOT"/press/*.md; do
  cp -f "$f" "$TMP/"
done
shopt -u nullglob
mkdir -p "$TMP/brand" "$TMP/screenshots" "$TMP/media"
cp -f "$ROOT"/assets/logo/* "$TMP/brand/"
cp -f "$ROOT/assets/screenshots/demo.png" "$TMP/screenshots/demo.png"
cp -f "$ROOT/assets/screenshots/splits.png" "$TMP/screenshots/splits.png"
cp -f "$ROOT/assets/screenshots/settings.png" "$TMP/screenshots/settings.png"
cp -f "$ROOT/assets/screenshots/palette.png" "$TMP/screenshots/command-palette.png"
if [[ -f "$ROOT/press/media/bloodtty-demo.mp4" ]]; then
  cp -f "$ROOT/press/media/bloodtty-demo.mp4" "$TMP/media/bloodtty-demo.mp4"
fi
if [[ -f "$ROOT/press/media/poster.png" ]]; then
  cp -f "$ROOT/press/media/poster.png" "$TMP/media/poster.png"
fi
(cd "$TMP" && zip -qr "$PUB/press/bloodtty-press-kit.zip" .)
