#!/usr/bin/env bash
set -euo pipefail

OS="$(uname -s)"
if [[ "$OS" != "Darwin" ]]; then
  printf 'uninstall.sh: macOS is required (found %s)\n' "$OS" >&2
  exit 1
fi

if [[ -n "${BLOODTTY_INSTALL_DIR:-}" ]]; then
  APP="$BLOODTTY_INSTALL_DIR/Bloodtty.app"
elif [[ -d "/Applications/Bloodtty.app" ]]; then
  APP="/Applications/Bloodtty.app"
else
  APP="$HOME/Applications/Bloodtty.app"
fi
rm -rf "$APP"
if [[ -n "${BLOODTTY_BIN_DIR:-}" && -f "$BLOODTTY_BIN_DIR/bloodtty" ]] && grep -q 'Bloodtty.app/Contents/MacOS/bloodtty' "$BLOODTTY_BIN_DIR/bloodtty" 2>/dev/null; then
  rm -f "$BLOODTTY_BIN_DIR/bloodtty"
  printf 'Removed %s\n' "$BLOODTTY_BIN_DIR/bloodtty"
fi
for wrapper in /usr/local/bin/bloodtty "$HOME/.local/bin/bloodtty"; do
  if [[ -f "$wrapper" ]] && grep -q 'Bloodtty.app/Contents/MacOS/bloodtty' "$wrapper" 2>/dev/null; then
    rm -f "$wrapper"
    printf 'Removed %s\n' "$wrapper"
  fi
done
printf 'Removed %s\n' "$APP"
