#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/package-linux.sh [OPTIONS]

Build Bloodtty for Linux x86_64 and package a tar.gz and .deb.

  --version <ver>     Release version (default: package.blood version)
  --out <dir>         Output directory (default: target/release)
  --no-smoke          Skip the local smoke checks
  -h, --help          Print this usage message
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
OUT_DIR="$REPO_ROOT/target/release"
VERSION=""
DO_SMOKE=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version) VERSION="${2:-}"; shift 2 ;;
    --out) OUT_DIR="${2:-}"; shift 2 ;;
    --no-smoke) DO_SMOKE=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'package-linux.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

if [[ "$(uname -s)" != "Linux" ]]; then
  printf 'package-linux.sh: Linux is required\n' >&2
  exit 1
fi
if [[ "$(uname -m)" != "x86_64" ]]; then
  printf 'package-linux.sh: x86_64 is required\n' >&2
  exit 1
fi
if [[ -z "$VERSION" ]]; then
  VERSION="$(sed -nE 's/^[[:space:]]*version:[[:space:]]*"([^"]+)".*/\1/p' "$REPO_ROOT/package.blood" | head -n 1)"
fi
[[ -n "$VERSION" ]] || { printf 'package-linux.sh: could not determine version\n' >&2; exit 1; }
if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
mkdir -p "$OUT_DIR"

WGPU_LIB="${WGPU_NATIVE_LIB:-}"
if [[ -z "$WGPU_LIB" ]]; then
  for cand in /usr/local/lib/libwgpu_native.so /usr/lib/x86_64-linux-gnu/libwgpu_native.so /usr/lib/libwgpu_native.so; do
    if [[ -f "$cand" ]]; then WGPU_LIB="$cand"; break; fi
  done
fi
[[ -n "$WGPU_LIB" && -f "$WGPU_LIB" ]] || { printf 'package-linux.sh: libwgpu_native.so not found (set WGPU_NATIVE_LIB)\n' >&2; exit 1; }

BLOOD_BIN="${BLOOD:-blood}"
command -v "$BLOOD_BIN" >/dev/null 2>&1 || { printf 'package-linux.sh: blood compiler not found on PATH\n' >&2; exit 1; }

STAGE_NAME="Bloodtty-$VERSION-linux-x86_64"
STAGE="$OUT_DIR/$STAGE_NAME"
rm -rf "$STAGE"
mkdir -p "$STAGE/libexec" "$STAGE/share/icons/hicolor" "$OUT_DIR/build-linux"

DB_DIR="${BLOODTTY_DB:-$OUT_DIR/build-linux/db}"
(cd "$REPO_ROOT" && "$BLOOD_BIN" pkg fetch)
if [[ ! -d "$DB_DIR" ]]; then
  (cd "$REPO_ROOT" && "$BLOOD_BIN" --db "$DB_DIR" load --stage-only .)
fi
(cd "$REPO_ROOT" && "$BLOOD_BIN" --db "$DB_DIR" build --opt=z --lto=full --strip-blame bloodtty.cli.main -o "$STAGE/libexec/bloodtty")
(cd "$REPO_ROOT" && "$BLOOD_BIN" --db "$DB_DIR" build --opt=z --lto=full --strip-blame bloodtty.main -o "$STAGE/libexec/bloodtty-gui")
chmod 0755 "$STAGE/libexec/bloodtty" "$STAGE/libexec/bloodtty-gui"

cp -f "$REPO_ROOT/assets/ghostty_docs.z" "$STAGE/ghostty_docs.z"
cp -f "$WGPU_LIB" "$STAGE/libwgpu_native.so"
cp -f "$REPO_ROOT/LICENSE" "$STAGE/LICENSE"
cp -f "$REPO_ROOT/THIRD_PARTY_NOTICES.md" "$STAGE/THIRD_PARTY_NOTICES.md"
cp -f "$REPO_ROOT/README.md" "$STAGE/README.md"
cp -R "$REPO_ROOT/licenses" "$STAGE/licenses"
cp -R "$REPO_ROOT/assets/icons/hicolor/." "$STAGE/share/icons/hicolor/"

if [[ "$DO_SMOKE" == "1" ]]; then
  cli_out="$(LD_LIBRARY_PATH="$STAGE" BLOODTTY_RESOURCES_DIR="$STAGE" "$STAGE/libexec/bloodtty" +version)"
  case "$cli_out" in
    *"$VERSION"*) ;;
    *) printf 'package-linux.sh: CLI version mismatch: %s\n' "$cli_out" >&2; exit 1 ;;
  esac
  doc_out="$(LD_LIBRARY_PATH="$STAGE" BLOODTTY_RESOURCES_DIR="$STAGE" "$STAGE/libexec/bloodtty" +explain-config --option=background-opacity)"
  case "$doc_out" in
    *[Oo]pacity*) ;;
    *) printf 'package-linux.sh: bundled docs lookup failed\n' >&2; exit 1 ;;
  esac
  if LD_LIBRARY_PATH="$STAGE" ldd "$STAGE/libexec/bloodtty-gui" | grep -q 'not found'; then
    LD_LIBRARY_PATH="$STAGE" ldd "$STAGE/libexec/bloodtty-gui" >&2
    printf 'package-linux.sh: missing shared libraries for bloodtty-gui\n' >&2
    exit 1
  fi
  shot="$OUT_DIR/smoke-linux.png"
  rm -f "$shot"
  if command -v xvfb-run >/dev/null 2>&1; then
    xvfb-run -a env LD_LIBRARY_PATH="$STAGE" BLOODTTY_RESOURCES_DIR="$STAGE" "$STAGE/libexec/bloodtty-gui" --demo --headless-mode terminal --screenshot "$shot" > "$OUT_DIR/build-linux/smoke.log" 2>&1 || {
      cat "$OUT_DIR/build-linux/smoke.log" >&2
      exit 1
    }
  else
    LD_LIBRARY_PATH="$STAGE" BLOODTTY_RESOURCES_DIR="$STAGE" "$STAGE/libexec/bloodtty-gui" --demo --headless-mode terminal --screenshot "$shot" > "$OUT_DIR/build-linux/smoke.log" 2>&1 || {
      cat "$OUT_DIR/build-linux/smoke.log" >&2
      exit 1
    }
  fi
  [[ -s "$shot" ]] || { printf 'package-linux.sh: headless screenshot smoke test failed\n' >&2; exit 1; }
  file "$shot" | grep -q 'PNG image' || { printf 'package-linux.sh: smoke screenshot is not a PNG\n' >&2; exit 1; }
fi

TARBALL="$OUT_DIR/$STAGE_NAME.tar.gz"
rm -f "$TARBALL"
tar -czf "$TARBALL" -C "$OUT_DIR" "$STAGE_NAME"

DEB_ROOT="$OUT_DIR/build-linux/deb-root"
rm -rf "$DEB_ROOT"
mkdir -p "$DEB_ROOT/DEBIAN" "$DEB_ROOT/usr/lib/bloodtty/libexec" "$DEB_ROOT/usr/bin" "$DEB_ROOT/usr/share/applications" "$DEB_ROOT/usr/share/icons/hicolor" "$DEB_ROOT/usr/share/doc/bloodtty"
cp -f "$STAGE/libexec/bloodtty" "$STAGE/libexec/bloodtty-gui" "$DEB_ROOT/usr/lib/bloodtty/libexec/"
cp -f "$STAGE/ghostty_docs.z" "$STAGE/libwgpu_native.so" "$DEB_ROOT/usr/lib/bloodtty/"
chmod 0755 "$DEB_ROOT/usr/lib/bloodtty/libexec/bloodtty" "$DEB_ROOT/usr/lib/bloodtty/libexec/bloodtty-gui"
cat > "$DEB_ROOT/usr/bin/bloodtty" <<'EOF'
#!/bin/sh
export LD_LIBRARY_PATH="/usr/lib/bloodtty${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="/usr/lib/bloodtty"
exec /usr/lib/bloodtty/libexec/bloodtty "$@"
EOF
cat > "$DEB_ROOT/usr/bin/bloodtty-gui" <<'EOF'
#!/bin/sh
export LD_LIBRARY_PATH="/usr/lib/bloodtty${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="/usr/lib/bloodtty"
exec /usr/lib/bloodtty/libexec/bloodtty-gui "$@"
EOF
chmod 0755 "$DEB_ROOT/usr/bin/bloodtty" "$DEB_ROOT/usr/bin/bloodtty-gui"
cp -R "$STAGE/share/icons/hicolor/." "$DEB_ROOT/usr/share/icons/hicolor/"
cat > "$DEB_ROOT/usr/share/applications/bloodtty.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Bloodtty
GenericName=Terminal
Comment=A fast, native terminal emulator written in Blood
Exec=/usr/bin/bloodtty-gui
Icon=bloodtty
Terminal=false
Categories=System;TerminalEmulator;
StartupNotify=true
StartupWMClass=bloodtty
EOF
cp -f "$REPO_ROOT/LICENSE" "$DEB_ROOT/usr/share/doc/bloodtty/copyright"
cp -f "$REPO_ROOT/THIRD_PARTY_NOTICES.md" "$DEB_ROOT/usr/share/doc/bloodtty/THIRD_PARTY_NOTICES.md"
cp -f "$REPO_ROOT/README.md" "$DEB_ROOT/usr/share/doc/bloodtty/README.md"
cp -R "$REPO_ROOT/licenses" "$DEB_ROOT/usr/share/doc/bloodtty/licenses"
INSTALLED_KB="$(du -sk "$DEB_ROOT/usr" | awk '{print $1}')"
cat > "$DEB_ROOT/DEBIAN/control" <<EOF
Package: bloodtty
Version: $VERSION
Section: x11
Priority: optional
Architecture: amd64
Maintainer: Zaghloul <https://github.com/zaghloulme>
Installed-Size: $INSTALLED_KB
Depends: libc6 (>= 2.35), libgcc-s1, libwayland-client0, libxkbcommon0, libxcb1, libfontconfig1, libfreetype6, libharfbuzz0b, libdbus-1-3, libvulkan1
Recommends: mesa-vulkan-drivers
Description: A fast, native terminal emulator written in Blood
 Bloodtty is a GPU-accelerated terminal emulator with tabs, splits,
 Ghostty-compatible themes and configuration, and SSH terminfo support.
EOF
DEB="$OUT_DIR/bloodtty_${VERSION}_amd64.deb"
rm -f "$DEB"
dpkg-deb --root-owner-group --build "$DEB_ROOT" "$DEB" >/dev/null

printf 'linux tar: %s\n' "$TARBALL"
printf 'linux deb: %s\n' "$DEB"
