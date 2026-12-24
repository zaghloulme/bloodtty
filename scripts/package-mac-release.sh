#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/package-mac-release.sh [OPTIONS]

Build a universal (arm64 + x86_64) Bloodtty.app and package a zip and DMG.

  --version <ver>       Release version (default: package.blood version)
  --build-number <n>    CFBundleVersion (default: 1)
  --out <dir>           Output directory (default: target/release)
  --no-smoke            Skip the local smoke checks
  -h, --help            Print this usage message
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
OUT_DIR="$REPO_ROOT/target/release"
VERSION=""
BUILD_NUMBER="${BLOODTTY_BUILD_NUMBER:-1}"
DO_SMOKE=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version) VERSION="${2:-}"; shift 2 ;;
    --build-number) BUILD_NUMBER="${2:-}"; shift 2 ;;
    --out) OUT_DIR="${2:-}"; shift 2 ;;
    --no-smoke) DO_SMOKE=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'package-mac-release.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

if [[ -z "$VERSION" ]]; then
  VERSION="$(sed -nE 's/^[[:space:]]*version:[[:space:]]*"([^"]+)".*/\1/p' "$REPO_ROOT/package.blood" | head -n 1)"
fi
[[ -n "$VERSION" ]] || { printf 'package-mac-release.sh: could not determine version\n' >&2; exit 1; }
if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
mkdir -p "$OUT_DIR"
MAC_OUT="$OUT_DIR/mac"

"$SCRIPT_DIR/package-mac.sh" --arch universal --out "$MAC_OUT" --version "$VERSION" --build-number "$BUILD_NUMBER"
APP="$MAC_OUT/Bloodtty.app"
[[ -d "$APP" ]] || { printf 'package-mac-release.sh: missing app bundle: %s\n' "$APP" >&2; exit 1; }

for bin in bloodtty bloodtty-gui; do
  archs="$(lipo -archs "$APP/Contents/MacOS/$bin")"
  case " $archs " in
    *" arm64 "*) ;;
    *) printf 'package-mac-release.sh: %s is missing arm64 slice (%s)\n' "$bin" "$archs" >&2; exit 1 ;;
  esac
  case " $archs " in
    *" x86_64 "*) ;;
    *) printf 'package-mac-release.sh: %s is missing x86_64 slice (%s)\n' "$bin" "$archs" >&2; exit 1 ;;
  esac
done
codesign --verify --deep --strict "$APP"

if [[ "$DO_SMOKE" == "1" ]]; then
  cli_out="$("$APP/Contents/MacOS/bloodtty" +version)"
  case "$cli_out" in
    *"$VERSION"*) ;;
    *) printf 'package-mac-release.sh: CLI version mismatch: %s\n' "$cli_out" >&2; exit 1 ;;
  esac
  doc_out="$("$APP/Contents/MacOS/bloodtty" +explain-config --option=background-opacity)"
  case "$doc_out" in
    *[Oo]pacity*) ;;
    *) printf 'package-mac-release.sh: bundled docs lookup failed\n' >&2; exit 1 ;;
  esac
  shot="$OUT_DIR/smoke-macos.png"
  rm -f "$shot"
  "$APP/Contents/MacOS/bloodtty-gui" --demo --headless-mode terminal --screenshot "$shot" >/dev/null 2>&1
  [[ -s "$shot" ]] || { printf 'package-mac-release.sh: headless screenshot smoke test failed\n' >&2; exit 1; }
  file "$shot" | grep -q 'PNG image' || { printf 'package-mac-release.sh: smoke screenshot is not a PNG\n' >&2; exit 1; }
fi

ZIP="$OUT_DIR/Bloodtty-$VERSION-macos-universal.zip"
rm -f "$ZIP"
ditto -c -k --keepParent "$APP" "$ZIP"

DMG="$OUT_DIR/Bloodtty-$VERSION-macos-universal.dmg"
DMG_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-dmg.XXXXXX")"
cleanup() { rm -rf "$DMG_ROOT"; }
trap cleanup EXIT
ditto "$APP" "$DMG_ROOT/Bloodtty.app"
ln -s /Applications "$DMG_ROOT/Applications"
rm -f "$DMG"
hdiutil create -quiet -volname "Bloodtty $VERSION" -srcfolder "$DMG_ROOT" -ov -format UDZO "$DMG"
cleanup
trap - EXIT

printf 'mac zip: %s\n' "$ZIP"
printf 'mac dmg: %s\n' "$DMG"
