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

Requires macOS 15 or later on Apple Silicon or Intel.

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
- 191 config options, 86 actions, 350 bundled themes and custom theme files
- TOML config with live reload, a comment-preserving Settings editor, and `+validate-config`, `+show-config`, `+explain-config`, `+edit-config` commands
- Kitty graphics, Kitty keyboard protocol, DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard policy, truecolor and Unicode grapheme handling
- macOS-only xterm-compatible VT engine coverage for left/right margins, reverse wraparound, rectangular fill/erase/copy/attributes, DEC and ISO selective protection, 8-bit C1 controls, XTWINOPS window operations/title/geometry reporting with an AppKit window adapter, DECRQM/DECRQSS/DECDSR, OSC 4/5/10–12/104/105/110–112, OSC 52 host clipboard bridge and Xcms CIE/TekHVC color formats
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

## Verification and conformance

- `scripts/lint.sh` runs type/ownership checks, lint, the workspace test suite and version-surface validation.
- `scripts/embed-smoke.sh` builds the release embed cdylib and generated C header, compiles `embed/examples/c_driver.c` and verifies the C ABI lifecycle, snapshots, title/CWD, reply draining, XTWINOPS geometry/window operations, OSC 52 clipboard query/reply, theme/palette reset, Media Copy print events, and locator pointer state.
- `scripts/esctest.sh` builds the embed library and a macOS PTY host runner, then runs Ghostty's pinned [`esctest2`](https://github.com/ThomasDickey/esctest2) suite against the VT engine (`82893b9fcf97cedc5c856d70dc2fbfde8a3bc6bb`). The latest local run (2026-12-29) reported **614 passed, 26 expected xterm-profile known deviations, 0 failed**. Bloodtty advertises only implemented Device Attributes features (`65;1;2;6;9;15;16;17;18;21;22;28;29`): printer port/Media Copy, national replacement charsets and DEC Technical charset, locator reporting, plus state reports, color, rectangular editing and 132-column mode. The XTWINOPS tests pass through the deterministic macOS window host, and OSC 52 and palette reset pass through the embed host bridge. This is an engine conformance metric, not a claim of complete xterm parity or GUI rendering coverage.
- `scripts/macos-window-smoke.py` launches the real release GUI/AppKit host with a PTY command and verifies live XTWINOPS state, position, pixel/character geometry, move, iconify and deiconify (`target/bench/macos-window-smoke.json` passes). Deterministic host tests cover maximize, fullscreen and pixel/character resize behavior; those transitions are not live-GUI automated.
- `scripts/bench_ghostty.py` compares CLI latency, GUI launch, idle RSS and terminal-output throughput against an installed Ghostty binary with isolated configs, identical runner scripts/payloads and raw sample output. `scripts/bench.sh` measures Bloodtty-only CLI/headless metrics and gates regressions; `scripts/bench_pty.py` measures macOS PTY round-trip latency, PTY throughput, real GUI command-stream throughput and idle RSS/open-FD stability.

## Performance

Release builds compile with `--opt=3 --lto=full`. The measurements below were taken on an Apple M5 (10 cores, 16 GiB, macOS 27.2.1, arm64) using an unsigned arm64 release build (`target/bench-build/`) and Ghostty 1.4.0 with isolated configs and identical runner scripts. Raw samples are in `target/bench/current.json` and `target/bench/pty.json`.

| Metric | Bloodtty | Ghostty |
| --- | ---: | ---: |
| CLI `+version` p50 (warm, n=30) | 2.03 ms | 8.34 ms |
| CLI `+list-themes` p50 (warm, n=30) | 2.10 ms | 28.18 ms |
| GUI launch-to-command marker p50 (n=5) | 208.7 ms | 287.5 ms |
| Idle RSS after 1 s, p50 (n=3) | 72.9 MiB | 117.0 MiB |
| Terminal output plain / ANSI / UTF-8 / scrollback (MiB/s, n=7) | 197.8 / 178.7 / 243.4 / 63.8 | 358.9 / 260.5 / 170.7 / 308.8 |

Bloodtty-only measurements (same host/release build):

| Metric | Result |
| --- | ---: |
| Headless demo terminal render to PNG, p50 / p95 (n=5) | 48.3 / 76.4 ms |
| Headless demo terminal RSS, p50 | 63.0 MiB |
| Headless `--cmd true` render, p50 / RSS p50 | 39.0 ms / 49.0 MiB |
| macOS PTY round-trip latency p50 / p95 / p99 (n=300, `/bin/cat` echo) | 7.71 / 9.33 / 10.38 µs |
| macOS PTY sustained input throughput p50 (n=5, 32 MiB/run) | 23.72 MiB/s |
| Bloodtty GUI command-stream intake over real PTY, p50 / p95 (n=10, 16 MiB/run) | 206.7 / 212.1 MiB/s |
| Bloodtty GUI RSS at stream end, p50 | 84.6 MiB |
| Bloodtty GUI idle stability over 1.75 s (3 runs) | 0–0.36 MiB RSS growth, 9 open FDs constant |

The GUI throughput numbers use a launch-to-marker delta with only 7 samples per workload; p95/p99 variance is high and values change run-to-run, so treat them as directional rather than a renderer-quality benchmark. The PTY group measures host PTY latency/throughput and Bloodtty's command-stream intake, not rendered frame latency. Commands:

- `scripts/bench.sh <bloodtty-cli> <bloodtty-gui>` — Bloodtty CLI/headless checks with optional `--save`/`--compare` regression gates.
- `scripts/bench_ghostty.py --bloodtty-cli <cli> --bloodtty-gui <gui> --ghostty <ghostty> --json target/bench/current.json` — matched Bloodtty/Ghostty measurements.
- `scripts/bench_pty.py --bloodtty-gui <gui> --json target/bench/pty.json` — PTY and app-process KPIs.

## Limitations

- macOS 15+ only, universal binary.
- The Shortcuts app extension is not bundled; AppleScript commands work with Shortcuts and `osascript`.
- A few host-specific options (custom shaders, background images, some titlebar settings) are recognized in config but not applied.
- Local development builds are ad-hoc signed and need **System Settings → Privacy & Security → Open Anyway** on first launch.
- `+ssh` multiplexing is POSIX-only and uses your system `ssh`.

## License and credits

Bloodtty is MIT licensed (see `LICENSE`). It is built on [Blood](https://github.com/anomalyco/blood). Third-party licenses and notices are in `THIRD_PARTY_NOTICES.md` and `licenses/`.
