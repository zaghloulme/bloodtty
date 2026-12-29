# Bloodtty

**A native macOS terminal built in [Blood](https://github.com/anomalyco/blood).**

AppKit + Metal · AppleScript & CLI automation · embeddable C core · signed and notarized · no telemetry.

| Terminal | Tabs & splits |
| --- | --- |
| ![Bloodtty terminal](assets/screenshots/demo.png) | ![Bloodtty tabs and splits](assets/screenshots/splits.png) |

[Read the Bloodtty 1.0.4 launch post](https://bloodtty.org/blog/bloodtty-1-0-4/).

## Why Bloodtty

- **Built in Blood, native on macOS.** A real AppKit + Metal application, not a web view or Electron shell. Universal binary for Apple Silicon and Intel.
- **Scriptable.** Control windows, tabs and terminal input from AppleScript, Shortcuts or `osascript`; inspect configuration and behavior from the `bloodtty` CLI.
- **Embeddable.** The terminal/session engine ships with a C ABI so Mac apps and tools written in C, Swift, Rust or any C-interoperable language can embed a terminal without shipping a browser stack.

## Install

One-line installer (verifies SHA-256, installs `Bloodtty.app` and the `bloodtty` launcher):

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

Manual downloads (DMG and ZIP) are on [GitHub Releases](https://github.com/zaghloulme/bloodtty/releases). Release builds are Developer ID signed, hardened-runtime, notarized and stapled, with Sparkle 2 automatic updates and `SHA256SUMS.txt`.

Homebrew alternative:

```sh
brew trust zaghloulme/tap
brew install --cask zaghloulme/tap/bloodtty
```

Requires macOS 15 or later on Apple Silicon or Intel.

## Automation

Bloodtty ships an AppleScript scripting dictionary (`assets/Bloodtty.sdef`) and works with `osascript` and Shortcuts:

```applescript
tell application "Bloodtty"
  activate
  new window
  delay 0.5
  new tab
  send text "echo 'Hello from AppleScript'" & return
  set title "Bloodtty Automation"
  return get title
end tell
```

See [examples/applescript](examples/applescript/) for a ready-to-run script.

The `bloodtty` CLI exposes the same configuration surface headlessly:

```sh
bloodtty +version
bloodtty +validate-config --config-file ~/.config/bloodtty/config.toml
bloodtty +explain-config --option background-opacity
bloodtty +ssh --check -- my-server
```

Remote sessions can use the `+ssh` wrapper for `xterm-bloodtty` terminfo, clipboard/environment forwarding and opt-in mux persistence:

```sh
bloodtty +ssh -- my-server
bloodtty +ssh --mux -- prod
```

## Embedding

The engine is reusable through `embed/`, with a stable C ABI exported as `libbloodtty_embed` plus a minimal C example in [embed/examples/minimal.c](embed/examples/minimal.c). See [embed/README.md](embed/README.md) for the API, build commands and lifecycle.

```c
#include "bloodtty_embed.h"

uint64_t term = bt_terminal_new(80, 24);
bt_terminal_feed(term, (const uint8_t *)"hello\r\n", 7);
char out[4096];
bt_terminal_snapshot_text(term, (uint8_t *)out, sizeof out);
bt_terminal_free(term);
```

## Features

- AppKit + Metal UI, native menus, vibrancy/glass, IME, accessibility, notifications, Quick Terminal, AppleScript automation, Quick Look, window restore and Secure Keyboard Entry
- Tabs, horizontal and vertical splits, resize, zoom, equalize, drag reorder, rename/color tabs and right-click menus
- 191 config options, 86 actions, TOML config with live reload, a comment-preserving Settings editor, and `+validate-config`, `+show-config`, `+explain-config`, `+edit-config` commands
- Kitty graphics, Kitty keyboard protocol, DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard policy, truecolor and Unicode grapheme handling
- macOS-only xterm-compatible VT engine coverage for left/right margins, reverse wraparound, rectangular fill/erase/copy/attributes, DEC and ISO selective protection, 8-bit C1 controls, XTWINOPS window operations/title/geometry reporting with an AppKit window adapter, DECRQM/DECRQSS/DECDSR, Media Copy printing, national replacement and DEC Technical character sets, DEC locator reporting, OSC 4/5/10–12/104/105/110–112, OSC 52 host clipboard bridge and Xcms CIE/TekHVC color formats
- Shell integration for zsh, bash, fish, Nushell and Elvish
- `bloodtty +ssh` with `xterm-bloodtty` terminfo, clipboard/environment forwarding, optional mux persistence and a destination cache
- Headless PNG screenshots and an embeddable terminal/session library with C ABI (`embed/`)
- No telemetry, analytics or crash reporting

`bloodtty +version`, `+help`, `+list-actions`, `+list-keybinds`, `+list-fonts` and `+show-config` expose information from the CLI.

## Configuration

Bloodtty reads TOML from `$XDG_CONFIG_HOME/bloodtty/config.toml` or `~/.config/bloodtty/config.toml`. Use `--config <path>` to select another file. Native snake_case and hyphenated keys are both accepted.

```toml
font_size = 14
background_opacity = 0.9
glass = true
unfocused_split_opacity = 0.7
shell_integration = "detect"

[keys]
"super+d" = "new_split:right"
"super+shift+d" = "new_split:down"
```

## Verification

- `scripts/lint.sh` runs type/ownership checks, lint, the workspace test suite and version-surface validation.
- `scripts/embed-smoke.sh` builds the embed cdylib and generated C header, compiles the C examples, and verifies the ABI lifecycle, snapshots, title/CWD, replies, XTWINOPS geometry/window operations, OSC 52 clipboard, palette reset, Media Copy print events and locator pointer state.
- `scripts/esctest.sh` runs Ghostty's pinned [`esctest2`](https://github.com/ThomasDickey/esctest2) suite against the VT engine (`82893b9fcf97cedc5c856d70dc2fbfde8a3bc6bb`). Bloodtty advertises only implemented Device Attributes features (`65;1;2;6;9;15;16;17;18;21;22;28;29`): printer port/Media Copy, national replacement and DEC Technical character sets, locator reporting, state reports, color, rectangular editing and 132-column mode. This is an engine behavior check, not a claim of complete xterm parity or GUI rendering coverage.
- `scripts/macos-window-smoke.py` launches the real GUI/AppKit host with a PTY command and verifies live XTWINOPS state, position, pixel/character geometry, move, iconify and deiconify.
- `scripts/bench_ghostty.py`, `scripts/bench.sh` and `scripts/bench_pty.py` provide reproducible performance measurements.

## Performance

Release builds compile with `--opt=3 --lto=full`. The measurements below were taken on an Apple M5 (10 cores, 16 GiB, macOS 27.2.1, arm64) using an unsigned arm64 release build (`target/bench-build/`) and Ghostty 1.4.0 with isolated configs and identical runner scripts. Raw samples are in `target/bench/current.json` and `target/bench/pty.json`.

| Metric | Bloodtty | Ghostty |
| --- | ---: | ---: |
| CLI `+version` p50 (warm, n=30) | 2.03 ms | 8.34 ms |
| GUI launch-to-command marker p50 (n=5) | 208.7 ms | 287.5 ms |
| Idle RSS after 1 s, p50 (n=3) | 72.9 MiB | 117.0 MiB |
| Terminal output plain / ANSI / UTF-8 / scrollback (MiB/s, n=7) | 197.8 / 178.7 / 243.4 / 63.8 | 358.9 / 260.5 / 170.7 / 308.8 |

Same-host comparison with major macOS terminals (release builds, Apple M5 10-core, 16 GiB, macOS 27.2.1; `scripts/bench_terminals.py`, raw samples in `bench/terminals-2026-12-29.json`):

| Metric | Bloodtty | Ghostty 1.4.0 | Alacritty 0.17.0 | kitty 0.51.1 |
| --- | ---: | ---: | ---: | ---: |
| CLI `--version` warm p50 (n=30) | 2.0 ms | 8.4 ms | 3.6 ms | 4.0 ms |
| GUI launch to command marker p50 (n=5) | 200 ms | 307 ms | 368 ms | 617 ms |
| Idle RSS after 1 s p50 (n=3) | 73 MiB | 116 MiB | 97 MiB | 127 MiB |
| App bundle on disk | 18 MB | 67 MB | 14 MB | 247 MB |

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
scripts/package-mac-release.sh --version 1.0.4 --out target/release
```

Tag releases run `.github/workflows/release.yml`, which lints, builds and signs the universal app, notarizes it, smokes the installer and publishes the DMG, ZIP, appcast and checksums. The same signed/notarized pipeline can be run locally from a tagged checkout with `scripts/package-mac-release.sh` when hosted macOS runners are unavailable.

## Project layout

| Path | Role |
| --- | --- |
| `main.blood` | Root app `bloodtty.main`, window/tab/split host, shortcuts, context menu |
| `core/` | CLI parser, TOML config, keymaps, `+` commands and SSH wrapper |
| `cli/` | `bloodtty.cli.main` dispatcher and GUI launcher |
| `transport.blood`, `worker.blood`, `redact.blood`, `notif.blood` | PTY/WebSocket transport, PTY workers, OSC 99 notifications, auth redaction |
| `layout.blood`, `chrome.blood`, `inspector.blood` | Split/tab state machine, UI chrome, terminal inspector |
| `embed/` | Embeddable terminal/session library, C ABI and examples |
| `examples/` | Tested AppleScript automation and embedding examples |
| `pkg/ui/**`, `pkg/vt/**` | Native UI and VT packages (MIT) |
| `assets/` | App icon, logo/wordmark, screenshots |
| `scripts/` | Packaging, DMG, notarization, Sparkle appcast, installers, lint |
| `packaging/` | Homebrew cask template and DMG background |
| `.github/workflows/` | CI (`build.yml`), tag releases (`release.yml`), manual packaging (`macos.yml`) |

The `bloodtty.org` website lives in a separate repository: [zaghloulme/bloodtty-website](https://github.com/zaghloulme/bloodtty-website).

## Code signing and verification

Official release artifacts are Developer ID signed (`Developer ID Application: Ahmed Zaghloul (L5NFSWU858)`), built with the hardened runtime, notarized by Apple and stapled. The Sparkle update feed is EdDSA-signed and release assets are covered by `SHA256SUMS.txt`.

The `v1.0.4` release was built from tagged source with `scripts/package-mac-release.sh` and notarized with Apple `notarytool`.

```sh
shasum -a 256 -c SHA256SUMS.txt
codesign --verify --deep --strict --verbose=2 /Applications/Bloodtty.app
spctl --assess --type execute --verbose=4 /Applications/Bloodtty.app
xcrun stapler validate /Applications/Bloodtty.app
```

The app checks `https://github.com/zaghloulme/bloodtty/releases/latest/download/appcast.xml` (also available via `https://bloodtty.org/appcast.xml`). Local development builds are ad-hoc signed and are not releases.

## Project status

Bloodtty is an early-stage, single-maintainer open-source project. The `1.x` version number follows semantic versioning; it is not a claim of production readiness, independent security audit, or a long track record of stability. Expect changes and limited support.

## Limitations

- macOS 15+ only, universal binary.
- The Shortcuts app extension is not bundled; AppleScript commands work with Shortcuts and `osascript`.
- A few host-specific options (custom shaders, background images, some titlebar settings) are recognized in config but not applied.
- Local development builds are ad-hoc signed and need **System Settings → Privacy & Security → Open Anyway** on first launch.
- `+ssh` multiplexing is POSIX-only and uses your system `ssh`.

## License and credits

Bloodtty is MIT licensed (see `LICENSE`). It is built on [Blood](https://github.com/anomalyco/blood). Third-party licenses and notices are in `THIRD_PARTY_NOTICES.md` and `licenses/`.
