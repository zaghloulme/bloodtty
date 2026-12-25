# Bloodtty 1.0.2 — Press Kit

Everything needed to write about Bloodtty v1.0.2. All claims come from the
repository, its documentation, or clearly labeled local test data.
Last updated: December 25, 2026.

**Quick links**

- Website: <https://bloodtty.org> (headline: "A terminal with a pulse.")
- Download: <https://bloodtty.org/download>
- Docs: <https://bloodtty.org/docs>
- Source: <https://github.com/zaghloulme/bloodtty>
- Releases: <https://github.com/zaghloulme/bloodtty/releases>
- 1.0.2 notes: <https://github.com/zaghloulme/bloodtty/releases/tag/v1.0.2>
- Discussions: <https://github.com/zaghloulme/bloodtty/discussions>
- Press contact: [ADD EMAIL OR CONTACT HANDLE BEFORE PUBLISHING]

---

## Boilerplate

### One line

Bloodtty is a fast, native, GPU-accelerated terminal emulator for macOS and Linux,
written in Blood.

### Short (about 45 words)

Bloodtty is a native, GPU-accelerated terminal emulator for macOS and Linux,
written in Blood. It combines tabs and splits, compatible configuration
and themes, modern terminal protocols, shell integration, and an embeddable
terminal core with native AppKit/Metal and Wayland/X11 interfaces. MIT licensed;
no analytics, telemetry, or crash reporting.

### Long (about 140 words)

Bloodtty is a fast, native, GPU-accelerated terminal emulator for macOS and Linux,
written in Blood. On macOS it is an AppKit + Metal app with native menus,
vibrancy/glass, IME, accessibility, notifications, Quick Terminal, AppleScript
automation (usable from Shortcuts), Quick Look, window restore, Secure Keyboard
Entry, and Sparkle 2 automatic updates via an EdDSA-signed appcast
(opt-out in Settings). On Linux it is a Wayland/X11 client on
wgpu/Vulkan with custom titlebar/tabs, D-Bus notifications, AT-SPI2
accessibility, xdg-open/reveal, text input, Wayland layer-shell Quick Terminal
and X11/portal global hotkeys, and fractional scaling. Both
share tabs and splits, shell integration for zsh, bash, fish, Nushell, and Elvish,
211 recognized config options, 350 bundled themes plus theme files,
88 actions, Kitty graphics and keyboard protocols, OSC 52 clipboard
policy, OSC 8 hyperlinks, a `+ssh` terminfo wrapper, headless PNG screenshots,
and an embeddable terminal core with a C ABI. Bloodtty is MIT licensed, with no
analytics, telemetry, or crash reporting. Version 1.0.2 supports macOS 15+ and
Linux x86_64; Windows is not supported.

---

## Founder note (placeholder)

> **PLACEHOLDER — Zaghloul (@zaghloulme) to write or approve before publication.**
> Suggested length: 120–180 words. Keep it direct and technical. Cover: why another
> terminal, why Blood, what 1.0 includes, what is still missing, and what comes
> next. The draft below is an outline, not final copy.

> "I built Bloodtty because I wanted a terminal that felt native on macOS and Linux
> without giving up the configurability that makes Bloodtty appealing. Bloodtty is
> written in Blood and built on its VT, PTY, and UI stack.
>
> Version 1.0 focuses on the things I use every day: tabs and splits, shell
> integration across common shells, themes and configuration that follow the upstream
> conventions, and a CLI that is useful in scripts. It ships as a real macOS app
> and a real Linux app from the same codebase, plus an embeddable terminal core
> and C ABI for other applications. It is an independent project, MIT licensed,
> with no analytics or telemetry.
>
> What is not finished: Windows is not supported in 1.0. Wayland Quick Terminal
> requires layer-shell and an XDG Desktop Portal GlobalShortcuts provider for
> global hotkeys; compositors without them fall back to xdg-shell and the in-app
> Toggle Quick Terminal action. A few host-specific features are recognized in
> config but not applied.
>
> If you try it, I'd like to hear what works, what breaks, and which Linux
> compositor or driver you are on.
>
> — Zaghloul (@zaghloulme), creator of Bloodtty"

---

## Key facts

| Item | Detail |
| --- | --- |
| Product | Bloodtty |
| Version | 1.0.2 |
| Release date | December 25, 2026 |
| Tagline | A fast, native, GPU-accelerated terminal emulator written in Blood. |
| Platforms | macOS 15 or later (universal: Apple Silicon + Intel); Linux x86_64 with Wayland or X11 and a Vulkan driver. **Windows is not supported in 1.0.2.** |
| Written in | Blood (toolchain 0.0.21 pinned in `workspace.blood`) |
| License | MIT, Copyright (c) 2026 Zaghloul |
| Website / Docs | <https://bloodtty.org> · <https://bloodtty.org/docs> |
| GitHub repository | <https://github.com/zaghloulme/bloodtty> |
| Maintainer | Zaghloul ([@zaghloulme](https://github.com/zaghloulme)) |
| Price | Free and open source; no paid tier, no feature gating. |
| Privacy | No analytics, telemetry, or crash reporting. Update checks are on by default against official release feeds (Sparkle appcast on macOS; apt/Flatpak/AppImage metadata on Linux) and can be turned off in Settings. |
| macOS signing | Official release builds are Developer ID signed, hardened-runtime, notarized with `notarytool`, and stapled. Local development builds are ad-hoc signed and need the standard **Open Anyway** approval. Homebrew casks are published only for notarized releases. |
| Updates | macOS: Sparkle 2 automatic updates with an EdDSA-signed appcast (`bloodtty.org/appcast.xml`). Linux: apt, Flatpak, AppImage metadata, and package managers. Update checks can be disabled in Settings. |
| macOS install | DMG/ZIP, install script, Homebrew cask (`brew install --cask zaghloulme/tap/bloodtty`). |
| Linux install | Signed apt repository, install script, AppImage, Flatpak (Flathub), signed RPM repository / COPR, AUR (`bloodtty`). |
| Linux signing | Packages are signed with the Bloodtty archive GPG key: apt `InRelease`/`Release.gpg` metadata, RPM repository metadata, Flatpak OSTree commits, and AppImage SHA-256/AppImageUpdate metadata. |
| Relationship | Independent project built on Blood. |

---

## What's in 1.0.2

Bloodtty 1.0.2 is the current stable release and follows the 1.0.1 performance
update and 1.0.0 launch release (December 24, 2026). It is a native macOS app and
Linux app from the same codebase, backed by an embeddable terminal core. Windows
is not supported in 1.0.2; there are no Windows downloads, packages, or installers.

- **Linux performance:** software Vulkan (lavapipe/llvmpipe) automatically
  switches to a lightweight reduced-effects 30 fps renderer; hardware Vulkan keeps
  full quality. Added a HarfBuzz shaping cache, high-performance adapter
  preference, and the removal of blocking `gsettings`/`gdbus` theme probes.
- **Wayland Quick Terminal:** `zwlr_layer_shell_v1` drop-down with xdg-shell
  fallback and XDG Desktop Portal GlobalShortcuts for global hotkeys; X11 uses
  `quick_terminal_hotkey` and the Toggle Quick Terminal action remains available.
- **Linux accessibility:** AT-SPI2 over D-Bus (roles, states, actions, text,
  focus, announcements and cache registration for Orca and other screen readers).
- **macOS release:** Developer ID signed, hardened-runtime, notarized and
  stapled DMG/ZIP with embedded Sparkle 2 automatic updates and a Homebrew cask.

### Configuration compatibility at a glance

| Area | Bloodtty 1.0.2 |
| --- | --- |
| Config keys | 211 config options accepted, validated, imported, and hot-reloaded; comment-preserving Settings editor; native `snake_case` and hyphenated keys |
| Themes | 350 bundled themes plus compatible theme files; live light/dark switching; custom themes |
| Actions and keybindings | 88 compatible actions; default macOS and Linux keymaps; command palette; `+list-actions`, `+list-keybinds` |
| Shell integration | zsh, bash, fish, Nushell, and Elvish: CWD tracking, prompt marking and jumping, resize-safe prompts, new splits in the current directory |
| Terminal protocols | Truecolor, styled underlines, Kitty graphics, Kitty keyboard protocol, DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard policy, host color-scheme notifications, Unicode grapheme handling |
| Introspection CLI | `+explain-config`, `+validate-config`, `+show-config`, `+list-themes`, `+list-fonts`, `+show-face`, `+ssh`, `+ssh-cache` |

### Features

**Performance and native rendering**

- Metal on macOS and wgpu/Vulkan on Linux. No Electron, no bundled browser
  runtime, no web view.
- Multithreaded PTY workers, synchronized rendering, and idle-efficient frame
  pacing that sleeps until input or PTY output arrives.
- Platform text stacks: CoreText/AppKit on macOS; FreeType, HarfBuzz, and
  Fontconfig on Linux. Bloodtty does not bundle fonts.
- Headless PNG screenshots and deterministic demo modes for visual checks in CI.

**Native macOS**

- AppKit + Metal app bundle, universal for Apple Silicon and Intel; macOS 15+.
- Native menus and keyboard conventions, vibrancy/glass, background opacity, and
  unfocused split opacity.
- Native IME, accessibility, and notifications.
- Quick Terminal: a drop-down terminal with configurable position, size, screen,
  autohide, and global hotkey.
- AppleScript automation (usable from Shortcuts), Quick Look preview, window state
  restore, and Secure Keyboard Entry with automatic secure input.
- File and URL opening, including revealing local files in Finder.
- Sparkle 2 automatic updates with an EdDSA-signed appcast, opt-out in Settings.

**Native Linux (Wayland and X11)**

- Native Wayland and X11 clients rendered through wgpu/Vulkan, with
  FreeType/HarfBuzz/Fontconfig for text.
- Custom titlebar and tabs, xdg-open and reveal, D-Bus notifications, native
  AT-SPI2 accessibility, text input, and fractional scaling.
- Quick Terminal: Wayland uses `zwlr_layer_shell_v1` and XDG Desktop Portal
  GlobalShortcuts where available; X11 supports `quick_terminal_hotkey`. The
  Toggle Quick Terminal action remains available as a fallback.
  Compositor transparency depends on the compositor.
- Official builds are x86_64 and bundle the official wgpu-native v29.0.1.1
  `libwgpu_native.so`.
- Runtime requirements: a working Vulkan driver (for example
  `mesa-vulkan-drivers` for Intel/AMD integrated graphics or software Vulkan)
  and the desktop libraries declared by the packages (`libwayland-client0`,
  `libxkbcommon0`, `libxcb1`, `libfontconfig1`, `libfreetype6`,
  `libharfbuzz0b`, `libdbus-1-3`, `libvulkan1`; see each package for its exact
  dependency list).

**App windows, tabs, and splits**

- Multiple windows and tabs, horizontal and vertical splits, pane resize, zoom,
  and equalize.
- Drag tab reordering, rename and color tabs, prompt titles, and a right-click
  context menu for panes and tabs.
- Active-pane border and focused-split contrast.
- Default macOS shortcuts include Cmd+T (new tab), Cmd+D (split right), and
  Cmd+Shift+D (split down); Cmd+F opens find and Cmd+Shift+P opens the command
  palette. On Linux, defaults use Ctrl+Shift shortcuts such as Ctrl+Shift+T (new
  tab), Ctrl+Shift+O / Ctrl+Shift+E (splits), Ctrl+Shift+F (find),
  Ctrl+Shift+P (command palette), and Ctrl+, (settings). All are configurable.

**Shell integration**

- zsh, bash, fish, Nushell, and Elvish on macOS and Linux.
- CWD tracking (OSC 7 / 9;9), OSC 133 prompt marking and jumping, resize-safe
  prompts, and new splits that open in the current directory.
- Hooks are staged automatically for detected interactive shells; no manual shell
  setup is required for detected shells.

**Themes, configuration, and customization**

- TOML configuration at `$XDG_CONFIG_HOME/bloodtty/config.toml`,
  `~/.config/bloodtty/config.toml`, or a custom path passed with `--config`.
- Native `snake_case` keys and compatible hyphenated keys are both accepted.
- 350 bundled themes plus theme files, custom themes, live light/dark
  switching, and `--light` / `--dark` overrides for one launch.
- 211 config options accepted, validated, imported, and hot-reloaded; the
  Settings dialog edits the same file while preserving comments.
- Fonts, ligatures, and OpenType features; padding, cursor, scrollback,
  keybindings, and window decorations.
- Command palette with shortcuts, theme browser, and inspector drawer.
- Some host-specific features (custom shaders, background images,
  AppleScript automation on non-macOS, GTK-specific settings) are recognized in
  config but not applied.

**Modern terminal protocols**

- ANSI/ECMA-48/xterm-compatible VT emulation with truecolor, styled underlines
  (single, double, curly, dotted, dashed), scrollback, search, reflow, and
  mouse reporting including tmux-compatible modes.
- Kitty graphics protocol and Kitty keyboard protocol.
- DEC 2026 synchronized output handling, OSC 8 hyperlinks, OSC 52 clipboard
  read/write with configurable policy, and host color-scheme notifications.
- Unicode grapheme handling, emoji, CJK, and cursor shapes.

**Security and usability**

- Safe-paste confirmation and password-prompt detection.
- macOS Secure Keyboard Entry and automatic secure input.
- Configurable clipboard write/read policies and OSC 52 handling.
- Accessible UI on both platforms (VoiceOver on macOS, AT-SPI2 on Linux).
- No analytics, telemetry, or crash reporting. Update checks contact only the
  official release feeds and can be disabled in Settings.
- Release artifacts are built in public CI from tagged commits; macOS release
  builds are Developer ID signed, hardened-runtime, notarized and stapled, and
  Linux packages use signed repository metadata and `SHA256SUMS.txt`.
- Private vulnerability reporting through GitHub Security Advisories.

**Quick Terminal**

- On macOS: a drop-down terminal with configurable position, size, screen,
  autohide, and global hotkey.
- On Linux Wayland: a `zwlr_layer_shell_v1` drop-down (anchored top, full-width
  when spanning the output) and XDG Desktop Portal GlobalShortcuts where
  available; fallback is an xdg-shell window plus the in-app action.
- On Linux X11: `quick_terminal_hotkey` registers a system-wide XGrabKey hotkey;
  the Toggle Quick Terminal action is also available.

**SSH workflow**

- `bloodtty +ssh -- host` wraps the system `ssh` client with an
  `xterm-bloodtty` terminfo entry, `Ms` clipboard support, environment
  forwarding, optional persistent mux, and a destination cache managed with
  `+ssh-cache`.
- The multiplexing layer is POSIX-only (macOS and Linux). It uses the system
  `ssh` and its configuration.

**CLI and automation**

- Info commands: `+help`, `+version`, `+list-themes`, `+list-keybinds`,
  `+list-actions`, `+list-fonts`, `+list-colors`, `+show-config`,
  `+validate-config`, `+explain-config`, `+show-face`, `+edit-config`, `+ssh`,
  and `+ssh-cache`.
- Headless PNG screenshots: `bloodtty --demo --headless-mode <mode> --screenshot out.png`,
  where `<mode>` is `terminal`, `settings`, `palette`, or `splits`. Used by CI
  smoke tests and the screenshots in this kit.
- Launch options include `--dir`, `--cmd`, `--config`, `--font-size`, `--title`,
  `--cols`, `--rows`, `--light`/`--dark`, and `-e`.
- Remote sessions: `--ws ws://…` attaches to a remote `/api/pty` WebSocket URL,
  with explicit `--allow-insecure` and `--allow-private-ips` opt-ins.

**Embeddable core (`embed/`)**

- `bloodtty.embed` is a headless VT500/xterm terminal engine with a pure-Blood
  API, an optional local PTY `Session` wrapper, and a C ABI library. It depends
  only on `vt`, the locked `pty` package, and `std`; it does not pull in the
  desktop UI, renderer, GPU stack, or config parser.
- The pure-Blood API includes terminal feed/resize/snapshot/text accessors,
  themes and custom palettes, key/mouse/paste encoding, clipboard event hooks,
  and scrollback configuration.
- The C ABI (`bt_embed_version`, `bt_embed_abi_version`, `bt_terminal_new`,
  `bt_terminal_feed`, `bt_terminal_resize`, text/VT dump and query functions,
  `bt_terminal_free`) can be built as a static or shared library with a
  generated header. The C surface is intentionally small; themes, custom
  scrollback, input encoding, clipboard extraction, and PTY spawning live in the
  pure-Blood API.
- For a rendered terminal pane inside a Blood UI, `pkg/ui/terminal` remains the
  widget library; `embed/` is the headless core/session/C ABI surface.

---

## Measured highlights (internal reference)

> **Internal reference only — not a public marketing claim.** These numbers come
> from the repository's local benchmark artifact (`target/bench/latest.json`,
> run 2026-12-23) and compare a **pre-1.0 Bloodtty development build (0.1.0)**
> against a **reference terminal build 1.4.0** on one **Apple M5, 10 cores, 16 GB, macOS 27.2.1**
> machine. It is a single-host synthetic harness, not an independently audited
> benchmark. Re-run it on the final 1.0.2 artifacts before citing numbers in
> coverage; label the host, date, versions, and test conditions if you do.

| Measurement (local, 2026-12-23) | Bloodtty 0.1.0 dev | Reference terminal 1.4.0 |
| --- | ---: | ---: |
| App bundle, apparent size | 4.6 MiB | 64.2 MiB |
| CLI cold start (`+version`, median) | 1.6 ms | 11.8 ms |
| GUI direct launch, first content mark (median) | 20.3 ms | 150.2 ms |
| Idle GUI resident memory (median, after 3 s settle) | 77.8 MiB | 115.4 MiB |
| Synthetic PTY throughput (plain, ANSI, UTF-8, scrollback) | 171–201 MiB/s | 125–169 MiB/s |

Notes: the local harness skipped its standalone VT script because the single-file
Blood script could not resolve the `vt` package, and skipped multi-pane
automation because the installed CLIs do not expose that path. Treat throughput
and launch figures as directional. For press use, the safe unqualified claims
are structural: native executables, Metal/wgpu rendering, multithreaded PTY
workers, synchronized rendering, and a small on-disk footprint.

---

## Brand assets

All files are copied into [`press/brand/`](brand/) for easy download. Originals
live in [`assets/logo/`](../assets/logo/).

| File | Format | Size | Use |
| --- | --- | --- | --- |
| [`bloodtty-icon-rounded.png`](brand/bloodtty-icon-rounded.png) / [`.svg`](brand/bloodtty-icon-rounded.svg) | PNG / SVG | 1024×1024 | App icon on rounded dark tile; social avatars, app lists |
| [`bloodtty-icon.png`](brand/bloodtty-icon.png) / [`.svg`](brand/bloodtty-icon.svg) | PNG / SVG | 1024×1024 | Full-bleed app icon tile |
| [`bloodtty-mark.png`](brand/bloodtty-mark.png) / [`.svg`](brand/bloodtty-mark.svg) | PNG / SVG | 512×512 PNG; 1024 viewBox SVG | Droplet + `>_` prompt mark, transparent background; small placements |
| [`bloodtty-wordmark.png`](brand/bloodtty-wordmark.png) / [`.svg`](brand/bloodtty-wordmark.svg) | PNG / SVG | 1320×280 | Horizontal wordmark with icon on dark gradient; headers, end cards |
| [`bloodtty-social.png`](brand/bloodtty-social.png) / [`.svg`](brand/bloodtty-social.svg) | PNG / SVG | 1280×640 | Open Graph / social card: icon, wordmark, and tagline |

### Brand palette

| Token | Value | Notes |
| --- | --- | --- |
| Blood Red (accent) | `#ff5666` | "blood" in the wordmark, links, primary accent |
| Droplet gradient | `#ff7d88` → `#ff485b` → `#de2541` → `#9c0e28` | Top-left to bottom-right highlight on the drop |
| Prompt cream | `#fff6ee` | The `>_` prompt glyph inside the droplet |
| Ink | `#eef0f5` | "tty" in the wordmark, primary text on dark |
| Secondary text | `#aab1c2` | Tagline and supporting copy on dark |
| Background gradient | `#1d2231` → `#10121a` → `#07080d` | Dark surfaces and social card backgrounds |
| Warm glow | `#741b29` at 42–52% opacity | Radial glow behind the icon on dark surfaces |

Suggested usage (not a legal license): keep clear space of at least one quarter
of the mark's height around the mark or icon; do not recolor, stretch, rotate, or
add effects; do not place the mark on low-contrast or busy backgrounds; use the
SVG files when possible. Minimum sizes: mark 24 px, wordmark 120 px wide. Use the
social card for link previews and post images.

Voice notes for headlines: the site uses **"A terminal with a pulse."** as its
headline and **"A fast, native, GPU-accelerated terminal emulator written in
Blood."** as its descriptor. The social card carries the shorter line "A fast,
native terminal emulator written in Blood." Keep copy direct; avoid hype words
and unverified speed claims.

Screenshot captures are 2× PNGs at 1720×1112 from Bloodtty's headless demo mode.

---

## Screenshots

| File | What it shows | Suggested alt text |
| --- | --- | --- |
| [`screenshots/demo.png`](screenshots/demo.png) | Bloodtty `--demo` on Blood Dark: truecolor gradient, ANSI 16 swatches, bold/italic/dim/strike/reverse styles, single/double/curly/dotted/dashed underlines, sparkline, Powerline segments, Japanese/Chinese/Korean text, emoji and flags, links, a Blood code sample, and a shortcut hint line. | Bloodtty terminal window showing colorful text styles, Unicode, links, and code. |
| [`screenshots/splits.png`](screenshots/splits.png) | A three-pane layout across two tabs ("Bloodtty Demo", "logs"): one full-height left pane and two stacked right panes, with the focused pane outlined in blue, scrollbars, and the tab bar. | Bloodtty window split into three terminal panes with two tabs. |
| [`screenshots/settings.png`](screenshots/settings.png) | Settings modal (captured on 1.0.0), Appearance section: sidebar (Appearance, Typography, Terminal, Behavior, Keybindings, Reveal Config, Reload), theme cards (Blood Dark, Blood Light, Catppuccin Mocha, Catppuccin Latte, Tokyo Night, Rose Pine, Gruvbox Dark/Light, Dracula), Background opacity, Glass blur, and Inactive pane opacity controls. Theme counts shown in the UI reflect local theme files on the capture machine. | Bloodtty settings window on the Appearance tab with a theme picker and opacity controls. |
| [`screenshots/command-palette.png`](screenshots/command-palette.png) | Command palette over the demo session with search field, Tabs and Panes results (New Tab, Close Tab, Next/Previous Tab, Move Tab Left/Right, Split Right, Split Down), shortcut keycaps, and footer hints. | Bloodtty command palette listing tab and pane commands with keyboard shortcuts. |

All four screenshots are 1720×1112 PNGs in [`press/screenshots/`](screenshots/).
Attribution: "Screenshot courtesy of Bloodtty." Do not alter the UI in the
screenshots.

---

## Coverage angles

- **A terminal written in Blood, with an embedding core:** a desktop app built on
  Blood and its VT/PTY/UI stack, plus a headless `bloodtty.embed` terminal engine
  and C ABI (`embed/`) for putting the same VT core inside other applications.
- **Configurable, portable config:** 211 config keys, themes, 88
  actions, and default keymaps, implemented on a different stack.
- **Native on both platforms:** AppKit/Metal on macOS with AppleScript automation,
  Quick Look, Secure Keyboard Entry, Quick Terminal, and signed-appcast update
  checks; Wayland/X11 + wgpu/Vulkan on Linux with D-Bus notifications, text
  input, and custom titlebar/tabs.
- **Complete distribution and update story:** notarized macOS DMG/ZIP, Homebrew
  cask, Sparkle 2 EdDSA-signed appcast; signed apt repository, AppImage, Flatpak
  (Flathub), RPM/COPR, and AUR on Linux.
- **Indie and open:** MIT licensed, no analytics/telemetry/crash reporting,
  update checks on by default and opt-out in Settings.

---

## Contact and links

| Purpose | Link |
| --- | --- |
| Website | <https://bloodtty.org> |
| Download | <https://bloodtty.org/download> |
| Documentation | <https://bloodtty.org/docs> |
| GitHub / issues / discussions | <https://github.com/zaghloulme/bloodtty> · <https://github.com/zaghloulme/bloodtty/issues> · <https://github.com/zaghloulme/bloodtty/discussions> |
| Releases / checksums | <https://github.com/zaghloulme/bloodtty/releases> |
| Security reports | <https://github.com/zaghloulme/bloodtty/security/advisories/new> |
| Privacy policy | <https://github.com/zaghloulme/bloodtty/blob/main/PRIVACY.md> |
| Code signing policy | <https://github.com/zaghloulme/bloodtty/blob/main/CODE_SIGNING.md> · <https://bloodtty.org/code-signing> |
| Embedding docs | <https://bloodtty.org/docs/embedding/> · <https://github.com/zaghloulme/bloodtty/tree/main/embed> |
| Maintainer | Zaghloul, [@zaghloulme](https://github.com/zaghloulme) |
| Press email | [ADD BEFORE PUBLISHING] |
| Social accounts | [ADD HANDLES BEFORE PUBLISHING] |

Bloodtty is an independent project built on
[Blood](https://github.com/anomalyco/blood). Third-party licenses and notices are in
[`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and `licenses/`.
