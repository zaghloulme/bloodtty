# Bloodtty 1.0.0

**Release date:** December 24, 2026 · **Platforms:** macOS 15+ (universal) and
Linux x86_64 · **License:** MIT · **Website:** <https://bloodtty.org> ·
**Download:** <https://bloodtty.org/download> · **Source:**
<https://github.com/zaghloulme/bloodtty>

Bloodtty 1.0.0 is the first stable release of Bloodtty, a fast, native,
GPU-accelerated terminal emulator for macOS and Linux, written in
[Blood](https://github.com/anomalyco/blood). It pairs a Ghostty-compatible
terminal with native AppKit/Metal and Wayland/X11 apps, full package-manager
distribution and signed updates, and an embeddable terminal core with a C ABI.

**Platform note:** Bloodtty 1.0.0 supports **macOS and Linux only**. Windows is
not supported in this release: there are no Windows downloads, packages, or
installers.

---

## Highlights

- **Native on both platforms.** AppKit + Metal on macOS with native menus,
  vibrancy/glass, IME, accessibility, notifications, Quick Terminal, AppleScript
  automation (usable from Shortcuts), Quick Look, window restore, and Secure
  Keyboard Entry. Wayland + X11 on Linux via wgpu/Vulkan, with custom
  titlebar/tabs, D-Bus notifications, xdg-open/reveal, text input, and
  fractional scaling.
- **Ghostty compatibility.** 211 Ghostty config keys accepted, validated,
  imported, and hot-reloaded; 350 bundled themes plus Ghostty theme files; 88
  Ghostty-compatible actions and default macOS/Linux keymaps. TOML config with
  live reload and a comment-preserving Settings editor.
- **Built for daily terminal work.** Multiple windows, tabs, horizontal and
  vertical splits with resize/zoom/equalize, drag tab reordering, rename/color
  tabs, prompt titles, right-click menus, and shell integration for zsh, bash,
  fish, Nushell, and Elvish (CWD tracking, prompt marking/jumping, resize-safe
  prompts, new splits in the same directory).
- **Modern protocols.** Truecolor, styled underlines, Kitty graphics, Kitty
  keyboard protocol, DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52
  clipboard policy, host color-scheme notifications, and Unicode grapheme
  handling.
- **Security and usability.** Safe-paste confirmation, password-prompt
  detection, macOS Secure Keyboard Entry and automatic secure input, configurable
  clipboard write/read policies, and an accessible UI.
- **Embeddable core.** `bloodtty.embed` is a headless VT500/xterm terminal engine
  with a pure-Blood API, an optional local PTY `Session`, and a C ABI library
  with a generated header. It depends only on `vt`, `pty`, and `std`.
- **Full distribution and updates.** Notarized macOS DMG/ZIP, Homebrew cask, and
  automatic update checks via a Sparkle 2-compatible EdDSA-signed appcast
  (opt-out in Settings); signed apt repository, AppImage, Flatpak (Flathub),
  signed RPM repository / COPR, and AUR on Linux.
- **Private by default.** No analytics, telemetry, or crash reporting. Update
  checks are on by default against the official release feeds and can be turned
  off in Settings.
- **Open source.** MIT licensed, built only in public CI from tagged source, and
  published with `SHA256SUMS.txt`.

---

## What's in 1.0.0

### Rendering and performance

- Metal on macOS and wgpu/Vulkan on Linux. No Electron, no bundled browser
  runtime, no web view.
- Multithreaded PTY workers, synchronized rendering, and idle-efficient frame
  pacing that sleeps until input or PTY output arrives.
- Platform text stacks: CoreText/AppKit on macOS; FreeType, HarfBuzz, and
  Fontconfig on Linux. Bloodtty does not bundle fonts.
- Headless PNG screenshots and deterministic demo modes for visual checks in CI.

### Native macOS

- AppKit + Metal app bundle, universal for Apple Silicon and Intel; macOS 15+.
- Native menus and keyboard conventions, vibrancy/glass, background opacity, and
  unfocused split opacity.
- Native IME, accessibility, and notifications.
- Quick Terminal: a drop-down terminal with configurable position, size, screen,
  and autohide.
- AppleScript automation (usable from Shortcuts), Quick Look preview, window state
  restore, and Secure Keyboard Entry with automatic secure input.
- File and URL opening, including Finder reveal for local file links.
- Sparkle 2-compatible EdDSA-signed appcast with automatic update checks (opt-out in Settings).

### Native Linux

- Native Wayland and X11 clients rendered through wgpu/Vulkan, using
  FreeType/HarfBuzz/Fontconfig for text.
- Custom titlebar and tabs, xdg-open and reveal, D-Bus notifications, text
  input, and fractional scaling.
- Quick Terminal's layer-shell drop-down and global hotkey are macOS-only in
  1.0; on Linux the Toggle Quick Terminal action opens an in-app window.
  Transparency depends on the compositor.
- Official builds are x86_64 and bundle the official wgpu-native v29.0.1.1
  `libwgpu_native.so`. Runtime requirements: a working Vulkan driver (for
  example `mesa-vulkan-drivers`) and the desktop libraries declared by the
  package.
- Signed apt repository, AppImage, Flatpak (Flathub), signed RPM repository /
  COPR, AUR (`bloodtty`), and install script.

### App windows, tabs, and splits

- Multiple windows and tabs, horizontal and vertical splits, pane resize, zoom,
  and equalize.
- Drag tab reordering, rename and color tabs, prompt titles, and a right-click
  context menu for panes and tabs.
- Active-pane border and focused-split contrast.
- Default macOS shortcuts include Cmd+T (new tab), Cmd+D (split right), and
  Cmd+Shift+D (split down); Cmd+F opens find and Cmd+Shift+P opens the command
  palette. Linux defaults include Ctrl+Shift+T (new tab), Ctrl+Shift+O /
  Ctrl+Shift+E (splits), Ctrl+Shift+F (find), Ctrl+Shift+P (command palette), and
  Ctrl+, (settings). All are configurable.

### Shell integration

- zsh, bash, fish, Nushell, and Elvish on macOS and Linux.
- CWD tracking (OSC 7 / 9;9), OSC 133 prompt marking and jumping, resize-safe
  prompts, and new splits that open in the current directory.
- Hooks are staged automatically for detected interactive shells. Nushell loads
  the hook after the normal config via `--execute`; Elvish uses `-rc` with a
  private staged copy of the XDG `rc.elv` (if present) plus the hook.

### Themes, configuration, and customization

- TOML configuration at `$XDG_CONFIG_HOME/bloodtty/config.toml`,
  `~/.config/bloodtty/config.toml`, or a custom path passed with `--config`.
- Native `snake_case` keys and Ghostty-style hyphenated keys are both accepted.
- 211 Ghostty config keys accepted, validated, imported, and hot-reloaded;
  edited files reload live, and the Settings dialog edits the same file while
  preserving comments.
- 350 bundled themes plus Ghostty theme files (hundreds of themes available in
  the browser when Ghostty themes are present), custom themes, live light/dark
  switching, and `--light` / `--dark` overrides for one launch.
- Fonts, ligatures, and OpenType features; padding, cursor, scrollback,
  keybindings, and window decorations.
- Command palette, theme browser, and inspector drawer.
- Some Ghostty-only host features (custom shaders, background images,
  AppleScript automation on non-macOS, GTK-specific settings) are recognized in
  config but not applied.

### Terminal protocols

- ANSI/ECMA-48/xterm-compatible VT emulation, truecolor, styled underlines
  (single, double, curly, dotted, dashed), scrollback, search, reflow, and mouse
  reporting including tmux-compatible modes.
- Kitty graphics protocol and Kitty keyboard protocol.
- DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard read/write
  with configurable policy, and host color-scheme notifications.
- Unicode grapheme handling, emoji, CJK, and cursor shapes.

### Security and usability

- Safe-paste confirmation and password-prompt detection.
- macOS Secure Keyboard Entry and automatic secure input.
- Configurable clipboard write/read policies and OSC 52 handling.
- Accessible UI on both platforms.

### Quick Terminal

- Drop-down terminal with configurable position, size, screen, and autohide.
- Available on macOS and on Linux Wayland compositors with layer-shell and
  global shortcuts. Not available on X11 or compositors without those protocols.

### SSH

- `bloodtty +ssh -- host` wraps the system `ssh` client with an
  `xterm-bloodtty` terminfo entry (including `Ms` clipboard support), environment
  forwarding, optional persistent mux, and a destination cache managed with
  `+ssh-cache`.
- The multiplexing layer is POSIX-only (macOS and Linux). It uses the system
  `ssh` and its configuration.

### CLI and automation

- `bloodtty +help`, `+version`, `+list-themes`, `+list-keybinds`,
  `+list-actions`, `+list-fonts`, `+list-colors`, `+show-config`,
  `+validate-config`, `+explain-config`, `+show-face`, `+edit-config`, `+ssh`,
  and `+ssh-cache`.
- Headless screenshots:
  `bloodtty --demo --headless-mode terminal|settings|palette|splits --screenshot out.png`.
- Launch options include `--dir`, `--cmd`, `--config`, `--font-size`, `--title`,
  `--cols`, `--rows`, `--light`/`--dark`, and `-e`.
- Remote WebSocket PTY sessions with `--ws ws://…` (with explicit
  `--allow-insecure` / `--allow-private-ips` opt-ins where needed).

### Embeddable core (`embed/`)

- `bloodtty.embed` is a headless VT500/xterm terminal engine for embedding
  Bloodtty's terminal core in other applications. It depends only on `vt`, the
  locked `pty` package, and `std`; it does not pull in the desktop UI, renderer,
  GPU stack, or config parser.
- Pure-Blood API: `Terminal`, `Config`, `Theme`, scrollback configuration,
  feed/resize/snapshot/text accessors, key/mouse/paste encoding, clipboard event
  hooks, and an optional `Session` wrapper for spawning and driving a local PTY.
- C ABI: `bt_embed_version` (1.0.0 packed as `0x00010000`),
  `bt_embed_abi_version` (ABI 1), and opaque-handle functions for creating,
  feeding, resizing, dumping text/VT, querying viewport text, title, CWD, and
  size, and freeing a terminal. Build as static or shared library with
  `--emit-header` to generate `bloodtty_embed.h`; a C11 example ships in
  `embed/examples/c_driver.c`.
- The C surface is intentionally small: themes, custom scrollback, input
  encoding, clipboard extraction, and PTY spawning are exposed through the
  pure-Blood API. For a rendered terminal pane inside a Blood UI, `pkg/ui/terminal`
  remains the widget library.

---

## Downloads

All assets are attached to the
[GitHub Release](https://github.com/zaghloulme/bloodtty/releases) with
`SHA256SUMS.txt`. Package repositories and copy-paste commands for every channel
are collected at <https://bloodtty.org/download>.

| Platform | Asset / channel | Notes |
| --- | --- | --- |
| macOS 15+ | `Bloodtty-1.0.0-macos-universal.dmg` | Universal (Apple Silicon + Intel); drag to Applications |
| macOS 15+ | `Bloodtty-1.0.0-macos-universal.zip` | Universal app archive; used by the install script |
| macOS 15+ | Homebrew cask | `brew install --cask zaghloulme/tap/bloodtty` (notarized releases) |
| Linux x86_64 | `Bloodtty-1.0.0-x86_64.AppImage` | Single-file app; checksums and AppImageUpdate metadata |
| Linux x86_64 | `bloodtty_1.0.0_amd64.deb` | Debian/Ubuntu package |
| Linux x86_64 | `Bloodtty-1.0.0-linux-x86_64.tar.gz` | Portable tree with bundled `libwgpu_native.so` |
| Linux x86_64 | Signed apt repository, Flatpak (Flathub), signed RPM repository / COPR, AUR (`bloodtty`) | See [Linux installation](#linux) |
| All | `SHA256SUMS.txt` | SHA-256 checksums for every release asset |

No Windows assets are published for 1.0.0.

---

## Installation

### macOS

**Requirements:** macOS 15 or later; universal for Apple Silicon and Intel.

**Option A — Homebrew cask (notarized releases):**

```sh
brew install --cask zaghloulme/tap/bloodtty
```

Homebrew 7 disables unsigned casks that fail Gatekeeper checks, so the cask is
published only for notarized releases.

**Option B — Install script.** Downloads the release archive with `curl`,
verifies its SHA-256 against `SHA256SUMS.txt`, installs `Bloodtty.app`
(`/Applications` if writable, otherwise `~/Applications`), adds a `bloodtty` CLI
wrapper, and clears any quarantine attribute so the first launch opens normally:

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

Launch with `open -a Bloodtty` or from Applications. The CLI wrapper is placed
in `/usr/local/bin` if writable, otherwise `~/.local/bin`.

**Option C — DMG.** Download
[`Bloodtty-1.0.0-macos-universal.dmg`](https://github.com/zaghloulme/bloodtty/releases/download/v1.0.0/Bloodtty-1.0.0-macos-universal.dmg),
open it, and drag **Bloodtty** to Applications.

Official macOS release builds will be Developer ID signed, hardened-runtime,
notarized with Apple's `notarytool`, and stapled once the Apple Developer
Program membership is funded. The 1.0.0 macOS artifacts published before that
membership is active are ad-hoc signed pre-notarization builds; if you install
one from a browser, click **Done** (not Move to Trash) when macOS reports that
Bloodtty was not opened, then approve it in **System Settings → Privacy &
Security → Open Anyway** once.

**Auto-updates:** macOS builds check an EdDSA-signed Sparkle 2-compatible appcast
(`bloodtty.org/appcast.xml`). Update checks are on by default and can be turned
off in Settings.

### Linux

**Requirements:** Linux x86_64; Wayland or X11; a working Vulkan driver (for
example `mesa-vulkan-drivers` for Intel/AMD integrated graphics or software
Vulkan); common desktop libraries declared by the packages (`libwayland-client0`,
`libxkbcommon0`, `libxcb1`, `libfontconfig1`, `libfreetype6`, `libharfbuzz0b`,
`libdbus-1-3`, `libvulkan1`). The builds bundle the official wgpu-native
v29.0.1.1 `libwgpu_native.so`.

**Option A — Signed apt repository (Debian/Ubuntu):**

```sh
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://apt.bloodtty.org/bloodtty-archive-keyring.gpg | sudo tee /etc/apt/keyrings/bloodtty.gpg > /dev/null
echo 'deb [signed-by=/etc/apt/keyrings/bloodtty.gpg] https://apt.bloodtty.org stable main' | sudo tee /etc/apt/sources.list.d/bloodtty.list
sudo apt update && sudo apt install bloodtty
```

The repository exposes signed `InRelease` / `Release.gpg` metadata with SHA-256,
SHA-512, and MD5 checksums, `Valid-Until`, and by-hash metadata; updates flow
through `apt`.

**Option B — Install script.** Verifies SHA-256, installs into `~/.local`
(configurable with `--prefix`), and installs `bloodtty` / `bloodtty-gui`
wrappers, icons, and a `.desktop` launcher:

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

If `~/.local/bin` is not on your `PATH`, add it to your shell profile.

**Option C — AppImage:**

```sh
curl -fLO https://github.com/zaghloulme/bloodtty/releases/download/v1.0.0/Bloodtty-1.0.0-x86_64.AppImage
chmod +x Bloodtty-1.0.0-x86_64.AppImage
./Bloodtty-1.0.0-x86_64.AppImage
```

AppImage releases carry `SHA256SUMS.txt` and AppImageUpdate metadata.

**Option D — Flatpak (Flathub):** find the app ID with `flatpak search
bloodtty` or from the Flathub listing linked at <https://bloodtty.org/download>,
then install:

```sh
flatpak install flathub <app-id>
```

Flatpak updates come from the signed OSTree repository.

**Option E — RPM repository / COPR (Fedora/RHEL):** enable the signed RPM
repository or COPR listed at <https://bloodtty.org/download>, then install:

```sh
sudo dnf install bloodtty
```

**Option F — AUR (Arch Linux):**

```sh
yay -S bloodtty
# or
paru -S bloodtty
# or build manually
git clone https://aur.archlinux.org/bloodtty.git
cd bloodtty && makepkg -si
```

**Option G — `.deb` file directly:**

```sh
sudo apt install ./bloodtty_1.0.0_amd64.deb
```

**Option H — Tarball (manual):** extract
`Bloodtty-1.0.0-linux-x86_64.tar.gz`, then run the GUI with the bundled library
and resource paths:

```sh
tar -xzf Bloodtty-1.0.0-linux-x86_64.tar.gz
LD_LIBRARY_PATH="$PWD/Bloodtty-1.0.0-linux-x86_64" \
  BLOODTTY_RESOURCES_DIR="$PWD/Bloodtty-1.0.0-linux-x86_64" \
  ./Bloodtty-1.0.0-linux-x86_64/libexec/bloodtty-gui
```

Use the install script or packages if you want desktop launchers and update
management set up for you.

<!-- PUBLISH NOTE: replace the Flathub and RPM/COPR descriptions with the exact
`flatpak install flathub <app-id>` command, COPR project/repo URL, and `dnf`
setup commands from bloodtty.org/download once those identifiers are live. -->

### Uninstall

macOS and Linux (pass the same `BLOODTTY_INSTALL_DIR`, `BLOODTTY_BIN_DIR`, or
`BLOODTTY_PREFIX` you used during installation, if you customized them):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/uninstall.sh | bash
```

For package-manager installs, remove with the package manager (`sudo apt remove
bloodtty`, `flatpak uninstall …`, `pacman -Rns bloodtty`, or uninstall the
Homebrew cask).

---

## Signing, verification, and updates

### macOS

- **Signing:** Official release builds use a Developer ID Application
  certificate, the hardened runtime, Apple's `notarytool`, and stapling.
  Development and pre-notarization builds are ad-hoc signed and clearly marked;
  manual browser installs of those builds need the standard **Open Anyway**
  approval. Homebrew casks are published only for notarized releases.
- **Updates:** a Sparkle 2-compatible EdDSA-signed `appcast.xml`. The public key is
  distributed in the app and at `bloodtty.org/appcast.xml`; the private key is
  stored only in GitHub Actions secrets.
- **Verification:** `SHA256SUMS.txt` covers every release asset. Verify with:

  ```sh
  shasum -a 256 -c SHA256SUMS.txt --ignore-missing
  ```

### Linux

- **Signing:** packages are signed with the Bloodtty archive GPG key:
  - **apt:** `InRelease` is clearsigned and `Release.gpg` is detached-signed;
    metadata carries SHA-256/SHA-512/MD5 checksums, `Valid-Until`, and by-hash
    entries. Install with the `signed-by` keyring published for the repository.
  - **RPM:** repository metadata is signed with the same GPG key.
  - **Flatpak:** repository commits are signed with the Bloodtty OSTree key.
  - **AppImage:** releases carry `SHA256SUMS.txt` and AppImageUpdate metadata.
  - GPG key fingerprint: `2CA9 7FB1 7360 5784 4C72  6095 1E50 C352 5690 6D88`; public keys and rotation details are at
    <https://bloodtty.org/code-signing>.
- **Updates:** apt, Flatpak, AppImage metadata, COPR, and AUR follow their normal
  update mechanisms.
- **Verification:**

  ```sh
  sha256sum -c SHA256SUMS.txt --ignore-missing
  ```

  For apt, use `apt update` with the published keyring or `gpg --verify
  InRelease`.

### Updates and privacy

- Bloodtty checks for updates by default against the official release feeds:
  the Sparkle appcast on macOS and apt/Flatpak/AppImage metadata on Linux. You
  can turn update checks off in Settings.
- There are **no analytics, telemetry, or crash-reporting services**. Remote
  connections happen only when you explicitly use a remote feature (`--ws` or
  `+ssh`), run a command that uses the network, open a link, or allow an update
  check. See
  [`PRIVACY.md`](https://github.com/zaghloulme/bloodtty/blob/main/PRIVACY.md).

### Provenance and security

- All release artifacts are produced only by CI from the tagged commit; no local
  developer build is published as a release.
- Every release includes `SHA256SUMS.txt`.
- Report vulnerabilities privately through
  [GitHub Security Advisories](https://github.com/zaghloulme/bloodtty/security/advisories/new).
  See
  [`SECURITY.md`](https://github.com/zaghloulme/bloodtty/blob/main/SECURITY.md)
  and
  [`CODE_SIGNING.md`](https://github.com/zaghloulme/bloodtty/blob/main/CODE_SIGNING.md).
- The project's first funding goal is the $99/year Apple Developer Program
  membership, followed by release infrastructure (signed apt/RPM/Flatpak
  repositories, Sparkle appcast, and bloodtty.org). Sponsorship is through
  [GitHub Sponsors](https://github.com/sponsors/zaghloulme).

> **Checksums:** The authoritative checksum list is the CI-generated
> `SHA256SUMS.txt` attached to the GitHub Release. It is not copied into these
> notes because hashes are produced from the tagged build. If republishing these
> notes elsewhere, download `SHA256SUMS.txt` from the release and attach it
> alongside.

---

## Upgrade notes

- **From 0.1.0:** 0.1.0 was the initial public release; 1.0.0 is the first stable
  release. Configuration remains at `~/.config/bloodtty/config.toml` (or
  `$XDG_CONFIG_HOME/bloodtty/config.toml`), so existing configs and themes
  continue to load. Back up `config.toml`, quit 0.1.0, install 1.0.0 through your
  preferred channel, and run `bloodtty +validate-config` to review any warnings.
- **macOS packaging change:** 1.0.0 introduces notarized release builds, the
  Homebrew cask, and signed appcast update checks. If you are replacing a pre-notarization
  or ad-hoc build, install the 1.0.0 release through the DMG, Homebrew, or the
  install script and remove the old app. A manually downloaded pre-notarization
  build may still require **Open Anyway** once.
- **Update checks:** 1.0.0 checks for updates by default against official feeds.
  To disable update checks, turn them off in Settings.
- **Linux packages:** move from a manual tarball to the signed apt repository,
  Flatpak, AppImage, RPM/COPR, or AUR for managed updates. Package names:
  `bloodtty` (apt/RPM/AUR), Homebrew cask `zaghloulme/tap/bloodtty`.
- **Windows:** not supported in 1.0.0. There is no Windows upgrade path or
  Windows binary in this release.
- **Rollback:** uninstall 1.0.0 and reinstall the previous package if you need to
  roll back. Back up `config.toml` first.

---

## Known limitations

- **Platforms:** Bloodtty 1.0 officially supports macOS 15+ and Linux x86_64.
  Windows is not supported. Official Linux builds are x86_64 only.
- **Signing:** Official macOS release builds are Developer ID signed,
  hardened-runtime, notarized, and stapled. Development/pre-notarization builds
  are ad-hoc signed, clearly marked, and need the standard **Open Anyway**
  approval. Homebrew casks are published only for notarized releases. Linux
  packages are signed with the Bloodtty archive GPG key.
- **Transparency/glass:** native on macOS; on Linux, compositor transparency
  depends on the Wayland/X11 compositor.
- **Quick Terminal on Linux:** the layer-shell drop-down and global hotkey are
  macOS-only in 1.0; Linux supports the in-app Toggle Quick Terminal action.
- **Ghostty-only host features:** custom shaders, background images,
  AppleScript automation on non-macOS, and GTK-specific settings are recognized
  in config but not applied.
- **SSH:** `+ssh` wraps the system `ssh` client; it does not replace SSH config
  or authentication. Its multiplexing layer is POSIX-only.
- **Embedding limits:** the C ABI is intentionally small (create a dark-theme
  terminal with default scrollback, feed, resize, dump/query text and VT, read
  title/CWD/size, free). Themes, custom scrollback, input encoding, clipboard
  extraction, and PTY spawning are available through the pure-Blood API only.
  The `Session` PTY wrapper does not include shell integration, URL link
  detection, Kitty graphics rendering, or IME. Hosts poll for events and
  clipboard data; there is no background reader thread. Wasm builds of the
  library were not validated.
- **Update checks:** on by default against official release feeds; disable in
  Settings if you prefer no update network traffic.

---

## Credits and license

Bloodtty is MIT licensed, Copyright (c) 2026 Zaghloul. See
[`LICENSE`](https://github.com/zaghloulme/bloodtty/blob/main/LICENSE).

It is built on [Blood](https://github.com/anomalyco/blood) and inspired by
[Ghostty](https://github.com/ghostty-org/ghostty). Bloodtty is an independent
project and is not affiliated with or endorsed by Ghostty or Anomaly.
Third-party licenses and notices are in
[`THIRD_PARTY_NOTICES.md`](https://github.com/zaghloulme/bloodtty/blob/main/THIRD_PARTY_NOTICES.md)
and the repository's `licenses/` directory, including Blood, Ghostty
documentation used for `+explain-config`, and wgpu-native.

- Website: <https://bloodtty.org>
- Download: <https://bloodtty.org/download>
- GitHub: <https://github.com/zaghloulme/bloodtty>
- Release assets: <https://github.com/zaghloulme/bloodtty/releases>
- Sponsor: <https://github.com/sponsors/zaghloulme>
