# Bloodtty 1.0 — Social Launch Copy

Ready-to-post copy for the 1.0.0 launch. **Nothing here has been posted.** The
maintainer posts from personal accounts. Replace `[link]` with
<https://bloodtty.org> or the GitHub release URL, and attach the suggested asset
from [`brand/`](brand/) or [`screenshots/`](screenshots/).

Character counts are plain-text counts (X shortens links via t.co; X premium
limits are not assumed). Alt text for every image is in the
[alt text bank](#alt-text-bank).

**Assets to attach**

- Primary: [`brand/bloodtty-social.png`](brand/bloodtty-social.png) (1280×640)
- Feature shots: [`screenshots/splits.png`](screenshots/splits.png),
  [`screenshots/settings.png`](screenshots/settings.png),
  [`screenshots/command-palette.png`](screenshots/command-palette.png),
  [`screenshots/demo.png`](screenshots/demo.png)
- Video/GIF: see [`launch-storyboard.md`](launch-storyboard.md)

---

## X / Twitter thread

Attach `brand/bloodtty-social.png` to post 1 with the alt text from the bank.

**1/7**

> Bloodtty 1.0 is out: a fast, native terminal emulator for macOS and Linux, written in Blood. Tabs, splits, shell integration, Ghostty-compatible config and themes, and zero telemetry. MIT licensed. https://bloodtty.org

**2/7**

> Native on both platforms:
> - macOS: AppKit + Metal, vibrancy/glass, IME, accessibility, notifications, global quick-terminal hotkey
> - Linux: Wayland + X11 on wgpu/Vulkan, FreeType/HarfBuzz/Fontconfig
> No Electron, no web view.

**3/7**

> Ghostty users: 211 Ghostty config keys are recognized, validated, imported, and round-tripped. 42 built-in themes plus Ghostty theme files. 88 Ghostty actions and default macOS keybindings. TOML config with live reload and a settings editor that preserves comments.

**4/7**

> Terminal core: truecolor, styled underlines, Unicode/emoji, reflow, search, mouse reporting including tmux modes, Kitty graphics, OSC 52 clipboard policy, safe paste, and bloodtty +ssh for xterm-bloodtty terminfo on remote hosts.

**5/7**

> Also included: command palette, inspector drawer, headless PNG screenshots, and CLI info commands like +explain-config and +validate-config. No analytics, crash reporting, or update checks.

**6/7**

> Honest status: macOS builds are ad-hoc signed, not notarized yet (the install script verifies SHA-256; browser downloads need Open Anyway). Linux does not have native notifications or the quick-terminal hotkey yet. Windows is not supported in 1.0.

**7/7**

> The $99/year Apple Developer Program fee is the first funding goal: it gets macOS builds signed and notarized, then a Homebrew cask. Download, release notes, sponsor:
> https://bloodtty.org
> https://github.com/zaghloulme/bloodtty
> https://github.com/sponsors/zaghloulme

---

## Bluesky thread

Attach `brand/bloodtty-social.png` to post 1 with alt text.

**1/5**

> Bloodtty 1.0 is out: a fast, native, GPU-accelerated terminal emulator for macOS and Linux, written in Blood. Tabs, splits, shell integration, Ghostty-compatible config and themes, no telemetry. MIT licensed. https://bloodtty.org

**2/5**

> Native interfaces: AppKit + Metal on macOS with vibrancy/glass, IME, accessibility, notifications, and a global quick-terminal hotkey. Wayland + X11 on Linux via wgpu/Vulkan. No Electron or web view.

**3/5**

> Ghostty compatibility: 211 config keys recognized, validated, imported, and round-tripped; 42 built-in themes plus Ghostty theme files; 88 Ghostty actions and default macOS keybindings. TOML config with live reload. Bloodtty is independent, not a Ghostty fork.

**4/5**

> Core features: truecolor, styled underlines, Unicode, reflow, search, Kitty graphics, OSC 52 clipboard policy, safe paste, mouse reporting, and bloodtty +ssh with xterm-bloodtty terminfo. No analytics or update checks.

**5/5**

> Known limits: macOS builds are ad-hoc signed and not notarized yet; Linux lacks native notifications and the quick-terminal hotkey for now; Windows is not supported in 1.0. Checksums and details: https://bloodtty.org

---

## Mastodon thread

Attach `brand/bloodtty-social.png` to post 1 with the alt text block. Keep
`#OpenSource` and `#FOSS` on the first and last posts; the rest stay clean.

**1/6**

> Bloodtty 1.0 is out: a fast, native, GPU-accelerated terminal emulator for macOS and Linux, written in Blood. Tabs, splits, shell integration, Ghostty-compatible configuration and themes, zero telemetry, MIT licensed. https://bloodtty.org #TerminalEmulator #macOS #Linux #OpenSource #FOSS

**2/6**

> Native interfaces on both platforms: AppKit + Metal on macOS, with vibrancy/glass, native IME, accessibility, notifications, and a global quick-terminal hotkey. Wayland + X11 on Linux via wgpu/Vulkan, with FreeType/HarfBuzz/Fontconfig. No Electron, no web view.

**3/6**

> Ghostty users: 211 Ghostty config keys are recognized, validated, imported, and round-tripped. 42 built-in themes plus Ghostty theme files. 88 Ghostty actions and default macOS keybindings. TOML config with live reload and a comment-preserving settings editor. Bloodtty is independent and not affiliated with Ghostty.

**4/6**

> Terminal core: truecolor, styled underlines, Unicode and emoji, reflow, search, mouse reporting including tmux modes, Kitty graphics, OSC 52 clipboard policy, safe paste, shell integration for zsh/bash/fish, and bloodtty +ssh with xterm-bloodtty terminfo.

**5/6**

> Also in 1.0: command palette, settings modal, inspector drawer, headless PNG screenshots, and CLI info commands like +explain-config and +validate-config. No analytics, telemetry, crash reporting, or update checks.

**6/6**

> Status notes: macOS builds are ad-hoc signed and not notarized yet (the install script verifies SHA-256; browser downloads need Open Anyway). Linux doesn't have native notifications or the quick-terminal hotkey yet. Windows is not supported in 1.0.
>
> Download, checksums, release notes: https://bloodtty.org and https://github.com/zaghloulme/bloodtty
>
> Sponsors fund the $99/year Apple Developer Program fee for signing and notarization: https://github.com/sponsors/zaghloulme #FOSS

---

## Hacker News

**Title (61 characters)**

> Show HN: Bloodtty – a native GPU terminal for macOS and Linux

**URL**

> https://bloodtty.org

**First comment from the maintainer**

> Hi HN, I'm Zaghloul. I've been building Bloodtty, a terminal emulator written in
> Blood (https://github.com/anomalyco/blood), and 1.0 is the first stable release.
> It runs on macOS and Linux.
>
> What it is: a native app on both platforms. On macOS it's AppKit + Metal with
> vibrancy/glass, native IME, accessibility, notifications, and a drop-down quick
> terminal on a global hotkey. On Linux it's a Wayland/X11 client on wgpu/Vulkan
> using FreeType/HarfBuzz/Fontconfig. The CLI, config, themes, and keymaps live in
> a platform-neutral Blood package.
>
> Ghostty compatibility is a big part of it: 211 Ghostty config keys are
> recognized, validated, imported, and round-tripped; 42 built-in themes plus
> Ghostty theme files; 88 Ghostty actions and default macOS keybindings. It is not
> a Ghostty fork and is not affiliated with Ghostty; it's built on Blood's
> VT/PTY/UI stack and uses Ghostty's MIT-licensed docs for +explain-config. Tabs
> and splits, shell integration (zsh/bash/fish, OSC 133 and OSC 7), Kitty
> graphics, OSC 52 policy, command palette, inspector, a +ssh terminfo wrapper, and
> headless PNG screenshots are included.
>
> What is not done: macOS builds are ad-hoc signed, not notarized. The install
> script verifies SHA-256 and avoids Gatekeeper, but manual DMG downloads need
> Open Anyway. The $99/year Apple Developer Program fee is the first sponsor goal;
> a Homebrew cask comes after notarization. Linux lacks native notifications and
> the quick-terminal hotkey for now. Some Ghostty host-only features are
> recognized in config but not applied. Windows is not supported in 1.0. There is
> no telemetry, analytics, or update checks, and releases are built in public CI
> from tags with SHA256SUMS.txt.
>
> Install script: curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
>
> I'd especially value Linux testing across Wayland/X11 compositors and Vulkan
> drivers, and feedback on terminal edge cases. Happy to answer questions about
> the implementation.

**Optional follow-up comment (install and verification)**

> Downloads and SHA256SUMS.txt are on the GitHub release page:
> https://github.com/zaghloulme/bloodtty/releases
>
> Linux: grab the .deb (sudo apt install ./bloodtty_1.0.0_amd64.deb) or the
> tarball. Linux builds are x86_64 only in 1.0 and need a working Vulkan driver.
>
> macOS: the DMG is universal (macOS 15+). Because it is not notarized yet,
> browser downloads need System Settings → Privacy & Security → Open Anyway once.

---

## Reddit

Reddit communities vary on self-promotion rules. Read each subreddit's rules and
post only where Show-and-tell or launch posts are allowed. Disclose that you are
the maintainer in the first line. Do not post all of these at once; space them
out over several days and answer questions in each thread.

### r/terminal

**Title**

> Bloodtty 1.0 – a native GPU terminal for macOS and Linux with Ghostty-compatible config

**Body**

> I'm the maintainer of Bloodtty, an open-source terminal emulator written in
> Blood. 1.0 is out for macOS (AppKit + Metal) and Linux (Wayland/X11 on
> wgpu/Vulkan). Windows is not supported in 1.0.
>
> Terminal-relevant bits: tabs and resizable splits with drag reordering, shell
> integration for zsh/bash/fish (OSC 133 prompt marks and OSC 7 / 9;9 cwd
> tracking), truecolor, styled underlines, Kitty graphics, OSC 52 clipboard
> read/write policy, safe paste, search, reflow, mouse reporting including
> tmux-compatible modes, and OSC 8/file links.
>
> Ghostty compatibility: 211 config keys recognized, validated, imported, and
> round-tripped; 42 built-in themes plus Ghostty theme files; 88 Ghostty actions
> and default macOS keybindings. Not a Ghostty fork and not affiliated with it.
> Also bundled: command palette, settings modal, inspector drawer, a +ssh wrapper
> that installs xterm-bloodtty terminfo on remote hosts, and headless PNG
> screenshots.
>
> Caveats worth knowing up front: macOS builds are ad-hoc signed and not
> notarized yet (the install script verifies SHA-256 and avoids Gatekeeper;
> manual DMG downloads need Open Anyway). On Linux, native notifications and the
> quick-terminal hotkey are not there yet. No AppImage/Flatpak/RPM/AUR in 1.0.
> No telemetry or update checks.
>
> Links: https://bloodtty.org · https://github.com/zaghloulme/bloodtty
>
> I'd like feedback from people who live in terminals: shell-integration edge
> cases, terminfo under +ssh, OSC 52 behavior, Kitty graphics, and anything odd
> on Wayland vs X11. Repro steps and `bloodtty +version` output are helpful.

### r/programming

**Title**

> Show r/programming: Bloodtty 1.0 – a terminal emulator written in Blood

**Body**

> I'm the author of Bloodtty, a terminal emulator written in Blood
> (https://github.com/anomalyco/blood). 1.0 ships for macOS and Linux.
>
> Implementation notes: the app is split into a platform-neutral `core/` package
> (CLI parsing, TOML and Ghostty config import, themes, keymaps, `+` commands,
> SSH wrapper) and platform shells. macOS is AppKit + Metal; Linux is Wayland/X11
> on wgpu/Vulkan with FreeType/HarfBuzz/Fontconfig. `pkg/ui` and `pkg/vt` are
> vendored from Blood v0.0.19 with local changes documented in `pkg/UPSTREAM.md`.
> The pinned toolchain is Blood 0.0.21.
>
> Ghostty compatibility was treated as an import/round-trip problem: 211 Ghostty
> config keys, 42 built-in themes plus Ghostty theme files, 88 Ghostty actions and
> default macOS keybindings. The terminal also includes tabs/splits, shell
> integration, Kitty graphics, OSC 52 policy, a command palette, an inspector, a
> +ssh terminfo wrapper, and a headless screenshot mode (`--demo --headless-mode
> ... --screenshot`) used by CI smoke tests.
>
> Release engineering: builds run in public GitHub Actions from tagged commits;
> artifacts and SHA256SUMS.txt are attached to the GitHub release. There is no
> telemetry, analytics, crash reporting, or update check.
>
> Limitations: macOS builds are ad-hoc signed and not notarized yet (sponsorship
> goal is the $99/year Apple Developer Program fee). Linux has no native
> notifications or quick-terminal hotkey yet. Windows is not supported in 1.0.
> Some Ghostty host-only features are recognized in config but not applied.
>
> Code: https://github.com/zaghloulme/bloodtty · Site: https://bloodtty.org
>
> Happy to talk about the Blood implementation, config importer, or the native
> shells.

### r/macapps

**Title**

> Bloodtty 1.0 – native AppKit/Metal terminal for macOS (universal), with Ghostty-compatible config and themes

**Body**

> I'm the maintainer of Bloodtty, a native terminal emulator for macOS 15+ and
> Linux. The macOS app is universal (Apple Silicon + Intel), built with
> AppKit + Metal, and 1.0 is out now.
>
> macOS features: native vibrancy/glass and background opacity, unfocused split
> opacity, native IME, accessibility, desktop notifications (OSC 99), link opening
> and Finder reveal for local file links, and a global quick-terminal hotkey for
> a drop-down terminal (you set the hotkey in config). Default shortcuts include
> Cmd+T for a new tab, Cmd+D / Cmd+Shift+D for splits, Cmd+F for find, and
> Cmd+Shift+P for the command palette.
>
> If you use Ghostty: 211 Ghostty config keys are recognized, validated,
> imported, and round-tripped, with 42 built-in themes plus Ghostty theme files
> and 88 Ghostty actions. Bloodtty is independent and not a Ghostty fork.
>
> Two honest caveats. First, the app is ad-hoc signed and not notarized yet, so a
> browser-downloaded DMG may show "Bloodtty Not Opened"; click Done, then approve
> it in System Settings → Privacy & Security → Open Anyway. The install script
> downloads with curl, verifies SHA-256, and avoids that prompt. Second, a
> Homebrew cask is not available yet because Homebrew 7 rejects unsigned casks;
> it will follow once the $99/year Apple Developer Program fee is funded through
> GitHub Sponsors. No telemetry, no update checks.
>
> Site: https://bloodtty.org · Releases: https://github.com/zaghloulme/bloodtty/releases
>
> Feedback on macOS behavior, IME, accessibility, and shortcuts is welcome.

### r/linux

**Title**

> Bloodtty 1.0 – native Wayland/X11 terminal on Vulkan, Ghostty-compatible config, .deb available

**Body**

> I'm the maintainer of Bloodtty, a GPU-accelerated terminal emulator written in
> Blood. 1.0 is out for Linux x86_64 (Wayland and X11 via wgpu/Vulkan) and macOS.
> Windows is not supported in 1.0.
>
> Linux support in 1.0: native Wayland and X11 clients, FreeType/HarfBuzz/
> Fontconfig text, tabs and resizable splits, drag tab reordering, right-click
> context menu, settings modal, command palette, inspector drawer, shell
> integration for zsh/bash/fish (OSC 133 + OSC 7), OSC 52 clipboard policy,
> Kitty graphics, and a +ssh wrapper with xterm-bloodtty terminfo. No telemetry,
> analytics, crash reporting, or update checks.
>
> Packages: a `.deb` (Debian/Ubuntu), a `.tar.gz` with the bundled
> libwgpu_native.so (wgpu-native v29.0.1.1), and an install script that verifies
> SHA-256 and installs to ~/.local with a desktop launcher.
>
> ```sh
> sudo apt install ./bloodtty_1.0.0_amd64.deb
> ```
>
> The .deb pulls the usual runtime libs (libwayland-client0, libxkbcommon0,
> libxcb1, libfontconfig1, libfreetype6, libharfbuzz0b, libdbus-1-3, libvulkan1)
> and recommends mesa-vulkan-drivers. You need a working Vulkan driver.
>
> Not there yet: native notifications and the reveal-file bridge on Linux, and
> the quick-terminal hotkey/glass effects are macOS-only. Packaging is .deb,
> tarball, and script only in 1.0; no AppImage, Flatpak, RPM, or AUR packages yet.
> Contributions for those are welcome after 1.0.
>
> Links: https://bloodtty.org · https://github.com/zaghloulme/bloodtty
>
> I'd value testing on different compositors and drivers: please include your
> distro, session type (Wayland/X11), desktop/compositor, GPU, and Vulkan driver
> with bug reports.

---

## Product Hunt

**Name:** Bloodtty

**Tagline (43 characters)**

> A fast, native terminal for macOS and Linux

**Description (about 230 characters)**

> Bloodtty is a native, GPU-accelerated terminal emulator for macOS and Linux, written in Blood. Tabs, splits, shell integration, Ghostty-compatible config and themes, command palette, and no telemetry. Free and open source (MIT).

**Topics:** Developer Tools, Open Source, macOS, Linux, Terminal

**Pricing:** Free

**Gallery order**

1. `brand/bloodtty-social.png` — icon, wordmark, tagline
2. `screenshots/splits.png` — three-pane split layout
3. `screenshots/command-palette.png` — command palette with shortcuts
4. `screenshots/settings.png` — theme picker and appearance controls
5. `screenshots/demo.png` — terminal rendering demo
6. Optional 20–30s muted vertical cut from
   [`launch-storyboard.md`](launch-storyboard.md)

**First comment (maker)**

> Hi Product Hunt, I'm Zaghloul, the creator of Bloodtty.
>
> Bloodtty is a native terminal emulator for macOS and Linux, written in Blood.
> I wanted the configurability that makes Ghostty appealing, in an app that feels
> native on both platforms: AppKit and Metal on macOS, Wayland/X11 and
> wgpu/Vulkan on Linux.
>
> Version 1.0 includes tabs and splits, shell integration for zsh/bash/fish, a
> command palette and settings modal, 42 built-in themes plus Ghostty theme
> files, 211 recognized Ghostty config keys, Kitty graphics, OSC 52 clipboard
> controls, and a +ssh terminfo wrapper. It is MIT licensed, with no telemetry or
> update checks.
>
> It is not finished. macOS builds are ad-hoc signed and not notarized yet, so
> browser downloads need Open Anyway; the install script verifies SHA-256 and
> avoids that. Linux lacks native notifications and the quick-terminal hotkey for
> now, and Windows is not supported in 1.0. The first sponsor goal is the
> $99/year Apple Developer Program fee, which unlocks notarized macOS builds and
> then a Homebrew cask.
>
> Download and release notes: https://bloodtty.org
>
> I'd love feedback, especially from Linux users on different compositors and
> drivers. Thanks for taking a look.

---

## Alt text bank

Use one alt text per image. Keep it under 1,000 characters.

**`brand/bloodtty-social.png`**

> Dark social card with the red Bloodtty droplet-and-prompt icon, the wordmark "bloodtty" with "blood" in red and "tty" in white, and the tagline "A fast, native terminal emulator written in Blood."

**`screenshots/splits.png`**

> Bloodtty terminal window with two tabs, "Bloodtty Demo" and "logs", and a three-pane split: one tall pane on the left and two stacked panes on the right. The focused pane has a blue border, and each pane shows the colorful terminal demo text.

**`screenshots/settings.png`**

> Bloodtty Settings window on the Appearance tab. A theme grid shows Blood Dark selected, with Blood Light, Catppuccin Mocha, Catppuccin Latte, Tokyo Night, Rose Pine, Gruvbox Dark, Gruvbox Light, and Dracula visible, above controls for background opacity, glass blur, and inactive pane opacity.

**`screenshots/command-palette.png`**

> Bloodtty command palette floating over the terminal demo. The search field reads "Search commands and themes..." and the list shows tab and pane commands including New Tab, Close Tab, Next Tab, Previous Tab, Move Tab Left, Move Tab Right, Split Right, and Split Down, with keyboard shortcut keycaps.

**`screenshots/demo.png`**

> Bloodtty terminal window showing a rendering demo: a truecolor gradient, ANSI color swatches, bold and decorated text styles, single, double, curly, dotted, and dashed underlines, block sparklines, Powerline segments, Japanese, Chinese, and Korean text, emoji and flags, links, a Blood code sample, and shortcut hints.

---

## Posting checklist

- [ ] Confirm every download link resolves and `SHA256SUMS.txt` is attached to the
      release.
- [ ] Post the release notes and verify install commands on clean macOS and Linux
      machines or VMs.
- [ ] Attach `brand/bloodtty-social.png` (or `screenshots/splits.png`) with the
      matching alt text.
- [ ] Replace any `[link]` placeholders in the final post text.
- [ ] Keep posts text-only where a community bans link posts; put links in a
      comment and disclose authorship.
- [ ] Reply to comments with reproducible answers; open GitHub issues for bugs.
- [ ] Do not ask for upvotes, do not cross-post the same body to every subreddit,
      and do not post to communities that prohibit launch posts.

**Do not claim:** notarization, Homebrew/AppImage/Flatpak/RPM/AUR availability,
Windows support, or benchmark superiority. If someone asks about speed, point to
the structural facts (native executables, Metal/wgpu rendering, no Electron) and
say reproducible benchmarks will follow; do not quote the internal dev-machine
numbers from `press-kit.md` publicly.

**Suggested order:** publish the release and verify downloads → personal
X/Bluesky/Mastodon thread → Hacker News Show HN (weekday morning US Eastern,
then answer comments) → one or two relevant subreddits over the following days →
Product Hunt once gallery assets and a launch-day reply window are ready.
