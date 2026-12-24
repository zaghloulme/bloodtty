#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
APP_ID="org.bloodtty.Bloodtty"

usage() {
  cat <<'EOF'
usage: scripts/release-linux-repos.sh [OPTIONS]

Build the complete Bloodtty Linux distribution set from release artifacts.

Inputs:
  --dist <dir>              Directory with Bloodtty-<ver>-linux-x86_64.tar.gz and bloodtty_<ver>_amd64.deb
  --tar <file>              Explicit release tar.gz
  --deb <file>              Explicit Debian package
  --version <ver>           Release version (default: package.blood version)
  --out <dir>               Output directory (default: target/release/linux-repos)

Signing and URLs:
  --key-id <id>             GPG key id/fingerprint (env: RELEASE_GPG_KEY_ID, GPG_KEY_ID)
  --key-file <file>         Secret GPG key file (env: RELEASE_GPG_KEY_FILE, GPG_KEY_FILE)
  --gnupghome <dir>         GNUPGHOME containing the key (env: GNUPGHOME)
  --passphrase-env <name>   Env var holding the key passphrase
  --apt-url <url>           Public apt repo URL (default: https://apt.bloodtty.org)
  --rpm-url <url>           Public RPM repo URL (default: https://rpm.bloodtty.org)
  --flatpak-url <url>       Public Flatpak repo URL (default: https://flatpak.bloodtty.org)
  --website-url <url>       Website hosting /.well-known/org.bloodtty.Bloodtty (default: https://bloodtty.org)
  --appimage-update-info <s> AppImage update info (default: gh-releases-zsync|zaghloulme|bloodtty|latest|Bloodtty-*-x86_64.AppImage.zsync)

Component selection:
  --skip-apt                Skip the signed Debian repository
  --skip-appimage           Skip the AppImage build
  --skip-flatpak            Skip the Flathub bundle and Flatpak OSTree repository
  --skip-rpm                Skip the RPM build and signed RPM repository
  --skip-aur                Skip AUR metadata generation
  --no-update-packaging     Do not rewrite packaging/aur and packaging/flatpak templates
  --skip-if-missing         Let missing flatpak-builder/flatpak skip the Flatpak repo gracefully
  -h, --help                Print this usage message

Outputs:
  <out>/apt/                Signed apt repository (pool, dists, keys, INSTALL.md, _headers)
  <out>/appimage/           AppImage, .zsync (when zsyncmake exists), .updateinfo, AppDir
  <out>/flathub/            Rendered Flathub submission dir, PR_BODY.md, website verification file
  <out>/flatpak/            Signed OSTree repository, bloodtty.flatpakrepo, key, INSTALL.md
  <out>/rpm/                Signed RPM repository (RPMs, repodata, key, bloodtty.repo, INSTALL.md)
  <out>/aur/                PKGBUILD and .SRCINFO with release pkgver and sha256
  <out>/SHA256SUMS.txt      SHA256 of every generated file under <out>
EOF
}

die() {
  printf 'release-linux-repos.sh: %s\n' "$*" >&2
  exit 1
}

hash_sha256() {
  local file="$1"
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$file" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$file" | awk '{print $1}'
  else openssl dgst -sha256 "$file" | awk '{print $NF}'
  fi
}

DIST_DIR="$REPO_ROOT/target/release"
OUT_DIR="$REPO_ROOT/target/release/linux-repos"
VERSION=""
TAR=""
DEB=""
KEY_ID="${RELEASE_GPG_KEY_ID:-${GPG_KEY_ID:-}}"
KEY_FILE="${RELEASE_GPG_KEY_FILE:-${GPG_KEY_FILE:-}}"
KEY_DATA="${RELEASE_GPG_KEY:-${BLOODTTY_GPG_PRIVATE_KEY:-${GPG_PRIVATE_KEY:-}}}"
GNUPGHOME_OPT="${GNUPGHOME:-}"
PASS_ENV="${RELEASE_GPG_PASSPHRASE_ENV:-}"
APT_URL="${APT_REPO_URL:-https://apt.bloodtty.org}"
RPM_URL="${RPM_REPO_URL:-https://rpm.bloodtty.org}"
FLATPAK_URL="${FLATPAK_REPO_URL:-https://flatpak.bloodtty.org}"
WEBSITE_URL="${BLOODTTY_WEBSITE_URL:-https://bloodtty.org}"
UPDATE_INFO="${BLOODTTY_APPIMAGE_UPDATE_INFO:-gh-releases-zsync|zaghloulme|bloodtty|latest|Bloodtty-*-x86_64.AppImage.zsync}"
SKIP_APT=0
SKIP_APPIMAGE=0
SKIP_FLATPAK=0
SKIP_RPM=0
SKIP_AUR=0
UPDATE_PACKAGING=1
SKIP_IF_MISSING=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dist)
      [[ $# -ge 2 ]] || die "--dist requires a directory"
      DIST_DIR="$2"; shift 2 ;;
    --tar)
      [[ $# -ge 2 ]] || die "--tar requires a file"
      TAR="$2"; shift 2 ;;
    --deb)
      [[ $# -ge 2 ]] || die "--deb requires a file"
      DEB="$2"; shift 2 ;;
    --version)
      [[ $# -ge 2 ]] || die "--version requires a value"
      VERSION="$2"; shift 2 ;;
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
    --apt-url)
      [[ $# -ge 2 ]] || die "--apt-url requires a URL"
      APT_URL="$2"; shift 2 ;;
    --rpm-url)
      [[ $# -ge 2 ]] || die "--rpm-url requires a URL"
      RPM_URL="$2"; shift 2 ;;
    --flatpak-url)
      [[ $# -ge 2 ]] || die "--flatpak-url requires a URL"
      FLATPAK_URL="$2"; shift 2 ;;
    --website-url)
      [[ $# -ge 2 ]] || die "--website-url requires a URL"
      WEBSITE_URL="$2"; shift 2 ;;
    --appimage-update-info)
      [[ $# -ge 2 ]] || die "--appimage-update-info requires a value"
      UPDATE_INFO="$2"; shift 2 ;;
    --skip-apt) SKIP_APT=1; shift ;;
    --skip-appimage) SKIP_APPIMAGE=1; shift ;;
    --skip-flatpak) SKIP_FLATPAK=1; shift ;;
    --skip-rpm) SKIP_RPM=1; shift ;;
    --skip-aur) SKIP_AUR=1; shift ;;
    --no-update-packaging) UPDATE_PACKAGING=0; shift ;;
    --skip-if-missing) SKIP_IF_MISSING=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

if [[ -z "$VERSION" ]]; then
  VERSION="$(sed -nE 's/^[[:space:]]*version:[[:space:]]*"([^"]+)".*/\1/p' "$REPO_ROOT/package.blood" | head -n 1)"
fi
VERSION="${VERSION#v}"
[[ -n "$VERSION" ]] || die "could not determine version"
[[ "$VERSION" =~ ^[0-9A-Za-z][0-9A-Za-z._+-]*$ ]] || die "invalid version: $VERSION"

if [[ "$DIST_DIR" != /* ]]; then DIST_DIR="$(pwd -P)/$DIST_DIR"; fi
if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
if [[ -n "$TAR" && "$TAR" != /* ]]; then TAR="$(pwd -P)/$TAR"; fi
if [[ -n "$DEB" && "$DEB" != /* ]]; then DEB="$(pwd -P)/$DEB"; fi
if [[ -z "$TAR" ]]; then TAR="$DIST_DIR/Bloodtty-$VERSION-linux-x86_64.tar.gz"; fi
if [[ -z "$DEB" ]]; then DEB="$DIST_DIR/bloodtty_${VERSION}_amd64.deb"; fi
if [[ -n "$KEY_FILE" && "$KEY_FILE" != /* ]]; then KEY_FILE="$(pwd -P)/$KEY_FILE"; fi
if [[ -n "$GNUPGHOME_OPT" && "$GNUPGHOME_OPT" != /* ]]; then GNUPGHOME_OPT="$(pwd -P)/$GNUPGHOME_OPT"; fi
if [[ -n "$KEY_DATA" ]]; then
  export BLOODTTY_GPG_PRIVATE_KEY="$KEY_DATA"
fi

need_tar=0
need_deb=0
[[ "$SKIP_APPIMAGE" != "1" ]] && need_tar=1
[[ "$SKIP_FLATPAK" != "1" ]] && need_tar=1
[[ "$SKIP_RPM" != "1" ]] && need_tar=1
[[ "$SKIP_AUR" != "1" ]] && need_tar=1
[[ "$SKIP_APT" != "1" ]] && need_deb=1
if [[ "$need_tar" == "1" ]]; then
  [[ -f "$TAR" ]] || die "release tar.gz not found: $TAR (build with scripts/package-linux.sh or pass --tar/--dist)"
fi
if [[ "$need_deb" == "1" ]]; then
  [[ -f "$DEB" ]] || die "Debian package not found: $DEB (build with scripts/package-linux.sh or pass --deb/--dist)"
fi

TAR_SHA256=""
if [[ -f "$TAR" ]]; then
  TAR_SHA256="$(hash_sha256 "$TAR")"
fi

mkdir -p "$OUT_DIR"
rm -rf "$OUT_DIR/apt" "$OUT_DIR/appimage" "$OUT_DIR/flathub" "$OUT_DIR/flatpak" "$OUT_DIR/rpm" "$OUT_DIR/aur" "$OUT_DIR/SHA256SUMS.txt"

key_args() {
  KEY_ARGS=()
  PASS_ARGS=()
  if [[ -n "$KEY_ID" ]]; then KEY_ARGS+=(--key-id "$KEY_ID"); fi
  if [[ -n "$KEY_FILE" ]]; then KEY_ARGS+=(--key-file "$KEY_FILE"); fi
  if [[ -n "$GNUPGHOME_OPT" ]]; then KEY_ARGS+=(--gnupghome "$GNUPGHOME_OPT"); fi
  if [[ -n "$PASS_ENV" ]]; then PASS_ARGS=(--passphrase-env "$PASS_ENV"); fi
}

if [[ "$SKIP_APT" != "1" ]]; then
  key_args
  apt_args=(--deb "$DEB" --out "$OUT_DIR/apt" --base-url "$APT_URL" --clean-pool)
  if [[ ${#KEY_ARGS[@]} -gt 0 ]]; then apt_args+=("${KEY_ARGS[@]}"); fi
  if [[ ${#PASS_ARGS[@]} -gt 0 ]]; then apt_args+=("${PASS_ARGS[@]}"); fi
  "$SCRIPT_DIR/build-apt-repo.sh" "${apt_args[@]}" || die "apt repository build failed"
fi

if [[ "$SKIP_APPIMAGE" != "1" ]]; then
  appimage_args=(--tar "$TAR" --out "$OUT_DIR/appimage" --version "$VERSION" --update-info "$UPDATE_INFO")
  "$SCRIPT_DIR/package-appimage.sh" "${appimage_args[@]}" || die "AppImage build failed"
fi

if [[ "$SKIP_FLATPAK" != "1" ]]; then
  submit_args=(--tar "$TAR" --version "$VERSION" --sha256 "$TAR_SHA256" --out "$OUT_DIR/flathub" --website-url "$WEBSITE_URL")
  "$SCRIPT_DIR/submit-flathub.sh" "${submit_args[@]}" || die "Flathub submission preparation failed"
  if [[ "$UPDATE_PACKAGING" == "1" ]]; then
    cp -f "$OUT_DIR/flathub/$APP_ID/$APP_ID.yml" "$REPO_ROOT/packaging/flatpak/$APP_ID.yml"
  fi
  key_args
  flatpak_args=(--manifest "$OUT_DIR/flathub/$APP_ID/$APP_ID.yml" --out "$OUT_DIR/flatpak" --base-url "$FLATPAK_URL" --local-archive "$TAR")
  if [[ ${#KEY_ARGS[@]} -gt 0 ]]; then flatpak_args+=("${KEY_ARGS[@]}"); fi
  if [[ "$SKIP_IF_MISSING" == "1" ]]; then flatpak_args+=(--skip-if-missing); fi
  "$SCRIPT_DIR/build-flatpak-repo.sh" "${flatpak_args[@]}" || die "Flatpak repository build failed"
fi

if [[ "$SKIP_RPM" != "1" ]]; then
  key_args
  rpm_args=(--tar "$TAR" --version "$VERSION" --out "$OUT_DIR/rpm" --base-url "$RPM_URL")
  if [[ ${#KEY_ARGS[@]} -gt 0 ]]; then rpm_args+=("${KEY_ARGS[@]}"); fi
  if [[ ${#PASS_ARGS[@]} -gt 0 ]]; then rpm_args+=("${PASS_ARGS[@]}"); fi
  "$SCRIPT_DIR/build-rpm-repo.sh" "${rpm_args[@]}" || die "RPM repository build failed"
fi

if [[ "$SKIP_AUR" != "1" ]]; then
  [[ -n "$TAR_SHA256" ]] || die "release tar.gz missing; cannot render AUR checksums"
  mkdir -p "$OUT_DIR/aur"
  sed -E \
    -e "s|^pkgver=.*|pkgver=$VERSION|" \
    -e "s|^sha256sums=.*|sha256sums=('$TAR_SHA256')|" \
    "$REPO_ROOT/packaging/aur/PKGBUILD" > "$OUT_DIR/aur/PKGBUILD"
  sed -E \
    -e "s|^([[:space:]]*)pkgver = .*|\1pkgver = $VERSION|" \
    -e "s|^([[:space:]]*)source = .*|\1source = https://github.com/zaghloulme/bloodtty/releases/download/v$VERSION/Bloodtty-$VERSION-linux-x86_64.tar.gz|" \
    -e "s|^([[:space:]]*)sha256sums = .*|\1sha256sums = $TAR_SHA256|" \
    "$REPO_ROOT/packaging/aur/.SRCINFO" > "$OUT_DIR/aur/.SRCINFO"
  grep -q "$TAR_SHA256" "$OUT_DIR/aur/PKGBUILD" || die "failed to update AUR PKGBUILD sha256"
  grep -q "pkgver=$VERSION" "$OUT_DIR/aur/PKGBUILD" || die "failed to update AUR PKGBUILD pkgver"
  grep -q "$TAR_SHA256" "$OUT_DIR/aur/.SRCINFO" || die "failed to update AUR .SRCINFO sha256"
  if [[ -f "$REPO_ROOT/packaging/aur/README.md" ]]; then
    cp -f "$REPO_ROOT/packaging/aur/README.md" "$OUT_DIR/aur/README.md"
  fi
  if [[ "$UPDATE_PACKAGING" == "1" ]]; then
    cp -f "$OUT_DIR/aur/PKGBUILD" "$REPO_ROOT/packaging/aur/PKGBUILD"
    cp -f "$OUT_DIR/aur/.SRCINFO" "$REPO_ROOT/packaging/aur/.SRCINFO"
  fi
fi

CHECKSUMS="$OUT_DIR/SHA256SUMS.txt"
rm -f "$CHECKSUMS"
(
  cd "$OUT_DIR"
  find . -type f ! -name 'SHA256SUMS.txt' | LC_ALL=C sort | while IFS= read -r rel; do
    rel="${rel#./}"
    printf '%s  %s\n' "$(hash_sha256 "$rel")" "$rel"
  done
) > "$CHECKSUMS"

printf 'release version: %s\n' "$VERSION"
printf 'release tar sha256: %s\n' "$TAR_SHA256"
printf 'release outputs: %s\n' "$OUT_DIR"
printf 'release checksums: %s\n' "$CHECKSUMS"
printf 'release next: upload component directories to their CDN buckets; publish AUR PKGBUILD/.SRCINFO; open Flathub PR with %s/flathub/PR_BODY.md\n' "$OUT_DIR"
