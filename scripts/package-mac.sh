#!/usr/bin/env bash

usage() {
  cat <<'EOF'
usage: scripts/package-mac.sh [OPTIONS]

Build, bundle, sign, verify, and optionally install Bloodtty.app on macOS.

  --dev                  Build Bloodtty Dev.app (com.anomaly.bloodtty.dev)
  --arch <arch>          Build host, arm64, x86_64, or universal (default: universal for release, host for --dev)
  --release              Require timestamped hardened-runtime signing (no ad-hoc/dev fallback)
  --no-build             Reuse existing staged binaries at <out>/bloodtty.stage and <out>/bloodtty-gui.stage
  --stage-only <bin> <app.app>  Package an already-built binary into <app.app> without compiling
  --stage-gui <path>     Companion GUI binary for --stage-only split bundles (default: <bin>-gui when present)
  --unsigned             Skip codesign (disallowed with --release; also reads BLOODTTY_UNSIGNED=1)
  --install [DIR]        Copy the verified bundle into DIR (default: /Applications) and register
  --update-bin <path>    Atomically install the CLI at <path> and GUI at <path>-gui with docs resource
  --out <dir>            Output staging directory (default: <repo>/target/bloodtty-mac)
  --blood <path>         Blood compiler binary (default: BLOOD env or blood on PATH)
  --db <dir>             Blood store directory (default: <out>/store)
  --id <bundle-id>       Override CFBundleIdentifier (also reads BLOODTTY_BUNDLE_ID)
  --version <ver>        Override CFBundleShortVersionString (default: package.blood version; BLOODTTY_VERSION)
  --build-number <n>     Override CFBundleVersion (default: 1; BLOODTTY_BUILD_NUMBER)
  --sign-id <identity>   Override codesign identity (also reads BLOODTTY_SIGN_ID)
  --feed-url <url>       SUFeedURL for appcast updates (also reads BLOODTTY_FEED_URL)
  --public-ed-key <key>  Sparkle Ed25519 public key for SUPublicEDKey (SPARKLE_PUBLIC_ED_KEY)
  --update-channel <ch>  Sparkle update channel for SUUpdateChannel (default: stable)
  -h, --help             Print this usage message
EOF
}

set -euo pipefail

CALLER_PWD="$(pwd -P)"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
APP_SRC_DIR="$(cd "$SCRIPT_DIR/.." && pwd -P)"
REPO_ROOT="$APP_SRC_DIR"
SPARKLE_VERSION="${BLOODTTY_SPARKLE_VERSION:-2.11.1}"
SPARKLE_URL="https://github.com/sparkle-project/Sparkle/releases/download/${SPARKLE_VERSION}/Sparkle-${SPARKLE_VERSION}.tar.xz"
SPARKLE_SHA256="d1ab0b72bb04127d1bc3c530a65521a69399149c772d18937e4b5a18a73ade98"

die() {
  printf 'package-mac.sh: %s\n' "$*" >&2
  exit "${DIE_CODE:-1}"
}

die_usage() {
  DIE_CODE=2 die "$*"
}

require_nonempty() {
  local flag="$1" val="$2"
  [[ -n "$val" ]] || die_usage "$flag requires a non-empty value"
}

abs_path() {
  local p="$1"
  if [[ "$p" == /* ]]; then
    printf '%s\n' "$p"
  else
    printf '%s/%s\n' "$CALLER_PWD" "$p"
  fi
}

validate_app_dest() {
  local p="$1" label="$2" base
  [[ -n "$p" ]] || die_usage "$label must be non-empty"
  [[ "$p" != "/" && "$p" != */ ]] || die_usage "$label must name a .app bundle, not a directory with trailing slash: $p"
  base="$(basename "$p")"
  [[ "$base" == *.app && "$base" != ".app" ]] || die_usage "$label must end in .app: $p"
  if [[ -e "$p" || -L "$p" ]]; then
    [[ -d "$p" && ! -L "$p" ]] || die_usage "$label exists and is not an .app directory: $p"
  fi
}

DEV_MODE=0
ARCH_MODE="auto"
RELEASE_MODE=0
DO_BUILD=1
UNSIGNED="${BLOODTTY_UNSIGNED:-0}"
STAGE_ONLY=0
STAGE_BIN=""
STAGE_APP=""
STAGE_GUI=""
DO_INSTALL=0
INSTALL_DIR="/Applications"
UPDATE_BIN=""
OUT_DIR="$REPO_ROOT/target/bloodtty-mac"
BLOOD_BIN="${BLOOD:-}"
DB_DIR=""
BUNDLE_ID_OVERRIDE="${BLOODTTY_BUNDLE_ID:-}"
APP_VERSION="${BLOODTTY_VERSION:-$(sed -nE 's/^[[:space:]]*version:[[:space:]]*"([^"]+)".*/\1/p' "$REPO_ROOT/package.blood" | head -n 1)}"
BUILD_NUMBER="${BLOODTTY_BUILD_NUMBER:-1}"
SIGN_ID="${BLOODTTY_SIGN_ID:-}"
MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-15.0}"
FEED_URL="${BLOODTTY_FEED_URL:-https://github.com/zaghloulme/bloodtty/releases/latest/download/appcast.xml}"
PUBLIC_ED_KEY="${SPARKLE_PUBLIC_ED_KEY:-}"
UPDATE_CHANNEL="${BLOODTTY_UPDATE_CHANNEL:-stable}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dev) DEV_MODE=1; shift ;;
    --arch)
      [[ $# -ge 2 ]] || die_usage "missing value for --arch"
      ARCH_MODE="$2"; shift 2 ;;
    --release) RELEASE_MODE=1; shift ;;
    --no-build) DO_BUILD=0; shift ;;
    --unsigned) UNSIGNED=1; shift ;;
    --stage-only)
      [[ $# -ge 3 ]] || die_usage "--stage-only requires <bin> <app.app>"
      require_nonempty "--stage-only <bin>" "$2"
      require_nonempty "--stage-only <app.app>" "$3"
      STAGE_ONLY=1; DO_BUILD=0; STAGE_BIN="$2"; STAGE_APP="$3"; shift 3 ;;
    --stage-gui)
      [[ $# -ge 2 ]] || die_usage "missing value for --stage-gui"
      require_nonempty "--stage-gui" "$2"
      STAGE_GUI="$2"; shift 2 ;;
    --install)
      DO_INSTALL=1
      if [[ $# -ge 2 && "$2" != -* ]]; then
        require_nonempty "--install" "$2"
        INSTALL_DIR="$2"; shift 2
      else
        shift
      fi ;;
    --update-bin)
      [[ $# -ge 2 ]] || die_usage "missing value for --update-bin"
      require_nonempty "--update-bin" "$2"
      UPDATE_BIN="$2"; shift 2 ;;
    --out)
      [[ $# -ge 2 ]] || die_usage "missing value for --out"
      require_nonempty "--out" "$2"
      OUT_DIR="$2"; shift 2 ;;
    --blood)
      [[ $# -ge 2 ]] || die_usage "missing value for --blood"
      require_nonempty "--blood" "$2"
      BLOOD_BIN="$2"; shift 2 ;;
    --db)
      [[ $# -ge 2 ]] || die_usage "missing value for --db"
      require_nonempty "--db" "$2"
      DB_DIR="$2"; shift 2 ;;
    --id)
      [[ $# -ge 2 ]] || die_usage "missing value for --id"
      require_nonempty "--id" "$2"
      BUNDLE_ID_OVERRIDE="$2"; shift 2 ;;
    --version)
      [[ $# -ge 2 ]] || die_usage "missing value for --version"
      require_nonempty "--version" "$2"
      APP_VERSION="$2"; shift 2 ;;
    --build-number)
      [[ $# -ge 2 ]] || die_usage "missing value for --build-number"
      require_nonempty "--build-number" "$2"
      BUILD_NUMBER="$2"; shift 2 ;;
    --sign-id)
      [[ $# -ge 2 ]] || die_usage "missing value for --sign-id"
      require_nonempty "--sign-id" "$2"
      SIGN_ID="$2"; shift 2 ;;
    --feed-url)
      [[ $# -ge 2 ]] || die_usage "missing value for --feed-url"
      require_nonempty "--feed-url" "$2"
      FEED_URL="$2"; shift 2 ;;
    --public-ed-key)
      [[ $# -ge 2 ]] || die_usage "missing value for --public-ed-key"
      require_nonempty "--public-ed-key" "$2"
      PUBLIC_ED_KEY="$2"; shift 2 ;;
    --update-channel)
      [[ $# -ge 2 ]] || die_usage "missing value for --update-channel"
      require_nonempty "--update-channel" "$2"
      UPDATE_CHANNEL="$2"; shift 2 ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      die_usage "unknown flag: $1" ;;
  esac
done

[[ "$(uname -s)" == "Darwin" ]] || die "macOS (Darwin) is required to build Bloodtty.app"
[[ "$ARCH_MODE" == "auto" ]] && ARCH_MODE="$([[ "$DEV_MODE" == "1" ]] && printf 'host' || printf 'universal')"
case "$ARCH_MODE" in
  host|arm64|x86_64|universal) ;;
  *) die_usage "invalid --arch value: $ARCH_MODE (expected host, arm64, x86_64, or universal)" ;;
esac
[[ "$DEV_MODE" == "1" && "$RELEASE_MODE" == "1" ]] && die_usage "--dev and --release are mutually exclusive"
[[ "$STAGE_ONLY" == "1" && ( "$DO_INSTALL" == "1" || -n "$UPDATE_BIN" ) ]] && die_usage "--stage-only cannot be combined with --install or --update-bin"
[[ -n "$STAGE_GUI" && "$STAGE_ONLY" != "1" ]] && die_usage "--stage-gui requires --stage-only"
[[ "$RELEASE_MODE" == "1" && "$UNSIGNED" == "1" ]] && die_usage "--release cannot be combined with --unsigned"
[[ "$RELEASE_MODE" == "1" && "$SIGN_ID" == "-" ]] && die_usage "--release cannot use ad-hoc signing (--sign-id -)"

if [[ "$DEV_MODE" == "1" ]]; then
  DISPLAY_NAME="Bloodtty Dev"
  BUNDLE_NAME="Bloodtty Dev.app"
  BUNDLE_ID="${BUNDLE_ID_OVERRIDE:-com.anomaly.bloodtty.dev}"
else
  DISPLAY_NAME="Bloodtty"
  BUNDLE_NAME="Bloodtty.app"
  BUNDLE_ID="${BUNDLE_ID_OVERRIDE:-com.anomaly.bloodtty}"
fi

[[ "$BUNDLE_ID" =~ ^[A-Za-z0-9.-]+$ ]] || die_usage "invalid bundle identifier: $BUNDLE_ID"
[[ "$APP_VERSION" =~ ^[0-9]+(\.[0-9]+)*(-[A-Za-z0-9.-]+)?$ ]] || die_usage "invalid version: $APP_VERSION"
[[ "$BUILD_NUMBER" =~ ^[0-9]+(\.[0-9]+)*$ ]] || die_usage "invalid build number: $BUILD_NUMBER"
[[ "$MACOSX_DEPLOYMENT_TARGET" =~ ^[0-9]+(\.[0-9]+)?$ ]] || die_usage "invalid MACOSX_DEPLOYMENT_TARGET: $MACOSX_DEPLOYMENT_TARGET"

OUT_DIR="$(abs_path "$OUT_DIR")"
if [[ -n "$DB_DIR" ]]; then
  DB_DIR="$(abs_path "$DB_DIR")"
else
  DB_DIR="$OUT_DIR/store"
fi
GUI_STAGE=""
if [[ "$STAGE_ONLY" == "1" ]]; then
  BIN_STAGE="$(abs_path "$STAGE_BIN")"
  APP_DIR="$(abs_path "$STAGE_APP")"
  if [[ -n "$STAGE_GUI" ]]; then
    GUI_STAGE="$(abs_path "$STAGE_GUI")"
  elif [[ -f "${BIN_STAGE}-gui" ]]; then
    GUI_STAGE="${BIN_STAGE}-gui"
  fi
else
  BIN_STAGE="$OUT_DIR/bloodtty.stage"
  GUI_STAGE="$OUT_DIR/bloodtty-gui.stage"
  APP_DIR="$OUT_DIR/$BUNDLE_NAME"
fi
INSTALL_DIR="$(abs_path "$INSTALL_DIR")"
if [[ -n "$UPDATE_BIN" ]]; then
  UPDATE_BIN="$(abs_path "$UPDATE_BIN")"
  [[ ! -d "$UPDATE_BIN" ]] || die_usage "--update-bin must name a file, not a directory: $UPDATE_BIN"
fi
validate_app_dest "$APP_DIR" "output bundle path"
if [[ "$DO_INSTALL" == "1" ]]; then
  validate_app_dest "$INSTALL_DIR/$BUNDLE_NAME" "install destination"
fi

resolve_blood() {
  local cand=""
  if [[ -n "$BLOOD_BIN" ]]; then
    if [[ "$BLOOD_BIN" == */* ]]; then
      BLOOD_BIN="$(abs_path "$BLOOD_BIN")"
    else
      BLOOD_BIN="$(command -v -- "$BLOOD_BIN" 2>/dev/null || true)"
      [[ -n "$BLOOD_BIN" ]] || die "compiler not found on PATH"
      if [[ "$BLOOD_BIN" != */* ]]; then
        die "compiler not found on PATH"
      fi
      BLOOD_BIN="$(abs_path "$BLOOD_BIN")"
    fi
    [[ -f "$BLOOD_BIN" && -x "$BLOOD_BIN" ]] || die "compiler not executable: $BLOOD_BIN"
    return
  fi
  if cand="$(command -v -- blood 2>/dev/null || true)" && [[ "$cand" == */* ]]; then
    cand="$(abs_path "$cand")"
    if [[ -f "$cand" && -x "$cand" ]]; then
      BLOOD_BIN="$cand"
      return
    fi
  fi
  local seed="$REPO_ROOT/.github/release/seed.json"
  if [[ -f "$seed" ]]; then
    local tag=""
    if command -v jq >/dev/null 2>&1; then
      tag="$(jq -r '.tag // empty' "$seed" 2>/dev/null || true)"
    else
      tag="$(sed -nE 's/^[[:space:]]*"tag"[[:space:]]*:[[:space:]]*"([^"]+)"[[:space:]]*,?[[:space:]]*$/\1/p' "$seed" | head -n 1)"
    fi
    if [[ "$tag" =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]]; then
      cand="$HOME/.blood/toolchains/$tag/blood"
      if [[ -f "$cand" && -x "$cand" ]]; then
        BLOOD_BIN="$cand"
        return
      fi
    fi
  fi
  die "could not locate blood compiler (pass --blood, put blood on PATH, or install the pinned toolchain)"
}

resolve_signing() {
  if [[ "$UNSIGNED" == "1" ]]; then
    SIGN_MODE="unsigned"
    SIGN_ID=""
    return
  fi
  if [[ -z "$SIGN_ID" ]]; then
    SIGN_ID="$(security find-identity -v -p codesigning 2>/dev/null | awk '/Developer ID Application:/ {print $2; exit}' || true)"
  fi
  if [[ -z "$SIGN_ID" && "$RELEASE_MODE" != "1" ]]; then
    SIGN_ID="$(security find-identity -v -p codesigning 2>/dev/null | awk '/Apple Development:/ {print $2; exit}' || true)"
  fi
  if [[ -z "$SIGN_ID" ]]; then
    if [[ "$RELEASE_MODE" == "1" ]]; then
      die "--release requires a valid Developer ID Application identity (or explicit --sign-id)"
    fi
    SIGN_MODE="adhoc"
    SIGN_ID="-"
  elif [[ "$SIGN_ID" == "-" ]]; then
    SIGN_MODE="adhoc"
  else
    SIGN_MODE="identity"
  fi
}

fetch_sparkle_framework() {
  if [[ "${BLOODTTY_NO_SPARKLE:-0}" == "1" ]]; then
    return 1
  fi
  if [[ -n "${BLOODTTY_SPARKLE_FRAMEWORK:-}" && -d "${BLOODTTY_SPARKLE_FRAMEWORK}" ]]; then
    printf '%s\n' "$BLOODTTY_SPARKLE_FRAMEWORK"
    return 0
  fi
  local cache_dir="${BLOODTTY_SPARKLE_CACHE:-$HOME/Library/Caches/bloodtty/Sparkle}/$SPARKLE_VERSION"
  local fw="$cache_dir/Sparkle.framework"
  if [[ -d "$fw" ]]; then
    printf '%s\n' "$fw"
    return 0
  fi
  mkdir -p "$cache_dir"
  local archive="$cache_dir/Sparkle-$SPARKLE_VERSION.tar.xz"
  if [[ ! -f "$archive" ]]; then
    curl -fsSL --retry 3 --connect-timeout 15 -o "$archive.tmp" "$SPARKLE_URL" || { rm -f "$archive.tmp"; return 1; }
    mv -f "$archive.tmp" "$archive"
  fi
  if [[ "$SPARKLE_VERSION" == "2.11.1" ]]; then
    local got
    got="$(shasum -a 256 "$archive" | awk '{print $1}')"
    if [[ "$got" != "$SPARKLE_SHA256" ]]; then
      echo "package-mac.sh: warning: Sparkle archive checksum mismatch; skipping auto-update framework" >&2
      return 1
    fi
  fi
  tar -xf "$archive" -C "$cache_dir" ./Sparkle.framework ./LICENSE >/dev/null 2>&1 || return 1
  [[ -d "$fw" ]] || return 1
  printf '%s\n' "$fw"
}

codesign_target() {
  local target="$1"
  local ident="${2:-$BUNDLE_ID}"
  if [[ "$SIGN_MODE" == "unsigned" ]]; then
    return
  elif [[ "$SIGN_MODE" == "adhoc" ]]; then
    codesign --force --sign - --identifier "$ident" "$target"
  else
    local ts_flag="--timestamp=none"
    [[ "$RELEASE_MODE" == "1" ]] && ts_flag="--timestamp"
    codesign --force --options runtime "$ts_flag" --sign "$SIGN_ID" --identifier "$ident" "$target"
  fi
}

codesign_framework_target() {
  local target="$1"
  if [[ "$SIGN_MODE" == "unsigned" ]]; then
    return
  elif [[ "$SIGN_MODE" == "adhoc" ]]; then
    codesign --force --deep --sign - --identifier "org.sparkle-project.Sparkle" "$target"
  else
    local ts_flag="--timestamp=none"
    [[ "$RELEASE_MODE" == "1" ]] && ts_flag="--timestamp"
    codesign --force --deep --options runtime "$ts_flag" --sign "$SIGN_ID" --identifier "org.sparkle-project.Sparkle" "$target"
  fi
}

CLEANUP_PATHS=()
ACTIVE_LOCK=""
RESTORE_FROM=""
RESTORE_TO=""
register_cleanup() {
  CLEANUP_PATHS+=("$1")
}
cleanup() {
  if [[ -n "$RESTORE_FROM" && -n "$RESTORE_TO" ]]; then
    if [[ -d "$RESTORE_FROM" && ! -e "$RESTORE_TO" ]]; then
      mv "$RESTORE_FROM" "$RESTORE_TO" 2>/dev/null || true
    fi
    rmdir "$(dirname "$RESTORE_FROM")" 2>/dev/null || true
  fi
  local p
  if (( ${#CLEANUP_PATHS[@]} > 0 )); then
    for p in "${CLEANUP_PATHS[@]}"; do
      [[ -n "$p" && ( -e "$p" || -L "$p" ) ]] && rm -rf "$p" || true
    done
  fi
  if [[ -n "$ACTIVE_LOCK" && -d "$ACTIVE_LOCK" ]]; then
    rmdir "$ACTIVE_LOCK" 2>/dev/null || true
  fi
}
trap cleanup EXIT

replace_bundle() {
  local src="$1" dst="$2" verify="$3" parent base lock stage tmp bak_dir bak
  parent="$(dirname "$dst")"
  base="$(basename "$dst")"
  mkdir -p "$parent"
  lock="$parent/.${base}.lock"
  local lock_err=""
  if ! lock_err="$(mkdir "$lock" 2>&1)"; then
    if [[ -e "$lock" || -L "$lock" ]]; then
      die "another package-mac.sh instance is updating $dst (lock exists: $lock)"
    fi
    die "failed to create lock directory $lock: $lock_err"
  fi
  ACTIVE_LOCK="$lock"

  stage="$(mktemp -d "$parent/.${base}.tmp.XXXXXX")"
  register_cleanup "$stage"
  tmp="$stage/$base"
  ditto "$src" "$tmp"
  if [[ "$verify" == "1" && "$SIGN_MODE" != "unsigned" ]]; then
    codesign --verify --deep --strict "$tmp"
  fi

  bak_dir=""
  bak=""
  if [[ -d "$dst" && ! -L "$dst" ]]; then
    bak_dir="$(mktemp -d "$parent/.${base}.bak.XXXXXX")"
    bak="$bak_dir/$base"
    RESTORE_FROM="$bak"
    RESTORE_TO="$dst"
    mv "$dst" "$bak"
  elif [[ -e "$dst" || -L "$dst" ]]; then
    die "destination exists and is not an .app directory: $dst"
  fi

  if ! mv "$tmp" "$dst"; then
    if [[ -n "$bak" && -d "$bak" && ! -e "$dst" ]]; then
      mv "$bak" "$dst" || true
    fi
    RESTORE_FROM=""
    RESTORE_TO=""
    [[ -n "$bak_dir" ]] && rmdir "$bak_dir" 2>/dev/null || true
    die "failed to move staged bundle into $dst"
  fi

  RESTORE_FROM=""
  RESTORE_TO=""
  if [[ -n "$bak_dir" && -d "$bak_dir" ]]; then
    rm -rf "$bak_dir"
  fi
  rm -rf "$stage"
  local done_lock="$ACTIVE_LOCK"
  ACTIVE_LOCK=""
  [[ -n "$done_lock" ]] && rmdir "$done_lock" 2>/dev/null || true
}

resolve_signing

build_one_slice() {
  local entry="$1"
  local out="$2"
  local target="$3"
  local build_args
  if [[ "$DEV_MODE" == "1" ]]; then
    build_args=(--db "$DB_DIR" build --dev)
  else
    build_args=(--db "$DB_DIR" build --opt=3 --lto=full --strip-blame)
  fi
  if [[ -n "$target" ]]; then
    build_args+=(--target "$target")
  fi
  if [[ "$target" == "macos-x64" ]]; then
    local has_strip=0
    local a
    for a in "${build_args[@]}"; do
      [[ "$a" == "--strip-blame" ]] && has_strip=1
    done
    if [[ "$has_strip" != "1" ]]; then
      build_args+=(--strip-blame)
    fi
  fi
  build_args+=("$entry" -o "$out")
  if [[ "$DEV_MODE" == "1" ]]; then
    (cd "$REPO_ROOT" && "$BLOOD_BIN" "${build_args[@]}")
  else
    (cd "$REPO_ROOT" && unset BLOOD_CC && PATH="$BUILD_PATH" "$BLOOD_BIN" "${build_args[@]}")
  fi
}

build_one() {
  local entry="$1"
  local out="$2"
  local target_arg
  if [[ "$ARCH_MODE" == "universal" ]]; then
    local arm_out="${out}.arm64"
    local x64_out="${out}.x86_64"
    build_one_slice "$entry" "$arm_out" "macos-arm64"
    build_one_slice "$entry" "$x64_out" "macos-x64"
    lipo -create "$arm_out" "$x64_out" -output "$out"
    rm -f "$arm_out" "$x64_out"
    return
  fi
  target_arg=""
  if [[ "$ARCH_MODE" == "arm64" ]]; then
    target_arg="macos-arm64"
  elif [[ "$ARCH_MODE" == "x86_64" ]]; then
    target_arg="macos-x64"
  fi
  build_one_slice "$entry" "$out" "$target_arg"
}

if [[ "$DO_BUILD" == "1" ]]; then
  resolve_blood
  mkdir -p "$OUT_DIR"
  export MACOSX_DEPLOYMENT_TARGET
  (cd "$REPO_ROOT" && "$BLOOD_BIN" pkg fetch)
  if [[ ! -d "$DB_DIR" ]]; then
    (cd "$REPO_ROOT" && "$BLOOD_BIN" --db "$DB_DIR" load --stage-only .)
  fi
  BUILD_PATH="$PATH"
  if [[ "$DEV_MODE" != "1" ]]; then
    CC_SHIM_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-cc.XXXXXX")"
    register_cleanup "$CC_SHIM_DIR"
    ln -sf "$SCRIPT_DIR/clang-size-shim.sh" "$CC_SHIM_DIR/clang"
    BUILD_PATH="$CC_SHIM_DIR:$PATH"
  fi
  build_one bloodtty.cli.main "$BIN_STAGE"
  build_one bloodtty.main "$GUI_STAGE"
  cp -f "$GUI_STAGE" "${BIN_STAGE}-gui"
  chmod 0755 "$BIN_STAGE" "$GUI_STAGE" "${BIN_STAGE}-gui"
elif [[ "$STAGE_ONLY" != "1" ]]; then
  mkdir -p "$OUT_DIR"
  [[ -f "$BIN_STAGE" && -x "$BIN_STAGE" ]] || die "missing executable compiled binary at $BIN_STAGE"
  [[ -f "$GUI_STAGE" && -x "$GUI_STAGE" ]] || die "missing executable compiled binary at $GUI_STAGE"
  cp -f "$GUI_STAGE" "${BIN_STAGE}-gui"
  chmod 0755 "${BIN_STAGE}-gui"
fi

[[ -f "$BIN_STAGE" && -x "$BIN_STAGE" ]] || die "missing executable compiled binary at $BIN_STAGE"
if [[ -n "$GUI_STAGE" ]]; then
  [[ -f "$GUI_STAGE" && -x "$GUI_STAGE" ]] || die "missing executable compiled GUI binary at $GUI_STAGE"
fi

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-bundle.XXXXXX")"
TMP_ICON_OUT="$(mktemp -d "${TMPDIR:-/tmp}/bloodtty-icon.XXXXXX")"
register_cleanup "$TMP_ROOT"
register_cleanup "$TMP_ICON_OUT"
TMP_APP="$TMP_ROOT/$BUNDLE_NAME"

mkdir -p "$TMP_APP/Contents/MacOS" "$TMP_APP/Contents/Resources"
cp -f "$BIN_STAGE" "$TMP_APP/Contents/MacOS/bloodtty"
chmod 0755 "$TMP_APP/Contents/MacOS/bloodtty"
if [[ -n "$GUI_STAGE" ]]; then
  cp -f "$GUI_STAGE" "$TMP_APP/Contents/MacOS/bloodtty-gui"
  chmod 0755 "$TMP_APP/Contents/MacOS/bloodtty-gui"
fi

DOCS_RESOURCE="$APP_SRC_DIR/assets/ghostty_docs.z"
if [[ -f "$DOCS_RESOURCE" ]]; then
  cp -f "$DOCS_RESOURCE" "$TMP_APP/Contents/Resources/ghostty_docs.z"
else
  echo "package-mac.sh: warning: missing docs resource $DOCS_RESOURCE" >&2
fi
cp -f "$APP_SRC_DIR/LICENSE" "$TMP_APP/Contents/Resources/LICENSE"
cp -f "$APP_SRC_DIR/THIRD_PARTY_NOTICES.md" "$TMP_APP/Contents/Resources/THIRD_PARTY_NOTICES.md"
if [[ -f "$APP_SRC_DIR/assets/Bloodtty.sdef" ]]; then
  cp -f "$APP_SRC_DIR/assets/Bloodtty.sdef" "$TMP_APP/Contents/Resources/Bloodtty.sdef"
fi
if [[ -d "$APP_SRC_DIR/licenses" ]]; then
  mkdir -p "$TMP_APP/Contents/Resources/licenses"
  cp -R "$APP_SRC_DIR/licenses/." "$TMP_APP/Contents/Resources/licenses/"
fi

SPARKLE_FW_SRC=""
if SPARKLE_FW_SRC="$(fetch_sparkle_framework 2>/dev/null)"; then
  mkdir -p "$TMP_APP/Contents/Frameworks"
  ditto "$SPARKLE_FW_SRC" "$TMP_APP/Contents/Frameworks/Sparkle.framework"
  if [[ -f "$(dirname "$SPARKLE_FW_SRC")/LICENSE" ]]; then
    cp -f "$(dirname "$SPARKLE_FW_SRC")/LICENSE" "$TMP_APP/Contents/Resources/LICENSE-Sparkle"
  fi
else
  SPARKLE_FW_SRC=""
  echo "package-mac.sh: warning: Sparkle.framework unavailable; building without embedded auto-updater" >&2
fi

ICON_BUNDLE="$APP_SRC_DIR/assets/AppIcon.icon"
ICON_PNG="$ICON_BUNDLE/Assets/terminal-drop.png"
ICON_ICNS="$ICON_BUNDLE/AppIcon.icns"
ICON_OK=0
if [[ -f "$ICON_ICNS" ]]; then
  cp -f "$ICON_ICNS" "$TMP_APP/Contents/Resources/AppIcon.icns"
  ICON_OK=1
fi
if [[ "$ICON_OK" != "1" && -d "$ICON_BUNDLE" ]] && xcrun --find actool >/dev/null 2>&1; then
  ACTOOL_LOG="$TMP_ICON_OUT/actool.log"
  if xcrun actool "$ICON_BUNDLE" \
      --compile "$TMP_ICON_OUT" \
      --app-icon AppIcon \
      --enable-on-demand-resources NO \
      --development-region en \
      --target-device mac \
      --minimum-deployment-target "$MACOSX_DEPLOYMENT_TARGET" \
      --platform macosx \
      --output-partial-info-plist "$TMP_ICON_OUT/partial.plist" \
      --include-all-app-icons >"$ACTOOL_LOG" 2>&1; then
    if [[ -f "$TMP_ICON_OUT/Assets.car" ]]; then
      cp -f "$TMP_ICON_OUT/Assets.car" "$TMP_APP/Contents/Resources/Assets.car"
      ICON_OK=1
    fi
    if [[ -f "$TMP_ICON_OUT/AppIcon.icns" ]]; then
      cp -f "$TMP_ICON_OUT/AppIcon.icns" "$TMP_APP/Contents/Resources/AppIcon.icns"
      ICON_OK=1
    fi
    if [[ "$ICON_OK" != "1" ]]; then
      echo "package-mac.sh: warning: actool produced neither Assets.car nor AppIcon.icns; falling back to iconutil" >&2
      cat "$ACTOOL_LOG" >&2
    fi
  else
    echo "package-mac.sh: warning: actool failed; falling back to iconutil" >&2
    cat "$ACTOOL_LOG" >&2
  fi
fi

if [[ "$ICON_OK" != "1" ]]; then
  if [[ -f "$ICON_PNG" ]] && command -v iconutil >/dev/null 2>&1 && command -v sips >/dev/null 2>&1; then
    ICONSET="$TMP_ICON_OUT/AppIcon.iconset"
    mkdir -p "$ICONSET"
    for sz in 16 32 128 256 512; do
      sips -z "$sz" "$sz" "$ICON_PNG" --out "$ICONSET/icon_${sz}x${sz}.png" >/dev/null
      sz2=$((sz * 2))
      sips -z "$sz2" "$sz2" "$ICON_PNG" --out "$ICONSET/icon_${sz}x${sz}@2x.png" >/dev/null
    done
    iconutil -c icns "$ICONSET" -o "$TMP_APP/Contents/Resources/AppIcon.icns"
    ICON_OK=1
  else
    echo "package-mac.sh: warning: skipping icon compilation (missing actool/iconutil or $ICON_BUNDLE)" >&2
  fi
fi

PLIST="$TMP_APP/Contents/Info.plist"
cat > "$PLIST" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key><string>en</string>
  <key>CFBundleExecutable</key><string>bloodtty</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundleIconName</key><string>AppIcon</string>
  <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>LSApplicationCategoryType</key><string>public.app-category.developer-tools</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSSupportsAutomaticGraphicsSwitching</key><true/>
</dict>
</plist>
PLIST
plutil -replace CFBundleDisplayName -string "$DISPLAY_NAME" "$PLIST"
plutil -replace CFBundleName -string "$DISPLAY_NAME" "$PLIST"
plutil -replace CFBundleIdentifier -string "$BUNDLE_ID" "$PLIST"
plutil -replace CFBundleShortVersionString -string "$APP_VERSION" "$PLIST"
plutil -replace CFBundleVersion -string "$BUILD_NUMBER" "$PLIST"
plutil -replace LSMinimumSystemVersion -string "$MACOSX_DEPLOYMENT_TARGET" "$PLIST"
plutil -replace NSAppleScriptEnabled -bool true "$PLIST"
plutil -replace OSAScriptingDefinition -string "Bloodtty.sdef" "$PLIST"
plutil -replace SUFeedURL -string "$FEED_URL" "$PLIST"
plutil -replace SUUpdateChannel -string "$UPDATE_CHANNEL" "$PLIST"
plutil -replace SUEnableAutomaticChecks -bool true "$PLIST"
plutil -replace SUAllowsAutomaticUpdates -bool true "$PLIST"
if [[ -n "$PUBLIC_ED_KEY" ]]; then
  plutil -replace SUPublicEDKey -string "$PUBLIC_ED_KEY" "$PLIST"
fi
plutil -lint -s "$PLIST"

if [[ -n "$GUI_STAGE" ]]; then
  codesign_target "$TMP_APP/Contents/MacOS/bloodtty-gui" "$BUNDLE_ID.gui"
fi
if [[ -d "$TMP_APP/Contents/Frameworks/Sparkle.framework" ]]; then
  codesign_framework_target "$TMP_APP/Contents/Frameworks/Sparkle.framework"
fi
codesign_target "$TMP_APP"
if [[ "$SIGN_MODE" != "unsigned" ]]; then
  if [[ -n "$GUI_STAGE" ]]; then
    codesign --verify --strict "$TMP_APP/Contents/MacOS/bloodtty-gui"
  fi
  codesign --verify --deep --strict "$TMP_APP"
fi

replace_bundle "$TMP_APP" "$APP_DIR" 0
SIGN_DESC="$SIGN_MODE"
[[ "$SIGN_MODE" == "identity" ]] && SIGN_DESC="identity:$SIGN_ID"
echo "packaged: $APP_DIR (id=$BUNDLE_ID, version=$APP_VERSION, sign=$SIGN_DESC)"

if [[ "$STAGE_ONLY" == "1" ]]; then
  exit 0
fi

if [[ "$DO_INSTALL" == "1" ]]; then
  DST_APP="$INSTALL_DIR/$BUNDLE_NAME"
  replace_bundle "$APP_DIR" "$DST_APP" 1
  LSREG="/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
  [[ -x "$LSREG" ]] && "$LSREG" -f "$DST_APP" >/dev/null 2>&1 || true
  echo "installed: $DST_APP"
fi

install_binary() {
  local stage="$1"
  local dest="$2"
  local ident="$3"
  local parent base tmp
  parent="$(dirname "$dest")"
  base="$(basename "$dest")"
  mkdir -p "$parent"
  tmp="$(mktemp "$parent/.${base}.tmp.XXXXXX")"
  register_cleanup "$tmp"
  cp -f "$stage" "$tmp"
  chmod 0755 "$tmp"
  codesign_target "$tmp" "$ident"
  if [[ "$SIGN_MODE" != "unsigned" ]]; then
    codesign --verify --strict "$tmp"
  fi
  mv -f "$tmp" "$dest"
}

install_docs() {
  local dest_dir="$1"
  local docs="$APP_SRC_DIR/assets/ghostty_docs.z"
  local tmp
  if [[ ! -f "$docs" ]]; then
    echo "package-mac.sh: warning: missing docs resource $docs" >&2
    return
  fi
  tmp="$(mktemp "$dest_dir/.ghostty_docs.z.tmp.XXXXXX")"
  register_cleanup "$tmp"
  cp -f "$docs" "$tmp"
  chmod 0644 "$tmp"
  mv -f "$tmp" "$dest_dir/ghostty_docs.z"
}

if [[ -n "$UPDATE_BIN" ]]; then
  [[ -n "$GUI_STAGE" ]] || die "missing companion GUI binary for --update-bin"
  install_binary "$BIN_STAGE" "$UPDATE_BIN" "$BUNDLE_ID"
  install_binary "$GUI_STAGE" "${UPDATE_BIN}-gui" "$BUNDLE_ID.gui"
  install_docs "$(dirname "$UPDATE_BIN")"
  echo "updated: $UPDATE_BIN"
  echo "updated: ${UPDATE_BIN}-gui"
fi