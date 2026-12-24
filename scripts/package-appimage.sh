#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"

usage() {
  cat <<'EOF'
usage: scripts/package-appimage.sh [OPTIONS] [TAR]

Build a Bloodtty AppImage from the staged Linux tar.gz.

  --tar <file>            Staged Linux tar.gz (default: target/release/Bloodtty-*-linux-x86_64.tar.gz)
  --out <dir>             Output directory (default: target/release/appimage)
  --version <ver>         Release version (default: inferred from tar or package.blood)
  --update-info <string>  AppImage update info (default: gh-releases-zsync|zaghloulme|bloodtty|latest|Bloodtty-*-x86_64.AppImage.zsync)
  --appimagetool <path>   appimagetool executable or AppImage
  --runtime-file <path>   AppImage type2 runtime binary
  --cache-dir <dir>       Download cache (default: APPIMAGE_CACHE_DIR or ~/.cache/bloodtty-appimage)
  --no-download           Never download appimagetool or runtime
  --stage-only            Prepare AppDir and metadata without building the AppImage
  --no-zsync              Do not try to generate a .zsync file
  -h, --help              Print this usage message
EOF
}

die() {
  printf 'package-appimage.sh: %s\n' "$*" >&2
  exit 1
}

OUT_DIR="$REPO_ROOT/target/release/appimage"
TAR=""
VERSION=""
UPDATE_INFO="${BLOODTTY_APPIMAGE_UPDATE_INFO:-${APPIMAGE_UPDATE_INFO:-gh-releases-zsync|zaghloulme|bloodtty|latest|Bloodtty-*-x86_64.AppImage.zsync}}"
APPIMAGETOOL_OPT=""
RUNTIME_FILE="${APPIMAGE_RUNTIME_FILE:-}"
CACHE_DIR="${APPIMAGE_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/bloodtty-appimage}"
NO_DOWNLOAD=0
STAGE_ONLY=0
NO_ZSYNC=0
APPIMAGETOOL_URL="${APPIMAGETOOL_URL:-https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage}"
RUNTIME_URL="${APPIMAGE_RUNTIME_URL:-https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --tar)
      [[ $# -ge 2 ]] || die "--tar requires a file"
      TAR="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || die "--out requires a directory"
      OUT_DIR="$2"; shift 2 ;;
    --version)
      [[ $# -ge 2 ]] || die "--version requires a version"
      VERSION="$2"; shift 2 ;;
    --update-info)
      [[ $# -ge 2 ]] || die "--update-info requires a string"
      UPDATE_INFO="$2"; shift 2 ;;
    --appimagetool)
      [[ $# -ge 2 ]] || die "--appimagetool requires a path"
      APPIMAGETOOL_OPT="$2"; shift 2 ;;
    --runtime-file)
      [[ $# -ge 2 ]] || die "--runtime-file requires a file"
      RUNTIME_FILE="$2"; shift 2 ;;
    --cache-dir)
      [[ $# -ge 2 ]] || die "--cache-dir requires a directory"
      CACHE_DIR="$2"; shift 2 ;;
    --no-download)
      NO_DOWNLOAD=1; shift ;;
    --stage-only)
      STAGE_ONLY=1; shift ;;
    --no-zsync)
      NO_ZSYNC=1; shift ;;
    -h|--help)
      usage; exit 0 ;;
    -*)
      die "unknown argument: $1" ;;
    *)
      [[ -z "$TAR" ]] || die "unexpected argument: $1"
      TAR="$1"; shift ;;
  esac
done

if [[ -z "$TAR" ]]; then
  for f in "$REPO_ROOT"/target/release/Bloodtty-*-linux-x86_64.tar.gz; do
    [[ -f "$f" ]] || continue
    TAR="$f"
  done
fi
[[ -n "$TAR" && -f "$TAR" ]] || die "release tar.gz not found (pass --tar <file> built by scripts/package-linux.sh)"
if [[ "$TAR" != /* ]]; then TAR="$(pwd -P)/$TAR"; fi

if [[ -z "$VERSION" ]]; then
  base="$(basename "$TAR")"
  case "$base" in
    Bloodtty-*-linux-x86_64.tar.gz)
      VERSION="${base#Bloodtty-}"
      VERSION="${VERSION%-linux-x86_64.tar.gz}"
      ;;
  esac
fi
if [[ -z "$VERSION" ]]; then
  VERSION="$(sed -nE 's/^[[:space:]]*version:[[:space:]]*"([^"]+)".*/\1/p' "$REPO_ROOT/package.blood" | head -n 1)"
fi
VERSION="${VERSION#v}"
[[ -n "$VERSION" ]] || die "could not determine version"
[[ "$VERSION" =~ ^[0-9A-Za-z][0-9A-Za-z._+-]*$ ]] || die "invalid version: $VERSION"

case "$UPDATE_INFO" in
  zsync\|*|gh-releases-zsync\|*|pling-v1-zsync\|*) ;;
  *) die "invalid update info (must start with zsync|, gh-releases-zsync|, or pling-v1-zsync|): $UPDATE_INFO" ;;
esac

if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
if [[ -n "$RUNTIME_FILE" && "$RUNTIME_FILE" != /* ]]; then RUNTIME_FILE="$(pwd -P)/$RUNTIME_FILE"; fi
if [[ -n "$APPIMAGETOOL_OPT" && "$APPIMAGETOOL_OPT" != /* ]]; then APPIMAGETOOL_OPT="$(pwd -P)/$APPIMAGETOOL_OPT"; fi
if [[ "$CACHE_DIR" != /* ]]; then CACHE_DIR="$(pwd -P)/$CACHE_DIR"; fi
mkdir -p "$OUT_DIR"

fetch_file() {
  local url="$1" dest="$2" tmp rc=1
  mkdir -p "$(dirname "$dest")"
  tmp="$dest.part.$$"
  rm -f "$tmp"
  if command -v curl >/dev/null 2>&1; then
    if curl -fsSL --retry 2 --connect-timeout 20 -o "$tmp" "$url" && [[ -s "$tmp" ]]; then
      mv -f "$tmp" "$dest"
      return 0
    fi
    rm -f "$tmp"
    return 1
  fi
  if command -v wget >/dev/null 2>&1; then
    if wget -q -T 20 -O "$tmp" "$url" && [[ -s "$tmp" ]]; then
      mv -f "$tmp" "$dest"
      return 0
    fi
    rm -f "$tmp"
    return 1
  fi
  return 2
}

WORK=""
cleanup() { [[ -n "$WORK" && -d "$WORK" ]] && rm -rf "$WORK"; return 0; }
trap cleanup EXIT
WORK="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-appimage.XXXXXX")"

tar -xzf "$TAR" -C "$WORK"
SRC=""
for d in "$WORK"/*; do
  [[ -d "$d" ]] || continue
  if [[ -f "$d/libexec/bloodtty" && -f "$d/libexec/bloodtty-gui" ]]; then
    SRC="$d"
    break
  fi
done
[[ -n "$SRC" ]] || die "release tar does not contain libexec/bloodtty and libexec/bloodtty-gui"
[[ -f "$SRC/libwgpu_native.so" ]] || die "release tar is missing libwgpu_native.so"
[[ -f "$SRC/ghostty_docs.z" ]] || die "release tar is missing ghostty_docs.z"
if [[ ! -d "$SRC/share/icons/hicolor/512x512/apps" && ! -d "$SRC/share/icons/hicolor/256x256/apps" ]]; then
  die "release tar is missing hicolor icons"
fi

APP_DIR="$OUT_DIR/Bloodtty-$VERSION-x86_64.AppDir"
rm -rf "$APP_DIR"
mkdir -p "$APP_DIR/usr/libexec" "$APP_DIR/usr/lib" "$APP_DIR/usr/bin" \
  "$APP_DIR/usr/share/bloodtty" "$APP_DIR/usr/share/applications" \
  "$APP_DIR/usr/share/icons/hicolor" "$APP_DIR/usr/share/doc/bloodtty" \
  "$APP_DIR/usr/share/licenses/bloodtty"

install -m 0755 "$SRC/libexec/bloodtty" "$APP_DIR/usr/libexec/bloodtty"
install -m 0755 "$SRC/libexec/bloodtty-gui" "$APP_DIR/usr/libexec/bloodtty-gui"
install -m 0644 "$SRC/libwgpu_native.so" "$APP_DIR/usr/lib/libwgpu_native.so"
install -m 0644 "$SRC/ghostty_docs.z" "$APP_DIR/usr/share/bloodtty/ghostty_docs.z"

if [[ -d "$SRC/share/icons/hicolor" ]]; then
  cp -R "$SRC/share/icons/hicolor/." "$APP_DIR/usr/share/icons/hicolor/"
fi
if [[ -d "$SRC/licenses" ]]; then
  mkdir -p "$APP_DIR/usr/share/doc/bloodtty/licenses"
  cp -R "$SRC/licenses/." "$APP_DIR/usr/share/doc/bloodtty/licenses/"
fi
for f in LICENSE README.md THIRD_PARTY_NOTICES.md; do
  if [[ -f "$SRC/$f" ]]; then
    install -m 0644 "$SRC/$f" "$APP_DIR/usr/share/doc/bloodtty/$f"
  fi
done

cat > "$APP_DIR/usr/share/applications/bloodtty.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Bloodtty
GenericName=Terminal
Comment=A fast, native terminal emulator written in Blood
Exec=bloodtty-gui
Icon=bloodtty
Terminal=false
Categories=System;TerminalEmulator;
StartupNotify=true
StartupWMClass=bloodtty
X-AppImage-Version=$VERSION
EOF
cp -f "$APP_DIR/usr/share/applications/bloodtty.desktop" "$APP_DIR/bloodtty.desktop"

ICON_SRC="$APP_DIR/usr/share/icons/hicolor/512x512/apps/bloodtty.png"
if [[ ! -f "$ICON_SRC" ]]; then
  ICON_SRC="$APP_DIR/usr/share/icons/hicolor/256x256/apps/bloodtty.png"
fi
[[ -f "$ICON_SRC" ]] || die "missing hicolor app icon for AppDir"
install -m 0644 "$ICON_SRC" "$APP_DIR/bloodtty.png"
install -m 0644 "$ICON_SRC" "$APP_DIR/.DirIcon"

{
  printf '%s\n' '#!/bin/sh'
  cat <<'EOF'
APPDIR="${APPDIR:-$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)}"
export LD_LIBRARY_PATH="$APPDIR/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="$APPDIR/usr/share/bloodtty"
exec "$APPDIR/usr/libexec/bloodtty" "$@"
EOF
} > "$APP_DIR/usr/bin/bloodtty"

{
  printf '%s\n' '#!/bin/sh'
  cat <<'EOF'
APPDIR="${APPDIR:-$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)}"
export LD_LIBRARY_PATH="$APPDIR/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="$APPDIR/usr/share/bloodtty"
exec "$APPDIR/usr/libexec/bloodtty-gui" "$@"
EOF
} > "$APP_DIR/usr/bin/bloodtty-gui"

{
  printf '%s\n' '#!/bin/sh'
  cat <<'EOF'
if [ -z "${APPDIR:-}" ]; then
  APPDIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
  export APPDIR
fi
export LD_LIBRARY_PATH="$APPDIR/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="$APPDIR/usr/share/bloodtty"
mode="${BLOODTTY_APPIMAGE_MODE:-}"
if [ -z "$mode" ]; then
  case "${0##*/}" in
    bloodtty) mode=cli ;;
    *) mode=gui ;;
  esac
fi
if [ "$#" -gt 0 ]; then
  case "$1" in
    --cli) shift; mode=cli ;;
    +*) mode=cli ;;
  esac
fi
if [ "$mode" = "cli" ]; then
  exec "$APPDIR/usr/bin/bloodtty" "$@"
fi
exec "$APPDIR/usr/bin/bloodtty-gui" "$@"
EOF
} > "$APP_DIR/AppRun"

printf '%s\n' "$UPDATE_INFO" > "$APP_DIR/usr/share/bloodtty/appimage-update-info"
UPDATEFILE="$OUT_DIR/Bloodtty-$VERSION-x86_64.AppImage.updateinfo"
printf '%s\n' "$UPDATE_INFO" > "$UPDATEFILE"

chmod 0755 "$APP_DIR/AppRun" "$APP_DIR/usr/bin/bloodtty" "$APP_DIR/usr/bin/bloodtty-gui" \
  "$APP_DIR/usr/libexec/bloodtty" "$APP_DIR/usr/libexec/bloodtty-gui"
chmod -R a+rX "$APP_DIR"

if [[ "$STAGE_ONLY" == "1" ]]; then
  printf 'appimage AppDir: %s\n' "$APP_DIR"
  printf 'appimage update info: %s\n' "$UPDATEFILE"
  printf 'appimage build: skipped (--stage-only)\n'
  exit 0
fi

[[ "$(uname -s)" == "Linux" ]] || die "building an AppImage requires Linux appimagetool/mksquashfs; use --stage-only to prepare the AppDir"
command -v mksquashfs >/dev/null 2>&1 || die "missing required command: mksquashfs (install squashfs-tools)"

if [[ -n "$APPIMAGETOOL_OPT" ]]; then
  [[ -f "$APPIMAGETOOL_OPT" ]] || die "appimagetool not found: $APPIMAGETOOL_OPT"
  [[ -x "$APPIMAGETOOL_OPT" ]] || die "appimagetool is not executable: $APPIMAGETOOL_OPT"
  TOOL_BIN="$APPIMAGETOOL_OPT"
elif [[ -n "${APPIMAGETOOL:-}" ]]; then
  if [[ "$APPIMAGETOOL" == */* ]]; then
    [[ -f "$APPIMAGETOOL" ]] || die "appimagetool not found: $APPIMAGETOOL"
    [[ -x "$APPIMAGETOOL" ]] || die "appimagetool is not executable: $APPIMAGETOOL"
    TOOL_BIN="$APPIMAGETOOL"
  else
    TOOL_BIN="$(command -v "$APPIMAGETOOL" || true)"
    [[ -n "$TOOL_BIN" ]] || die "appimagetool not found on PATH: $APPIMAGETOOL"
  fi
elif command -v appimagetool >/dev/null 2>&1; then
  TOOL_BIN="$(command -v appimagetool)"
else
  TOOL_BIN="$CACHE_DIR/appimagetool-x86_64.AppImage"
  if [[ ! -x "$TOOL_BIN" ]]; then
    if [[ "$NO_DOWNLOAD" == "1" ]]; then
      die "missing required command: appimagetool (install appimagetool or set APPIMAGETOOL; --no-download is set)"
    fi
    rc=0
    fetch_file "$APPIMAGETOOL_URL" "$TOOL_BIN" || rc=$?
    if [[ "$rc" == "2" ]]; then
      die "missing required command: curl or wget (needed to download appimagetool to $TOOL_BIN)"
    elif [[ "$rc" != "0" ]]; then
      die "appimagetool not found and download failed: $APPIMAGETOOL_URL (install appimagetool or set APPIMAGETOOL)"
    fi
    chmod 0755 "$TOOL_BIN"
  fi
fi

if [[ -z "$RUNTIME_FILE" ]]; then
  RUNTIME_FILE="$CACHE_DIR/runtime-x86_64"
  if [[ ! -s "$RUNTIME_FILE" ]]; then
    if [[ "$NO_DOWNLOAD" == "1" ]]; then
      die "AppImage runtime not found: $RUNTIME_FILE (pass --runtime-file or APPIMAGE_RUNTIME_FILE; --no-download is set)"
    fi
    rc=0
    fetch_file "$RUNTIME_URL" "$RUNTIME_FILE" || rc=$?
    if [[ "$rc" == "2" ]]; then
      die "missing required command: curl or wget (needed to download the AppImage runtime to $RUNTIME_FILE)"
    elif [[ "$rc" != "0" ]]; then
      die "AppImage runtime download failed: $RUNTIME_URL (pass --runtime-file or APPIMAGE_RUNTIME_FILE)"
    fi
    chmod 0644 "$RUNTIME_FILE"
  fi
else
  [[ -f "$RUNTIME_FILE" ]] || die "runtime file not found: $RUNTIME_FILE"
fi

APPIMAGE="$OUT_DIR/Bloodtty-$VERSION-x86_64.AppImage"
rm -f "$APPIMAGE" "$APPIMAGE.zsync"
if ! (cd "$OUT_DIR" && env ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 VERSION="$VERSION" \
    "$TOOL_BIN" --no-appstream --runtime-file "$RUNTIME_FILE" \
    --updateinformation "$UPDATE_INFO" "$APP_DIR" "$APPIMAGE"); then
  die "appimagetool failed (tool: $TOOL_BIN, runtime: $RUNTIME_FILE)"
fi
[[ -s "$APPIMAGE" ]] || die "appimagetool did not create $APPIMAGE"
chmod 0755 "$APPIMAGE"

if [[ "$(uname -s)" == "Linux" && -x "$APPIMAGE" ]]; then
  ui_out=""
  if command -v timeout >/dev/null 2>&1; then
    ui_out="$(timeout 10 "$APPIMAGE" --appimage-updateinformation 2>/dev/null || true)"
  fi
  if [[ -n "$ui_out" ]]; then
    [[ "$ui_out" == "$UPDATE_INFO" ]] || die "embedded update information mismatch: $ui_out"
  else
    grep -aqF "$UPDATE_INFO" "$APPIMAGE" || die "embedded update information not found in $APPIMAGE"
  fi
fi

ZSYNC="$APPIMAGE.zsync"
if [[ "$NO_ZSYNC" != "1" && ! -f "$ZSYNC" ]]; then
  if command -v zsyncmake >/dev/null 2>&1; then
    (cd "$OUT_DIR" && zsyncmake -u "$(basename "$APPIMAGE")" "$(basename "$APPIMAGE")" >/dev/null 2>&1) || true
  fi
fi
if [[ "$NO_ZSYNC" != "1" && ! -f "$ZSYNC" && -f "$SCRIPT_DIR/make-zsync.py" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    python3 "$SCRIPT_DIR/make-zsync.py" -u "$(basename "$APPIMAGE")" -o "$ZSYNC" "$APPIMAGE" >/dev/null 2>&1 || true
  fi
fi
if [[ "$NO_ZSYNC" != "1" ]]; then
  if [[ -f "$ZSYNC" ]]; then
    printf 'appimage zsync: %s\n' "$ZSYNC"
  else
    printf 'package-appimage.sh: warning: could not generate .zsync; wrote update info sidecar only: %s\n' "$UPDATEFILE" >&2
  fi
fi
printf 'appimage: %s\n' "$APPIMAGE"
printf 'appimage update info: %s\n' "$UPDATEFILE"
printf 'appimage AppDir: %s\n' "$APP_DIR"
