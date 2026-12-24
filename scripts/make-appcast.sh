#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/make-appcast.sh [OPTIONS]

Generate a Sparkle 2-compatible signed appcast.xml for a release artifact.

  --version <ver>                CFBundleShortVersionString (required)
  --build-number <n>             CFBundleVersion / sparkle:version (default: 1)
  --artifact <path>              Release archive to sign and publish (required)
  --private-key <path|base64>    Ed25519 private key file or base64 seed
                                 (default: SPARKLE_ED25519_PRIVATE_KEY or
                                 SPARKLE_ED25519_PRIVATE_KEY_PATH)
  --public-key <path|base64>     Public key used to verify the signature
                                 (default: derived from the private key)
  --base-url <url>               Release download directory URL
  --url <url>                    Explicit enclosure URL (overrides --base-url)
  --out <path>                   Output appcast path (default: stdout)
  --metadata <path>              Optional JSON metadata output path
  --channel <name>               Sparkle channel (default: stable)
  --minimum-system-version <ver> Minimum macOS version (default: 15.0)
  --release-notes-url <url>      Optional release notes link
  --pub-date <rfc2822>           Optional publication date
  --link <url>                   Channel link (default: project releases page)
  --title <title>                Channel title (default: Bloodtty)
  --type <mime>                  Enclosure MIME type (default inferred)
  -h, --help                     Print this usage message
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"

VERSION=""
BUILD_NUMBER="1"
ARTIFACT=""
PRIVATE_KEY="${SPARKLE_ED25519_PRIVATE_KEY_PATH:-${SPARKLE_ED25519_PRIVATE_KEY:-}}"
PUBLIC_KEY="${SPARKLE_PUBLIC_ED_KEY:-${SPARKLE_PUBLIC_KEY:-}}"
BASE_URL=""
ENCLOSURE_URL=""
OUT=""
METADATA=""
CHANNEL="stable"
MIN_SYSTEM="15.0"
RELEASE_NOTES_URL=""
PUB_DATE=""
LINK="https://github.com/zaghloulme/bloodtty/releases"
TITLE="Bloodtty"
MIME_TYPE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --version\n' >&2; exit 2; }
      VERSION="$2"; shift 2 ;;
    --build-number)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --build-number\n' >&2; exit 2; }
      BUILD_NUMBER="$2"; shift 2 ;;
    --artifact)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --artifact\n' >&2; exit 2; }
      ARTIFACT="$2"; shift 2 ;;
    --private-key)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --private-key\n' >&2; exit 2; }
      PRIVATE_KEY="$2"; shift 2 ;;
    --public-key)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --public-key\n' >&2; exit 2; }
      PUBLIC_KEY="$2"; shift 2 ;;
    --base-url)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --base-url\n' >&2; exit 2; }
      BASE_URL="$2"; shift 2 ;;
    --url)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --url\n' >&2; exit 2; }
      ENCLOSURE_URL="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --out\n' >&2; exit 2; }
      OUT="$2"; shift 2 ;;
    --metadata)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --metadata\n' >&2; exit 2; }
      METADATA="$2"; shift 2 ;;
    --channel)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --channel\n' >&2; exit 2; }
      CHANNEL="$2"; shift 2 ;;
    --minimum-system-version)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --minimum-system-version\n' >&2; exit 2; }
      MIN_SYSTEM="$2"; shift 2 ;;
    --release-notes-url)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --release-notes-url\n' >&2; exit 2; }
      RELEASE_NOTES_URL="$2"; shift 2 ;;
    --pub-date)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --pub-date\n' >&2; exit 2; }
      PUB_DATE="$2"; shift 2 ;;
    --link)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --link\n' >&2; exit 2; }
      LINK="$2"; shift 2 ;;
    --title)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --title\n' >&2; exit 2; }
      TITLE="$2"; shift 2 ;;
    --type)
      [[ $# -ge 2 ]] || { printf 'make-appcast.sh: missing value for --type\n' >&2; exit 2; }
      MIME_TYPE="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'make-appcast.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

[[ -n "$VERSION" ]] || { printf 'make-appcast.sh: --version is required\n' >&2; exit 2; }
[[ "$VERSION" =~ ^[0-9]+(\.[0-9]+)*(-[A-Za-z0-9.-]+)?$ ]] || { printf 'make-appcast.sh: invalid version: %s\n' "$VERSION" >&2; exit 2; }
[[ "$BUILD_NUMBER" =~ ^[0-9]+(\.[0-9]+)*$ ]] || { printf 'make-appcast.sh: invalid build number: %s\n' "$BUILD_NUMBER" >&2; exit 2; }
[[ -n "$ARTIFACT" && -f "$ARTIFACT" ]] || { printf 'make-appcast.sh: artifact not found: %s\n' "$ARTIFACT" >&2; exit 1; }
[[ -n "$PRIVATE_KEY" ]] || { printf 'make-appcast.sh: private key is required (--private-key or SPARKLE_ED25519_PRIVATE_KEY)\n' >&2; exit 2; }
if [[ -z "$ENCLOSURE_URL" ]]; then
  [[ -n "$BASE_URL" ]] || { printf 'make-appcast.sh: --base-url or --url is required\n' >&2; exit 2; }
  BASE_URL="${BASE_URL%/}"
  ENCLOSURE_URL="$BASE_URL/$(basename "$ARTIFACT")"
fi
case "$ENCLOSURE_URL" in
  https://*|http://*) ;;
  *) printf 'make-appcast.sh: invalid enclosure URL: %s\n' "$ENCLOSURE_URL" >&2; exit 2 ;;
esac
command -v swift >/dev/null 2>&1 || { printf 'make-appcast.sh: swift is required\n' >&2; exit 1; }

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-appcast.XXXXXX")"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

KEY_FILE=""
if [[ -f "$PRIVATE_KEY" ]]; then
  KEY_FILE="$PRIVATE_KEY"
else
  KEY_FILE="$TMP_DIR/private_key"
  (umask 077; printf '%s\n' "$(printf '%s' "$PRIVATE_KEY" | tr -d '[:space:]')" > "$KEY_FILE")
fi

if [[ ! -f "$KEY_FILE" ]]; then
  printf 'make-appcast.sh: private key file not found: %s\n' "$PRIVATE_KEY" >&2
  exit 1
fi

if [[ -z "$MIME_TYPE" ]]; then
  case "$ARTIFACT" in
    *.zip) MIME_TYPE="application/zip" ;;
    *.dmg) MIME_TYPE="application/x-apple-diskimage" ;;
    *.pkg) MIME_TYPE="application/octet-stream" ;;
    *) MIME_TYPE="application/octet-stream" ;;
  esac
fi

xml_escape() {
  printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' -e 's/"/\&quot;/g' -e "s/'/\&apos;/g"
}

json_escape() {
  printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'
}

sha_tool=""
if command -v shasum >/dev/null 2>&1; then
  sha_tool="shasum -a 256"
elif command -v sha256sum >/dev/null 2>&1; then
  sha_tool="sha256sum"
else
  printf 'make-appcast.sh: shasum or sha256sum is required\n' >&2
  exit 1
fi
SHA256="$($sha_tool "$ARTIFACT" | awk '{print $1}')"
LENGTH="$(wc -c < "$ARTIFACT" | tr -d '[:space:]')"
[[ -n "$SHA256" ]] || { printf 'make-appcast.sh: failed to compute artifact sha256\n' >&2; exit 1; }

SIGNATURE="$(swift "$SCRIPT_DIR/sparkle_ed25519.swift" sign "$KEY_FILE" "$ARTIFACT")"
[[ -n "$SIGNATURE" ]] || { printf 'make-appcast.sh: signing failed\n' >&2; exit 1; }

if [[ -z "$PUBLIC_KEY" ]]; then
  PUBLIC_KEY="$(swift "$SCRIPT_DIR/sparkle_ed25519.swift" public "$KEY_FILE")"
fi
swift "$SCRIPT_DIR/sparkle_ed25519.swift" verify "$PUBLIC_KEY" "$ARTIFACT" "$SIGNATURE" || {
  printf 'make-appcast.sh: generated signature did not verify with public key\n' >&2
  exit 1
}
PUBLIC_KEY_B64="$PUBLIC_KEY"
if [[ -f "$PUBLIC_KEY_B64" ]]; then
  PUBLIC_KEY_B64="$(tr -d '[:space:]' < "$PUBLIC_KEY_B64")"
else
  PUBLIC_KEY_B64="$(printf '%s' "$PUBLIC_KEY_B64" | tr -d '[:space:]')"
fi

if [[ -z "$PUB_DATE" ]]; then
  PUB_DATE="$(LC_ALL=C date -u '+%a, %d %b %Y %H:%M:%S +0000')"
fi

ARTIFACT_NAME="$(basename "$ARTIFACT")"
XML_TITLE="$(xml_escape "$TITLE")"
XML_LINK="$(xml_escape "$LINK")"
XML_VERSION="$(xml_escape "$VERSION")"
XML_BUILD="$(xml_escape "$BUILD_NUMBER")"
XML_MIN_SYSTEM="$(xml_escape "$MIN_SYSTEM")"
XML_CHANNEL="$(xml_escape "$CHANNEL")"
XML_PUB_DATE="$(xml_escape "$PUB_DATE")"
XML_URL="$(xml_escape "$ENCLOSURE_URL")"
XML_SIGNATURE="$(xml_escape "$SIGNATURE")"
XML_MIME="$(xml_escape "$MIME_TYPE")"
XML_ARTIFACT_NAME="$(xml_escape "$ARTIFACT_NAME")"

emit_appcast() {
  printf '<?xml version="1.0" encoding="utf-8"?>\n'
  printf '<rss version="2.0" xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle" xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
  printf '  <channel>\n'
  printf '    <title>%s</title>\n' "$XML_TITLE"
  printf '    <link>%s</link>\n' "$XML_LINK"
  printf '    <description>%s release updates</description>\n' "$XML_TITLE"
  printf '    <language>en</language>\n'
  printf '    <item>\n'
  printf '      <title>%s %s</title>\n' "$XML_TITLE" "$XML_VERSION"
  printf '      <pubDate>%s</pubDate>\n' "$XML_PUB_DATE"
  printf '      <sparkle:version>%s</sparkle:version>\n' "$XML_BUILD"
  printf '      <sparkle:shortVersionString>%s</sparkle:shortVersionString>\n' "$XML_VERSION"
  printf '      <sparkle:minimumSystemVersion>%s</sparkle:minimumSystemVersion>\n' "$XML_MIN_SYSTEM"
  printf '      <sparkle:channel>%s</sparkle:channel>\n' "$XML_CHANNEL"
  if [[ -n "$RELEASE_NOTES_URL" ]]; then
    printf '      <sparkle:releaseNotesLink>%s</sparkle:releaseNotesLink>\n' "$(xml_escape "$RELEASE_NOTES_URL")"
  fi
  printf '      <enclosure url="%s" length="%s" type="%s" sparkle:edSignature="%s" />\n' "$XML_URL" "$LENGTH" "$XML_MIME" "$XML_SIGNATURE"
  printf '    </item>\n'
  printf '  </channel>\n'
  printf '</rss>\n'
}

if [[ -n "$OUT" ]]; then
  mkdir -p "$(dirname "$OUT")"
  TMP_OUT="$TMP_DIR/appcast.xml"
  emit_appcast > "$TMP_OUT"
  mv -f "$TMP_OUT" "$OUT"
else
  emit_appcast
fi

if [[ -n "$METADATA" ]]; then
  mkdir -p "$(dirname "$METADATA")"
  cat > "$METADATA" <<EOF
{
  "schema": 1,
  "version": "$(json_escape "$VERSION")",
  "build_number": "$(json_escape "$BUILD_NUMBER")",
  "artifact": "$(json_escape "$ARTIFACT_NAME")",
  "url": "$(json_escape "$ENCLOSURE_URL")",
  "length": $LENGTH,
  "sha256": "$SHA256",
  "edSignature": "$(json_escape "$SIGNATURE")",
  "public_key": "$(json_escape "$PUBLIC_KEY_B64")",
  "channel": "$(json_escape "$CHANNEL")",
  "minimum_system_version": "$(json_escape "$MIN_SYSTEM")",
  "pub_date": "$(json_escape "$PUB_DATE")"
}
EOF
fi
