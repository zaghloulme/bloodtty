#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/package-mac-release.sh [OPTIONS]

Build a universal (arm64 + x86_64) Bloodtty.app, package a polished DMG and
zip, optionally sign/notarize/staple with Apple credentials, and optionally
generate a signed Sparkle appcast.xml.

  --version <ver>           Release version (default: package.blood version)
  --build-number <n>        CFBundleVersion (default: 1)
  --out <dir>               Output directory (default: target/release)
  --sign-id <identity>      Developer ID Application identity (also BLOODTTY_SIGN_ID;
                            use '-' to force ad-hoc signing)
  --feed-url <url>          SUFeedURL embedded in Info.plist
  --base-url <url>          Release asset URL directory for appcast.xml
  --channel <name>          Sparkle update channel (default: stable)
  --sparkle-key <path>      Ed25519 private key file (default:
                            SPARKLE_ED25519_PRIVATE_KEY or SPARKLE_ED25519_PRIVATE_KEY_PATH)
  --no-appcast              Skip appcast.xml generation even if a key is present
  --no-notarize             Skip signing/notarization submission
  --require-notarize        Fail unless Developer ID signing + notarization run
  --no-smoke                Skip the local smoke checks
  -h, --help                Print this usage message

Notarization uses APPSTORE_API_KEY_ID, APPSTORE_API_ISSUER_ID and either
APPSTORE_API_KEY_PATH or APPSTORE_API_KEY_BASE64. Without those secrets the
script preserves the ad-hoc build fallback and skips notarization.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
OUT_DIR="$REPO_ROOT/target/release"
VERSION=""
BUILD_NUMBER="${BLOODTTY_BUILD_NUMBER:-1}"
DO_SMOKE=1
SIGN_ID_OPT="${BLOODTTY_SIGN_ID:-}"
FEED_URL="${BLOODTTY_FEED_URL:-https://github.com/zaghloulme/bloodtty/releases/latest/download/appcast.xml}"
BASE_URL="${BLOODTTY_RELEASE_BASE_URL:-}"
CHANNEL="${BLOODTTY_UPDATE_CHANNEL:-stable}"
SPARKLE_KEY="${SPARKLE_ED25519_PRIVATE_KEY_PATH:-${SPARKLE_ED25519_PRIVATE_KEY:-}}"
SPARKLE_PUBLIC_KEY="${SPARKLE_PUBLIC_ED_KEY:-}"
DO_APPCAST=1
DO_NOTARIZE=1
REQUIRE_NOTARIZE=0

die() {
  printf 'package-mac-release.sh: %s\n' "$*" >&2
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version)
      [[ $# -ge 2 ]] || die "missing value for --version"
      VERSION="$2"; shift 2 ;;
    --build-number)
      [[ $# -ge 2 ]] || die "missing value for --build-number"
      BUILD_NUMBER="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || die "missing value for --out"
      OUT_DIR="$2"; shift 2 ;;
    --sign-id)
      [[ $# -ge 2 ]] || die "missing value for --sign-id"
      SIGN_ID_OPT="$2"; shift 2 ;;
    --feed-url)
      [[ $# -ge 2 ]] || die "missing value for --feed-url"
      FEED_URL="$2"; shift 2 ;;
    --base-url)
      [[ $# -ge 2 ]] || die "missing value for --base-url"
      BASE_URL="$2"; shift 2 ;;
    --channel)
      [[ $# -ge 2 ]] || die "missing value for --channel"
      CHANNEL="$2"; shift 2 ;;
    --sparkle-key)
      [[ $# -ge 2 ]] || die "missing value for --sparkle-key"
      SPARKLE_KEY="$2"; shift 2 ;;
    --no-appcast) DO_APPCAST=0; shift ;;
    --no-notarize) DO_NOTARIZE=0; shift ;;
    --require-notarize) REQUIRE_NOTARIZE=1; shift ;;
    --no-smoke) DO_SMOKE=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'package-mac-release.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

if [[ -z "$VERSION" ]]; then
  VERSION="$(sed -nE 's/^[[:space:]]*version:[[:space:]]*"([^"]+)".*/\1/p' "$REPO_ROOT/package.blood" | head -n 1)"
fi
[[ -n "$VERSION" ]] || die "could not determine version"
if [[ -z "$BASE_URL" ]]; then
  BASE_URL="https://github.com/zaghloulme/bloodtty/releases/download/v$VERSION"
fi
if [[ "$OUT_DIR" != /* ]]; then OUT_DIR="$(pwd -P)/$OUT_DIR"; fi
mkdir -p "$OUT_DIR"
MAC_OUT="$OUT_DIR/mac"

RESOLVED_SIGN_ID="$SIGN_ID_OPT"
if [[ -z "$RESOLVED_SIGN_ID" ]]; then
  RESOLVED_SIGN_ID="$(security find-identity -v -p codesigning 2>/dev/null | awk '/Developer ID Application:/ {print $2; exit}' || true)"
fi
SIGN_ARGS=()
HAS_NOTARY_IDENTITY=0
if [[ -n "$RESOLVED_SIGN_ID" && "$RESOLVED_SIGN_ID" != "-" ]]; then
  SIGN_ARGS=(--release --sign-id "$RESOLVED_SIGN_ID")
  HAS_NOTARY_IDENTITY=1
else
  RESOLVED_SIGN_ID="-"
  SIGN_ARGS=(--sign-id -)
fi

if [[ -n "$SPARKLE_KEY" && -z "$SPARKLE_PUBLIC_KEY" ]]; then
  command -v swift >/dev/null 2>&1 || die "swift is required to derive SPARKLE_PUBLIC_ED_KEY from the Ed25519 private key"
  SPARKLE_PUBLIC_KEY="$(swift "$SCRIPT_DIR/sparkle_ed25519.swift" public "$SPARKLE_KEY")" || die "invalid Sparkle Ed25519 private key"
fi

NOTARY_KEY_PRESENT=0
if [[ -n "${APPSTORE_API_KEY_PATH:-}" || -n "${APPSTORE_API_KEY_BASE64:-${APPSTORE_API_KEY_P8_BASE64:-}}" ]]; then
  NOTARY_KEY_PRESENT=1
fi
DO_NOTARIZE_RUN=0
NOTARIZE_SKIP_REASON=""
if [[ "$DO_NOTARIZE" != "1" ]]; then
  NOTARIZE_SKIP_REASON="disabled by --no-notarize"
elif [[ -z "${APPSTORE_API_KEY_ID:-}" || -z "${APPSTORE_API_ISSUER_ID:-}" || "$NOTARY_KEY_PRESENT" != "1" || "$HAS_NOTARY_IDENTITY" != "1" ]]; then
  NOTARIZE_SKIP_REASON="Apple Developer ID / notary credentials not configured"
else
  DO_NOTARIZE_RUN=1
fi
if [[ "$DO_NOTARIZE_RUN" != "1" && "$REQUIRE_NOTARIZE" == "1" ]]; then
  die "notarization required but skipped: $NOTARIZE_SKIP_REASON"
fi

PKG_ARGS=(--arch universal --out "$MAC_OUT" --version "$VERSION" --build-number "$BUILD_NUMBER" --feed-url "$FEED_URL" --update-channel "$CHANNEL")
if [[ -n "$SPARKLE_PUBLIC_KEY" ]]; then
  PKG_ARGS+=(--public-ed-key "$SPARKLE_PUBLIC_KEY")
fi
PKG_ARGS+=("${SIGN_ARGS[@]}")
"$SCRIPT_DIR/package-mac.sh" "${PKG_ARGS[@]}"
APP="$MAC_OUT/Bloodtty.app"
[[ -d "$APP" ]] || die "missing app bundle: $APP"

for bin in bloodtty bloodtty-gui; do
  archs="$(lipo -archs "$APP/Contents/MacOS/$bin")"
  case " $archs " in
    *" arm64 "*) ;;
    *) die "$bin is missing arm64 slice ($archs)" ;;
  esac
  case " $archs " in
    *" x86_64 "*) ;;
    *) die "$bin is missing x86_64 slice ($archs)" ;;
  esac
done
codesign --verify --deep --strict "$APP"

if [[ "$DO_SMOKE" == "1" ]]; then
  cli_out="$("$APP/Contents/MacOS/bloodtty" +version)"
  case "$cli_out" in
    *"$VERSION"*) ;;
    *) die "CLI version mismatch: $cli_out" ;;
  esac
  doc_out="$("$APP/Contents/MacOS/bloodtty" +explain-config --option=background-opacity)"
  case "$doc_out" in
    *[Oo]pacity*) ;;
    *) die "bundled docs lookup failed" ;;
  esac
  shot="$OUT_DIR/smoke-macos.png"
  rm -f "$shot"
  "$APP/Contents/MacOS/bloodtty-gui" --demo --headless-mode terminal --screenshot "$shot" >/dev/null 2>&1
  [[ -s "$shot" ]] || die "headless screenshot smoke test failed"
  file "$shot" | grep -q 'PNG image' || die "smoke screenshot is not a PNG"
fi

if [[ "$DO_NOTARIZE_RUN" != "1" ]]; then
  printf 'package-mac-release.sh: warning: skipping notarization (%s)\n' "$NOTARIZE_SKIP_REASON" >&2
  if [[ "$HAS_NOTARY_IDENTITY" == "1" && "$NOTARY_KEY_PRESENT" == "1" && ( -z "${APPSTORE_API_KEY_ID:-}" || -z "${APPSTORE_API_ISSUER_ID:-}" ) ]]; then
    printf 'package-mac-release.sh: warning: APPSTORE_API_KEY_ID or APPSTORE_API_ISSUER_ID is missing\n' >&2
  fi
else
  "$SCRIPT_DIR/notarize-mac.sh" --app "$APP" --require
  codesign --verify --deep --strict "$APP"
fi

ZIP="$OUT_DIR/Bloodtty-$VERSION-macos-universal.zip"
rm -f "$ZIP"
ditto -c -k --keepParent "$APP" "$ZIP"

DMG="$OUT_DIR/Bloodtty-$VERSION-macos-universal.dmg"
rm -f "$DMG"
"$SCRIPT_DIR/make-mac-dmg.sh" --app "$APP" --out "$DMG" --version "$VERSION"

if [[ "$DO_NOTARIZE_RUN" == "1" ]]; then
  "$SCRIPT_DIR/notarize-mac.sh" --dmg-only --dmg "$DMG" --require --sign-id "$RESOLVED_SIGN_ID"
fi

if [[ "$DO_APPCAST" == "1" ]]; then
  if [[ -z "$SPARKLE_KEY" ]]; then
    printf 'package-mac-release.sh: warning: skipping appcast.xml generation (SPARKLE_ED25519_PRIVATE_KEY not set)\n' >&2
  else
    APPCAST="$OUT_DIR/appcast.xml"
    META="$OUT_DIR/appcast-metadata.json"
    APPCAST_ARGS=(--version "$VERSION" --build-number "$BUILD_NUMBER" --artifact "$ZIP" --private-key "$SPARKLE_KEY" --base-url "$BASE_URL" --channel "$CHANNEL" --minimum-system-version "${MACOSX_DEPLOYMENT_TARGET:-15.0}" --release-notes-url "https://github.com/zaghloulme/bloodtty/releases/tag/v$VERSION" --out "$APPCAST" --metadata "$META")
    if [[ -n "$SPARKLE_PUBLIC_KEY" ]]; then
      APPCAST_ARGS+=(--public-key "$SPARKLE_PUBLIC_KEY")
    fi
    "$SCRIPT_DIR/make-appcast.sh" "${APPCAST_ARGS[@]}"
    printf 'mac appcast: %s\n' "$APPCAST"
  fi
fi

printf 'mac zip: %s\n' "$ZIP"
printf 'mac dmg: %s\n' "$DMG"
