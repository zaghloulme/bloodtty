# Bloodtty 1.0.2 — FAQ

Short answers for readers, reviewers, and curious users. For the full feature
list see [`press-kit.md`](press-kit.md), the concise
[`release-notes-v1.0.2.md`](release-notes-v1.0.2.md),
[`release-notes-v1.0.1.md`](release-notes-v1.0.1.md), and the
[`release-notes-v1.0.md`](release-notes-v1.0.md) 1.0.0 launch archive.

---

## Basics

### What is Bloodtty?

Bloodtty is a fast, native, GPU-accelerated terminal emulator for macOS and
Linux, written in [Blood](https://github.com/anomalyco/blood). It combines a
compatible terminal core, native AppKit/Metal and Wayland/X11 apps, full
package-manager distribution, and an embeddable terminal core with a C ABI.

### Who makes it?

Bloodtty is maintained by Zaghloul ([@zaghloulme](https://github.com/zaghloulme)).
It is an independent project built on Blood.

### Is it free?

Yes. Bloodtty is MIT licensed, with no paid tier and no feature gating.

### What platforms are supported in 1.0.2?

- **macOS 15 or later**, universal (Apple Silicon and Intel).
- **Linux x86_64**, with Wayland or X11 and a working Vulkan driver.

### Is there a Windows version?

No. **Windows is not supported in Bloodtty 1.0.2.** There are no official
Windows downloads, packages, or installers. Do not run Windows builds claiming to
be official Bloodtty 1.0.2.

### What's new in 1.0.2?

Bloodtty 1.0.2 is a focused update:

- **Linux performance:** software Vulkan (lavapipe/llvmpipe) automatically uses
  a lightweight reduced-effects 30 fps renderer; hardware Vulkan keeps full
  quality. HarfBuzz shaping cache added, high-performance adapter preference,
  and blocking `gsettings`/`gdbus` theme probes removed.
- **Wayland Quick Terminal:** layer-shell drop-down (`zwlr_layer_shell_v1`) with
  xdg-shell fallback and XDG Desktop Portal GlobalShortcuts where available.
- **Linux accessibility:** AT-SPI2 over D-Bus for Orca and other screen readers.
- **macOS and packaging:** signed, notarized builds and updated packages/docs.

See [`release-notes-v1.0.2.md`](release-notes-v1.0.2.md) for details.

### What shipped in 1.0.1?

Bloodtty 1.0.1 fixed Linux UI responsiveness by removing blocking theme probes,
added high-performance Vulkan adapter preference and software-Vulkan warnings,
and included signed/notarized macOS builds and updated Linux packages. See
[`release-notes-v1.0.1.md`](release-notes-v1.0.1.md).

### What shipped in 1.0.0?

Bloodtty 1.0.0 was the first stable release. Highlights:

- Native macOS app (AppKit + Metal) with native menus, vibrancy/glass, IME,
  accessibility, notifications, Quick Terminal, AppleScript automation, Quick
  Look, window restore, Secure Keyboard Entry, and Sparkle 2-compatible signed-appcast update checks.
- Native Linux app (Wayland/X11 + wgpu/Vulkan) with custom titlebar/tabs,
  xdg-open/reveal, D-Bus notifications, text input, and fractional scaling.
- Multiple windows, tabs, horizontal/vertical splits, resize/zoom/equalize, drag
  tab reordering, rename/color tabs, prompt titles, and right-click menus.
- Shell integration for zsh, bash, fish, Nushell, and Elvish (CWD tracking,
  prompt marking/jumping, resize-safe prompts, new splits in the current
  directory).
- 211 config options accepted, validated, imported, and hot-reloaded; 350
  bundled themes plus theme files; 88 compatible actions and
  default macOS/Linux keymaps.
- Kitty graphics, Kitty keyboard protocol, DEC 2026 synchronized output, OSC 8
  hyperlinks, OSC 52 clipboard policy, host color-scheme notifications,
  truecolor, styled underlines, safe paste, password-prompt detection, and
  accessible UI.
- `bloodtty +ssh` with `xterm-bloodtty` terminfo, clipboard/environment
  forwarding, optional persistent mux, and destination cache.
- An embeddable terminal core (`bloodtty.embed` in `embed/`) with a pure-Blood
  API, optional PTY session, and a C ABI.
- Full distribution: notarized macOS DMG/ZIP, Homebrew cask, signed
  Sparkle 2-compatible appcast; signed apt repository, AppImage, Flatpak
  (Flathub), RPM/COPR, AUR, and install script on Linux.

See [`release-notes-v1.0.md`](release-notes-v1.0.md) for the 1.0.0 archive.

---

## Configuration and features

### Where is the config file?

Bloodtty reads TOML from `$XDG_CONFIG_HOME/bloodtty/config.toml`, falling back
to `~/.config/bloodtty/config.toml`. Pass `--config <path>` to use another file.
It accepts native `snake_case` keys and compatible hyphenated keys. Edits
reload live, and the Settings dialog edits the same file while preserving
comments. Useful commands:

```sh
bloodtty +show-config --changes-only
bloodtty +validate-config
bloodtty +explain-config --option=background-opacity
bloodtty +edit-config
```

### Is there a Quick Terminal on Linux?

Yes. On Wayland, Quick Terminal uses `zwlr_layer_shell_v1` (top layer, anchored
top, keyboard-exclusive) when the compositor supports it, with global hotkeys via
XDG Desktop Portal GlobalShortcuts where available; otherwise it falls back to an
xdg-shell window and the in-app Toggle Quick Terminal action. On X11,
`quick_terminal_hotkey` registers a system-wide XGrabKey shortcut. On macOS,
Quick Terminal is a native drop-down with configurable position, size, screen,
autohide, and global hotkey.

### Does Quick Terminal work out of the box?

You configure the hotkey in `config.toml` (`quick_terminal_hotkey` or
compatible `quick-terminal-hotkey`); until you do, no global hotkey is bound.
Position (default `top`), autohide, screen, and size are configurable. Wayland
layer-shell Quick Terminal always anchors top; X11 uses `quick_terminal_hotkey`;
the Toggle Quick Terminal action works on both.

### Does it work with tmux, SSH, and TUI apps?

Yes. Bloodtty is a standards-oriented terminal with ANSI/ECMA-48 and
xterm-compatible emulation, truecolor, mouse reporting including tmux-compatible
modes, OSC 52 clipboard policy, Kitty graphics/keyboard, OSC 8 hyperlinks, and
DEC 2026 synchronized output. `bloodtty +ssh -- host` wraps the system `ssh`
client, installs `xterm-bloodtty` terminfo on remote hosts, and adds `Ms`
clipboard support, environment forwarding, optional persistent mux, and a
destination cache. If a program misrenders, report the program and a minimal
reproduction.

### How do search, copy, and paste work?

Cmd+F (macOS) or Ctrl+Shift+F (Linux) opens find; Cmd+C / Cmd+V copy and paste on
macOS, Ctrl+Shift+C / Ctrl+Shift+V on Linux. Bloodtty includes safe-paste
confirmation, password-prompt detection, configurable clipboard write/read
policies, and OS-level secure input on macOS (Secure Keyboard Entry and automatic
secure input). Copy-on-select is configurable (`copy_on_select`).

### Are there tabs and splits?

Yes: multiple windows, tabs, horizontal and vertical splits, resize, zoom, and
equalize, draggable tab reordering, rename/color tabs, prompt titles, and a
right-click context menu for panes and tabs. Shell integration opens new splits
in the current directory.

### Is there a command palette and settings UI?

Yes. Both are available on macOS and Linux, along with an inspector drawer that
shows session details, scrollback statistics, cursor state, selected cell
attributes and colors, and active terminal modes.

### Does Bloodtty support fonts, ligatures, and light/dark switching?

Yes. Fonts, ligatures, and OpenType features are configurable, along with
padding, cursor, scrollback, keybindings, and window decorations. Themes support
live light/dark switching and custom theme files. 350 themes are bundled, and
the picker can show additional installed theme files.

---

## Signing, privacy, and security

### Are macOS builds signed and notarized?

Yes for official release builds. The code-signing policy is:

- **Official releases:** Developer ID Application signed, hardened runtime,
  notarized with Apple's `notarytool`, and stapled. Homebrew casks are published
  only for notarized releases.
- **Local development builds:** ad-hoc signed. If you install one from a
  browser, click **Done**, then approve it in **System Settings → Privacy &
  Security → Open Anyway** once.

Check the release page or <https://bloodtty.org/download> to confirm the signing
status of a specific build.

### Is there a Homebrew cask, AppImage, Flatpak, RPM, or AUR package?

Yes, these are part of the 1.0 distribution:

- **macOS Homebrew cask:** `brew install --cask zaghloulme/tap/bloodtty`
  (published for notarized releases).
- **Linux apt repository:** signed repository with published keyring; commands
  are in the [release notes](release-notes-v1.0.2.md#linux) and at
  <https://bloodtty.org/download>.
- **Linux AppImage:** `Bloodtty-1.0.2-x86_64.AppImage`, with checksums and
  AppImageUpdate metadata.
- **Flatpak:** `flatpak install flathub <app-id>` after checking the Flathub
  listing (or `flatpak search bloodtty`) linked from
  <https://bloodtty.org/download>.
- **RPM / COPR:** signed RPM repository / COPR; enable it and `sudo dnf install
  bloodtty`.
- **AUR:** package `bloodtty` (`yay -S bloodtty` or `paru -S bloodtty`).

There are no official installers for Windows. Use the official repositories and
download page; treat packages from elsewhere claiming to be Bloodtty as
unofficial.

### Does Bloodtty collect telemetry or track me?

No. Bloodtty has **no analytics, telemetry, or crash reporting**. It does check
for updates by default on macOS against the official signed Sparkle 2
appcast, and you can turn automatic checks off in Settings; Linux updates follow
apt, Flatpak, AppImage metadata, or your package manager. Beyond update checks, it does not transfer information to any
networked system unless you explicitly request it:

- Local sessions talk only to the shell on your machine.
- `--ws` connects only to the URL you pass.
- `+ssh` runs the system `ssh` client with the destination you pass.
- Config, scrollback, clipboard contents, and themes stay on your machine; there
  is no Bloodtty cloud service.
- Links open in your default browser through the system handler.

### Does Bloodtty make network connections on its own?

On macOS, only for automatic update checks against the official signed appcast
(disabled in Settings or with `auto-update = "off"`). Linux package managers
contact their configured repositories. It does not connect to analytics, crash-reporting, or other
third-party services. Any other network traffic comes from remote features you
explicitly use (`--ws`, `+ssh`) or commands you run.

### How are releases verified?

- Release artifacts are produced only by CI from tagged commits and published
  with `SHA256SUMS.txt`. On macOS verify with `shasum -a 256 -c SHA256SUMS.txt
  --ignore-missing`; on Linux use `sha256sum -c SHA256SUMS.txt --ignore-missing`.
- **apt:** `InRelease` is clearsigned and `Release.gpg` is detached-signed; the
  `signed-by` keyring is published for the repository.
- **RPM:** repository metadata is signed with the Bloodtty archive GPG key.
- **Flatpak:** repository commits are signed with the Bloodtty OSTree key.
- **AppImage:** releases carry `SHA256SUMS.txt` and AppImageUpdate metadata.
- **macOS updates:** a Sparkle 2 EdDSA-signed appcast; the public key is in
  the app and at `bloodtty.org/appcast.xml`.
- GPG key fingerprint and rotation details: <https://bloodtty.org/code-signing>.

### How do I report a bug or a security issue?

Open an issue at <https://github.com/zaghloulme/bloodtty/issues> with your OS,
version (`bloodtty +version`), display server/Vulkan driver on Linux, config
(`bloodtty +show-config --changes-only`), and reproduction steps. Report security
issues privately through
[GitHub Security Advisories](https://github.com/zaghloulme/bloodtty/security/advisories/new),
not in a public issue.

---

## Embedding and building

### Can I embed Bloodtty or its terminal engine?

Yes. Bloodtty 1.0 ships `bloodtty.embed` in the repository's `embed/` directory:

- **Pure-Blood API:** a headless VT500/xterm terminal engine (`Terminal`,
  `Config`, `Theme`) with feed/resize/snapshot/text accessors, scrollback
  configuration, key/mouse/paste encoding, clipboard event hooks, and an optional
  `Session` wrapper that spawns and drives a local PTY.
- **C ABI:** exported functions with opaque handles, including
  `bt_embed_version`, `bt_embed_abi_version`, `bt_terminal_new`,
  `bt_terminal_feed`, `bt_terminal_resize`, text/VT dump and query functions,
  `bt_terminal_title`, `bt_terminal_cwd`, `bt_terminal_size`, and
  `bt_terminal_free`. Build as a static or shared library with a generated
  header (`--emit-header`); a C11 example lives in `embed/examples/c_driver.c`.
- **Dependencies:** only `vt`, the locked `pty` package, and `std`. It does not
  pull in the desktop UI, renderer, GPU stack, or config parser.

Limits: the C ABI is intentionally small and creates a dark-theme terminal with
default scrollback. Themes, custom scrollback, input encoding, clipboard
extraction, and PTY spawning are available through the pure-Blood API; the C
surface can feed, resize, dump/query text and VT, read title/CWD/size, and free.
Hosts poll for events and clipboard data rather than running a background reader
thread. The `Session` wrapper does not include shell integration, URL link
detection, Kitty rendering, or IME. For a rendered terminal pane inside a Blood
UI, use `pkg/ui/terminal`. Wasm builds of the library were not validated.

Docs: <https://bloodtty.org/docs/embedding/> and `embed/README.md` in the
repository.

### Is Bloodtty really written in Blood?

Yes. Bloodtty is written in Blood and pins compiler `0.0.21` in
`workspace.blood`. `pkg/ui/**` and `pkg/vt/**` are vendored from Blood v0.0.19
with local changes documented in `pkg/UPSTREAM.md`. `bloodtty.embed` is a
pure-Blood package with a C ABI export layer. macOS and Linux link small C
helpers for quit handling and Kitty transfers, and macOS also links a small
Objective-C launch helper (`mac_launch_opt.m`).

### Can I build it from source?

Yes. Install Blood 0.0.21, then:

```sh
git clone https://github.com/zaghloulme/bloodtty.git
cd bloodtty
blood pkg fetch
blood check
blood lint bloodtty core cli
scripts/lint.sh
```

Packaging scripts live in `scripts/`: `package-mac-release.sh --version 1.0.2`
(macOS universal DMG/ZIP), `package-linux.sh --version 1.0.2` (Linux `.deb` and
tarball), and `package-mac.sh` for development bundles. The embedding package
builds with `blood build embed --emit staticlib --emit-header embed/bloodtty_embed.h -o libbloodtty_embed.a`
(use `--emit cdylib` for a shared library). See the repository README for build
dependencies and `CONTRIBUTING.md`.

### Does Bloodtty update itself?

It can check on macOS and shows the up-to-date status or opens the signed
release download when a newer build is available in the EdDSA-signed
Sparkle 2 appcast. Linux installs update through apt, Flatpak,
AppImage metadata (AppImageUpdate metadata is included), COPR/RPM repositories,
or AUR via their normal tools. Automatic macOS update checks are on by default
and can be turned off in Settings.

### How do I uninstall?

Run the uninstall script (use the same `BLOODTTY_INSTALL_DIR`, `BLOODTTY_BIN_DIR`,
or `BLOODTTY_PREFIX` values you installed with, if customized):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/uninstall.sh | bash
```

For package-manager installs, remove with the package manager (`sudo apt remove
bloodtty`, `flatpak uninstall`, `pacman -Rns bloodtty`, or uninstall the Homebrew
cask).
