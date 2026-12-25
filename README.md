<div align="center">

<img src="assets/logo/bloodtty-wordmark.svg" alt="bloodtty" width="560">

**A fast, native, GPU-accelerated terminal emulator written in [Blood](https://github.com/anomalyco/blood).**

[Website](https://bloodtty.org) · [Download](https://bloodtty.org/download) · [Docs](https://bloodtty.org/docs)

</div>

## About

Bloodtty is a standalone, native terminal emulator for **macOS and Linux**
built on Blood's VT, PTY and UI stack. It aims to give developers the speed of
a modern GPU terminal, the convenience of a feature-rich one, and the feel of a
native desktop application — without asking you to rebuild your workflow.

- **macOS:** AppKit + Metal app bundle, native menus and keyboard conventions,
  vibrancy/glass, IME, accessibility, notifications, Quick Terminal, AppleScript
  automation, Quick Look, Secure Keyboard Entry, and window restore.
- **Linux:** Wayland/X11 + wgpu/Vulkan, FreeType/HarfBuzz/Fontconfig, custom
  titlebar/tabs, xdg-open/reveal, D-Bus notifications, AT-SPI2 accessibility,
  and X11/Wayland text input.

<div align="center">
  <img src="assets/screenshots/demo.png" alt="Bloodtty demo rendering colors, styles, Unicode and links" width="760">
</div>

## Download and install

Official releases, checksums and release notes live at
[github.com/zaghloulme/bloodtty/releases](https://github.com/zaghloulme/bloodtty/releases)
and [bloodtty.org/download](https://bloodtty.org/download).

### macOS (macOS 15+, universal Apple Silicon + Intel)

**Install script** (verifies SHA-256, installs `Bloodtty.app`, and avoids the
Gatekeeper warning):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

**Homebrew cask:**

```sh
brew install --cask zaghloulme/tap/bloodtty
```

Homebrew 7 removed `--no-quarantine` and disables unsigned casks that fail
Gatekeeper checks, so a Homebrew tap (`zaghloulme/homebrew-tap`) is published
only for notarized releases. See [`packaging/README.md`](packaging/README.md)
for the macOS release, notarization, Sparkle appcast/update-check, and cask
flow.

**Manual download:** `Bloodtty-<version>-macos-universal.dmg` or `.zip`.
Official macOS builds are Developer ID signed, hardened-runtime, notarized and
stapled. Local development builds are ad-hoc signed; if you install one
manually, click **Done** then approve it in **System Settings → Privacy &
Security → Open Anyway**.

macOS updates use Sparkle 2 with an EdDSA-signed appcast. Automatic checks are
enabled by default and can be disabled in **Settings → Behavior** or with
`auto-update = "off"`.

### Linux (x86_64)

**Signed apt repository** (Debian/Ubuntu, automatic updates through apt):

```sh
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://apt.bloodtty.org/bloodtty-archive-keyring.gpg | sudo tee /etc/apt/keyrings/bloodtty.gpg > /dev/null
echo 'deb [signed-by=/etc/apt/keyrings/bloodtty.gpg] https://apt.bloodtty.org stable main' | sudo tee /etc/apt/sources.list.d/bloodtty.list
sudo apt update && sudo apt install bloodtty
```

**Install script** (verifies SHA-256, installs into `~/.local`, adds desktop
launcher and icons):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

**Other packages:** AppImage, Flatpak (Flathub), signed RPM repository / COPR,
and AUR (`bloodtty`). See [bloodtty.org/download](https://bloodtty.org/download)
for copy-paste commands for every channel.

Bloodtty needs a working Vulkan driver (for example `mesa-vulkan-drivers` for
Intel/AMD integrated graphics or CPU rendering). Linux builds prefer
high-performance Vulkan adapters, automatically switch to a lightweight
reduced-effects 30 fps renderer on software Vulkan, and warn on stderr when only
a CPU/software Vulkan device is available. Set `BLOODTTY_GPU_INFO=1` to log the
selected adapter, and `BLOODTTY_SYSTEM_APPEARANCE=dark|light` to override system
appearance detection. The Linux builds bundle `libwgpu_native.so`; the
`.deb`/RPM declare the required desktop libraries.

### Uninstall

```sh
# macOS or Linux (set BLOODTTY_INSTALL_DIR / BLOODTTY_BIN_DIR / BLOODTTY_PREFIX
# if you customized them, or remove the apt/Flatpak package with your package manager)
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/uninstall.sh | bash
```

## Features

- **Performance:** Metal on macOS and wgpu/Vulkan on Linux, multithreaded PTY
  workers, synchronized rendering, and idle-efficient frame pacing.
- **Native terminal core:** ANSI/ECMA-48/xterm-compatible VT emulation,
  truecolor, underlines, Unicode/emoji, scrollback, search, reflow, mouse
  reporting including tmux-compatible modes.
- **Native desktop feel:** native menus and shortcuts, system integration,
  window state recovery, file/URL opening, notifications, IME and accessibility.
- **Tabs and splits:** multiple windows, tabs, horizontal/vertical splits,
  split right/left/up/down, pane resize/zoom/equalize, drag tab reordering,
  rename/color tabs, prompt titles, and a right-click context menu for panes
  and tabs.
- **Home-based sessions:** new tabs, splits, and windows start in `~` by
  default (`*_inherit_cwd = false`).
- **Shell integration:** zsh, bash, fish, Nushell and Elvish — CWD tracking,
  prompt marking/jumping, resize-safe prompts, and new splits in the same
  directory.
- **Customization:** 211 config options accepted, validated, imported and
  hot-reloaded; 350 bundled themes plus theme files; live light/dark
  switching; fonts, ligatures and OpenType features; padding, cursor,
  scrollback, keybindings and window decorations.
- **Config lifecycle:** TOML config with live external reload, comment-
  preserving settings editor, `--option=value` overrides, and config
  import.
- **Modern terminal protocols:** Kitty graphics, Kitty keyboard protocol,
  DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard with policy,
  host color-scheme notifications, Unicode grapheme handling.
- **Quick Terminal:** a drop-down terminal on macOS with configurable position,
  size, screen, and autohide. On Linux, Wayland uses `zwlr_layer_shell_v1` plus
  XDG Desktop Portal GlobalShortcuts where available; X11 registers
  `quick_terminal_hotkey` via XGrabKey. The Toggle Quick Terminal action remains
  the fallback.
- **SSH:** `bloodtty +ssh` wraps `ssh` with an `xterm-bloodtty` terminfo
  (including `Ms` clipboard support), environment forwarding, optional
  persistent mux and destination cache.
- **Embeddable core:** reusable terminal/session library and C ABI for
  embedding Bloodtty's terminal engine in other applications.
- **Security & usability:** safe-paste confirmation, password-prompt detection,
  macOS Secure Keyboard Entry and automatic secure input, configurable
  clipboard write/read policies, and a native accessible UI on macOS and Linux
  (AT-SPI2).
- **Scripting/automation:** `+list-themes`, `+list-keybinds`, `+list-actions`,
  `+list-fonts`, `+show-config`, `+validate-config`, `+explain-config`,
  `+show-face`, `+edit-config`, `+ssh`, `+ssh-cache`, and headless PNG
  screenshots (`--screenshot`).
- **Configuration compatibility:** config, themes, keybindings, actions, and `+`
  information commands; switch terminals without changing your workflow.

## Configuration

Bloodtty reads and writes TOML configuration at:

- `$XDG_CONFIG_HOME/bloodtty/config.toml`, or
- `~/.config/bloodtty/config.toml`.

Pass `--config <path>` to use another file. Native snake_case keys and
compatible hyphenated keys are both supported.

```toml
theme = "Blood Dark"
font_size = 14
background_opacity = 0.9
glass = true
unfocused_split_opacity = 0.7
shell_integration = detect
copy_on_select = clipboard
```

Follow the system light/dark appearance (and update live) with a theme pair:

```toml
theme = "light:GitHub Light Default,dark:Dracula"
window_theme = "auto"
font_features = ["calt", "liga"]
```

Common commands:

```sh
bloodtty +help
bloodtty +explain-config --option=background-opacity
bloodtty +show-config --changes-only
bloodtty +validate-config
bloodtty +list-themes
bloodtty +list-actions
bloodtty +list-keybinds
bloodtty +ssh -- my-server
```

Configuration hot-reloads when edited on disk, and the Settings dialog edits
the same file while preserving comments.

## Build from source

Bloodtty pins the Blood compiler in `workspace.blood` (`toolchain: "0.0.21"`).
Install Blood from its releases or:

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.21
export PATH="$HOME/.blood/bin:$PATH"
```

Then:

```sh
git clone https://github.com/zaghloulme/bloodtty.git
cd bloodtty
blood pkg fetch
blood check
blood lint bloodtty core cli
scripts/lint.sh
```

### Build packages

**macOS** (Xcode Command Line Tools; universal arm64 + x86_64):

```sh
scripts/package-mac.sh --arch universal --out target/release/mac
scripts/package-mac-release.sh --version 1.0.2 --out target/release
```

**Linux x86_64** (Clang 19+, Wayland/XCB/xkbcommon/FreeType/HarfBuzz/
Fontconfig dev packages, Vulkan driver, wgpu-native v29 headers and library in
`/usr/local` or `WGPU_NATIVE_LIB`):

```sh
scripts/package-linux.sh --version 1.0.2 --out target/release
```

The release workflow builds signed apt/RPM/Flatpak repositories, AppImage,
Homebrew cask, and the Sparkle 2 appcast; see [`CONTRIBUTING.md`](CONTRIBUTING.md)
and [`CODE_SIGNING.md`](CODE_SIGNING.md).

### Cutting a release

Push a tag such as `v1.0.2`. The `release` workflow builds and smoke-tests Linux,
signs the apt/RPM/Flatpak repositories, builds the AppImage, deploys the
repository trees to Cloudflare Pages, and publishes archives, checksums and
repository metadata to GitHub Releases. The `macos` workflow is dispatched
manually for macOS DMG/ZIP/appcast packaging.

## Project layout

| Path | Role |
| --- | --- |
| `main.blood` | Root GUI app `bloodtty.main`, multi-window/tab/split host, shortcuts, context menu |
| `core/` | Platform-neutral CLI parser, config/TOML import, themes, keymaps, `+` commands, SSH wrapper |
| `cli/` | `bloodtty.cli.main` dispatcher and GUI launcher |
| `transport.blood`, `worker.blood`, `redact.blood`, `notif.blood` | PTY/WebSocket transport, PTY workers, OSC 99 notifications, auth redaction |
| `layout.blood`, `chrome.blood`, `inspector.blood` | Split/tab state machine, UI chrome, terminal inspector |
| `embed/` | Embeddable terminal/session library and C ABI |
| `pkg/ui/**`, `pkg/vt/**` | Vendored Blood UI and VT packages (MIT; local changes in `pkg/UPSTREAM.md`) |
| `assets/` | App icon, logo/wordmark, Linux icons, option/theme resources |
| `scripts/` | Packaging, repository builders, installers, lint |
| `site/` | `bloodtty.org` website (Astro, Cloudflare Pages) |
| `press/` | Press kit, launch storyboard, release notes, social copy |
| `licenses/` | Third-party license texts |
| `.github/workflows/build.yml` | macOS/Linux CI and release publishing |

## Performance

Release builds compile with `--opt=3 --lto=full`. Measured with
[`scripts/bench.sh`](scripts/bench.sh) on an Apple M5 (macOS 27.2.1, arm64),
v1.0.0 release build:

| Metric | Result |
| --- | ---: |
| `bloodtty +version` startup, median of 25 runs | 2.00 ms |
| Headless demo terminal render to PNG, median of 5 runs | 85.4 ms |
| CLI binary | 2.70 MiB |
| GUI binary (universal) | 11.17 MiB |

Run it on your own machine: `scripts/bench.sh <bloodtty-cli> <bloodtty-gui>`.

## Known limitations

- **Platforms:** Bloodtty 1.0 officially supports macOS 15+ and Linux x86_64.
  Windows is not supported.
- **Signing:** Official macOS releases use Developer ID signing and
  notarization; local development builds are ad-hoc signed and need the standard
  Open Anyway approval. Linux packages are signed with the Bloodtty archive GPG
  key.
- **Transparency/glass** is native on macOS; Linux compositor transparency
  depends on the Wayland/X11 compositor.
- **Quick Terminal:** macOS has the native layer-style drop-down and global
  hotkey. On Linux, X11 uses `quick_terminal_hotkey`; Wayland uses
  `zwlr_layer_shell_v1` when available plus XDG Desktop Portal GlobalShortcuts,
  with the Toggle Quick Terminal action as a fallback.
- **Shortcuts app extension** is not bundled in 1.0; AppleScript commands work
  with Shortcuts and `osascript`.
- **Linux AT-SPI2** accessibility is enabled over the D-Bus accessibility bus
  (for example Orca); it requires an accessibility bus in the session. Linux
  clipboard file/PNG transfers and file pickers use `wl-clipboard`/`xclip` and
  `zenity`/`kdialog` when available; X11/Wayland text input, notifications,
  reveal-file, and opacity are built in.
- **Shell integration staging** writes per-shell hook files under the user
  cache directory (`~/.cache/bloodtty/shell-integration`, or
  `~/Library/Caches/bloodtty/shell-integration` on macOS) only when
  `shell_integration=true` and an interactive detected shell is launched.
  Nushell loads the hook after the normal config via `--execute`; Elvish uses
  `-rc` with a private staged copy of the XDG `rc.elv` (if present) plus the
  hook, so edits to `rc.elv` take effect in new shells.
- Some host-specific features (custom shaders, background images,
  AppleScript/Shortcuts on non-macOS, GTK-specific settings) are recognized in
  config but not applied.
- The `+ssh` helper's multiplexing layer is POSIX-only.

## License and credits

Bloodtty is MIT licensed (see [`LICENSE`](LICENSE)). It is built on
[Blood](https://github.com/anomalyco/blood). Third-party licenses and notices are in
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and [`licenses/`](licenses/).
