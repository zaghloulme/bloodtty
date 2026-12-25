# Bloodtty 1.0.2

Bloodtty 1.0.2 is a focused update for Linux performance, accessibility and Quick
Terminal on Wayland, following Bloodtty 1.0.1. Bloodtty targets macOS 15+ and
Linux x86_64; Windows is not supported.

## Highlights

- **Linux performance:** software Vulkan adapters (lavapipe/llvmpipe) automatically
  switch to a lightweight 30 fps renderer that skips expensive dither, shadow,
  glass and squircle effects while hardware Vulkan keeps full quality. Added a
  HarfBuzz shaping cache and high-performance adapter preference.
- **Wayland Quick Terminal:** the Quick Terminal uses `zwlr_layer_shell_v1` (top
  layer, anchored top, keyboard-exclusive, full-width when spanning the output)
  with xdg-shell fallback. Global hotkeys use XDG Desktop Portal GlobalShortcuts
  where available; X11 `quick_terminal_hotkey` remains supported.
- **Linux accessibility:** AT-SPI2 is enabled over D-Bus for screen readers such
  as Orca, including the accessible tree, roles, states, actions, text, focus,
  announcements and cache registration. The accessibility fd is integrated into
  the Wayland and X11 poll loops with fallback when no bus is available.
- **Copy and docs:** cleaned public copy and stale links while preserving legal
  attribution in `THIRD_PARTY_NOTICES.md` and `licenses/`, corrected version and
  docs facts, regenerated config option/action docs, and refreshed the press kit.

## Packaging and verification

- Release builds compile with `--opt=3 --lto=full` on macOS and Linux.
- macOS builds are Developer ID signed, hardened-runtime, notarized and stapled,
  with Sparkle 2 automatic updates and a Homebrew cask.
- Linux packages include the signed apt, RPM and Flatpak repositories, AppImage,
  `.deb`, tarball and install script. `SHA256SUMS.txt` covers every release asset.

## Platform notes

- **macOS:** requires macOS 15 or later; universal Apple Silicon and Intel.
- **Linux:** requires x86_64, Wayland or X11, and a working Vulkan driver. CPU
  Vulkan works automatically with reduced effects at 30 fps; a GPU Vulkan driver
  is required for full quality.
- **Wayland limits:** layer-shell Quick Terminal anchors to the top edge; XDG
  Desktop Portal GlobalShortcuts availability depends on the compositor/portal.
  The Toggle Quick Terminal action is the fallback.
- **Accessibility:** requires an AT-SPI2 accessibility bus (`at-spi2-core`) in the
  session. Multi-window accessibility registers each window as an application.
- **Windows:** not supported.

## Verification

```sh
shasum -a 256 -c SHA256SUMS.txt --ignore-missing
codesign --verify --deep --strict /Applications/Bloodtty.app
spctl -a -vv -t exec /Applications/Bloodtty.app
```
