# Bloodtty press kit

## Boilerplate

**One line:** Bloodtty is a terminal emulator for macOS and Linux, written in Blood.

**Short:** Bloodtty is a native terminal emulator for macOS and Linux, written in Blood. It has tabs and splits, 211 configuration options, 350 bundled themes, an SSH wrapper, and a C ABI for embedding its terminal core. It is MIT licensed and collects no telemetry.

**About:** Bloodtty runs through AppKit and Metal on macOS and Wayland/X11 with wgpu/Vulkan on Linux. It supports live-reloaded TOML configuration, shell integration for zsh, bash, fish, Nushell and Elvish, Kitty graphics and keyboard protocols, sync output, hyperlinks, and clipboard policies. macOS builds use Developer ID signing, Apple notarization and Sparkle 2 updates. Linux builds are distributed through signed apt/RPM/Flatpak repositories, AppImage, a tarball and `.deb`, with optional X11 and Wayland Quick Terminal support.

## Facts

| Item | Detail |
| --- | --- |
| Product | Bloodtty |
| Version | 1.0.2 |
| Platforms | macOS 15+ (universal); Linux x86_64 with Wayland or X11 and Vulkan |
| Written in | Blood (toolchain 0.0.21) |
| License | MIT |
| Maintainer | Zaghloul ([@zaghloulme](https://github.com/zaghloulme)) |
| Website | <https://bloodtty.org> |
| Source | <https://github.com/zaghloulme/bloodtty> |
| Privacy | No analytics, telemetry or crash reporting |
| Config | 211 options, 88 actions, 350 bundled themes, TOML with live reload |

Windows is not supported.

## What is included

- AppKit + Metal macOS app with native menus, vibrancy/glass, IME, accessibility, Quick Terminal, AppleScript automation, Quick Look and window restore.
- Wayland/X11 Linux app with wgpu/Vulkan, custom titlebar/tabs, D-Bus notifications, AT-SPI2 accessibility, fractional scaling, clipboard file/PNG transfer and file dialogs.
- Tabs, splits, command palette, settings editor, inspector and right-click menus.
- Shell integration, SSH terminfo wrapper, remote WebSocket mode, headless screenshots and an embeddable terminal core with a C ABI.
- Signed/notarized macOS DMG/ZIP and Homebrew cask; signed Linux repositories, AppImage, `.deb`, RPM and Flatpak repository.

## Assets

- Logos and icons: `brand/` (also in `assets/logo/`).
- Screenshots: `screenshots/` (also in `assets/screenshots/`).
- Demo video and poster: `media/`.

## Usage guidelines

Use the unmodified logos when referring to Bloodtty. Don't imply endorsement by Bloodtty or Blood, alter the marks, or use them as your own product icon. Bloodtty is an independent project built on Blood.
