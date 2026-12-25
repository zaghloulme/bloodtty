#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"

usage() {
  cat <<'EOF'
usage: scripts/build-flatpak-repo.sh [OPTIONS]

Build and sign a Bloodtty Flatpak OSTree repository with flatpak-builder.

  --manifest <file>      Flatpak manifest (default: packaging/flatpak/org.bloodtty.Bloodtty.yml)
  --local-archive <file> Local release tar.gz to use instead of downloading the release URL
  --out <dir>            Output OSTree repository directory (default: target/release/flatpak-repo)
  --build-dir <dir>      flatpak-builder build directory (default: target/release/flatpak-build)
  --state-dir <dir>      flatpak-builder state directory (default: target/release/flatpak-state)
  --key-id <id>          GPG key id/fingerprint (env: FLATPAK_GPG_KEY_ID, GPG_KEY_ID)
  --key-file <file>      Secret GPG key file to import (env: FLATPAK_GPG_KEY_FILE, GPG_KEY_FILE)
  --gnupghome <dir>      GNUPGHOME containing the signing key (env: GNUPGHOME)
  --branch <name>        OSTree branch (default: stable)
  --arch <arch>          Flatpak architecture (default: x86_64)
  --base-url <url>       Public repository URL (default: https://flatpak.bloodtty.org)
  --skip-if-missing      Exit 0 with a skip message if flatpak-builder is not installed
  -h, --help             Print this usage message
EOF
}

die() {
  printf 'build-flatpak-repo.sh: %s\n' "$*" >&2
  exit 1
}

OUT_DIR="$REPO_ROOT/target/release/flatpak-repo"
MANIFEST="$REPO_ROOT/packaging/flatpak/org.bloodtty.Bloodtty.yml"
LOCAL_ARCHIVE=""
BUILD_DIR="$REPO_ROOT/target/release/flatpak-build"
STATE_DIR="$REPO_ROOT/target/release/flatpak-state"
KEY_ID="${FLATPAK_GPG_KEY_ID:-${GPG_KEY_ID:-${RELEASE_GPG_KEY_ID:-}}}"
KEY_FILE="${FLATPAK_GPG_KEY_FILE:-${GPG_KEY_FILE:-${RELEASE_GPG_KEY_FILE:-}}}"
KEY_DATA="${FLATPAK_GPG_KEY:-${BLOODTTY_GPG_PRIVATE_KEY:-${GPG_PRIVATE_KEY:-}}}"
GNUPGHOME_OPT="${GNUPGHOME:-}"
BRANCH="${FLATPAK_BRANCH:-stable}"
ARCH="${FLATPAK_ARCH:-x86_64}"
BASE_URL="${FLATPAK_REPO_URL:-https://flatpak.bloodtty.org}"
SKIP_IF_MISSING=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --manifest)
      [[ $# -ge 2 ]] || die "--manifest requires a file"
      MANIFEST="$2"; shift 2 ;;
    --local-archive)
      [[ $# -ge 2 ]] || die "--local-archive requires a file"
      LOCAL_ARCHIVE="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || die "--out requires a directory"
      OUT_DIR="$2"; shift 2 ;;
    --build-dir)
      [[ $# -ge 2 ]] || die "--build-dir requires a directory"
      BUILD_DIR="$2"; shift 2 ;;
    --state-dir)
      [[ $# -ge 2 ]] || die "--state-dir requires a directory"
      STATE_DIR="$2"; shift 2 ;;
    --key-id)
      [[ $# -ge 2 ]] || die "--key-id requires a value"
      KEY_ID="$2"; shift 2 ;;
    --key-file)
      [[ $# -ge 2 ]] || die "--key-file requires a file"
      KEY_FILE="$2"; shift 2 ;;
    --gnupghome)
      [[ $# -ge 2 ]] || die "--gnupghome requires a directory"
      GNUPGHOME_OPT="$2"; shift 2 ;;
    --branch)
      [[ $# -ge 2 ]] || die "--branch requires a value"
      BRANCH="$2"; shift 2 ;;
    --arch)
      [[ $# -ge 2 ]] || die "--arch requires a value"
      ARCH="$2"; shift 2 ;;
    --base-url)
      [[ $# -ge 2 ]] || die "--base-url requires a URL"
      BASE_URL="$2"; shift 2 ;;
    --skip-if-missing)
      SKIP_IF_MISSING=1; shift ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      die "unknown argument: $1" ;;
  esac
done

missing_tools=""
for tool in flatpak-builder flatpak gpg; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    missing_tools="$missing_tools $tool"
  fi
done
if [[ -n "$missing_tools" ]]; then
  if [[ "$SKIP_IF_MISSING" == "1" ]]; then
    printf 'build-flatpak-repo.sh: SKIP: missing required commands:%s\n' "$missing_tools"
    exit 0
  fi
  case "$missing_tools" in
    *flatpak-builder*) die "missing required command: flatpak-builder (install flatpak-builder or pass --skip-if-missing)" ;;
    *flatpak*) die "missing required command: flatpak (install flatpak or pass --skip-if-missing)" ;;
    *) die "missing required command: gpg (install gnupg or pass --skip-if-missing)" ;;
  esac
fi

[[ -f "$MANIFEST" ]] || die "manifest not found: $MANIFEST"
if [[ -n "$LOCAL_ARCHIVE" && ! -f "$LOCAL_ARCHIVE" ]]; then
  die "local archive not found: $LOCAL_ARCHIVE"
fi
if grep -q 'REPLACE_WITH_BLOODTTY_TARBALL_SHA256' "$MANIFEST"; then
  die "manifest contains a placeholder sha256; render it with scripts/release-linux-repos.sh or scripts/submit-flathub.sh first"
fi
[[ "$ARCH" =~ ^[A-Za-z0-9_]+$ ]] || die "invalid --arch: $ARCH"
[[ "$BRANCH" =~ ^[A-Za-z0-9._-]+$ ]] || die "invalid --branch: $BRANCH"
if [[ -n "$LOCAL_ARCHIVE" && "$LOCAL_ARCHIVE" != /* ]]; then LOCAL_ARCHIVE="$(pwd -P)/$LOCAL_ARCHIVE"; fi
if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
if [[ "$BUILD_DIR" != /* ]]; then BUILD_DIR="$(pwd -P)/$BUILD_DIR"; fi
if [[ "$STATE_DIR" != /* ]]; then STATE_DIR="$(pwd -P)/$STATE_DIR"; fi
if [[ "$MANIFEST" != /* ]]; then MANIFEST="$(pwd -P)/$MANIFEST"; fi
BASE_URL="${BASE_URL%/}"

WORK=""
TMP_GNUPGHOME=""
TMP_KEYFILE=""
cleanup() {
  [[ -n "$WORK" && -d "$WORK" ]] && rm -rf "$WORK"
  [[ -n "$TMP_GNUPGHOME" && -d "$TMP_GNUPGHOME" ]] && rm -rf "$TMP_GNUPGHOME"
  [[ -n "$TMP_KEYFILE" && -f "$TMP_KEYFILE" ]] && rm -f "$TMP_KEYFILE"
  return 0
}
trap cleanup EXIT
WORK="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-flatpak.XXXXXX")"

if [[ -n "$GNUPGHOME_OPT" ]]; then
  export GNUPGHOME="$GNUPGHOME_OPT"
  mkdir -p "$GNUPGHOME"
  chmod 700 "$GNUPGHOME" 2>/dev/null || true
fi
if [[ -z "$KEY_FILE" && -n "$KEY_DATA" ]]; then
  TMP_KEYFILE="$WORK/secret-key.asc"
  printf '%s\n' "$KEY_DATA" > "$TMP_KEYFILE"
  chmod 600 "$TMP_KEYFILE"
  KEY_FILE="$TMP_KEYFILE"
fi
if [[ -n "$KEY_FILE" ]]; then
  [[ -f "$KEY_FILE" ]] || die "GPG key file not found: $KEY_FILE"
  if [[ -z "$GNUPGHOME_OPT" && -z "${GNUPGHOME:-}" ]]; then
    TMP_GNUPGHOME="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-flatpak-gnupg.XXXXXX")"
    chmod 700 "$TMP_GNUPGHOME"
    export GNUPGHOME="$TMP_GNUPGHOME"
  fi
  gpg --batch --quiet --import "$KEY_FILE" >/dev/null 2>&1 || die "failed to import GPG key file: $KEY_FILE"
fi
if [[ -z "${GNUPGHOME:-}" ]]; then
  export GNUPGHOME="$HOME/.gnupg"
fi

if [[ -z "$KEY_ID" ]]; then
  KEY_ID="$(gpg --batch --with-colons --list-secret-keys 2>/dev/null | awk -F: '$1 == "fpr" { print $10; exit }')"
fi
[[ -n "$KEY_ID" ]] || die "no secret GPG key found (pass --key-id/--key-file or set FLATPAK_GPG_KEY_ID/FLATPAK_GPG_KEY_FILE)"
FPR="$(gpg --batch --with-colons --list-secret-keys "$KEY_ID" 2>/dev/null | awk -F: '$1 == "fpr" { print $10; exit }')"
[[ -n "$FPR" ]] || die "secret GPG key not found: $KEY_ID"
SIGN_ID="$FPR"

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR" "$BUILD_DIR" "$STATE_DIR"

BUILD_MANIFEST="$MANIFEST"
if [[ -n "$LOCAL_ARCHIVE" ]]; then
  MANIFEST_WORK="$WORK/manifest"
  mkdir -p "$MANIFEST_WORK"
  cp -f "$MANIFEST" "$MANIFEST_WORK/$(basename "$MANIFEST")"
  MANIFEST_DIR="$(dirname "$MANIFEST")"
  for sibling in "$MANIFEST_DIR"/*; do
    [[ -f "$sibling" ]] || continue
    case "$sibling" in
      *"/$(basename "$MANIFEST")") continue ;;
    esac
    cp -f "$sibling" "$MANIFEST_WORK/"
  done
  ARCHIVE_BASE="$(basename "$LOCAL_ARCHIVE")"
  cp -f "$LOCAL_ARCHIVE" "$MANIFEST_WORK/$ARCHIVE_BASE"
  awk -v base="$ARCHIVE_BASE" '
    /^[[:space:]]*url: https:\/\/github\.com\/zaghloulme\/bloodtty\/releases\/download\/v/ {
      match($0, /^[[:space:]]*/)
      print substr($0, RSTART, RLENGTH) "path: " base
      next
    }
    { print }
  ' "$MANIFEST" > "$MANIFEST_WORK/$(basename "$MANIFEST")"
  BUILD_MANIFEST="$MANIFEST_WORK/$(basename "$MANIFEST")"
fi

if ! flatpak-builder --force-clean \
    --repo="$OUT_DIR" \
    --gpg-sign="$SIGN_ID" \
    --gpg-homedir="$GNUPGHOME" \
    --default-branch="$BRANCH" \
    --arch="$ARCH" \
    --state-dir="$STATE_DIR" \
    "$BUILD_DIR" "$BUILD_MANIFEST"; then
  die "flatpak-builder failed (manifest: $MANIFEST)"
fi

if ! flatpak build-update-repo \
    --gpg-sign="$SIGN_ID" \
    --gpg-homedir="$GNUPGHOME" \
    --generate-static-deltas \
    "$OUT_DIR"; then
  die "flatpak build-update-repo failed"
fi

[[ -f "$OUT_DIR/summary" ]] || die "Flatpak repo is missing summary"
[[ -s "$OUT_DIR/summary.sig" ]] || die "Flatpak repo summary is not signed (summary.sig missing)"
gpg --batch --armor --export "$SIGN_ID" > "$OUT_DIR/bloodtty-flatpak.asc" || die "failed to export Flatpak GPG key"
gpg --batch --export "$SIGN_ID" > "$OUT_DIR/bloodtty-flatpak.gpg" || die "failed to export Flatpak GPG key"
[[ -s "$OUT_DIR/bloodtty-flatpak.gpg" ]] || die "exported Flatpak GPG key is empty"
cp -f "$OUT_DIR/bloodtty-flatpak.asc" "$OUT_DIR/bloodtty.asc"

VERIFY_REMOTE="bloodtty-verify-$$"
flatpak remote-delete --user --force "$VERIFY_REMOTE" >/dev/null 2>&1 || true
if ! flatpak remote-add --user --gpg-import="$OUT_DIR/bloodtty-flatpak.gpg" "$VERIFY_REMOTE" "file://$OUT_DIR" >"$WORK/flatpak-remote.log" 2>&1; then
  cat "$WORK/flatpak-remote.log" >&2 || true
  die "Flatpak repository could not be added with the exported GPG key"
fi
if ! flatpak remote-ls --user --app "$VERIFY_REMOTE" >"$WORK/flatpak-ls.log" 2>&1 || ! grep -q "org.bloodtty.Bloodtty" "$WORK/flatpak-ls.log"; then
  cat "$WORK/flatpak-ls.log" >&2 || true
  flatpak remote-delete --user --force "$VERIFY_REMOTE" >/dev/null 2>&1 || true
  die "Flatpak repo summary signature verification failed"
fi
flatpak remote-delete --user --force "$VERIFY_REMOTE" >/dev/null 2>&1 || true
GPG_B64="$(base64 < "$OUT_DIR/bloodtty-flatpak.gpg" | tr -d '\n')"
cat > "$OUT_DIR/bloodtty.flatpakrepo" <<EOF
[Flatpak Repo]
Title=Bloodtty
Url=$BASE_URL
Homepage=https://github.com/zaghloulme/bloodtty
Comment=Bloodtty Flatpak repository
Description=Bloodtty terminal emulator repository
GPGKey=$GPG_B64
EOF

cat > "$OUT_DIR/INSTALL.md" <<EOF
Bloodtty Flatpak repository
===========================

Repository URL: $BASE_URL

Install
-------

\`\`\`sh
flatpak remote-add --if-not-exists bloodtty $BASE_URL/bloodtty.flatpakrepo
flatpak install bloodtty org.bloodtty.Bloodtty
flatpak run org.bloodtty.Bloodtty
\`\`\`

Manual remote with the exported key:

\`\`\`sh
flatpak remote-add --if-not-exists --gpg-import=/path/to/bloodtty-flatpak.gpg bloodtty $BASE_URL
\`\`\`
EOF

printf 'flatpak repo: %s\n' "$OUT_DIR"
printf 'flatpak repo file: %s\n' "$OUT_DIR/bloodtty.flatpakrepo"
printf 'flatpak key: %s\n' "$OUT_DIR/bloodtty-flatpak.gpg"
