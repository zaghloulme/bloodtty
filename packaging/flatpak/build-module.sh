#!/usr/bin/env bash
set -euo pipefail

DEST="${FLATPAK_DEST:-/app}"
SRC=""
if [[ -f ./libexec/bloodtty ]]; then
  SRC="."
else
  SRC="$(find . -maxdepth 1 -mindepth 1 -type d -name 'Bloodtty-*-linux-x86_64' | head -n 1)"
  if [[ -z "$SRC" ]]; then
    for d in ./*; do
      if [[ -d "$d" && -f "$d/libexec/bloodtty" ]]; then
        SRC="$d"
        break
      fi
    done
  fi
fi
[[ -n "$SRC" && -d "$SRC" ]] || { printf 'build-module.sh: release archive directory not found\n' >&2; exit 1; }
[[ -f "$SRC/libexec/bloodtty" && -f "$SRC/libexec/bloodtty-gui" ]] || { printf 'build-module.sh: release binaries missing in %s\n' "$SRC" >&2; exit 1; }
[[ -f "$SRC/libwgpu_native.so" ]] || { printf 'build-module.sh: libwgpu_native.so missing in %s\n' "$SRC" >&2; exit 1; }
[[ -f "$SRC/ghostty_docs.z" ]] || { printf 'build-module.sh: ghostty_docs.z missing in %s\n' "$SRC" >&2; exit 1; }

BUNDLE="$DEST/lib/bloodtty"
mkdir -p "$BUNDLE/libexec" "$DEST/bin" "$DEST/share/applications" "$DEST/share/icons/hicolor" "$DEST/share/doc/bloodtty" "$DEST/share/licenses/bloodtty"

install -m 0755 "$SRC/libexec/bloodtty" "$BUNDLE/libexec/bloodtty"
install -m 0755 "$SRC/libexec/bloodtty-gui" "$BUNDLE/libexec/bloodtty-gui"
install -m 0644 "$SRC/libwgpu_native.so" "$BUNDLE/libwgpu_native.so"
install -m 0644 "$SRC/ghostty_docs.z" "$BUNDLE/ghostty_docs.z"

for icon in "$SRC"/share/icons/hicolor/*/apps/bloodtty.png; do
  [[ -f "$icon" ]] || continue
  size="$(basename "$(dirname "$(dirname "$icon")")")"
  mkdir -p "$DEST/share/icons/hicolor/$size/apps"
  install -m 0644 "$icon" "$DEST/share/icons/hicolor/$size/apps/org.bloodtty.Bloodtty.png"
done
if [[ ! -f "$DEST/share/icons/hicolor/512x512/apps/org.bloodtty.Bloodtty.png" ]]; then
  png="$(find "$DEST/share/icons/hicolor" -type f -name org.bloodtty.Bloodtty.png | head -n 1)"
  [[ -n "$png" ]] || { printf 'build-module.sh: no hicolor icons found in %s\n' "$SRC" >&2; exit 1; }
fi

if [[ -f org.bloodtty.Bloodtty.desktop ]]; then
  install -m 0644 org.bloodtty.Bloodtty.desktop "$DEST/share/applications/org.bloodtty.Bloodtty.desktop"
else
  cat > "$DEST/share/applications/org.bloodtty.Bloodtty.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Bloodtty
GenericName=Terminal
Comment=A fast, native terminal emulator written in Blood
Exec=bloodtty-gui
Icon=org.bloodtty.Bloodtty
Terminal=false
Categories=System;TerminalEmulator;
StartupNotify=true
StartupWMClass=bloodtty
EOF
fi

for f in LICENSE README.md THIRD_PARTY_NOTICES.md; do
  if [[ -f "$SRC/$f" ]]; then
    install -m 0644 "$SRC/$f" "$DEST/share/doc/bloodtty/$f"
  fi
done
if [[ -f "$SRC/LICENSE" ]]; then
  install -m 0644 "$SRC/LICENSE" "$DEST/share/licenses/bloodtty/LICENSE"
fi
if [[ -d "$SRC/licenses" ]]; then
  mkdir -p "$DEST/share/licenses/bloodtty/licenses"
  cp -R "$SRC/licenses/." "$DEST/share/licenses/bloodtty/licenses/"
fi

{
  printf '%s\n' '#!/bin/sh'
  cat <<EOF
export LD_LIBRARY_PATH="$BUNDLE\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="$BUNDLE"
exec "$BUNDLE/libexec/bloodtty" "\$@"
EOF
} > "$DEST/bin/bloodtty"

{
  printf '%s\n' '#!/bin/sh'
  cat <<EOF
export LD_LIBRARY_PATH="$BUNDLE\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="$BUNDLE"
exec "$BUNDLE/libexec/bloodtty-gui" "\$@"
EOF
} > "$DEST/bin/bloodtty-gui"

chmod 0755 "$DEST/bin/bloodtty" "$DEST/bin/bloodtty-gui" "$BUNDLE/libexec/bloodtty" "$BUNDLE/libexec/bloodtty-gui"
