#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-appcast-test.XXXXXX")"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

fail() {
  printf 'test-appcast.sh: %s\n' "$*" >&2
  exit 1
}

command -v swift >/dev/null 2>&1 || fail "swift is required"
command -v xmllint >/dev/null 2>&1 || fail "xmllint is required"

"$SCRIPT_DIR/generate-sparkle-key.sh" --out-dir "$TMP_DIR/keys" --force > "$TMP_DIR/keygen.log"
PRIV="$TMP_DIR/keys/sparkle_private_key"
PUB="$TMP_DIR/keys/sparkle_public_key"
[[ -f "$PRIV" && -f "$PUB" ]] || fail "key files were not generated"
[[ "$(stat -f '%Lp' "$PRIV" 2>/dev/null || stat -c '%a' "$PRIV")" == "600" ]] || fail "private key permissions are not 0600"
[[ "$(tr -d '[:space:]' < "$PUB" | wc -c | tr -d '[:space:]')" == "44" ]] || fail "public key is not 32-byte base64"

ARTIFACT="$TMP_DIR/Bloodtty-1.2.3-macos-universal.zip"
printf 'bloodtty appcast test payload\n' > "$ARTIFACT"
APPCAST="$TMP_DIR/appcast.xml"
META="$TMP_DIR/metadata.json"
BASE_URL="https://github.com/zaghloulme/bloodtty/releases/download/v1.2.3"

"$SCRIPT_DIR/make-appcast.sh" \
  --version 1.2.3 \
  --build-number 42 \
  --artifact "$ARTIFACT" \
  --private-key "$PRIV" \
  --base-url "$BASE_URL" \
  --channel stable \
  --minimum-system-version 15.0 \
  --release-notes-url "https://github.com/zaghloulme/bloodtty/releases/tag/v1.2.3" \
  --pub-date "Thu, 24 Dec 2026 00:00:00 +0000" \
  --out "$APPCAST" \
  --metadata "$META"

xmllint --noout "$APPCAST"
grep -q '<sparkle:version>42</sparkle:version>' "$APPCAST" || fail "missing sparkle:version"
grep -q '<sparkle:shortVersionString>1.2.3</sparkle:shortVersionString>' "$APPCAST" || fail "missing sparkle:shortVersionString"
grep -q '<sparkle:minimumSystemVersion>15.0</sparkle:minimumSystemVersion>' "$APPCAST" || fail "missing minimumSystemVersion"
grep -q '<sparkle:channel>stable</sparkle:channel>' "$APPCAST" || fail "missing channel"
grep -q '<sparkle:releaseNotesLink>https://github.com/zaghloulme/bloodtty/releases/tag/v1.2.3</sparkle:releaseNotesLink>' "$APPCAST" || fail "missing release notes link"
grep -q "url=\"$BASE_URL/Bloodtty-1.2.3-macos-universal.zip\"" "$APPCAST" || fail "missing enclosure url"
LEN="$(wc -c < "$ARTIFACT" | tr -d '[:space:]')"
grep -q "length=\"$LEN\"" "$APPCAST" || fail "enclosure length mismatch"
SHA="$(shasum -a 256 "$ARTIFACT" | awk '{print $1}')"
grep -q "\"sha256\": \"$SHA\"" "$META" || fail "metadata sha256 mismatch"
python3 -m json.tool "$META" >/dev/null

SIG="$(sed -nE 's/.*sparkle:edSignature="([^"]+)".*/\1/p' "$APPCAST")"
[[ -n "$SIG" ]] || fail "missing sparkle:edSignature"
printf '%s\n' "$SIG" > "$TMP_DIR/sig.b64"

swift "$SCRIPT_DIR/sparkle_ed25519.swift" verify "$PUB" "$ARTIFACT" "$SIG" || fail "swift signature verification failed"
if swift "$SCRIPT_DIR/sparkle_ed25519.swift" verify "$PUB" "$TMP_DIR/keygen.log" "$SIG" >/dev/null 2>&1; then
  fail "signature unexpectedly verified against wrong data"
fi

ENV_PRIV="$(tr -d '[:space:]' < "$PRIV")"
SPARKLE_ED25519_PRIVATE_KEY="$ENV_PRIV" "$SCRIPT_DIR/make-appcast.sh" \
  --version 1.2.3 \
  --build-number 42 \
  --artifact "$ARTIFACT" \
  --base-url "$BASE_URL" \
  --channel stable \
  --minimum-system-version 15.0 \
  --release-notes-url "https://github.com/zaghloulme/bloodtty/releases/tag/v1.2.3" \
  --pub-date "Thu, 24 Dec 2026 00:00:00 +0000" \
  --out "$TMP_DIR/appcast-env.xml"
ENV_SIG="$(sed -nE 's/.*sparkle:edSignature="([^"]+)".*/\1/p' "$TMP_DIR/appcast-env.xml")"
grep -q '<sparkle:shortVersionString>1.2.3</sparkle:shortVersionString>' "$TMP_DIR/appcast-env.xml" || fail "env key appcast missing version"
swift "$SCRIPT_DIR/sparkle_ed25519.swift" verify "$PUB" "$ARTIFACT" "$ENV_SIG" || fail "env key signature verification failed"

if command -v openssl >/dev/null 2>&1; then
  OSSL_VER="$(openssl version 2>/dev/null || true)"
  case "$OSSL_VER" in
    OpenSSL\ [3-9]*|OpenSSL\ [1-9][0-9]*)
      openssl base64 -d -A -in "$PUB" -out "$TMP_DIR/pub.raw"
      PUB_HEX="$(xxd -p "$TMP_DIR/pub.raw" | tr -d '\n')"
      [[ "${#PUB_HEX}" == "64" ]] || fail "unexpected public key hex length"
      printf '302a300506032b6570032100%s' "$PUB_HEX" | xxd -r -p > "$TMP_DIR/pub.der"
      openssl pkey -pubin -inform DER -in "$TMP_DIR/pub.der" -out "$TMP_DIR/pub.pem" >/dev/null 2>&1
      openssl base64 -d -A -in "$TMP_DIR/sig.b64" -out "$TMP_DIR/sig.bin"
      openssl pkeyutl -verify -pubin -inkey "$TMP_DIR/pub.pem" -rawin -in "$ARTIFACT" -sigfile "$TMP_DIR/sig.bin" >/dev/null 2>&1 || fail "openssl Ed25519 verification failed"
      ;;
  esac
fi

printf 'test-appcast.sh: all appcast checks passed\n'
