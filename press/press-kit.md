# Bloodtty 1.0.0 — Press Kit

Everything needed to write about Bloodtty v1.0.0. All claims below come from the
repository or from measured, clearly labeled local test data. Last updated:
December 2026.

**Quick links**

- Website: <https://bloodtty.org>
- Source: <https://github.com/zaghloulme/bloodtty>
- Releases: <https://github.com/zaghloulme/bloodtty/releases>
- Sponsors: <https://github.com/sponsors/zaghloulme>
- Press contact: [ADD EMAIL OR CONTACT HANDLE BEFORE PUBLISHING]

---

## Boilerplate

### One line

Bloodtty is a fast, native, GPU-accelerated terminal emulator for macOS and Linux,
written in Blood.

### Short (about 35 words)

Bloodtty is a GPU-accelerated terminal emulator for macOS and Linux with native
AppKit/Metal and Wayland/X11 interfaces. It offers tabs, split panes, shell
integration, a command palette, Ghostty-compatible configuration and themes, and
SSH terminfo integration. Written in Blood; MIT licensed; no telemetry.

### Long (about 115 words)

Bloodtty is a fast, native, GPU-accelerated terminal emulator for macOS and Linux.
It pairs a Ghostty-compatible terminal core with platform-native interfaces:
AppKit and Metal on macOS, including vibrancy, glass, IME, accessibility,
notifications, and a global quick-terminal hotkey; and a Wayland/X11 client built
on wgpu and Vulkan on Linux. Bloodtty includes tabs and resizable splits, shell
integration for zsh, bash, and fish, a command palette, a settings editor, an
inspector drawer, 42 built-in themes plus Ghostty theme files, Kitty graphics,
OSC 52 clipboard controls, and a `+ssh` terminfo wrapper. It is written in Blood,
distributed under the MIT License, collects no telemetry, and is built in public
CI from tagged source. Version 1.0.0 supports macOS 15+ and Linux x86_64; Windows
is not supported in this release.

---

## Founder note (placeholder)

> **PLACEHOLDER — Zaghloul (@zaghloulme) to write or approve before publication.**
> Suggested length: 120–180 words. Keep it direct and technical. Cover: why another
> terminal, why Blood, what 1.0 includes, what is still missing, and what comes
> next. The draft below is an outline, not final copy.

> "I built Bloodtty because I wanted a terminal that felt native on macOS and Linux
> without giving up the configurability that makes Ghostty appealing. Bloodtty is
> written in Blood and built on its VT, PTY, and UI stack.
>
> Version 1.0 focuses on the things I use every day: tabs and splits, shell
> integration, themes and configuration that follow Ghostty's conventions, and a
> CLI that is useful in scripts. It is an independent project, not a Ghostty fork,
> and it is MIT licensed with no telemetry.
>
> Two things are deliberately honest. macOS builds are ad-hoc signed and not
> notarized yet; the install script verifies SHA-256 and avoids the Gatekeeper
> prompt, and sponsorship will fund the $99/year Apple Developer Program fee.
> Windows is not supported in 1.0.
>
> If you try it, I'd like to hear what works, what breaks, and which Linux
> compositor or driver you are on.
>
> — Zaghloul (@zaghloulme), creator of Bloodtty"

---

## Key facts

| Item | Detail |
| --- | --- |
| Product | Bloodtty 1.0.0 |
| Tagline | A fast, native terminal emulator written in Blood. |
| Platforms | macOS 15 or later (universal: Apple Silicon + Intel); Linux x86_64 with Wayland or X11 and a Vulkan driver. **Windows is not supported in 1.0.0.** |
| Written in | Blood (toolchain 0.0.21 pinned in `workspace.blood`) |
| License | MIT, Copyright (c) 2026 Zaghloul |
| Website | <https://bloodtty.org> |
| Repository | <https://github.com/zaghloulme/bloodtty> |
| Maintainer | Zaghloul ([@zaghloulme](https://github.com/zaghloulme)) |
| Price | Free and open source; no paid tier, no feature gating. Optional [GitHub Sponsors](https://github.com/sponsors/zaghloulme). |
| Telemetry | None. No analytics, telemetry, crash reporting, or update checks. |
| Signing | macOS builds are ad-hoc signed and not notarized. Linux packages are built in public CI from tagged source and covered by `SHA256SUMS.txt`. |
| Available packages | macOS DMG/ZIP and install script; Linux `.deb`, `.tar.gz`, and install script. Homebrew cask, AppImage, Flatpak, RPM, and AUR packages are **not** available in 1.0.0. |
| Funding goal | $99/year Apple Developer Program membership for macOS signing and notarization. |
| Relationship | Independent project built on Blood and inspired by Ghostty. Not affiliated with or endorsed by Ghostty or Anomaly. |

---

## What's in 1.0.0

Bloodtty 1.0.0 is the first stable release. It ships as a native app and CLI for
macOS and Linux, with the same core terminal features and configuration model on
both platforms. Pre-1.0 Windows work is not part of 1.0.0: there are no Windows
downloads, packages, or support.

### Ghostty compatibility at a glance

| Area | Bloodtty 1.0.0 |
| --- | --- |
| Config keys | 211 Ghostty config keys recognized, validated, imported, and round-tripped |
| Themes | 42 built-in themes, plus Ghostty theme files and `light:NAME,dark:NAME` selection |
| Actions and keybindings | 88 Ghostty actions and default macOS keybindings; `+list-actions`, `+list-keybinds` |
| Shell integration | OSC 133 prompt marks and OSC 7 / 9;9 working-directory tracking; zsh, bash, and fish on macOS and Linux |
| Terminal protocols | Truecolor, styled underlines, Kitty graphics, OSC 52 clipboard policy, OSC 8 and file links, mouse reporting including tmux-compatible modes |
| Introspection CLI | `+explain-config`, `+validate-config`, `+show-config`, `+list-themes`, `+list-fonts`, `+show-face`, `+ssh`, `+ssh-cache` |

### Features

**Performance and native rendering**

- Native executables on both platforms: AppKit + Metal on macOS, Wayland/X11 +
  wgpu/Vulkan on Linux. No Electron, no bundled browser runtime.
- Platform text stacks: CoreText/AppKit on macOS; FreeType, HarfBuzz, and
  Fontconfig on Linux. Bloodtty does not bundle fonts.
- GPU-accelerated rendering with a compact app footprint. See
  [Measured highlights](#measured-highlights-internal-reference) for local test
  data.

**Native macOS**

- AppKit + Metal app bundle, universal for Apple Silicon and Intel.
- Native vibrancy and glass, background opacity, and unfocused split opacity.
- Native IME, accessibility, and desktop notifications (OSC 99).
- Link handling that opens URLs in the default browser and reveals local file
  links in Finder.
- Global quick-terminal hotkey with a drop-down window.

**Native Linux (Wayland and X11)**

- Native Wayland and X11 clients rendered through wgpu/Vulkan, using
  FreeType/HarfBuzz/Fontconfig for text.
- Tabs, resizable splits, tab drag-reordering, right-click context menu, settings
  modal, command palette, and inspector drawer.
- Shell integration for zsh, bash, and fish; OSC 52 clipboard policy; Kitty
  graphics; `+ssh` terminfo wrapper.
- Linux builds bundle the official wgpu-native v29.0.1.1 `libwgpu_native.so`.

**Tabs and split panes**

- Split panes right, left, up, or down; per-pane shells; draggable tab
  reordering.
- Active-pane border and focused-split contrast make it clear where input goes.
- Home-based sessions by default: new tabs, splits, and windows start in `~`
  (`tab_inherit_cwd`, `split_inherit_cwd`, and `window_inherit_cwd` default to
  `false`).
- Default macOS shortcuts include Cmd+T (new tab), Cmd+D (split right), and
  Cmd+Shift+D (split down); Cmd+F opens find and Cmd+Shift+P opens the command
  palette. On Linux, defaults use Ctrl+Shift shortcuts such as Ctrl+Shift+T (new
  tab), Ctrl+Shift+O / Ctrl+Shift+E (splits), Ctrl+Shift+F (find), and
  Ctrl+Shift+P (command palette). All are configurable.

**Shell integration**

- OSC 133 prompt marks for jumping between prompts, plus OSC 7 / 9;9 working
  directory tracking for new tabs and splits.
- Supported shells on macOS and Linux: zsh, bash, and fish. Enabled by default
  with automatic detection.

**Themes, configuration, and customization**

- TOML configuration at `$XDG_CONFIG_HOME/bloodtty/config.toml`,
  `~/.config/bloodtty/config.toml`, or a custom path passed with `--config`.
- Both native `snake_case` keys and Ghostty-style hyphenated keys are accepted.
- 42 built-in themes plus Ghostty theme files, including light/dark pairs.
- Live external reload, comment-preserving settings editor, import of Ghostty
  config, and `--option=value` overrides for single launches.
- Command palette and settings modal in the app; theme browser with live preview.
- `--light` and `--dark` flags override the configured theme for one launch.

**Modern terminal protocols**

- ANSI/ECMA-48/xterm-compatible VT emulation with truecolor, styled underlines
  (single, double, curly, dotted, dashed), Unicode and emoji, scrollback, search,
  and reflow.
- Kitty graphics protocol, including local file, temporary-file, and shared-memory
  transfers on macOS and Linux.
- OSC 52 clipboard read/write with configurable policy; safe-paste overlay;
  OSC 8 and file link handling; mouse reporting including tmux-compatible modes.
- DEC 2026 synchronized-output handling and cursor shapes (block, underline,
  bar; visible/hidden and blink states).

**Security and privacy**

- No analytics, telemetry, crash reporting, or update checks.
- Network connections are made only when you explicitly use a remote feature
  (`--ws` or `+ssh`) or run a command that uses the network.
- Config, scrollback, clipboard contents, and themes stay on the machine. There
  is no Bloodtty cloud service.
- Release artifacts are produced only by CI from tagged commits, with
  `SHA256SUMS.txt` published for every release.
- Private vulnerability reporting is available through GitHub Security Advisories.

**Quick terminal (macOS)**

- A global hotkey toggles a drop-down terminal over the current space.
- Configurable position (default `top`), autohide (default on), target screen,
  and size. The hotkey is unset by default until configured with
  `quick_terminal_hotkey` (or `quick-terminal-hotkey`).

**SSH workflow**

- `bloodtty +ssh -- host` wraps the system `ssh` client with an
  `xterm-bloodtty` terminfo entry, `Ms` clipboard support, remote environment
  forwarding, optional mux persistence, and a destination cache managed with
  `+ssh-cache`.
- Works on macOS and Linux. It uses the system `ssh` and its configuration.

**CLI and automation**

- Info commands: `+version`, `+help`, `+list-themes`, `+list-keybinds`,
  `+list-actions`, `+list-fonts`, `+list-colors`, `+show-config`,
  `+validate-config`, `+explain-config`, `+show-face`, `+edit-config`, `+ssh`,
  and `+ssh-cache`.
- Headless PNG screenshots: `bloodtty --demo --headless-mode
  terminal|settings|palette|splits --screenshot out.png`. Used by CI smoke tests
  and the screenshots in this kit.
- Launch options include `--dir`, `--cmd`, `--config`, `--font-size`,
  `--title`, `--cols`, `--rows`, `--light`/`--dark`, and `-e`.
- Remote sessions: `--ws ws://…` attaches to a remote `/api/pty` WebSocket URL,
  with explicit `--allow-insecure` and `--allow-private-ips` opt-ins.

**Embeddable core and architecture**

- Platform-neutral `core/` package in Blood: CLI parsing, TOML and Ghostty
  config import, themes, keymaps, `+` commands, and the SSH wrapper.
- `pkg/ui/terminal` is an embeddable terminal pane widget library (functional
  pane state machine, pure renderer, local PTY and WebSocket transports) built on
  `pkg/vt`, `pkg/pty`, `pkg/ui`, and `pkg/http`. Bloodtty's app uses it directly.
- `pkg/ui/**` and `pkg/vt/**` are vendored from Blood v0.0.19 with local changes
  documented in `pkg/UPSTREAM.md`.
- Embedding today is source-level against the pinned Blood toolchain (0.0.21).
  There is no separately versioned stable embedding ABI or library package in
  1.0.0; see the [FAQ](faq.md#can-i-embed-bloodtty-or-its-terminal-widget).

---

## Measured highlights (internal reference)

> **Internal reference only — not a public marketing claim.** These numbers come
> from the repository's local benchmark artifact (`target/bench/latest.json`,
> run 2026-12-23) and compare a **Bloodtty 0.1.0 development build** against
> **Ghostty 1.4.0** on one **Apple M5, 10 cores, 16 GB, macOS 27.2.1** machine.
> It is a single-host synthetic harness, not an independently audited benchmark.
> Re-run it on the final 1.0.0 artifacts before citing numbers in coverage; label
> the host, date, versions, and test conditions if you do.

| Measurement (local, 2026-12-23) | Bloodtty 0.1.0 dev | Ghostty 1.4.0 |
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
are structural: native executables, no Electron/web runtime, GPU rendering, and a
small on-disk footprint.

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

Screenshot captures are 2× PNGs at 1720×1112 from Bloodtty's headless demo mode.

---

## Screenshots

| File | What it shows | Suggested alt text |
| --- | --- | --- |
| [`screenshots/demo.png`](screenshots/demo.png) | Bloodtty `--demo` on Blood Dark: truecolor gradient, ANSI 16 swatches, bold/italic/dim/strike/reverse styles, single/double/curly/dotted/dashed underlines, sparkline, Powerline segments, Japanese/Chinese/Korean text, emoji and flags, links, a Blood code sample, and a shortcut hint line. | Bloodtty terminal window showing colorful text styles, Unicode, links, and code. |
| [`screenshots/splits.png`](screenshots/splits.png) | A three-pane layout across two tabs ("Bloodtty Demo", "logs"): one full-height left pane and two stacked right panes, with the focused pane outlined in blue, scrollbars, and the tab bar. | Bloodtty window split into three terminal panes with two tabs. |
| [`screenshots/settings.png`](screenshots/settings.png) | Settings modal, Appearance section: sidebar (Appearance, Typography, Terminal, Behavior, Keybindings, Reveal Config, Reload), theme cards (Blood Dark, Blood Light, Catppuccin Mocha, Catppuccin Latte, Tokyo Night, Rose Pine, Gruvbox Dark/Light, Dracula), Background opacity, Glass blur, and Inactive pane opacity controls. Theme counts shown in the UI reflect local Ghostty theme files on the capture machine. | Bloodtty settings window on the Appearance tab with a theme picker and opacity controls. |
| [`screenshots/command-palette.png`](screenshots/command-palette.png) | Command palette over the demo session with search field, Tabs and Panes results (New Tab, Close Tab, Next/Previous Tab, Move Tab Left/Right, Split Right, Split Down), shortcut keycaps, and footer hints. | Bloodtty command palette listing tab and pane commands with keyboard shortcuts. |

All four screenshots are 1720×1112 PNGs in [`press/screenshots/`](screenshots/).
Attribution: "Screenshot courtesy of Bloodtty." Do not alter the UI in the
screenshots.

> Note: the current settings capture was taken from a 0.1.0 build and shows
> `0.1.0` in its sidebar. Retake it on 1.0.0 before shipping this kit.

---

## Coverage angles

- **A terminal written in Blood:** a new desktop app built on the Blood language
  and its VT, PTY, and UI stack.
- **Ghostty-compatible, not a Ghostty fork:** 211 config keys, themes, 88 actions,
  and default macOS keybindings, implemented on a different stack.
- **Native on two platforms:** AppKit/Metal on macOS; Wayland/X11 + wgpu/Vulkan
  on Linux, with the same tabs, splits, palette, and config model.
- **Indie, transparent funding:** MIT licensed, no telemetry, CI-only releases,
  and a $99/year Apple Developer Program goal standing between today's ad-hoc
  signing and notarized macOS builds.
- **Built for scripting:** `+` info commands, headless PNG screenshots, and
  `+ssh` terminfo forwarding.

---

## Contact and links

| Purpose | Link |
| --- | --- |
| Website | <https://bloodtty.org> |
| GitHub / issues | <https://github.com/zaghloulme/bloodtty> · <https://github.com/zaghloulme/bloodtty/issues> |
| Releases / checksums | <https://github.com/zaghloulme/bloodtty/releases> |
| Sponsor (GitHub Sponsors) | <https://github.com/sponsors/zaghloulme> |
| Security reports | <https://github.com/zaghloulme/bloodtty/security/advisories/new> |
| Privacy policy | <https://github.com/zaghloulme/bloodtty/blob/main/PRIVACY.md> |
| Code signing policy | <https://github.com/zaghloulme/bloodtty/blob/main/CODE_SIGNING.md> |
| Maintainer | Zaghloul, [@zaghloulme](https://github.com/zaghloulme) |
| Press email | [ADD BEFORE PUBLISHING] |
| Social accounts | [ADD HANDLES BEFORE PUBLISHING] |

Bloodtty is an independent project. It is built on
[Blood](https://github.com/anomalyco/blood) and inspired by
[Ghostty](https://github.com/ghostty-org/ghostty); it is not affiliated with or
endorsed by either project. Third-party licenses and notices are in
[`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and `licenses/`.
