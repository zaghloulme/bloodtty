#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/make-mac-dmg.sh --app <Bloodtty.app> --out <file.dmg> --version <ver> [OPTIONS]

Create a polished macOS disk image with an Applications symlink and drop target.
Finder layout is best effort; the script falls back to a plain hdiutil UDZO image.

  --app <path>          Application bundle to package (required)
  --out <path>          Output DMG path (required)
  --version <ver>       Version used in the volume name (required)
  --volname <name>      Volume name (default: Bloodtty <version>)
  --background <png>    Background image (default: packaging/dmg/background.png)
  --no-layout           Skip Finder AppleScript layout and use plain hdiutil
  -h, --help            Print this usage message
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
APP=""
OUT=""
VERSION=""
VOLNAME=""
BACKGROUND="$REPO_ROOT/packaging/dmg/background.png"
NO_LAYOUT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --app)
      [[ $# -ge 2 ]] || { printf 'make-mac-dmg.sh: missing value for --app\n' >&2; exit 2; }
      APP="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || { printf 'make-mac-dmg.sh: missing value for --out\n' >&2; exit 2; }
      OUT="$2"; shift 2 ;;
    --version)
      [[ $# -ge 2 ]] || { printf 'make-mac-dmg.sh: missing value for --version\n' >&2; exit 2; }
      VERSION="$2"; shift 2 ;;
    --volname)
      [[ $# -ge 2 ]] || { printf 'make-mac-dmg.sh: missing value for --volname\n' >&2; exit 2; }
      VOLNAME="$2"; shift 2 ;;
    --background)
      [[ $# -ge 2 ]] || { printf 'make-mac-dmg.sh: missing value for --background\n' >&2; exit 2; }
      BACKGROUND="$2"; shift 2 ;;
    --no-layout) NO_LAYOUT=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'make-mac-dmg.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

[[ "$(uname -s)" == "Darwin" ]] || { printf 'make-mac-dmg.sh: macOS is required\n' >&2; exit 1; }
[[ -n "$APP" && -d "$APP" ]] || { printf 'make-mac-dmg.sh: app bundle not found: %s\n' "$APP" >&2; exit 1; }
[[ -n "$OUT" ]] || { printf 'make-mac-dmg.sh: --out is required\n' >&2; exit 2; }
[[ -n "$VERSION" ]] || { printf 'make-mac-dmg.sh: --version is required\n' >&2; exit 2; }
if [[ -z "$VOLNAME" ]]; then VOLNAME="Bloodtty $VERSION"; fi
command -v hdiutil >/dev/null 2>&1 || { printf 'make-mac-dmg.sh: hdiutil is required\n' >&2; exit 1; }
command -v ditto >/dev/null 2>&1 || { printf 'make-mac-dmg.sh: ditto is required\n' >&2; exit 1; }

APP_BASE="$(basename "$APP")"
TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-dmg.XXXXXX")"
DMG_SRC="$TMP_DIR/src"
RW_DMG="$TMP_DIR/Bloodtty-rw.dmg"
MOUNT="$TMP_DIR/mount"
MOUNTED=0
cleanup() {
  if [[ "$MOUNTED" == "1" ]]; then
    hdiutil detach "$MOUNT" -quiet >/dev/null 2>&1 || hdiutil detach "$MOUNT" -force -quiet >/dev/null 2>&1 || true
  fi
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

mkdir -p "$DMG_SRC/.background" "$(dirname "$OUT")"
ditto "$APP" "$DMG_SRC/$APP_BASE"
ln -s /Applications "$DMG_SRC/Applications"
if [[ -f "$BACKGROUND" ]]; then
  cp -f "$BACKGROUND" "$DMG_SRC/.background/background.png"
fi

CREATED=0
if [[ "$NO_LAYOUT" != "1" ]]; then
  if hdiutil create -quiet -volname "$VOLNAME" -srcfolder "$DMG_SRC" -ov -format UDRW "$RW_DMG" >/dev/null 2>&1; then
    hdiutil resize -quiet -size +16m "$RW_DMG" >/dev/null 2>&1 || true
    ATTACH_OUT="$TMP_DIR/attach.txt"
    if hdiutil attach -readwrite -noverify -noautoopen "$RW_DMG" >"$ATTACH_OUT" 2>/dev/null; then
      MOUNT="$(tail -n 1 "$ATTACH_OUT" | awk -F '\t' '{print $NF}')"
      if [[ -n "$MOUNT" && -d "$MOUNT" ]]; then
        MOUNTED=1
      fi
    fi
    if [[ "$MOUNTED" == "1" ]]; then
      APPLESCRIPT=$(cat <<EOF
tell application "Finder"
  tell disk "$VOLNAME"
    open
    set current view of container window to icon view
    set toolbar visible of container window to false
    set statusbar visible of container window to false
    set the bounds of container window to {120, 120, 780, 568}
    set viewOptions to the icon view options of container window
    set arrangement of viewOptions to not arranged
    set icon size of viewOptions to 128
    set background picture of viewOptions to file ".background:background.png"
    set position of item "$APP_BASE" of container window to {165, 220}
    set position of item "Applications" of container window to {495, 220}
    close
    open
    update without registering applications
    delay 1
    close
  end tell
end tell
EOF
)
      LAYOUT_OK=0
      if command -v osascript >/dev/null 2>&1; then
        if perl -e 'alarm shift; exec @ARGV' 20 osascript -e "$APPLESCRIPT" >/dev/null 2>&1; then
          LAYOUT_OK=1
        else
          printf 'make-mac-dmg.sh: warning: Finder layout failed; using default layout\n' >&2
        fi
      fi
      if hdiutil detach "$MOUNT" -quiet >/dev/null 2>&1 || hdiutil detach "$MOUNT" -force -quiet >/dev/null 2>&1; then
        MOUNTED=0
      else
        printf 'make-mac-dmg.sh: warning: could not detach %s cleanly\n' "$MOUNT" >&2
      fi
      if [[ "$LAYOUT_OK" == "1" ]]; then
        rm -f "$OUT"
        if hdiutil convert -quiet "$RW_DMG" -format UDZO -imagekey zlib-level=9 -ov -o "$OUT" >/dev/null 2>&1; then
          CREATED=1
        else
          printf 'make-mac-dmg.sh: warning: hdiutil convert failed; retrying plain image\n' >&2
        fi
      fi
    else
      printf 'make-mac-dmg.sh: warning: could not mount writable image; using default layout\n' >&2
    fi
  else
    printf 'make-mac-dmg.sh: warning: could not create writable image; using default layout\n' >&2
  fi
fi

if [[ "$CREATED" != "1" ]]; then
  if [[ "$MOUNTED" == "1" ]]; then
    if hdiutil detach "$MOUNT" -quiet >/dev/null 2>&1 || hdiutil detach "$MOUNT" -force -quiet >/dev/null 2>&1; then
      MOUNTED=0
    fi
  fi
  rm -f "$OUT"
  hdiutil create -quiet -volname "$VOLNAME" -srcfolder "$DMG_SRC" -ov -format UDZO "$OUT"
fi
