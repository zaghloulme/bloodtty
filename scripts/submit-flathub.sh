#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
APP_ID="org.bloodtty.Bloodtty"

usage() {
  cat <<'EOF'
usage: scripts/submit-flathub.sh [OPTIONS]

Prepare the org.bloodtty.Bloodtty Flathub submission and optionally open a PR.

  --version <ver>        Release version (default: package.blood version or tar name)
  --tar <file>           Release tar.gz (default: target/release/Bloodtty-<version>-linux-x86_64.tar.gz)
  --sha256 <hex>         Explicit sha256 of the release tar.gz
  --out <dir>            Output directory (default: target/release/flathub)
  --manifest <file>      Flatpak manifest template (default: packaging/flatpak/org.bloodtty.Bloodtty.yml)
  --website-url <url>    Website that hosts the verification file (default: https://bloodtty.org)
  --check-domain         Check that the live verification URL returns the app id
  --flathub-dir <dir>    Existing fork clone of flathub/flathub to update
  --fork <owner>         GitHub fork owner (default: env GITHUB_USER or gh api user)
  --branch <name>        Submission branch name (default: org.bloodtty.Bloodtty)
  --push                 Commit to the fork and push the submission branch
  --open-pr              Push and open the PR against flathub/flathub new-pr
  --dry-run              Print actions without modifying a flathub checkout
  -h, --help             Print this usage message
EOF
}

die() {
  printf 'submit-flathub.sh: %s\n' "$*" >&2
  exit 1
}

hash_sha256() {
  local file="$1"
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$file" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$file" | awk '{print $1}'
  else openssl dgst -sha256 "$file" | awk '{print $NF}'
  fi
}

OUT_DIR="$REPO_ROOT/target/release/flathub"
VERSION=""
TAR=""
SHA256=""
MANIFEST="$REPO_ROOT/packaging/flatpak/org.bloodtty.Bloodtty.yml"
WEBSITE_URL="${BLOODTTY_WEBSITE_URL:-https://bloodtty.org}"
CHECK_DOMAIN=0
FLATHUB_DIR=""
FORK_OWNER="${FORK_OWNER:-${GITHUB_USER:-}}"
BRANCH="$APP_ID"
DO_PUSH=0
OPEN_PR=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version)
      [[ $# -ge 2 ]] || die "--version requires a value"
      VERSION="$2"; shift 2 ;;
    --tar)
      [[ $# -ge 2 ]] || die "--tar requires a file"
      TAR="$2"; shift 2 ;;
    --sha256)
      [[ $# -ge 2 ]] || die "--sha256 requires a hex digest"
      SHA256="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || die "--out requires a directory"
      OUT_DIR="$2"; shift 2 ;;
    --manifest)
      [[ $# -ge 2 ]] || die "--manifest requires a file"
      MANIFEST="$2"; shift 2 ;;
    --website-url)
      [[ $# -ge 2 ]] || die "--website-url requires a URL"
      WEBSITE_URL="$2"; shift 2 ;;
    --check-domain)
      CHECK_DOMAIN=1; shift ;;
    --flathub-dir)
      [[ $# -ge 2 ]] || die "--flathub-dir requires a directory"
      FLATHUB_DIR="$2"; shift 2 ;;
    --fork)
      [[ $# -ge 2 ]] || die "--fork requires an owner"
      FORK_OWNER="$2"; shift 2 ;;
    --branch)
      [[ $# -ge 2 ]] || die "--branch requires a name"
      BRANCH="$2"; shift 2 ;;
    --push)
      DO_PUSH=1; shift ;;
    --open-pr)
      OPEN_PR=1; DO_PUSH=1; shift ;;
    --dry-run)
      DRY_RUN=1; shift ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      die "unknown argument: $1" ;;
  esac
done

if [[ -z "$VERSION" && -n "$TAR" ]]; then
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

if [[ -n "$SHA256" ]]; then
  SHA256="$(printf '%s' "$SHA256" | tr 'A-F' 'a-f')"
  [[ "$SHA256" =~ ^[0-9a-f]{64}$ ]] || die "invalid sha256: $SHA256"
else
  if [[ -z "$TAR" ]]; then
    TAR="$REPO_ROOT/target/release/Bloodtty-$VERSION-linux-x86_64.tar.gz"
  fi
  [[ -f "$TAR" ]] || die "release tar.gz not found: $TAR (pass --tar or --sha256)"
  SHA256="$(hash_sha256 "$TAR")"
  [[ "$SHA256" =~ ^[0-9a-f]{64}$ ]] || die "failed to hash $TAR"
fi

[[ -f "$MANIFEST" ]] || die "manifest template not found: $MANIFEST"
if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
if [[ "$MANIFEST" != /* ]]; then MANIFEST="$(pwd -P)/$MANIFEST"; fi
WEBSITE_URL="${WEBSITE_URL%/}"
[[ "$BRANCH" =~ ^[A-Za-z0-9._/-]+$ ]] || die "invalid branch name: $BRANCH"

mkdir -p "$OUT_DIR"
SUBMISSION_DIR="$OUT_DIR/$APP_ID"
WORK_MANIFEST="$OUT_DIR/.manifest.$$.yml"
trap 'rm -f "$WORK_MANIFEST"' EXIT

awk -v ver="$VERSION" -v sha="$SHA256" '
  {
    line = $0
    if (line ~ /^[[:space:]]*url: https:\/\/github\.com\/zaghloulme\/bloodtty\/releases\/download\/v/) {
      sub(/\/download\/v[^\/]+\//, "/download/v" ver "/", line)
      sub(/Bloodtty-[^\/]+-linux-x86_64\.tar\.gz/, "Bloodtty-" ver "-linux-x86_64.tar.gz", line)
    } else if (line ~ /^[[:space:]]*sha256: /) {
      match(line, /^[[:space:]]*/)
      indent = substr(line, RSTART, RLENGTH)
      line = indent "sha256: " sha
    }
    print line
  }
' "$MANIFEST" > "$WORK_MANIFEST"

grep -q "Bloodtty-$VERSION-linux-x86_64.tar.gz" "$WORK_MANIFEST" || die "manifest did not contain the release archive URL"
grep -q "sha256: $SHA256" "$WORK_MANIFEST" || die "manifest did not contain a sha256 field"
if grep -q 'REPLACE_WITH_BLOODTTY_TARBALL_SHA256' "$WORK_MANIFEST"; then
  die "rendered manifest still contains the sha256 placeholder"
fi

rm -rf "$SUBMISSION_DIR"
mkdir -p "$SUBMISSION_DIR" "$OUT_DIR/website/.well-known"
cp -f "$WORK_MANIFEST" "$SUBMISSION_DIR/$APP_ID.yml"
cp -f "$REPO_ROOT/packaging/flatpak/build-module.sh" "$SUBMISSION_DIR/build-module.sh"
cp -f "$REPO_ROOT/packaging/flatpak/$APP_ID.desktop" "$SUBMISSION_DIR/$APP_ID.desktop"
cp -f "$REPO_ROOT/packaging/flatpak/flathub.json" "$SUBMISSION_DIR/flathub.json"
chmod 0755 "$SUBMISSION_DIR/build-module.sh"
printf '%s\n' "$APP_ID" > "$OUT_DIR/website/.well-known/$APP_ID"

VERIFY_URL="$WEBSITE_URL/.well-known/$APP_ID"
ARCHIVE_URL="https://github.com/zaghloulme/bloodtty/releases/download/v$VERSION/Bloodtty-$VERSION-linux-x86_64.tar.gz"
cat > "$OUT_DIR/PR_BODY.md" <<EOF
Add $APP_ID
============

Bloodtty is a fast, native terminal emulator written in Blood.

- App ID: $APP_ID
- Upstream: https://github.com/zaghloulme/bloodtty
- Version: $VERSION
- Release archive: $ARCHIVE_URL
- SHA256: $SHA256
- License: MIT
- Architectures: x86_64 only (flathub.json only-arches)
- Domain verification: $VERIFY_URL (file content: $APP_ID)

The app bundles libwgpu_native.so and ghostty_docs.z with desktop integration and icons.
It requests PTY/host shell, Wayland/X11 fallback, GPU (DRM), home filesystem, notifications, and portal permissions.
EOF

if [[ "$CHECK_DOMAIN" == "1" ]]; then
  if ! command -v curl >/dev/null 2>&1; then
    die "--check-domain requires curl"
  fi
  body="$(curl -fsSL "$VERIFY_URL" 2>/dev/null || true)"
  if [[ -z "$body" ]]; then
    die "verification URL is not reachable: $VERIFY_URL"
  elif printf '%s' "$body" | grep -q "$APP_ID"; then
    printf 'submit-flathub: domain verification OK: %s\n' "$VERIFY_URL"
  else
    die "verification URL does not contain $APP_ID: $VERIFY_URL"
  fi
fi

if [[ "$DO_PUSH" == "1" && "$DRY_RUN" != "1" ]]; then
  command -v git >/dev/null 2>&1 || die "git is required for --push/--open-pr"
  if [[ -z "$FLATHUB_DIR" ]]; then
    if [[ -z "$FORK_OWNER" ]] && command -v gh >/dev/null 2>&1; then
      FORK_OWNER="$(gh api user --jq .login 2>/dev/null || true)"
    fi
    [[ -n "$FORK_OWNER" ]] || die "--push/--open-pr requires --fork <owner>, GITHUB_USER, or gh auth"
    if command -v gh >/dev/null 2>&1; then
      gh repo fork flathub/flathub --clone=false >/dev/null 2>&1 || true
    fi
    FLATHUB_DIR="$OUT_DIR/flathub-work"
    rm -rf "$FLATHUB_DIR"
    git clone --quiet "https://github.com/$FORK_OWNER/flathub.git" "$FLATHUB_DIR" || die "failed to clone fork $FORK_OWNER/flathub; pass --flathub-dir"
    git -C "$FLATHUB_DIR" remote add upstream https://github.com/flathub/flathub.git 2>/dev/null || true
    git -C "$FLATHUB_DIR" fetch --quiet upstream new-pr || git -C "$FLATHUB_DIR" fetch --quiet origin new-pr || die "failed to fetch flathub new-pr branch"
  fi
fi

if [[ "$DO_PUSH" == "1" && "$DRY_RUN" != "1" ]]; then
  [[ -d "$FLATHUB_DIR/.git" ]] || die "not a Git checkout: $FLATHUB_DIR"
  [[ -z "$(git -C "$FLATHUB_DIR" status --porcelain)" ]] || die "flathub checkout is not clean: $FLATHUB_DIR"
  base=""
  for cand in upstream/new-pr origin/new-pr new-pr; do
    if git -C "$FLATHUB_DIR" rev-parse --verify -q "$cand" >/dev/null 2>&1; then
      base="$cand"
      break
    fi
  done
  [[ -n "$base" ]] || die "could not find new-pr branch in $FLATHUB_DIR (fetch it first)"
  git -C "$FLATHUB_DIR" checkout -q -B "$BRANCH" "$base"
  rm -rf "$FLATHUB_DIR/$APP_ID"
  cp -R "$SUBMISSION_DIR" "$FLATHUB_DIR/$APP_ID"
  git -C "$FLATHUB_DIR" add "$APP_ID"
  if ! git -C "$FLATHUB_DIR" diff --cached --quiet; then
    git -C "$FLATHUB_DIR" commit -q -m "Add $APP_ID"
  fi
  origin_url="$(git -C "$FLATHUB_DIR" remote get-url origin 2>/dev/null || true)"
  if [[ -z "$FORK_OWNER" && "$origin_url" =~ github\.com[:/]([^/]+)/flathub(\.git)?$ ]]; then
    FORK_OWNER="${BASH_REMATCH[1]}"
  fi
  [[ -n "$FORK_OWNER" ]] || die "could not determine fork owner for PR head"
  [[ "$FORK_OWNER" != "flathub" ]] || die "origin points to flathub/flathub; use your own fork with --flathub-dir"
  git -C "$FLATHUB_DIR" push -u origin "$BRANCH" || die "failed to push $BRANCH to origin"
  if [[ "$OPEN_PR" == "1" ]]; then
    command -v gh >/dev/null 2>&1 || die "gh is required for --open-pr"
    gh pr create --repo flathub/flathub --base new-pr --head "$FORK_OWNER:$BRANCH" \
      --title "Add $APP_ID" --body-file "$OUT_DIR/PR_BODY.md"
  fi
fi

if [[ "$DO_PUSH" == "1" && "$DRY_RUN" == "1" ]]; then
  if [[ "$OPEN_PR" == "1" ]]; then
    printf 'submit-flathub.sh: dry-run: would push %s and open PR against flathub/flathub (base new-pr)\n' "$BRANCH"
  else
    printf 'submit-flathub.sh: dry-run: would push %s to the flathub fork\n' "$BRANCH"
  fi
fi

printf 'flathub app id: %s\n' "$APP_ID"
printf 'flathub submission: %s\n' "$SUBMISSION_DIR"
printf 'flathub PR body: %s\n' "$OUT_DIR/PR_BODY.md"
printf 'flathub verification file: %s\n' "$OUT_DIR/website/.well-known/$APP_ID"
printf 'flathub verification URL: %s\n' "$VERIFY_URL"
