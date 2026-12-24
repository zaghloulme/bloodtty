<div align="center">

<img src="assets/logo/bloodtty-wordmark.svg" alt="bloodtty" width="560">

**A fast, native, GPU-accelerated terminal emulator written in [Blood](https://github.com/anomalyco/blood).**

[Download](#download) · [Features](#features) · [Configuration](#configuration) · [Build from source](#build-from-source) · [Sponsor](SPONSORS.md)

</div>

## About

Bloodtty is a standalone, cross-platform terminal emulator built on Blood's
VT, PTY, and UI stack. It aims for Ghostty-style configurability with native
platform UI on every desktop:

- **macOS:** AppKit + Metal app bundle, native vibrancy/glass, IME,
  accessibility, notifications, and a global quick-terminal hotkey.
- **Windows:** Win32 + Direct3D 12 + DirectComposition + DirectWrite, with
  ConPTY sessions.
- **Linux:** Wayland/X11 + wgpu/Vulkan + FreeType/HarfBuzz/Fontconfig.

It supports tabs, resizable split panes, tab drag-reordering, a command
palette, a settings modal, an inspector drawer, quick terminal on macOS,
configurable themes and keybindings, OSC 52 clipboard policy, Kitty graphics,
and SSH terminfo integration.

<div align="center">
  <img src="assets/screenshots/demo.png" alt="Bloodtty demo rendering colors, styles, Unicode and links" width="760">
</div>

## Download

Release archives and checksums are on the
[GitHub Releases page](https://github.com/zaghloulme/bloodtty/releases).

### macOS (macOS 15+, universal Apple Silicon + Intel)

**Install script** (verifies SHA-256, installs `Bloodtty.app`, and avoids the
Gatekeeper warning):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

**Homebrew:** Homebrew 7 removed `--no-quarantine` and disables unsigned
casks that fail Gatekeeper checks, so a Homebrew tap will be published once
macOS notarization is funded. Use the install script or direct download for
now.

**Manual download:** grab `Bloodtty-<version>-macos-universal.dmg` or `.zip`.
The first launch of a browser-downloaded copy may show
“Bloodtty Not Opened”. Click **Done** (not Move to Trash), then approve it in
**System Settings → Privacy & Security → Open Anyway**.

### Linux (x86_64)

**Install script** (verifies SHA-256, installs into `~/.local`, installs a
desktop launcher and icons):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

**Debian/Ubuntu package:** download `bloodtty_<version>_amd64.deb` and run:

```sh
sudo apt install ./bloodtty_<version>_amd64.deb
```

Bloodtty needs a working Vulkan driver (for example `mesa-vulkan-drivers` for
Intel/AMD integrated graphics or CPU rendering), plus common desktop libraries
(`libwayland-client0`, `libxkbcommon0`, `libxcb1`, `libfontconfig1`,
`libfreetype6`, `libharfbuzz0b`, `libvulkan1`). The `.deb` lists these as
dependencies. The tarball bundles `libwgpu_native.so`; the install script sets
up the wrapper launchers automatically.

### Windows (Windows 10/11 x86_64)

**PowerShell installer** (verifies SHA-256, installs per-user to
`%LOCALAPPDATA%\Programs\Bloodtty`, adds it to `PATH`, creates a Start Menu
shortcut, and does not need Administrator):

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.ps1 | iex"
```

**Manual download:** grab `Bloodtty-<version>-windows-x86_64.zip`. If Windows
SmartScreen appears for a browser-downloaded archive, choose **More info →
Run anyway**; the installer verifies the release checksum before installing.
Windows releases are currently unsigned while we apply for free open-source
code signing through the SignPath Foundation.

### Uninstall

macOS or Linux (use the same `BLOODTTY_INSTALL_DIR`, `BLOODTTY_BIN_DIR`, or
`BLOODTTY_PREFIX` you installed with, if you customized them):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/uninstall.sh | bash
```

Windows (removes the app, Start Menu shortcut, and user PATH entry):

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/uninstall.ps1 | iex"
```

## Platform support

| Feature | macOS | Windows | Linux |
| --- | --- | --- | --- |
| GPU-native UI | Metal / AppKit | Direct3D 12 / Win32 | wgpu / Vulkan (Wayland + X11) |
| Tabs, splits, drag-reorder tabs | ✅ | ✅ | ✅ |
| Right-click context menu | ✅ | ✅ | ✅ |
| Settings, command palette, inspector | ✅ | ✅ | ✅ |
| Background opacity / vibrancy / glass | ✅ | — | — |
| Global quick-terminal hotkey | ✅ | — | — |
| Native desktop notifications / reveal file | ✅ | ✅ | — |
| Shell integration (OSC 133 / OSC 7) | zsh, bash, fish, nushell, elvish | — | zsh, bash, fish, nushell, elvish |
| OSC 52 clipboard read/write with policy | ✅ | ✅ | ✅ |
| Kitty graphics | ✅ | direct | ✅ |
| `+ssh` terminfo wrapper | ✅ | partial | ✅ |

“—” means not implemented yet in the current release, not that it is excluded
from future work. See [Known limitations](#known-limitations).

## Features

- **Native terminal core:** ANSI/ECMA-48/xterm-compatible VT emulation,
  truecolor, underlines, Unicode/emoji, scrollback, search, reflow, mouse
  reporting including tmux-compatible modes.
- **Tabs and splits:** split right/left/up/down, draggable tab reordering,
  per-pane shells, active-pane border and focused split contrast.
- **Home-based sessions:** new tabs, splits, and windows start in `~` by
  default (`*_inherit_cwd = false`).
- **Ghostty compatibility:** 211 Ghostty config keys recognized, validated,
  imported and round-tripped; 42 built-in themes plus Ghostty theme files;
  88 Ghostty actions and default macOS keybindings; `+` info commands.
- **Config lifecycle:** TOML config with live external reload, comment-
  preserving settings editor, `--option=value` overrides, and Ghostty config
  import.
- **Clipboard and links:** copy/paste, safe-paste overlay, configurable OSC 52
  policy, URL/file link handling, and a right-click menu with copy, paste,
  select all, split, close split, reset, inspector, read-only, new/close tab,
  and move tab.
- **SSH:** `bloodtty +ssh` wraps `ssh` with `xterm-bloodtty` terminfo, `Ms`
  clipboard support, remote environment forwarding, mux persistence, and a
  destination cache.
- **Scripting/automation:** `+list-themes`, `+list-keybinds`, `+list-actions`,
  `+list-fonts`, `+show-config`, `+validate-config`, `+explain-config`,
  `+show-face`, `+edit-config`, `+ssh`, `+ssh-cache`, and headless PNG
  screenshots (`--screenshot`).

## Configuration

Bloodtty reads and writes TOML configuration at:

- `$XDG_CONFIG_HOME/bloodtty/config.toml`, or
- `~/.config/bloodtty/config.toml`, or on Windows when `HOME` is not set,
  `%APPDATA%\bloodtty\config.toml`.

Pass `--config <path>` to use another file. Native snake_case keys (`font_size`,
`font_family`, `theme`, `background_opacity`, `glass`, `unfocused_split_opacity`,
`keybind`, etc.) and Ghostty-style hyphenated keys are both supported.

```toml
theme = "Blood Dark"
font_size = 14
background_opacity = 0.9
glass = true
unfocused_split_opacity = 0.7
tab_inherit_cwd = false
split_inherit_cwd = false
window_inherit_cwd = false
```

Common commands:

```sh
bloodtty +explain-config --option=background-opacity
bloodtty +show-config --changes-only
bloodtty +validate-config
bloodtty +list-themes
bloodtty +list-actions
```

## CLI examples

```sh
bloodtty --help
bloodtty --dir ~/code --dark
bloodtty --cmd "ls -la"
bloodtty --font-size=15 --title="Dev" --config-default-files=false
bloodtty --ws ws://127.0.0.1:4096/api/pty/<id>/connect --allow-insecure --allow-private-ips
bloodtty -e "echo hello"
bloodtty --demo --headless-mode terminal --screenshot /tmp/bloodtty.png
bloodtty +ssh -- my-server
```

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

**macOS** (Xcode Command Line Tools; builds universal arm64 + x86_64):

```sh
scripts/package-mac.sh --arch universal --out target/release/mac
scripts/package-mac-release.sh --version 0.1.0 --out target/release
```

**Linux x86_64** (Clang 19+, Wayland/XCB/xkbcommon/FreeType/HarfBuzz/
Fontconfig dev packages, Vulkan driver, wgpu-native v29 headers and library in
`/usr/local` or `WGPU_NATIVE_LIB`):

```sh
scripts/package-linux.sh --version 0.1.0 --out target/release
```

**Windows x86_64** (PowerShell 7, Clang/LLD and Visual Studio Build Tools with
the Windows SDK on `PATH`, as required by Blood):

```powershell
pwsh scripts/package-windows.ps1 -Version 0.1.0 -OutDir target\release
```

### Cutting a release

Push a tag such as `v0.1.0`. The `build` workflow runs lint plus macOS, Linux,
and Windows builds and smoke tests, then publishes the archives and
`SHA256SUMS.txt` to a GitHub Release.

## Project layout

| Path | Role |
| --- | --- |
| `main.blood` | Root GUI app `bloodtty.main`, multi-window/tab/split host, shortcuts, context menu dispatch |
| `core/` | Platform-neutral CLI parser, config/TOML/Ghostty import, themes, keymaps, `+` commands, SSH wrapper |
| `cli/` | `bloodtty.cli.main` dispatcher and GUI launcher |
| `transport.blood`, `worker.blood`, `redact.blood`, `notif.blood` | PTY/WebSocket transport, PTY workers, OSC 99 notifications, auth redaction |
| `layout.blood`, `chrome.blood`, `inspector.blood` | Split/tab state machine, UI chrome, terminal inspector |
| `pkg/ui/**`, `pkg/vt/**` | Vendored Blood UI and VT packages (MIT; local changes noted in `pkg/UPSTREAM.md`) |
| `assets/` | App icon, logo/wordmark, Windows `.ico`, Linux icons, Ghostty documentation resource |
| `scripts/` | Packaging (`package-*.sh`, `package-windows.ps1`), installers (`install.sh`, `install.ps1`), lint |
| `licenses/` | Third-party license texts |
| `.github/workflows/build.yml` | Multi-platform CI and release publishing |

## Known limitations

- **macOS signing:** releases are ad-hoc signed until the Apple Developer
  Program fee is funded; browser-downloaded copies need **Open Anyway** once.
  The install script downloads with `curl` and verifies SHA-256, so it avoids
  the warning.
- **Windows signing:** releases are unsigned while we apply to SignPath
  Foundation; SmartScreen may warn on manually downloaded archives.
- **Glass/vibrancy and quick-terminal hotkey** are macOS-only today.
- **Linux** has no native notifications/reveal-file bridge yet; the right-click
  context menu and core terminal features work.
- **Windows shell integration** is not implemented yet; PowerShell/cmd run
  through ConPTY with the normal terminal feature set.
- **Shell integration staging** writes per-shell hook files under the user cache
  directory (`~/.cache/bloodtty/shell-integration`, or `~/Library/Caches/bloodtty/shell-integration`
  on macOS) only when `shell_integration=true` and an interactive detected shell
  is launched. Nushell loads the hook after the normal config via `--execute`;
  Elvish uses `-rc` with a private staged copy of the XDG `rc.elv` (if present)
  plus the hook, so edits to `rc.elv` take effect in new shells.
- Some Ghostty-only host features (custom shaders, background images,
  `macos-titlebar-style`, AppleScript, native window save/restore,
  `toggle_maximize`, `toggle_secure_input`) are recognized during config
  import but not applied.
- The `+ssh` wrapper's multiplexing helper is POSIX-only; on Windows use
  `ssh` directly or the plain wrapper.

## Sponsors and code signing

Bloodtty is maintained by [@zaghloulme](https://github.com/zaghloulme). The
first funding goal is the **$99/year Apple Developer Program** membership so
macOS releases can be Developer ID signed and notarized, followed by applying
for free open-source Windows signing through the SignPath Foundation. See
[`SPONSORS.md`](SPONSORS.md) and [`CODE_SIGNING.md`](CODE_SIGNING.md).

[GitHub Sponsors](https://github.com/sponsors/zaghloulme) is the primary way to
support the project.

## License and credits

Bloodtty is MIT licensed (see [`LICENSE`](LICENSE)). It is built on
[Blood](https://github.com/anomalyco/blood) and inspired by
[Ghostty](https://github.com/ghostty-org/ghostty); it is not affiliated with or
endorsed by either project. Third-party licenses and notices are in
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and [`licenses/`](licenses/).
