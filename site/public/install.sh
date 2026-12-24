#!/usr/bin/env bash
set -euo pipefail

REPO="${BLOODTTY_REPO:-zaghloulme/bloodtty}"
VERSION="${BLOODTTY_VERSION:-latest}"
PREFIX="${BLOODTTY_PREFIX:-}"
INSTALL_DIR="${BLOODTTY_INSTALL_DIR:-}"
BIN_DIR="${BLOODTTY_BIN_DIR:-}"
ARCHIVE="${BLOODTTY_ARCHIVE:-}"
CHECKSUMS="${BLOODTTY_CHECKSUMS:-}"

usage() {
  cat <<'EOF'
usage: install.sh [OPTIONS]

Install the latest Bloodtty release on macOS or Linux.

  --version <ver>     Install a specific release (default: latest)
  --prefix <dir>      Linux install prefix (default: ~/.local)
  --install-dir <dir> macOS app directory (default: /Applications if writable)
  --bin-dir <dir>     Directory for the bloodtty CLI launcher
  --archive <file>    Install from a local release archive instead of downloading
  --checksums <file>  SHA256SUMS.txt for --archive (required with --archive)
  -h, --help          Print this usage message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version) VERSION="${2:-}"; shift 2 ;;
    --prefix) PREFIX="${2:-}"; shift 2 ;;
    --install-dir) INSTALL_DIR="${2:-}"; shift 2 ;;
    --bin-dir) BIN_DIR="${2:-}"; shift 2 ;;
    --archive) ARCHIVE="${2:-}"; shift 2 ;;
    --checksums) CHECKSUMS="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'install.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

die() {
  printf 'install.sh: %s\n' "$*" >&2
  exit 1
}

need() {
  command -v "$1" >/dev/null 2>&1 || die "missing required command: $1"
}

OS="$(uname -s)"
ARCH="$(uname -m)"
case "$OS" in
  Darwin)
    [[ "$ARCH" == "arm64" || "$ARCH" == "x86_64" ]] || die "unsupported macOS architecture: $ARCH"
    ASSET_SUFFIX="macos-universal.zip"
    ;;
  Linux)
    [[ "$ARCH" == "x86_64" ]] || die "unsupported Linux architecture: $ARCH (x86_64 only)"
    ASSET_SUFFIX="linux-x86_64.tar.gz"
    ;;
  *)
    die "unsupported operating system: $OS"
    ;;
esac

need curl
need awk
if command -v sha256sum >/dev/null 2>&1; then
  SHA_TOOL="sha256sum"
elif command -v shasum >/dev/null 2>&1; then
  SHA_TOOL="shasum"
else
  die "missing sha256sum or shasum"
fi

if [[ -n "$ARCHIVE" ]]; then
  [[ -f "$ARCHIVE" ]] || die "archive not found: $ARCHIVE"
  [[ -n "$CHECKSUMS" && -f "$CHECKSUMS" ]] || die "--archive requires --checksums <file>"
  [[ -n "$VERSION" && "$VERSION" != "latest" ]] || die "--archive requires --version <ver>"
  case "$VERSION" in
    v*) TAG="$VERSION" ;;
    *) TAG="v$VERSION" ;;
  esac
else
  if [[ -z "$VERSION" || "$VERSION" == "latest" ]]; then
    EFFECTIVE="$(curl -fsSL -o /dev/null -w '%{url_effective}' "https://github.com/$REPO/releases/latest")" || die "could not resolve the latest release"
    TAG="${EFFECTIVE##*/}"
    [[ -n "$TAG" && "$TAG" != "latest" ]] || die "could not resolve the latest release tag"
  else
    case "$VERSION" in
      v*) TAG="$VERSION" ;;
      *) TAG="v$VERSION" ;;
    esac
  fi
fi
VER="${TAG#v}"
ASSET="Bloodtty-$VER-$ASSET_SUFFIX"
BASE="https://github.com/$REPO/releases/download/$TAG"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-install.XXXXXX")"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

if [[ -n "$ARCHIVE" ]]; then
  cp -f "$ARCHIVE" "$TMP/$ASSET"
  cp -f "$CHECKSUMS" "$TMP/SHA256SUMS.txt"
else
  curl -fsSL "$BASE/$ASSET" -o "$TMP/$ASSET" || die "failed to download $ASSET"
  curl -fsSL "$BASE/SHA256SUMS.txt" -o "$TMP/SHA256SUMS.txt" || die "failed to download SHA256SUMS.txt"
fi
WANT="$(awk -v name="$ASSET" '$2 == name { print $1; exit }' "$TMP/SHA256SUMS.txt")"
[[ -n "$WANT" ]] || die "SHA256SUMS.txt has no entry for $ASSET"
if [[ "$SHA_TOOL" == "sha256sum" ]]; then
  GOT="$(sha256sum "$TMP/$ASSET" | awk '{print $1}')"
else
  GOT="$(shasum -a 256 "$TMP/$ASSET" | awk '{print $1}')"
fi
[[ "$GOT" == "$WANT" ]] || die "checksum mismatch for $ASSET"

if [[ "$OS" == "Darwin" ]]; then
  need ditto
  if [[ -z "$INSTALL_DIR" ]]; then
    if [[ -w /Applications ]]; then
      INSTALL_DIR="/Applications"
    else
      INSTALL_DIR="$HOME/Applications"
    fi
  fi
  mkdir -p "$INSTALL_DIR"
  ditto -x -k "$TMP/$ASSET" "$TMP/unpack"
  SRC="$TMP/unpack/Bloodtty.app"
  [[ -d "$SRC" ]] || die "archive did not contain Bloodtty.app"
  DEST="$INSTALL_DIR/Bloodtty.app"
  rm -rf "$DEST"
  ditto "$SRC" "$DEST"
  xattr -dr com.apple.quarantine "$DEST" 2>/dev/null || true
  if [[ -z "$BIN_DIR" ]]; then
    if [[ -w /usr/local/bin ]]; then
      BIN_DIR="/usr/local/bin"
    else
      BIN_DIR="$HOME/.local/bin"
    fi
  fi
  mkdir -p "$BIN_DIR"
  WRAPPER="$BIN_DIR/bloodtty"
  printf '#!/bin/sh\nexec "%s" "$@"\n' "$DEST/Contents/MacOS/bloodtty" > "$WRAPPER"
  chmod 0755 "$WRAPPER"
  if ! "$WRAPPER" +version >/dev/null 2>&1; then
    die "installed CLI failed its version check"
  fi
  printf 'Installed Bloodtty %s to %s\n' "$VER" "$DEST"
  printf 'CLI: %s\n' "$WRAPPER"
  printf 'Launch: open -a Bloodtty\n'
  exit 0
fi

need tar
if [[ -z "$PREFIX" ]]; then
  PREFIX="$HOME/.local"
fi
LIBDIR="$PREFIX/lib/bloodtty"
tar -xzf "$TMP/$ASSET" -C "$TMP"
SRC="$TMP/Bloodtty-$VER-linux-x86_64"
[[ -x "$SRC/libexec/bloodtty" && -x "$SRC/libexec/bloodtty-gui" ]] || die "archive did not contain Bloodtty binaries"
rm -rf "$LIBDIR"
mkdir -p "$LIBDIR" "$PREFIX/bin" "$PREFIX/share/applications" "$PREFIX/share/icons/hicolor"
cp -R "$SRC/." "$LIBDIR/"
chmod 0755 "$LIBDIR/libexec/bloodtty" "$LIBDIR/libexec/bloodtty-gui"
cp -R "$LIBDIR/share/icons/hicolor/." "$PREFIX/share/icons/hicolor/"
WRAPPER="$PREFIX/bin/bloodtty"
cat > "$WRAPPER" <<EOF
#!/bin/sh
export LD_LIBRARY_PATH="$LIBDIR\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="$LIBDIR"
exec "$LIBDIR/libexec/bloodtty" "\$@"
EOF
chmod 0755 "$WRAPPER"
GUI_WRAPPER="$PREFIX/bin/bloodtty-gui"
cat > "$GUI_WRAPPER" <<EOF
#!/bin/sh
export LD_LIBRARY_PATH="$LIBDIR\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="$LIBDIR"
exec "$LIBDIR/libexec/bloodtty-gui" "\$@"
EOF
chmod 0755 "$GUI_WRAPPER"
DESKTOP="$PREFIX/share/applications/bloodtty.desktop"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Bloodtty
GenericName=Terminal
Comment=A fast, native terminal emulator written in Blood
Exec="$GUI_WRAPPER"
Icon=bloodtty
Terminal=false
Categories=System;TerminalEmulator;
StartupNotify=true
StartupWMClass=bloodtty
EOF
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$PREFIX/share/applications" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q -t -f "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true
fi
if ! "$WRAPPER" +version >/dev/null 2>&1; then
  die "installed CLI failed its version check"
fi
printf 'Installed Bloodtty %s to %s\n' "$VER" "$LIBDIR"
printf 'CLI: %s\n' "$WRAPPER"
printf 'If %s is not on PATH, add it to your shell profile.\n' "$(dirname "$WRAPPER")"
printf 'A desktop launcher was installed as bloodtty.desktop.\n'
