# Bloodtty 1.0 — FAQ

Short answers for readers, reviewers, and curious users. For the full feature
list see [`press-kit.md`](press-kit.md) and [`release-notes-v1.0.md`](release-notes-v1.0.md).

---

## Basics

### What is Bloodtty?

Bloodtty is a fast, native, GPU-accelerated terminal emulator for macOS and
Linux, written in [Blood](https://github.com/anomalyco/blood). It combines a
Ghostty-compatible terminal core, native AppKit/Metal and Wayland/X11 apps, full
package-manager distribution, and an embeddable terminal core with a C ABI.

### Who makes it?

Bloodtty is maintained by Zaghloul ([@zaghloulme](https://github.com/zaghloulme)).
It is an independent project, built on Blood and inspired by Ghostty. It is not
affiliated with or endorsed by Ghostty or Anomaly.

### Is it free?

Yes. Bloodtty is MIT licensed, with no paid tier and no feature gating. Optional
sponsorship through [GitHub Sponsors](https://github.com/sponsors/zaghloulme)
funds the $99/year Apple Developer Program membership for notarization and
release infrastructure (signed apt/RPM/Flatpak repositories, the Sparkle
appcast, and bloodtty.org).

### What platforms are supported in 1.0.0?

- **macOS 15 or later**, universal (Apple Silicon and Intel).
- **Linux x86_64**, with Wayland or X11 and a working Vulkan driver.

### Is there a Windows version?

No. **Windows is not supported in Bloodtty 1.0.0.** There are no official
Windows downloads, packages, or installers. Do not run Windows builds claiming to
be official Bloodtty 1.0.0.

### What's new in 1.0.0?

Bloodtty 1.0.0 is the first stable release. Highlights:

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
- 211 Ghostty config keys accepted, validated, imported, and hot-reloaded; 350
  bundled themes plus Ghostty theme files; 88 Ghostty-compatible actions and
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

See [`release-notes-v1.0.md`](release-notes-v1.0.md) for details.

---

## Comparisons

### Why Bloodtty vs Ghostty?

Bloodtty is not a Ghostty fork. It implements Ghostty-style configuration on
Blood's VT, PTY, and UI stack: 211 Ghostty config keys accepted, validated,
imported, and hot-reloaded; 350 bundled themes plus Ghostty theme files; 88
Ghostty-compatible actions and default macOS/Linux keymaps. Bloodtty ships
native apps for both macOS and Linux, signed release channels with auto-updates,
and an embeddable terminal core with a C ABI.

Ghostty is a separate, established project with its own codebase and host
features that Bloodtty does not implement: custom shaders, background images,
AppleScript automation on non-macOS, and GTK-specific settings are recognized in
config but not applied. Pick Ghostty if you need those host features today. Pick
Bloodtty if you want Ghostty-style configuration on macOS and Linux, a small
MIT-licensed independent app, or the `bloodtty.embed` C ABI. You can import your
Ghostty config and test both side by side.

### Why Bloodtty vs iTerm2?

iTerm2 is a long-established macOS-only terminal with its own extensive feature
set and configuration model. Bloodtty is not a drop-in replacement for every
iTerm2 workflow: it does not import iTerm2 settings, and its macOS feature set is
younger. Bloodtty is a better fit if you also work on Linux, prefer plain TOML
with Ghostty-compatible keys and themes, or want a small native AppKit + Metal
app with signed appcast update checks and a Homebrew cask. If you depend on
iTerm2-specific features or only use macOS, stay with iTerm2 unless Bloodtty
covers what you need.

### Why Bloodtty vs Alacritty?

Alacritty is a focused, minimal GPU-accelerated terminal. It does not build in
tabs, splits, a command palette, a settings UI, or shell integration; users
typically pair it with a multiplexer such as tmux. Bloodtty includes tabs,
resizable splits, tab drag reordering, rename/color tabs, a settings modal,
command palette, inspector, shell integration for five shells, and
Ghostty-compatible config and themes out of the box. If you want the smallest
possible terminal and already live in tmux, Alacritty is a good fit. If you want
those features built in with native macOS and Linux UI, try Bloodtty.

### Why Bloodtty vs Kitty?

Kitty is a mature, highly scriptable terminal with its own configuration format
and ecosystem, and it originated the Kitty graphics protocol. Bloodtty implements
Kitty graphics, Kitty keyboard protocol, truecolor, styled underlines, and OSC
52 policy, but uses Ghostty-compatible TOML configuration and themes rather than
`kitty.conf`, and targets native AppKit/Metal and Wayland/X11 UI. If you rely on
Kitty's full feature set, remote-control features, or existing `kitty.conf`, stay
with Kitty. If you want Ghostty-style configuration plus built-in native UI and a
`+ssh` terminfo wrapper, try Bloodtty.

### Why Bloodtty vs WezTerm?

WezTerm is a GPU-accelerated terminal configured in Lua with built-in
multiplexing. Bloodtty uses TOML plus Ghostty-compatible configuration, focuses
on native platform UI (AppKit + Metal with vibrancy, AppleScript automation, Quick
Look, and Quick Terminal on macOS; Wayland/X11 on Linux), and integrates `+ssh`
terminfo forwarding and `+` info commands. If you rely on Lua configuration or
WezTerm's multiplexer, WezTerm is the better fit. If you prefer declarative TOML,
Ghostty compatibility, and native macOS/Linux interfaces, Bloodtty is aimed at
you.

### Is Bloodtty faster than Ghostty, Alacritty, Kitty, or WezTerm?

We don't lead with cross-terminal speed claims. Bloodtty is a native executable
on both platforms: AppKit + Metal on macOS and wgpu/Vulkan on Linux, with
multithreaded PTY workers, synchronized rendering, and idle-efficient frame
pacing. A single-machine local benchmark from the development cycle (Apple M5,
December 2026, Bloodtty 0.1.0 dev build vs Ghostty 1.4.0) measured lower idle
memory, faster CLI/GUI startup, and comparable or higher synthetic PTY
throughput for Bloodtty. Those results are local, synthetic, and not
independently audited. We will publish reproducible measurements against the
final 1.0.0 artifacts before making performance claims.

### Can I use my Ghostty config and themes?

Yes. Bloodtty accepts, validates, imports, and hot-reloads 211 Ghostty config
keys, loads Ghostty theme files, supports 88 Ghostty-compatible actions and
default macOS/Linux keymaps, and provides `+explain-config`, `+validate-config`,
and `+show-config`. Some Ghostty-only host features are recognized but not
applied: custom shaders, background images, AppleScript automation on non-macOS,
and GTK-specific settings.

---

## Configuration and features

### Where is the config file?

Bloodtty reads TOML from `$XDG_CONFIG_HOME/bloodtty/config.toml`, falling back
to `~/.config/bloodtty/config.toml`. Pass `--config <path>` to use another file.
It accepts native `snake_case` keys and Ghostty-style hyphenated keys. Edits
reload live, and the Settings dialog edits the same file while preserving
comments. Useful commands:

```sh
bloodtty +show-config --changes-only
bloodtty +validate-config
bloodtty +explain-config --option=background-opacity
bloodtty +edit-config
```

### Is there a Quick Terminal on Linux?

Not as a layer-shell drop-down with a global hotkey in 1.0; that feature is
macOS-only. On Linux the Toggle Quick Terminal action opens an in-app window,
and Quick Terminal position/size/autohide settings remain recognized in config.
On macOS, Quick Terminal is available with configurable position, size, screen,
autohide, and global hotkey.

### Does Quick Terminal work out of the box?

You configure the hotkey in `config.toml` (`quick_terminal_hotkey` or
Ghostty-style `quick-terminal-hotkey`); until you do, no global hotkey is bound.
Position (default `top`), autohide, screen, and size are configurable. On Linux
the in-app Toggle Quick Terminal action opens a regular window in 1.0.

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
live light/dark switching and custom Ghostty themes. 350 themes are bundled, and
the picker can show additional installed Ghostty theme files.

---

## Signing, privacy, and security

### Are macOS builds signed and notarized?

Yes for official release builds. The code-signing policy is:

- **Official releases:** Developer ID Application signed, hardened runtime,
  notarized with Apple's `notarytool`, and stapled. Homebrew casks are published
  only for notarized releases.
- **Development / pre-notarization builds:** ad-hoc signed and clearly marked. If
  you install one of those from a browser, click **Done**, then approve it in
  **System Settings → Privacy & Security → Open Anyway** once.

The $99/year Apple Developer Program membership and release infrastructure are
funded through sponsorships. Check the release page or
<https://bloodtty.org/download> to confirm the signing status of a specific
build.

### Is there a Homebrew cask, AppImage, Flatpak, RPM, or AUR package?

Yes, these are part of the 1.0 distribution:

- **macOS Homebrew cask:** `brew install --cask zaghloulme/tap/bloodtty`
  (published for notarized releases).
- **Linux apt repository:** signed repository with published keyring; commands
  are in the [release notes](release-notes-v1.0.md#linux) and at
  <https://bloodtty.org/download>.
- **Linux AppImage:** `Bloodtty-1.0.0-linux-x86_64.AppImage`, with checksums and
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
for updates by default on macOS against the official signed Sparkle-compatible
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
- **macOS updates:** a Sparkle 2-compatible EdDSA-signed appcast; the public key is in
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

Packaging scripts live in `scripts/`: `package-mac-release.sh --version 1.0.0`
(macOS universal DMG/ZIP), `package-linux.sh --version 1.0.0` (Linux `.deb` and
tarball), and `package-mac.sh` for development bundles. The embedding package
builds with `blood build embed --emit staticlib --emit-header embed/bloodtty_embed.h -o libbloodtty_embed.a`
(use `--emit cdylib` for a shared library). See the repository README for build
dependencies and `CONTRIBUTING.md`.

### Does Bloodtty update itself?

It can check on macOS and shows the up-to-date status or opens the signed
release download when a newer build is available in the EdDSA-signed
Sparkle 2-compatible appcast. Linux installs update through apt, Flatpak,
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
