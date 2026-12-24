#!/usr/bin/env bash
set -euo pipefail

OS="$(uname -s)"
if [[ "$OS" == "Darwin" ]]; then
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
  exit 0
fi

PREFIX="${BLOODTTY_PREFIX:-$HOME/.local}"
rm -rf "$PREFIX/lib/bloodtty"
rm -f "$PREFIX/bin/bloodtty" "$PREFIX/bin/bloodtty-gui" "$PREFIX/share/applications/bloodtty.desktop"
if [[ -d "$PREFIX/share/icons/hicolor" ]]; then
  find "$PREFIX/share/icons/hicolor" -type f -path '*/apps/bloodtty.png' -delete 2>/dev/null || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$PREFIX/share/applications" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q -t -f "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true
fi
printf 'Removed Bloodtty from %s\n' "$PREFIX"
