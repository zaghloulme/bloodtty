#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/site"

if [[ ! -d node_modules ]]; then
  npm ci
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
if [[ -z "${CLOUDFLARE_API_TOKEN:-}" && ! -f "$HOME/.wrangler/config/default.toml" && -f "$HOME/Library/Preferences/.wrangler/config/default.toml" ]]; then
  mkdir -p "$HOME/.wrangler/config"
  cp -f "$HOME/Library/Preferences/.wrangler/config/default.toml" "$HOME/.wrangler/config/default.toml"
  chmod 600 "$HOME/.wrangler/config/default.toml"
fi
export WRANGLER_HIDE_BANNER=true
cd "$ROOT"
if [[ "$WRANGLER" == npx* ]]; then
  npx --yes wrangler pages deploy site/dist --project-name bloodtty --branch main --commit-dirty=true
else
  "$WRANGLER" pages deploy site/dist --project-name bloodtty --branch main --commit-dirty=true
fi
