#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/notarize-mac.sh --app <Bloodtty.app> [OPTIONS]

Sign-check, submit to Apple's notary service, staple, and verify a macOS app
bundle and optionally a DMG. Credentials come from the environment:

  APPSTORE_API_KEY_ID       App Store Connect API key ID
  APPSTORE_API_ISSUER_ID    App Store Connect API issuer ID
  APPSTORE_API_KEY_PATH     Path to AuthKey_<id>.p8
  APPSTORE_API_KEY_BASE64   Base64-encoded .p8 contents (alternative to path)
  APPLE_TEAM_ID             Optional expected Developer ID team identifier
  BLOODTTY_SIGN_ID          Optional Developer ID Application identity for DMG

Options:
  --app <path>              Signed app bundle to notarize
  --dmg <path>              Optional DMG to sign, notarize, staple, and verify
  --dmg-only                Process only --dmg (app was already stapled)
  --sign-id <identity>      Developer ID Application identity for DMG signing
  --key-path <p8>           Override APPSTORE_API_KEY_PATH
  --require                 Fail instead of skipping when credentials are absent
  -h, --help                Print this usage message
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
APP=""
DMG=""
DMG_ONLY=0
REQUIRE=0
SIGN_ID="${BLOODTTY_SIGN_ID:-}"
KEY_PATH="${APPSTORE_API_KEY_PATH:-}"
KEY_B64="${APPSTORE_API_KEY_BASE64:-${APPSTORE_API_KEY_P8_BASE64:-}}"
TMP_DIR=""
KEY_TEMP=""

die() {
  printf 'notarize-mac.sh: %s\n' "$*" >&2
  exit 1
}

warn() {
  printf 'notarize-mac.sh: warning: %s\n' "$*" >&2
}

cleanup() {
  if [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]]; then
    rm -rf "$TMP_DIR"
  fi
  if [[ -n "$KEY_TEMP" && -f "$KEY_TEMP" ]]; then
    rm -f "$KEY_TEMP"
  fi
}
trap cleanup EXIT

while [[ $# -gt 0 ]]; do
  case "$1" in
    --app)
      [[ $# -ge 2 ]] || { printf 'notarize-mac.sh: missing value for --app\n' >&2; exit 2; }
      APP="$2"; shift 2 ;;
    --dmg)
      [[ $# -ge 2 ]] || { printf 'notarize-mac.sh: missing value for --dmg\n' >&2; exit 2; }
      DMG="$2"; shift 2 ;;
    --dmg-only) DMG_ONLY=1; shift ;;
    --sign-id)
      [[ $# -ge 2 ]] || { printf 'notarize-mac.sh: missing value for --sign-id\n' >&2; exit 2; }
      SIGN_ID="$2"; shift 2 ;;
    --key-path)
      [[ $# -ge 2 ]] || { printf 'notarize-mac.sh: missing value for --key-path\n' >&2; exit 2; }
      KEY_PATH="$2"; shift 2 ;;
    --require) REQUIRE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'notarize-mac.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

[[ "$(uname -s)" == "Darwin" ]] || die "macOS (Darwin) is required"

if [[ "$DMG_ONLY" == "0" && -z "$APP" ]]; then
  die "--app is required (or use --dmg-only with --dmg)"
fi
if [[ "$DMG_ONLY" == "1" && -z "$DMG" ]]; then
  die "--dmg-only requires --dmg"
fi
if [[ -n "$APP" && ! -d "$APP" ]]; then
  die "app bundle not found: $APP"
fi
if [[ -n "$DMG" && ! -f "$DMG" ]]; then
  die "DMG not found: $DMG"
fi

missing_creds=0
[[ -n "${APPSTORE_API_KEY_ID:-}" ]] || missing_creds=1
[[ -n "${APPSTORE_API_ISSUER_ID:-}" ]] || missing_creds=1
if [[ -z "$KEY_PATH" && -z "$KEY_B64" ]]; then
  missing_creds=1
fi
if [[ "$missing_creds" == "1" ]]; then
  if [[ "$REQUIRE" == "1" ]]; then
    die "missing notarization credentials (APPSTORE_API_KEY_ID, APPSTORE_API_ISSUER_ID, APPSTORE_API_KEY_PATH or APPSTORE_API_KEY_BASE64)"
  fi
  warn "skipping notarization: credentials not configured (APPSTORE_API_KEY_ID, APPSTORE_API_ISSUER_ID, APPSTORE_API_KEY_PATH or APPSTORE_API_KEY_BASE64)"
  exit 0
fi

command -v xcrun >/dev/null 2>&1 || die "xcrun is required"
xcrun --find notarytool >/dev/null 2>&1 || die "xcrun notarytool is unavailable (install Xcode 14 or newer Command Line Tools)"
command -v codesign >/dev/null 2>&1 || die "codesign is required"
command -v spctl >/dev/null 2>&1 || die "spctl is required"
command -v ditto >/dev/null 2>&1 || die "ditto is required"

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-notarize.XXXXXX")"
if [[ -n "$KEY_PATH" ]]; then
  [[ -f "$KEY_PATH" ]] || die "API key file not found: $KEY_PATH"
  KEY_FILE="$KEY_PATH"
else
  KEY_TEMP="$TMP_DIR/AuthKey.p8"
  (umask 077; printf '%s' "$KEY_B64" | tr -d '[:space:]' | base64 -D > "$KEY_TEMP" 2>/dev/null) || {
    (umask 077; printf '%s' "$KEY_B64" | tr -d '[:space:]' | base64 -d > "$KEY_TEMP")
  }
  chmod 600 "$KEY_TEMP"
  [[ -s "$KEY_TEMP" ]] || die "decoded APPSTORE_API_KEY_BASE64 is empty"
  KEY_FILE="$KEY_TEMP"
fi

staple_and_verify() {
  local target="$1"
  local label="$2"
  local attempt
  for attempt in 1 2 3 4 5; do
    if xcrun stapler staple "$target"; then
      for attempt in 1 2 3; do
        if xcrun stapler validate "$target"; then
          return 0
        fi
        sleep 3
      done
    fi
    sleep 5
  done
  die "stapler failed for $label after retries"
}

notary_submit() {
  local file="$1"
  local label="$2"
  local out="$TMP_DIR/notary-$label.json"
  local err="$TMP_DIR/notary-$label.err"
  local rc=0
  set +e
  xcrun notarytool submit "$file" \
    --key "$KEY_FILE" \
    --key-id "$APPSTORE_API_KEY_ID" \
    --issuer "$APPSTORE_API_ISSUER_ID" \
    --wait \
    --output-format json >"$out" 2>"$err"
  rc=$?
  set -e
  local status=""
  if [[ -f "$out" ]]; then
    status="$(sed -nE 's/.*"status"[[:space:]]*:[[:space:]]*"([^"]+)".*/\1/p' "$out" | head -n 1)"
  fi
  if [[ "$rc" != "0" || "$status" != "Accepted" ]]; then
    printf 'notarize-mac.sh: notarization failed for %s (exit=%s status=%s)\n' "$label" "$rc" "${status:-unknown}" >&2
    [[ -s "$err" ]] && cat "$err" >&2
    [[ -s "$out" ]] && cat "$out" >&2
    local submission_id=""
    if [[ -f "$out" ]]; then
      submission_id="$(sed -nE 's/.*"id"[[:space:]]*:[[:space:]]*"([^"]+)".*/\1/p' "$out" | head -n 1)"
    fi
    if [[ -n "$submission_id" ]]; then
      printf 'notarize-mac.sh: fetching notary log for submission %s\n' "$submission_id" >&2
      xcrun notarytool log "$submission_id" --key "$KEY_FILE" --key-id "$APPSTORE_API_KEY_ID" --issuer "$APPSTORE_API_ISSUER_ID" >&2 || true
    fi
    exit 1
  fi
  printf 'notarization accepted for %s\n' "$label"
}

resolve_sign_id() {
  if [[ -n "$SIGN_ID" && "$SIGN_ID" != "-" ]]; then
    return
  fi
  SIGN_ID="$(security find-identity -v -p codesigning 2>/dev/null | awk '/Developer ID Application:/ {print $2; exit}' || true)"
  [[ -n "$SIGN_ID" ]] || die "DMG signing requires a Developer ID Application identity (--sign-id or BLOODTTY_SIGN_ID)"
}

if [[ "$DMG_ONLY" == "0" ]]; then
  codesign --verify --deep --strict --verbose=2 "$APP"
  sig_info="$(codesign -dv --verbose=4 "$APP" 2>&1 || true)"
  printf '%s\n' "$sig_info" | grep -q 'Authority=Developer ID Application' || die "app is not signed with a Developer ID Application certificate: $APP"
  if [[ -n "${APPLE_TEAM_ID:-}" ]]; then
    team_id="$(printf '%s\n' "$sig_info" | sed -n 's/^TeamIdentifier=//p' | head -n 1)"
    [[ "$team_id" == "$APPLE_TEAM_ID" ]] || die "signing team identifier mismatch (expected $APPLE_TEAM_ID, got ${team_id:-none})"
  fi
  APP_ZIP="$TMP_DIR/$(basename "$APP" .app)-notarization.zip"
  ditto -c -k --keepParent "$APP" "$APP_ZIP"
  notary_submit "$APP_ZIP" "app"
  staple_and_verify "$APP" "app"
  codesign --verify --deep --strict --verbose=2 "$APP"
  spctl_out="$(spctl -a -vv -t exec "$APP" 2>&1)" || {
    printf '%s\n' "$spctl_out" >&2
    die "spctl verification failed for $APP"
  }
  printf '%s\n' "$spctl_out"
  printf 'notarized and stapled app: %s\n' "$APP"
fi

if [[ -n "$DMG" ]]; then
  resolve_sign_id
  codesign --force --sign "$SIGN_ID" --timestamp "$DMG"
  codesign --verify --verbose=2 "$DMG"
  notary_submit "$DMG" "dmg"
  staple_and_verify "$DMG" "dmg"
  codesign --verify --verbose=2 "$DMG"
  spctl_out="$(spctl -a -vv -t open --context context:primary-signature "$DMG" 2>&1)" || {
    printf '%s\n' "$spctl_out" >&2
    die "spctl verification failed for $DMG"
  }
  printf '%s\n' "$spctl_out"
  printf 'notarized and stapled dmg: %s\n' "$DMG"
fi
