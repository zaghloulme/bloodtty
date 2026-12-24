#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"

usage() {
  cat <<'EOF'
usage: scripts/build-rpm-repo.sh [OPTIONS]

Build a signed Bloodtty RPM repository with rpmbuild, createrepo_c, and GPG.

  --tar <file>           Release tar.gz to build an RPM from
  --rpm <file>           Prebuilt RPM to publish (repeatable; skips rpmbuild)
  --version <ver>        Version (default: inferred from tar or package.blood)
  --spec <file>          RPM spec file (default: packaging/rpm/bloodtty.spec)
  --out <dir>            Repository output directory (default: target/release/rpm-repo)
  --key-id <id>          GPG key id/fingerprint (env: RPM_GPG_KEY_ID, GPG_KEY_ID)
  --key-file <file>      Secret GPG key file to import (env: RPM_GPG_KEY_FILE, GPG_KEY_FILE)
  --gnupghome <dir>      GNUPGHOME containing the key (env: GNUPGHOME)
  --passphrase-env <n>   Env var holding key passphrase (default: RPM_GPG_PASSPHRASE)
  --base-url <url>       Public repository URL (default: https://rpm.bloodtty.org)
  --skip-rpm-sign        Do not sign RPM packages (repodata is still signed)
  -h, --help             Print this usage message
EOF
}

die() {
  printf 'build-rpm-repo.sh: %s\n' "$*" >&2
  exit 1
}

OUT_DIR="$REPO_ROOT/target/release/rpm-repo"
SPEC="$REPO_ROOT/packaging/rpm/bloodtty.spec"
TAR=""
VERSION=""
KEY_ID="${RPM_GPG_KEY_ID:-${GPG_KEY_ID:-${RELEASE_GPG_KEY_ID:-}}}"
KEY_FILE="${RPM_GPG_KEY_FILE:-${GPG_KEY_FILE:-${RELEASE_GPG_KEY_FILE:-}}}"
KEY_DATA="${RPM_GPG_KEY:-${BLOODTTY_GPG_PRIVATE_KEY:-${GPG_PRIVATE_KEY:-}}}"
GNUPGHOME_OPT="${GNUPGHOME:-}"
PASS_ENV="${RPM_GPG_PASSPHRASE_ENV:-RPM_GPG_PASSPHRASE}"
BASE_URL="${RPM_REPO_URL:-https://rpm.bloodtty.org}"
SKIP_RPM_SIGN=0
RPMS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --tar)
      [[ $# -ge 2 ]] || die "--tar requires a file"
      TAR="$2"; shift 2 ;;
    --rpm)
      [[ $# -ge 2 ]] || die "--rpm requires a file"
      RPMS+=("$2"); shift 2 ;;
    --version)
      [[ $# -ge 2 ]] || die "--version requires a value"
      VERSION="$2"; shift 2 ;;
    --spec)
      [[ $# -ge 2 ]] || die "--spec requires a file"
      SPEC="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || die "--out requires a directory"
      OUT_DIR="$2"; shift 2 ;;
    --key-id)
      [[ $# -ge 2 ]] || die "--key-id requires a value"
      KEY_ID="$2"; shift 2 ;;
    --key-file)
      [[ $# -ge 2 ]] || die "--key-file requires a file"
      KEY_FILE="$2"; shift 2 ;;
    --gnupghome)
      [[ $# -ge 2 ]] || die "--gnupghome requires a directory"
      GNUPGHOME_OPT="$2"; shift 2 ;;
    --passphrase-env)
      [[ $# -ge 2 ]] || die "--passphrase-env requires a variable name"
      PASS_ENV="$2"; shift 2 ;;
    --base-url)
      [[ $# -ge 2 ]] || die "--base-url requires a URL"
      BASE_URL="$2"; shift 2 ;;
    --skip-rpm-sign)
      SKIP_RPM_SIGN=1; shift ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      die "unknown argument: $1" ;;
  esac
done

[[ "$PASS_ENV" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || die "invalid passphrase variable name: $PASS_ENV"
if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
if [[ "$SPEC" != /* ]]; then SPEC="$(pwd -P)/$SPEC"; fi
if [[ -n "$TAR" && "$TAR" != /* ]]; then TAR="$(pwd -P)/$TAR"; fi
BASE_URL="${BASE_URL%/}"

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

command -v gpg >/dev/null 2>&1 || die "missing required command: gpg (install gnupg)"
if [[ ${#RPMS[@]} -eq 0 ]]; then
  [[ -n "$TAR" ]] || die "no RPM inputs (pass --tar <release.tar.gz> or --rpm <file>)"
  [[ -f "$TAR" ]] || die "release tar.gz not found: $TAR"
  [[ -f "$SPEC" ]] || die "RPM spec not found: $SPEC"
  command -v rpmbuild >/dev/null 2>&1 || die "missing required command: rpmbuild (install rpm-build)"
fi
if command -v createrepo_c >/dev/null 2>&1; then
  CREATOREPO_BIN="createrepo_c"
elif command -v createrepo >/dev/null 2>&1; then
  CREATOREPO_BIN="createrepo"
else
  die "missing required command: createrepo_c (install createrepo_c or createrepo)"
fi
RPMSIGN_BIN=""
if [[ "$SKIP_RPM_SIGN" != "1" ]]; then
  if command -v rpmsign >/dev/null 2>&1; then
    RPMSIGN_BIN="rpmsign"
  elif command -v rpm >/dev/null 2>&1; then
    RPMSIGN_BIN="rpm"
  else
    die "missing required command: rpmsign or rpm (install rpm-sign or rpm, or pass --skip-rpm-sign)"
  fi
fi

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
WORK="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-rpm.XXXXXX")"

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
    TMP_GNUPGHOME="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-rpm-gnupg.XXXXXX")"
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
[[ -n "$KEY_ID" ]] || die "no secret GPG key found (pass --key-id/--key-file or set RPM_GPG_KEY_ID/RPM_GPG_KEY_FILE)"
SIGN_ID="$(gpg --batch --with-colons --list-secret-keys "$KEY_ID" 2>/dev/null | awk -F: '$1 == "fpr" { print $10; exit }')"
[[ -n "$SIGN_ID" ]] || die "secret GPG key not found: $KEY_ID"

GPG_PASS=""
if [[ -n "${!PASS_ENV:-}" ]]; then
  GPG_PASS="${!PASS_ENV}"
fi
if [[ -z "$GPG_PASS" && -n "${GPG_PASSPHRASE:-}" ]]; then
  GPG_PASS="$GPG_PASSPHRASE"
fi
if [[ -z "$GPG_PASS" && -n "${RELEASE_GPG_PASSPHRASE:-}" ]]; then
  GPG_PASS="$RELEASE_GPG_PASSPHRASE"
fi

if [[ ${#RPMS[@]} -eq 0 ]]; then
  TOPDIR="$WORK/rpmbuild"
  mkdir -p "$TOPDIR/BUILD" "$TOPDIR/BUILDROOT" "$TOPDIR/RPMS" "$TOPDIR/SOURCES" "$TOPDIR/SPECS" "$TOPDIR/SRPMS"
  cp -f "$TAR" "$TOPDIR/SOURCES/Bloodtty-$VERSION-linux-x86_64.tar.gz"
  if ! rpmbuild -bb \
      --define "_topdir $TOPDIR" \
      --define "bloodtty_version $VERSION" \
      "$SPEC"; then
    die "rpmbuild failed (spec: $SPEC)"
  fi
  built_found=0
  for built in "$TOPDIR"/RPMS/*/*.rpm; do
    [[ -f "$built" ]] || continue
    RPMS+=("$built")
    built_found=1
  done
  [[ "$built_found" == "1" ]] || die "rpmbuild did not produce an RPM"
fi

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

sign_rpm() {
  local file="$1"
  local opts=(--addsign --define "_gpg_name $SIGN_ID")
  if [[ -n "$GPG_PASS" ]]; then
    local passfile="$WORK/rpm-passphrase"
    printf '%s' "$GPG_PASS" > "$passfile"
    chmod 600 "$passfile"
    opts+=(--define "_gpg_sign_cmd_extra_args --pinentry-mode loopback --passphrase-file $passfile")
  fi
  if [[ "$RPMSIGN_BIN" == "rpmsign" ]]; then
    rpmsign "${opts[@]}" "$file" || die "rpmsign failed for $file"
  else
    rpm "${opts[@]}" "$file" || die "rpm --addsign failed for $file"
  fi
}

for rpm in "${RPMS[@]}"; do
  [[ -f "$rpm" ]] || die "RPM file not found: $rpm"
  dest="$OUT_DIR/$(basename "$rpm")"
  cp -f "$rpm" "$dest"
  if [[ "$SKIP_RPM_SIGN" != "1" ]]; then
    sign_rpm "$dest"
  fi
done

if ! "$CREATOREPO_BIN" --checksum sha256 --database "$OUT_DIR"; then
  die "$CREATOREPO_BIN failed"
fi
[[ -s "$OUT_DIR/repodata/repomd.xml" ]] || die "createrepo did not create repodata/repomd.xml"

run_gpg() {
  if [[ -n "$GPG_PASS" ]]; then
    printf '%s' "$GPG_PASS" | gpg --batch --yes --no-tty --local-user "$SIGN_ID" --pinentry-mode loopback --passphrase-fd 0 "$@" || die "gpg signing failed"
  else
    gpg --batch --yes --no-tty --local-user "$SIGN_ID" "$@" || die "gpg signing failed"
  fi
}

run_gpg --armor --detach-sign --output "$OUT_DIR/repodata/repomd.xml.asc" "$OUT_DIR/repodata/repomd.xml"
[[ -s "$OUT_DIR/repodata/repomd.xml.asc" ]] || die "failed to sign repodata/repomd.xml"
gpg --batch --verify "$OUT_DIR/repodata/repomd.xml.asc" "$OUT_DIR/repodata/repomd.xml" >/dev/null 2>&1 || die "signed repodata failed verification"

gpg --batch --armor --export "$SIGN_ID" > "$OUT_DIR/RPM-GPG-KEY-bloodtty" || die "failed to export public GPG key"
gpg --batch --export "$SIGN_ID" > "$OUT_DIR/RPM-GPG-KEY-bloodtty.gpg" || die "failed to export public GPG key"
[[ -s "$OUT_DIR/RPM-GPG-KEY-bloodtty" && -s "$OUT_DIR/RPM-GPG-KEY-bloodtty.gpg" ]] || die "exported public key is empty"
cp -f "$OUT_DIR/RPM-GPG-KEY-bloodtty" "$OUT_DIR/repodata/repomd.xml.key"

cat > "$OUT_DIR/bloodtty.repo" <<EOF
[bloodtty]
name=Bloodtty
baseurl=$BASE_URL
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=$BASE_URL/RPM-GPG-KEY-bloodtty
EOF

cat > "$OUT_DIR/INSTALL.md" <<EOF
Bloodtty RPM repository
========================

Repository URL: $BASE_URL

Fedora / RHEL
-------------

\`\`\`sh
sudo curl -fsSL $BASE_URL/bloodtty.repo -o /etc/yum.repos.d/bloodtty.repo
sudo dnf install bloodtty
\`\`\`

The repository metadata is signed (\`repodata/repomd.xml.asc\`) and RPMs are
signed with key fingerprint \`$SIGN_ID\`. The armored public key is at
\`$BASE_URL/RPM-GPG-KEY-bloodtty\`.
EOF

cat > "$OUT_DIR/_headers" <<'EOF'
/RPM-GPG-KEY-bloodtty
  Cache-Control: public, max-age=300
/repodata/*
  Cache-Control: public, max-age=300, must-revalidate
EOF

printf 'rpm repo: %s\n' "$OUT_DIR"
printf 'rpm repo file: %s\n' "$OUT_DIR/bloodtty.repo"
printf 'rpm key: %s\n' "$OUT_DIR/RPM-GPG-KEY-bloodtty"
printf 'rpm packages: %s\n' "${#RPMS[@]}"
