# Bloodtty

A native terminal emulator for macOS 15+, written in Blood.

Bloodtty is an AppKit + Metal app with tabs, splits, 350 bundled themes, shell integration, SSH, and an embeddable terminal core.

## Project status

Bloodtty is an early-stage, single-maintainer open-source project. The `1.x` version number follows semantic versioning; it is not a claim of production readiness, independent security audit, or a long track record of stability. Expect changes and limited support.

## Install

Homebrew:

```sh
brew trust zaghloulme/tap
brew install --cask zaghloulme/tap/bloodtty
```

Update an existing Homebrew install with `brew upgrade --cask bloodtty` (after the tap is trusted).

Install script:

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

Manual downloads (DMG and ZIP) are on [GitHub Releases](https://github.com/zaghloulme/bloodtty/releases). Release builds are Developer ID signed, hardened-runtime, notarized and stapled, with Sparkle 2 automatic updates and a `SHA256SUMS.txt`.

Requires macOS 15 or later on Apple Silicon or Intel. The install script is macOS-only and exits on other platforms; Linux and Windows are not supported.

## Code signing and verification

Official release artifacts are Developer ID signed (`Developer ID Application: Ahmed Zaghloul (L5NFSWU858)`), built with the hardened runtime, notarized by Apple and stapled. The Sparkle update feed is EdDSA-signed and the release assets are covered by `SHA256SUMS.txt`.

The `v1.0.3` release was built from the tagged commit with `scripts/package-mac-release.sh` on the maintainer's macOS build host and notarized with Apple `notarytool`, because GitHub-hosted macOS runners were unavailable. The GitHub Actions workflow `.github/workflows/release.yml` is configured to run the same pipeline on future `v*` tags.

Verify a downloaded release:

```sh
shasum -a 256 -c SHA256SUMS.txt
codesign --verify --deep --strict --verbose=2 /Applications/Bloodtty.app
spctl --assess --type execute --verbose=4 /Applications/Bloodtty.app
xcrun stapler validate /Applications/Bloodtty.app
```

The app checks `https://github.com/zaghloulme/bloodtty/releases/latest/download/appcast.xml` (also available via `https://bloodtty.org/appcast.xml`, which redirects there). Local development builds are ad-hoc signed and are not releases.

## Features

- AppKit + Metal UI, native menus, vibrancy/glass, IME, accessibility, notifications, Quick Terminal, AppleScript automation, Quick Look, window restore and Secure Keyboard Entry
- Tabs, horizontal and vertical splits, resize, zoom, equalize, drag reorder, rename/color tabs and right-click menus
- 193 config options, 86 actions, 350 bundled themes and custom theme files
- TOML config with live reload, a comment-preserving Settings editor, and `+validate-config`, `+show-config`, `+explain-config`, `+edit-config` commands
- Kitty graphics, Kitty keyboard protocol, DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard policy, truecolor and Unicode grapheme handling
- Shell integration for zsh, bash, fish, Nushell and Elvish
- `bloodtty +ssh` with `xterm-bloodtty` terminfo, clipboard/environment forwarding, optional mux persistence and a destination cache
- Headless PNG screenshots and an embeddable terminal/session library with C ABI (`embed/`)
- No telemetry, analytics or crash reporting

`bloodtty +version`, `+help`, `+list-themes`, `+list-actions`, `+list-keybinds` and `+list-fonts` expose the same features from the CLI.

## Configuration

Bloodtty reads TOML from `$XDG_CONFIG_HOME/bloodtty/config.toml` or `~/.config/bloodtty/config.toml`. Use `--config <path>` to select another file. Native snake_case and hyphenated keys are both accepted.

```toml
theme = "Blood Dark"
font_size = 14
background_opacity = 0.9
glass = true
unfocused_split_opacity = 0.7
shell_integration = "detect"

[keys]
"super+d" = "new_split:right"
"super+shift+d" = "new_split:down"
```

## Build from source

Bloodtty pins Blood toolchain `0.0.21` in `workspace.blood`.

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.21
export PATH="$HOME/.blood/bin:$PATH"

git clone https://github.com/zaghloulme/bloodtty.git
cd bloodtty
blood pkg fetch
blood check
blood lint bloodtty core cli
scripts/lint.sh
```

Package a development or release build on macOS (Xcode Command Line Tools):

```sh
scripts/package-mac.sh --dev --unsigned
scripts/package-mac.sh --arch universal --out target/release/mac
scripts/package-mac-release.sh --version 1.0.3 --out target/release
```

Tag releases are configured to run `.github/workflows/release.yml`, which lints, builds and signs the universal app, notarizes it, smokes the installer, and publishes the DMG, ZIP, appcast and checksums. The same signed/notarized pipeline can be run locally from a tagged checkout with `scripts/package-mac-release.sh` when hosted macOS runners are unavailable.

## Project layout

| Path | Role |
| --- | --- |
| `main.blood` | Root app `bloodtty.main`, window/tab/split host, shortcuts, context menu |
| `core/` | CLI parser, TOML config, themes, keymaps, `+` commands and SSH wrapper |
| `cli/` | `bloodtty.cli.main` dispatcher and GUI launcher |
| `transport.blood`, `worker.blood`, `redact.blood`, `notif.blood` | PTY/WebSocket transport, PTY workers, OSC 99 notifications, auth redaction |
| `layout.blood`, `chrome.blood`, `inspector.blood` | Split/tab state machine, UI chrome, terminal inspector |
| `embed/` | Embeddable terminal/session library and C ABI |
| `pkg/ui/**`, `pkg/vt/**` | Native UI and VT packages (MIT) |
| `assets/` | App icon, logo/wordmark, screenshots |
| `scripts/` | Packaging, DMG, notarization, Sparkle appcast, installers, lint |
| `packaging/` | Homebrew cask template and DMG background |
| `.github/workflows/` | CI (`build.yml`), tag releases (`release.yml`), manual packaging (`macos.yml`) |

The `bloodtty.org` website lives in a separate repository: [zaghloulme/bloodtty-website](https://github.com/zaghloulme/bloodtty-website).

## Performance

Release builds compile with `--opt=3 --lto=full`. Measured with `scripts/bench.sh` on an Apple M5 (macOS 27.2.1, arm64), v1.0.3 host release build (15 runs):

| Metric | Result |
| --- | ---: |
| `bloodtty +version` startup, median | 2.26 ms |
| `bloodtty +version` peak RSS | 2.22 MiB |
| Headless demo terminal render to PNG, median | 69.4 ms |
| Headless demo terminal peak RSS | 67.0 MiB |
| CLI binary | 1.36 MiB |
| GUI binary (arm64, stripped) | 5.42 MiB |

Run it locally: `scripts/bench.sh <bloodtty-cli> <bloodtty-gui>`. Save a baseline with `--save <path>.json` and fail on regressions with `--compare <path>.json` (default threshold 5 %); use `--json` for machine output and `--runs N` for repetitions.

## Limitations

- macOS 15+ only, universal binary. Other platforms are not supported.
- The Shortcuts app extension is not bundled; AppleScript commands work with Shortcuts and `osascript`.
- A few host-specific options (custom shaders, background images, some titlebar settings) are recognized in config but not applied.
- Local development builds are ad-hoc signed and need **System Settings → Privacy & Security → Open Anyway** on first launch.
- `+ssh` multiplexing is POSIX-only and uses your system `ssh`.

## License and credits

Bloodtty is MIT licensed (see `LICENSE`). It is built on [Blood](https://github.com/anomalyco/blood). Third-party licenses and notices are in `THIRD_PARTY_NOTICES.md` and `licenses/`.
