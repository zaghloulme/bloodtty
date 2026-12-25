#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/site"

if [[ ! -d node_modules ]]; then
  npm ci
fi
mkdir -p public/media
cp -f "$ROOT/scripts/install.sh" public/install.sh
cp -f "$ROOT/scripts/uninstall.sh" public/uninstall.sh
chmod 0755 public/install.sh public/uninstall.sh
if [[ -f "$ROOT/press/media/bloodtty-launch.mp4" ]]; then
  cp -f "$ROOT/press/media/bloodtty-launch.mp4" public/media/bloodtty-launch.mp4
fi
if [[ -f "$ROOT/press/media/poster.png" ]]; then
  cp -f "$ROOT/press/media/poster.png" public/media/poster.png
fi

npm run build

WRANGLER="${WRANGLER_BIN:-}"
if [[ -z "$WRANGLER" ]]; then
  if [[ -x /tmp/cf-check/node_modules/.bin/wrangler ]]; then
    WRANGLER="/tmp/cf-check/node_modules/.bin/wrangler"
  elif command -v wrangler >/dev/null 2>&1; then
    WRANGLER="$(command -v wrangler)"
  else
    WRANGLER="npx --yes wrangler"
  fi
fi
export CLOUDFLARE_ACCOUNT_ID="${CLOUDFLARE_ACCOUNT_ID:-9f64617326dad745f6f5d78618a7501e}"
if [[ -z "${CLOUDFLARE_API_TOKEN:-}" ]]; then
  for cfg in "$HOME/.wrangler/config/default.toml" "$HOME/Library/Preferences/.wrangler/config/default.toml"; do
    if [[ -f "$cfg" ]]; then
      CLOUDFLARE_API_TOKEN="$(sed -nE 's/^oauth_token = "([^"]+)".*/\1/p' "$cfg" | head -n 1)"
      if [[ -n "$CLOUDFLARE_API_TOKEN" ]]; then
        export CLOUDFLARE_API_TOKEN
        break
      fi
    fi
  done
fi
export WRANGLER_HIDE_BANNER=true
cd "$ROOT"
if [[ "$WRANGLER" == npx* ]]; then
  npx --yes wrangler pages deploy site/dist --project-name bloodtty --branch main --commit-dirty=true
else
  "$WRANGLER" pages deploy site/dist --project-name bloodtty --branch main --commit-dirty=true
fi
