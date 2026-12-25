#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"

usage() {
  cat <<'EOF'
usage: scripts/build-apt-repo.sh [OPTIONS] [DEB...]

Build a signed static Debian apt repository for Bloodtty.

  --deb <file>           Debian package to publish (repeatable)
  --release-dir <dir>    Directory containing .deb artifacts
  --out <dir>            Repository output directory (default: target/release/apt-repo)
  --key-id <id>          GPG key id/fingerprint/email (env: APT_GPG_KEY_ID, GPG_KEY_ID)
  --key-file <file>      Secret GPG key file to import (env: APT_GPG_KEY_FILE, GPG_KEY_FILE)
  --gnupghome <dir>      GNUPGHOME containing the signing key (env: GNUPGHOME)
  --passphrase-env <n>   Env var holding the key passphrase (default: APT_GPG_PASSPHRASE)
  --suite <name>         Suite/codename (default: stable)
  --codename <name>      Codename (default: same as suite)
  --component <name>     Component (default: main)
  --arch <arch>          Architecture (default: amd64)
  --origin <name>        Release Origin (default: Bloodtty)
  --label <name>         Release Label (default: Bloodtty)
  --description <text>   Release Description (default: Bloodtty Debian repository)
  --base-url <url>       Public repository URL for docs (default: https://apt.bloodtty.org)
  --valid-days <n>       Days until Release Valid-Until (default: 14)
  --clean-pool           Remove existing pool/ before publishing
  --no-docs              Do not write INSTALL.md or bloodtty.sources
  -h, --help             Print this usage message
EOF
}

die() {
  printf 'build-apt-repo.sh: %s\n' "$*" >&2
  exit 1
}

hash_file() {
  local algo="$1" file="$2"
  case "$algo" in
    md5)
      if command -v md5sum >/dev/null 2>&1; then md5sum "$file" | awk '{print $1}'
      elif command -v md5 >/dev/null 2>&1; then md5 -q "$file"
      elif command -v openssl >/dev/null 2>&1; then openssl dgst -md5 "$file" | awk '{print $NF}'
      else die "no md5 tool available"
      fi
      ;;
    sha256)
      if command -v sha256sum >/dev/null 2>&1; then sha256sum "$file" | awk '{print $1}'
      elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$file" | awk '{print $1}'
      elif command -v openssl >/dev/null 2>&1; then openssl dgst -sha256 "$file" | awk '{print $NF}'
      else die "no sha256 tool available"
      fi
      ;;
    sha512)
      if command -v sha512sum >/dev/null 2>&1; then sha512sum "$file" | awk '{print $1}'
      elif command -v shasum >/dev/null 2>&1; then shasum -a 512 "$file" | awk '{print $1}'
      elif command -v openssl >/dev/null 2>&1; then openssl dgst -sha512 "$file" | awk '{print $NF}'
      else die "no sha512 tool available"
      fi
      ;;
    *) die "unsupported hash algorithm: $algo" ;;
  esac
}

format_date() {
  local epoch="$1"
  if LC_ALL=C date -u -d "@$epoch" "+%a, %d %b %Y %H:%M:%S +0000" >/dev/null 2>&1; then
    LC_ALL=C date -u -d "@$epoch" "+%a, %d %b %Y %H:%M:%S +0000"
  else
    LC_ALL=C date -u -r "$epoch" "+%a, %d %b %Y %H:%M:%S +0000"
  fi
}

deb_control() {
  local deb="$1"
  if command -v dpkg-deb >/dev/null 2>&1; then
    dpkg-deb -f "$deb"
    return 0
  fi
  local member tmp out
  member="$(ar t "$deb" 2>/dev/null | awk '/^control\.tar/{print; exit}')"
  [[ -n "$member" ]] || return 1
  tmp="$(mktemp "${TMPDIR:-/tmp}/bloodtty-control.XXXXXX")"
  if ! ar p "$deb" "$member" > "$tmp" 2>/dev/null; then
    rm -f "$tmp"
    return 1
  fi
  case "$member" in
    *.gz) out="$(tar -xzOf "$tmp" ./control 2>/dev/null || tar -xzOf "$tmp" control 2>/dev/null || true)" ;;
    *.xz) out="$(tar -xJOf "$tmp" ./control 2>/dev/null || tar -xJOf "$tmp" control 2>/dev/null || true)" ;;
    *.zst) out="$(tar --zstd -xOf "$tmp" ./control 2>/dev/null || tar --zstd -xOf "$tmp" control 2>/dev/null || true)" ;;
    *) out="$(tar -xOf "$tmp" ./control 2>/dev/null || tar -xOf "$tmp" control 2>/dev/null || true)" ;;
  esac
  rm -f "$tmp"
  [[ -n "$out" ]] || return 1
  printf '%s\n' "$out"
}

control_field() {
  local control="$1" want="$2"
  printf '%s\n' "$control" | awk -v want="$(printf '%s' "$want" | tr 'A-Z' 'a-z')" '
    {
      line = $0
      sub(/\r$/, "", line)
      pos = index(line, ":")
      if (pos > 0) {
        name = tolower(substr(line, 1, pos - 1))
        if (name == want) {
          val = substr(line, pos + 1)
          sub(/^[[:space:]]+/, "", val)
          print val
          exit
        }
      }
    }'
}

OUT_DIR="$REPO_ROOT/target/release/apt-repo"
SUITE="stable"
CODENAME=""
COMPONENT="main"
ARCH="amd64"
ORIGIN="Bloodtty"
LABEL="Bloodtty"
DESCRIPTION="Bloodtty Debian repository"
VALID_DAYS="${APT_VALID_UNTIL_DAYS:-14}"
BASE_URL="${APT_REPO_URL:-https://apt.bloodtty.org}"
KEY_ID="${APT_GPG_KEY_ID:-${GPG_KEY_ID:-${RELEASE_GPG_KEY_ID:-}}}"
KEY_FILE="${APT_GPG_KEY_FILE:-${GPG_KEY_FILE:-${RELEASE_GPG_KEY_FILE:-}}}"
KEY_DATA="${APT_GPG_KEY:-${BLOODTTY_GPG_PRIVATE_KEY:-${GPG_PRIVATE_KEY:-}}}"
GNUPGHOME_OPT="${GNUPGHOME:-}"
PASS_ENV="${APT_GPG_PASSPHRASE_ENV:-APT_GPG_PASSPHRASE}"
CLEAN_POOL=0
WRITE_DOCS=1
DEBS=()
RELEASE_DIRS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --deb)
      [[ $# -ge 2 ]] || die "--deb requires a file"
      DEBS+=("$2"); shift 2 ;;
    --release-dir)
      [[ $# -ge 2 ]] || die "--release-dir requires a directory"
      RELEASE_DIRS+=("$2"); shift 2 ;;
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
    --suite)
      [[ $# -ge 2 ]] || die "--suite requires a value"
      SUITE="$2"; shift 2 ;;
    --codename)
      [[ $# -ge 2 ]] || die "--codename requires a value"
      CODENAME="$2"; shift 2 ;;
    --component)
      [[ $# -ge 2 ]] || die "--component requires a value"
      COMPONENT="$2"; shift 2 ;;
    --arch)
      [[ $# -ge 2 ]] || die "--arch requires a value"
      ARCH="$2"; shift 2 ;;
    --origin)
      [[ $# -ge 2 ]] || die "--origin requires a value"
      ORIGIN="$2"; shift 2 ;;
    --label)
      [[ $# -ge 2 ]] || die "--label requires a value"
      LABEL="$2"; shift 2 ;;
    --description)
      [[ $# -ge 2 ]] || die "--description requires a value"
      DESCRIPTION="$2"; shift 2 ;;
    --base-url)
      [[ $# -ge 2 ]] || die "--base-url requires a URL"
      BASE_URL="$2"; shift 2 ;;
    --valid-days)
      [[ $# -ge 2 ]] || die "--valid-days requires a number"
      VALID_DAYS="$2"; shift 2 ;;
    --clean-pool)
      CLEAN_POOL=1; shift ;;
    --no-docs)
      WRITE_DOCS=0; shift ;;
    -h|--help)
      usage; exit 0 ;;
    -*)
      die "unknown argument: $1" ;;
    *)
      if [[ -d "$1" ]]; then
        RELEASE_DIRS+=("$1")
      else
        DEBS+=("$1")
      fi
      shift ;;
  esac
done

[[ -n "$CODENAME" ]] || CODENAME="$SUITE"
[[ "$VALID_DAYS" =~ ^[0-9]+$ ]] || die "invalid --valid-days: $VALID_DAYS"
[[ "$ARCH" =~ ^[A-Za-z0-9-]+$ ]] || die "invalid --arch: $ARCH"
[[ "$SUITE" =~ ^[A-Za-z0-9._-]+$ ]] || die "invalid --suite: $SUITE"
[[ "$COMPONENT" =~ ^[A-Za-z0-9._-]+$ ]] || die "invalid --component: $COMPONENT"
[[ "$PASS_ENV" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || die "invalid passphrase variable name: $PASS_ENV"

if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
BASE_URL="${BASE_URL%/}"

if [[ ${#RELEASE_DIRS[@]} -gt 0 ]]; then
  for dir in "${RELEASE_DIRS[@]}"; do
    [[ -d "$dir" ]] || die "release directory not found: $dir"
    found=0
    for f in "$dir"/*.deb; do
      [[ -f "$f" ]] || continue
      DEBS+=("$f")
      found=1
    done
    [[ "$found" == "1" ]] || die "no .deb files in release directory: $dir"
  done
fi
[[ ${#DEBS[@]} -gt 0 ]] || die "no .deb artifacts supplied (use --deb or --release-dir)"

command -v gpg >/dev/null 2>&1 || die "missing required command: gpg (install gnupg)"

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
WORK="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-apt.XXXXXX")"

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
    TMP_GNUPGHOME="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-apt-gnupg.XXXXXX")"
    chmod 700 "$TMP_GNUPGHOME"
    export GNUPGHOME="$TMP_GNUPGHOME"
  fi
  gpg --batch --quiet --import "$KEY_FILE" >/dev/null 2>&1 || die "failed to import GPG key file: $KEY_FILE"
fi

if [[ -z "$KEY_ID" ]]; then
  KEY_ID="$(gpg --batch --with-colons --list-secret-keys 2>/dev/null | awk -F: '$1 == "fpr" { print $10; exit }')"
fi
[[ -n "$KEY_ID" ]] || die "no secret GPG key found (pass --key-id/--key-file or set APT_GPG_KEY_ID/APT_GPG_KEY_FILE)"
gpg --batch --list-secret-keys "$KEY_ID" >/dev/null 2>&1 || die "secret GPG key not found: $KEY_ID"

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

FINGERPRINT="$(gpg --batch --with-colons --list-secret-keys "$KEY_ID" 2>/dev/null | awk -F: '$1 == "fpr" { print $10; exit }')"
[[ -n "$FINGERPRINT" ]] || FINGERPRINT="$KEY_ID"

run_gpg_sign() {
  local out="$1"
  shift
  if [[ -n "$GPG_PASS" ]]; then
    printf '%s' "$GPG_PASS" | gpg --batch --yes --no-tty --local-user "$KEY_ID" --digest-algo SHA256 --pinentry-mode loopback --passphrase-fd 0 "$@" || die "gpg signing failed for $out"
  else
    gpg --batch --yes --no-tty --local-user "$KEY_ID" --digest-algo SHA256 "$@" || die "gpg signing failed for $out"
  fi
}

mkdir -p "$OUT_DIR"
if [[ "$CLEAN_POOL" == "1" ]]; then
  rm -rf "$OUT_DIR/pool"
fi
DIST_DIR="$OUT_DIR/dists/$SUITE"
BIN_DIR="$DIST_DIR/$COMPONENT/binary-$ARCH"
rm -rf "$DIST_DIR"
mkdir -p "$BIN_DIR" "$OUT_DIR/pool/$COMPONENT"

DEB_LIST="$WORK/debs.list"
printf '%s\n' "${DEBS[@]}" | awk 'NF && !seen[$0]++' | sort > "$DEB_LIST"

PKG_FILE="$BIN_DIR/Packages"
: > "$PKG_FILE"
FIRST=1
while IFS= read -r deb; do
  [[ -n "$deb" ]] || continue
  [[ -f "$deb" ]] || die "Debian package not found: $deb"
  base="$(basename "$deb")"
  control="$(deb_control "$deb")" || die "cannot read control metadata from $deb"
  control="$(printf '%s\n' "$control" | tr -d '\r' | sed '/^[[:space:]]*$/d')"
  pkg="$(control_field "$control" Package)"
  ver="$(control_field "$control" Version)"
  deb_arch="$(control_field "$control" Architecture)"
  [[ -n "$pkg" ]] || die "missing Package field in $deb"
  [[ -n "$ver" ]] || die "missing Version field in $deb"
  [[ -n "$deb_arch" ]] || die "missing Architecture field in $deb"
  if [[ "$deb_arch" != "$ARCH" && "$deb_arch" != "all" ]]; then
    die "package $base has architecture $deb_arch (expected $ARCH)"
  fi
  [[ "$pkg" =~ ^[a-z0-9][a-z0-9+.-]+$ ]] || die "invalid package name in $deb: $pkg"
  case "$pkg" in
    lib?*) pool_sub="${pkg:0:4}" ;;
    *) pool_sub="${pkg:0:1}" ;;
  esac
  pool_rel="pool/$COMPONENT/$pool_sub/$pkg/$base"
  pool_path="$OUT_DIR/$pool_rel"
  mkdir -p "$(dirname "$pool_path")"
  if [[ ! "$deb" -ef "$pool_path" ]]; then
    cp -f "$deb" "$pool_path"
  fi
  size="$(wc -c < "$pool_path" | tr -d ' ')"
  md5="$(hash_file md5 "$pool_path")"
  sha256="$(hash_file sha256 "$pool_path")"
  sha512="$(hash_file sha512 "$pool_path")"
  if [[ "$FIRST" == "0" ]]; then
    printf '\n' >> "$PKG_FILE"
  fi
  FIRST=0
  {
    printf '%s\n' "$control"
    printf 'Filename: %s\n' "$pool_rel"
    printf 'Size: %s\n' "$size"
    printf 'MD5sum: %s\n' "$md5"
    printf 'SHA256: %s\n' "$sha256"
    printf 'SHA512: %s\n' "$sha512"
  } >> "$PKG_FILE"
done < "$DEB_LIST"

[[ -s "$PKG_FILE" ]] || die "no package stanzas were generated"

gzip -n -9 -c "$PKG_FILE" > "$BIN_DIR/Packages.gz"

write_by_hash() {
  local abs="$1" h
  h="$(hash_file sha256 "$abs")"
  mkdir -p "$BIN_DIR/by-hash/SHA256"
  cp -f "$abs" "$BIN_DIR/by-hash/SHA256/$h"
  h="$(hash_file sha512 "$abs")"
  mkdir -p "$BIN_DIR/by-hash/SHA512"
  cp -f "$abs" "$BIN_DIR/by-hash/SHA512/$h"
  h="$(hash_file md5 "$abs")"
  mkdir -p "$BIN_DIR/by-hash/MD5Sum"
  cp -f "$abs" "$BIN_DIR/by-hash/MD5Sum/$h"
}
write_by_hash "$PKG_FILE"
write_by_hash "$BIN_DIR/Packages.gz"

MD5_LINES="$WORK/md5.lines"
SHA256_LINES="$WORK/sha256.lines"
SHA512_LINES="$WORK/sha512.lines"
: > "$MD5_LINES"
: > "$SHA256_LINES"
: > "$SHA512_LINES"
for name in Packages Packages.gz; do
  rel="$COMPONENT/binary-$ARCH/$name"
  abs="$DIST_DIR/$rel"
  size="$(wc -c < "$abs" | tr -d ' ')"
  printf ' %s %s %s\n' "$(hash_file md5 "$abs")" "$size" "$rel" >> "$MD5_LINES"
  printf ' %s %s %s\n' "$(hash_file sha256 "$abs")" "$size" "$rel" >> "$SHA256_LINES"
  printf ' %s %s %s\n' "$(hash_file sha512 "$abs")" "$size" "$rel" >> "$SHA512_LINES"
done

EPOCH="${SOURCE_DATE_EPOCH:-$(date -u +%s)}"
[[ "$EPOCH" =~ ^[0-9]+$ ]] || die "invalid SOURCE_DATE_EPOCH: $EPOCH"
DATE_RFC="$(format_date "$EPOCH")"
VALID_EPOCH=$((EPOCH + VALID_DAYS * 86400))
VALID_RFC="$(format_date "$VALID_EPOCH")"

RELEASE="$DIST_DIR/Release"
{
  printf 'Origin: %s\n' "$ORIGIN"
  printf 'Label: %s\n' "$LABEL"
  printf 'Suite: %s\n' "$SUITE"
  printf 'Codename: %s\n' "$CODENAME"
  printf 'Date: %s\n' "$DATE_RFC"
  printf 'Valid-Until: %s\n' "$VALID_RFC"
  printf 'Architectures: %s\n' "$ARCH"
  printf 'Components: %s\n' "$COMPONENT"
  printf 'Description: %s\n' "$DESCRIPTION"
  printf 'Acquire-By-Hash: yes\n'
  printf 'MD5Sum:\n'
  cat "$MD5_LINES"
  printf 'SHA256:\n'
  cat "$SHA256_LINES"
  printf 'SHA512:\n'
  cat "$SHA512_LINES"
} > "$RELEASE"

run_gpg_sign "$DIST_DIR/InRelease" --clearsign --output "$DIST_DIR/InRelease" "$RELEASE"
run_gpg_sign "$DIST_DIR/Release.gpg" --armor --detach-sign --output "$DIST_DIR/Release.gpg" "$RELEASE"
[[ -s "$DIST_DIR/InRelease" && -s "$DIST_DIR/Release.gpg" ]] || die "failed to produce signed Release files"

gpg --batch --armor --export "$KEY_ID" > "$OUT_DIR/bloodtty-archive-keyring.asc" || die "failed to export public GPG key"
gpg --batch --export "$KEY_ID" > "$OUT_DIR/bloodtty-archive-keyring.gpg" || die "failed to export public GPG key"
[[ -s "$OUT_DIR/bloodtty-archive-keyring.asc" && -s "$OUT_DIR/bloodtty-archive-keyring.gpg" ]] || die "exported public GPG key is empty"
cp -f "$OUT_DIR/bloodtty-archive-keyring.gpg" "$OUT_DIR/bloodtty.gpg"
cp -f "$OUT_DIR/bloodtty-archive-keyring.asc" "$OUT_DIR/bloodtty.asc"

if [[ "$WRITE_DOCS" == "1" ]]; then
  cat > "$OUT_DIR/bloodtty.sources" <<EOF
Types: deb
URIs: $BASE_URL
Suites: $SUITE
Components: $COMPONENT
Architectures: $ARCH
Signed-By: /etc/apt/keyrings/bloodtty-archive-keyring.gpg
EOF
  cat > "$OUT_DIR/INSTALL.md" <<EOF
Bloodtty Debian repository
==========================

Repository URL: $BASE_URL

Signing key fingerprint: \`$FINGERPRINT\`

Install
-------

\`\`\`sh
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL $BASE_URL/bloodtty-archive-keyring.gpg | sudo tee /etc/apt/keyrings/bloodtty-archive-keyring.gpg >/dev/null
sudo curl -fsSL $BASE_URL/bloodtty.sources -o /etc/apt/sources.list.d/bloodtty.sources
sudo apt update
sudo apt install bloodtty
\`\`\`

The repository uses an explicit \`Signed-By\` keyring, HTTPS, \`Acquire-By-Hash: yes\`,
and a \`Valid-Until\` field in \`Release\`.
EOF
fi

cat > "$OUT_DIR/_headers" <<'EOF'
/pool/*
  Cache-Control: public, max-age=31536000, immutable
/dists/*
  Cache-Control: public, max-age=300, must-revalidate
/*.gpg
  Cache-Control: public, max-age=300
/*.asc
  Cache-Control: public, max-age=300
EOF

printf 'apt repo: %s\n' "$OUT_DIR"
printf 'apt suite: %s\n' "$SUITE"
printf 'apt key: %s\n' "$OUT_DIR/bloodtty-archive-keyring.gpg"
printf 'apt signed: %s\n' "$DIST_DIR/InRelease"
