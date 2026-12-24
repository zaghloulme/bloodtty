#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
usage: scripts/generate-sparkle-key.sh [OPTIONS]

Generate an Ed25519 keypair for Sparkle-compatible appcast signing.

  --out-dir <dir>       Output directory (default: .sparkle-keys)
  --private-key <path>  Private key output path (default: <out-dir>/sparkle_private_key)
  --public-key <path>   Public key output path (default: <out-dir>/sparkle_public_key)
  --force               Overwrite existing key files
  -h, --help            Print this usage message
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
OUT_DIR=".sparkle-keys"
PRIVATE_KEY=""
PUBLIC_KEY=""
FORCE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out-dir)
      [[ $# -ge 2 ]] || { printf 'generate-sparkle-key.sh: missing value for --out-dir\n' >&2; exit 2; }
      OUT_DIR="$2"; shift 2 ;;
    --private-key)
      [[ $# -ge 2 ]] || { printf 'generate-sparkle-key.sh: missing value for --private-key\n' >&2; exit 2; }
      PRIVATE_KEY="$2"; shift 2 ;;
    --public-key)
      [[ $# -ge 2 ]] || { printf 'generate-sparkle-key.sh: missing value for --public-key\n' >&2; exit 2; }
      PUBLIC_KEY="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'generate-sparkle-key.sh: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

command -v swift >/dev/null 2>&1 || { printf 'generate-sparkle-key.sh: swift is required (install Xcode Command Line Tools)\n' >&2; exit 1; }

if [[ -z "$PRIVATE_KEY" ]]; then PRIVATE_KEY="$OUT_DIR/sparkle_private_key"; fi
if [[ -z "$PUBLIC_KEY" ]]; then PUBLIC_KEY="$OUT_DIR/sparkle_public_key"; fi

if [[ "$FORCE" != "1" ]]; then
  if [[ -e "$PRIVATE_KEY" || -e "$PUBLIC_KEY" ]]; then
    printf 'generate-sparkle-key.sh: key file already exists (use --force to overwrite): %s\n' "$PRIVATE_KEY" >&2
    exit 1
  fi
fi

mkdir -p "$(dirname "$PRIVATE_KEY")" "$(dirname "$PUBLIC_KEY")"
swift "$SCRIPT_DIR/sparkle_ed25519.swift" keygen "$PRIVATE_KEY" "$PUBLIC_KEY"
chmod 600 "$PRIVATE_KEY"
chmod 644 "$PUBLIC_KEY"

PUB="$(tr -d '[:space:]' < "$PUBLIC_KEY")"
printf 'Sparkle Ed25519 keypair generated.\n'
printf 'Private key (secret, mode 600): %s\n' "$PRIVATE_KEY"
printf 'Public key: %s\n' "$PUBLIC_KEY"
printf 'Public key (set as SPARKLE_PUBLIC_ED_KEY / SUPublicEDKey): %s\n' "$PUB"
printf '\nGitHub Actions setup:\n'
printf '  gh secret set SPARKLE_ED25519_PRIVATE_KEY < "%s"\n' "$PRIVATE_KEY"
printf '  gh variable set SPARKLE_PUBLIC_ED_KEY --body "%s"\n' "$PUB"
printf 'Never commit the private key or paste it into a release artifact.\n'
