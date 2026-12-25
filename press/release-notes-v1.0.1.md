# Bloodtty 1.0.1

**Release date:** December 25, 2026 · **Platforms:** macOS 15+ (universal) and
Linux x86_64 · **License:** MIT · **Website:** <https://bloodtty.org> ·
**Download:** <https://bloodtty.org/download> · **Source:**
<https://github.com/zaghloulme/bloodtty>

Bloodtty 1.0.1 is a focused maintenance release on the 1.0 line. It improves
Linux UI responsiveness, selects high-performance Vulkan adapters, adds a clear
software-Vulkan warning, and publishes signed/notarized macOS builds with
Sparkle 2 automatic updates.

**Platform note:** Bloodtty 1.0.1 supports **macOS and Linux only**. Windows is
not supported; there are no Windows downloads, packages, or installers.

---

## Highlights

- **Linux responsiveness.** Removed periodic `gsettings`/`gdbus` theme probes
  that spawned subprocesses on the UI thread. Linux now reads GTK settings
  directly.
- **Vulkan adapter selection.** Requests a high-performance adapter and logs a
  warning on stderr when only a CPU/software Vulkan device (lavapipe/llvmpipe)
  is available.
- **Environment diagnostics.** Set `BLOODTTY_GPU_INFO=1` to log the selected
  Vulkan adapter, or `BLOODTTY_SYSTEM_APPEARANCE=dark|light` to set system
  appearance without probing.
- **macOS release packaging.** Release builds are Developer ID signed,
  hardened-runtime, notarized with `notarytool`, and stapled. The app embeds
  Sparkle 2 and checks an EdDSA-signed appcast; a Homebrew cask is updated from
  the signed release.
- **Linux packages.** Signed apt repository, AppImage with AppImageUpdate
  metadata, Flatpak (Flathub), signed RPM repository / COPR, and AUR package
  updated for 1.0.1.

---

## Linux notes

- **Requirements:** Linux x86_64 with Wayland or X11 and a working Vulkan
  driver (for example `mesa-vulkan-drivers`). The `.deb` and RPM packages
  declare the runtime libraries, including `libdbus-1-3`.
- **Software Vulkan:** if only lavapipe/llvmpipe is available, Bloodtty runs
  with a warning and slower rendering. Install a GPU Vulkan driver and check
  `vulkaninfo --summary`.
- **Quick Terminal:** the layer-shell drop-down is macOS-only. On Linux, X11
  supports a system-wide hotkey via `quick_terminal_hotkey`; the in-app Toggle
  Quick Terminal action opens a dedicated window on X11 and Wayland.
- **Accessibility:** Linux AT-SPI is not enabled in 1.0.1.

---

## macOS notes

- **Requirements:** macOS 15 or later, universal binary (Apple Silicon and
  Intel).
- **Install:** DMG or ZIP from GitHub Releases, the install script, or
  `brew install --cask zaghloulme/tap/bloodtty`.
- **Updates:** Sparkle 2 checks the EdDSA-signed appcast at
  `bloodtty.org/appcast.xml` by default. Disable automatic checks in
  **Settings → Behavior** or with `auto-update = "off"`.
- **Local development builds** are ad-hoc signed and need the standard
  **System Settings → Privacy & Security → Open Anyway** approval when opened
  manually.

---

## Upgrade notes

- **From 1.0.0:** install through your existing channel. Configuration remains
  at `$XDG_CONFIG_HOME/bloodtty/config.toml` or
  `~/.config/bloodtty/config.toml`; existing configs and themes continue to
  load.
- **From 0.1.0:** follow the 1.0.0 upgrade notes in
  [`release-notes-v1.0.md`](release-notes-v1.0.md); the config path is
  unchanged.
- **Linux driver tip:** if you see the software-Vulkan warning, install your
  GPU's Vulkan driver and restart Bloodtty.
- **Windows:** not supported in 1.0.1.

---

## Verification

- Release artifacts are produced only by public CI from tagged commits and
  published with `SHA256SUMS.txt`.
- Verify checksums with `shasum -a 256 -c SHA256SUMS.txt` on macOS or
  `sha256sum -c SHA256SUMS.txt` on Linux.
- Signing keys, GPG fingerprints, and verification commands are documented at
  <https://bloodtty.org/code-signing> and in [`CODE_SIGNING.md`](../CODE_SIGNING.md).

---

## Credits and license

Bloodtty is MIT licensed, Copyright (c) 2026 Zaghloul. It is built on
[Blood](https://github.com/anomalyco/blood). Third-party licenses and notices
are in [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and `licenses/`.

- Website: <https://bloodtty.org>
- Download: <https://bloodtty.org/download>
- Releases: <https://github.com/zaghloulme/bloodtty/releases>
- 1.0.0 launch notes: [`release-notes-v1.0.md`](release-notes-v1.0.md)
