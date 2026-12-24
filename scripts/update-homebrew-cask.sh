#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/update-homebrew-cask.sh <version> [OPTIONS]

Fetch SHA256SUMS.txt from a Bloodtty release and update the Homebrew cask in
zaghloulme/homebrew-tap (using a local checkout or a temporary gh/git clone).

  --repo <owner/repo>       Source repository (default: zaghloulme/bloodtty)
  --tap-repo <owner/repo>   Tap repository (default: zaghloulme/homebrew-tap)
  --tap-dir <dir>           Local tap checkout (default: $HOMEBREW_TAP_DIR or
                            ../homebrew-tap when present; otherwise clone)
  --cask <path>             Cask path inside the tap (default: Casks/bloodtty.rb)
  --template <path>         Cask template (default: packaging/homebrew/bloodtty.rb)
  --checksums <file>        Local SHA256SUMS.txt instead of downloading
  --dmg <file>              Local DMG to verify against the checksum
  --notarized               Mark the release as signed/notarized (also BLOODTTY_NOTARIZED=1)
  --allow-unnotarized       Permit an unnotarized cask (Homebrew 7 rejects it)
  --push                    Push the tap commit after updating
  --no-commit               Update the cask file without committing
  --no-push                 Do not auto-push a temporary clone
  -h, --help                Print this usage message
EOF
}

die() {
  printf 'update-homebrew-cask.sh: %s\n' "$*" >&2
  exit 1
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
VERSION=""
REPO="zaghloulme/bloodtty"
TAP_REPO="zaghloulme/homebrew-tap"
TAP_DIR="${HOMEBREW_TAP_DIR:-}"
CASK_REL="Casks/bloodtty.rb"
TEMPLATE="$REPO_ROOT/packaging/homebrew/bloodtty.rb"
CHECKSUMS_FILE=""
DMG_FILE=""
NOTARIZED="${BLOODTTY_NOTARIZED:-0}"
ALLOW_UNNOTARIZED=0
PUSH=0
NO_PUSH=0
DO_COMMIT=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)
      [[ $# -ge 2 ]] || die "missing value for --repo"
      REPO="$2"; shift 2 ;;
    --tap-repo)
      [[ $# -ge 2 ]] || die "missing value for --tap-repo"
      TAP_REPO="$2"; shift 2 ;;
    --tap-dir)
      [[ $# -ge 2 ]] || die "missing value for --tap-dir"
      TAP_DIR="$2"; shift 2 ;;
    --cask)
      [[ $# -ge 2 ]] || die "missing value for --cask"
      CASK_REL="$2"; shift 2 ;;
    --template)
      [[ $# -ge 2 ]] || die "missing value for --template"
      TEMPLATE="$2"; shift 2 ;;
    --checksums)
      [[ $# -ge 2 ]] || die "missing value for --checksums"
      CHECKSUMS_FILE="$2"; shift 2 ;;
    --dmg)
      [[ $# -ge 2 ]] || die "missing value for --dmg"
      DMG_FILE="$2"; shift 2 ;;
    --notarized) NOTARIZED=1; shift ;;
    --allow-unnotarized) ALLOW_UNNOTARIZED=1; shift ;;
    --push) PUSH=1; shift ;;
    --no-push) NO_PUSH=1; shift ;;
    --no-commit) DO_COMMIT=0; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) die "unknown option: $1" ;;
    *)
      if [[ -z "$VERSION" ]]; then
        VERSION="$1"; shift
      else
        die "unexpected argument: $1"
      fi ;;
  esac
done

[[ -n "$VERSION" ]] || { usage >&2; exit 2; }
VERSION="${VERSION#v}"
[[ "$VERSION" =~ ^[0-9]+(\.[0-9]+)*(-[A-Za-z0-9.-]+)?$ ]] || die "invalid version: $VERSION"
[[ -f "$TEMPLATE" ]] || die "template not found: $TEMPLATE"

if [[ "$NOTARIZED" != "1" && "$ALLOW_UNNOTARIZED" != "1" ]]; then
  die "refusing to update cask for an unnotarized release (Homebrew 7 disables unsigned casks); pass --notarized after Apple notarization or --allow-unnotarized for local testing"
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-cask.XXXXXX")"
TEMP_TAP=0
cleanup() {
  if [[ "$TEMP_TAP" == "1" && -n "$TAP_DIR" && -d "$TAP_DIR" && "$TAP_DIR" == "$TMP_DIR"* ]]; then
    rm -rf "$TAP_DIR"
  fi
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

ASSET="Bloodtty-$VERSION-macos-universal.dmg"
if [[ -n "$CHECKSUMS_FILE" ]]; then
  [[ -f "$CHECKSUMS_FILE" ]] || die "checksums file not found: $CHECKSUMS_FILE"
  CHECKSUMS="$CHECKSUMS_FILE"
else
  CHECKSUMS="$TMP_DIR/SHA256SUMS.txt"
  URL="https://github.com/$REPO/releases/download/v$VERSION/SHA256SUMS.txt"
  if command -v curl >/dev/null 2>&1 && curl -fsSL "$URL" -o "$CHECKSUMS"; then
    :
  elif command -v gh >/dev/null 2>&1; then
    gh release download "v$VERSION" -R "$REPO" -p SHA256SUMS.txt -O "$CHECKSUMS" >/dev/null 2>&1 || die "failed to download SHA256SUMS.txt for v$VERSION"
  else
    die "failed to download SHA256SUMS.txt from $URL"
  fi
fi

SHA256="$(awk -v name="$ASSET" '$2 == name || $2 == ("*" name) { print $1; exit }' "$CHECKSUMS")"
[[ "$SHA256" =~ ^[0-9a-fA-F]{64}$ ]] || die "SHA256SUMS.txt has no valid entry for $ASSET"
SHA256="$(printf '%s' "$SHA256" | tr 'A-Z' 'a-z')"

if [[ -n "$DMG_FILE" ]]; then
  [[ -f "$DMG_FILE" ]] || die "DMG not found: $DMG_FILE"
  if command -v shasum >/dev/null 2>&1; then
    GOT="$(shasum -a 256 "$DMG_FILE" | awk '{print $1}')"
  else
    GOT="$(sha256sum "$DMG_FILE" | awk '{print $1}')"
  fi
  [[ "$GOT" == "$SHA256" ]] || die "local DMG sha256 does not match SHA256SUMS.txt"
fi

if [[ -z "$TAP_DIR" ]]; then
  if [[ -d "$REPO_ROOT/../homebrew-tap" ]]; then
    TAP_DIR="$REPO_ROOT/../homebrew-tap"
  fi
fi

CLONED=0
if [[ -z "$TAP_DIR" || ! -d "$TAP_DIR/.git" ]]; then
  if [[ -n "$TAP_DIR" && -d "$TAP_DIR" && ! -e "$TAP_DIR/.git" ]]; then
    if [[ -n "$(ls -A "$TAP_DIR")" ]]; then
      die "tap directory is not a git checkout: $TAP_DIR"
    fi
  fi
  if [[ -z "$TAP_DIR" ]]; then
    TAP_DIR="$TMP_DIR/homebrew-tap"
    TEMP_TAP=1
  fi
  mkdir -p "$(dirname "$TAP_DIR")"
  if command -v gh >/dev/null 2>&1; then
    gh repo clone "$TAP_REPO" "$TAP_DIR" -- --depth 1 >/dev/null 2>&1 || die "failed to clone tap repository $TAP_REPO"
  else
    git clone --depth 1 "https://github.com/$TAP_REPO.git" "$TAP_DIR" >/dev/null 2>&1 || die "failed to clone tap repository $TAP_REPO"
  fi
  CLONED=1
fi

CASK_FILE="$TAP_DIR/$CASK_REL"
mkdir -p "$(dirname "$CASK_FILE")"

if [[ "$NOTARIZED" == "1" ]]; then
  EXTRA_CAVEAT="This release is signed and notarized for installation with Homebrew."
else
  EXTRA_CAVEAT="This cask points to an unnotarized build; Homebrew 7 will reject it until Apple notarization is available."
fi

TMP_CASK="$TMP_DIR/bloodtty.rb"
sed -e "s|__VERSION__|$VERSION|g" \
    -e "s|__SHA256__|$SHA256|g" \
    -e "s|__EXTRA_CAVEAT__|$EXTRA_CAVEAT|g" \
    "$TEMPLATE" > "$TMP_CASK"
if command -v ruby >/dev/null 2>&1; then
  ruby -c "$TMP_CASK" >/dev/null || die "generated cask has invalid Ruby syntax"
fi
cp -f "$TMP_CASK" "$CASK_FILE"

if [[ "$DO_COMMIT" == "1" ]]; then
  if ! git -C "$TAP_DIR" diff --quiet -- "$CASK_REL" || [[ -n "$(git -C "$TAP_DIR" status --porcelain -- "$CASK_REL")" ]]; then
    git -C "$TAP_DIR" add "$CASK_REL"
    git -C "$TAP_DIR" -c user.name="${GIT_AUTHOR_NAME:-Bloodtty Release Bot}" -c user.email="${GIT_AUTHOR_EMAIL:-bloodtty@users.noreply.github.com}" commit -m "Update bloodtty to $VERSION" >/dev/null
  else
    printf 'update-homebrew-cask.sh: cask is already up to date with %s/%s\n' "$VERSION" "$SHA256" >&2
  fi
fi

PUSH_NOW="$PUSH"
if [[ "$TEMP_TAP" == "1" && "$NO_PUSH" != "1" ]]; then PUSH_NOW=1; fi
if [[ "$PUSH_NOW" == "1" ]]; then
  git -C "$TAP_DIR" push >/dev/null || die "failed to push cask update in $TAP_DIR"
fi

printf 'cask updated: %s\n' "$CASK_FILE"
printf 'version: %s\n' "$VERSION"
printf 'sha256: %s\n' "$SHA256"
if [[ "$PUSH_NOW" != "1" ]]; then
  printf 'notarized: %s\n' "$([[ "$NOTARIZED" == "1" ]] && printf yes || printf no)"
  printf 'push with: git -C %q push\n' "$TAP_DIR"
fi
