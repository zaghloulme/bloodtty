#!/usr/bin/env bash
set -euo pipefail

REPO="${BLOODTTY_REPO:-zaghloulme/bloodtty}"
VERSION="${BLOODTTY_VERSION:-latest}"
INSTALL_DIR="${BLOODTTY_INSTALL_DIR:-}"
BIN_DIR="${BLOODTTY_BIN_DIR:-}"
ARCHIVE="${BLOODTTY_ARCHIVE:-}"
CHECKSUMS="${BLOODTTY_CHECKSUMS:-}"

usage() {
  cat <<'EOF'
usage: install.sh [OPTIONS]

Install the latest Bloodtty release on macOS 15+ (macOS only; Linux and Windows are not supported).

  --version <ver>     Install a specific release (default: latest)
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
[[ "$OS" == "Darwin" ]] || die "Bloodtty supports macOS 15+ only (found $OS)"
[[ "$ARCH" == "arm64" || "$ARCH" == "x86_64" ]] || die "unsupported macOS architecture: $ARCH"
ASSET_SUFFIX="macos-universal.zip"

need curl
need awk
need shasum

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
GOT="$(shasum -a 256 "$TMP/$ASSET" | awk '{print $1}')"
[[ "$GOT" == "$WANT" ]] || die "checksum mismatch for $ASSET"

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
