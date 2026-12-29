# Bloodtty 1.0.4

Bloodtty 1.0.4 is a native macOS 15+ terminal built in Blood, with AppKit + Metal rendering, AppleScript/CLI automation, and an embeddable C core.

## Highlights

- **xterm/VT conformance:** the engine now passes **614 esctest checks with 0 failures** (26 documented upstream xterm-profile deviations). Device Attributes advertises only implemented features (`65;1;2;6;9;15;16;17;18;21;22;28;29`).
- **Media Copy and printing:** `CSI Ps i` / `CSI ? Ps i` line, screen and all-pages printing, printer controller passthrough, autoprint on line/form feed/vertical tab and autowrap, DECPFF/DECPEX, host print events and AppKit `/usr/bin/lp` delivery.
- **Character sets:** national replacement sets (including Portuguese, Greek, Hebrew, Russian, Turkish and Serbo-Croatian) and the DEC Technical charset, with G0/G1 designations and VT serialization.
- **Locator support:** DECELR, DECSLE, DECRQLP and DECEFR with pointer state mapping, filter rectangles and locator status/type reports.
- **Terminal controls:** 8-bit C1 parsing and 7-bit/8-bit output switching, XTWINOPS window/title/geometry operations through an AppKit adapter, rectangular fill/erase/copy/attributes, DEC/ISO selective protection, left/right margins, reverse wraparound, extended DECRQM/DECRQSS/DECDSR, OSC 4/5/10–12/104/105/110–112 and Xcms CIE/TekHVC color formats.
- **Embedding:** expanded C ABI for clipboard events and replies, window operations, palette/base-color control, print events and locator pointer state; added `embed/README.md`, `embed/examples/minimal.c` and automated smoke coverage.
- **Automation and SSH:** tested AppleScript recipe and examples under `examples/applescript/`, plus documented `bloodtty +ssh` workflows.
- **Configuration:** 191 validated configuration options and 86 actions.

## Platforms and packaging

- macOS 15+ universal binary for Apple Silicon and Intel.
- Developer ID signed, hardened-runtime, Apple-notarized and stapled DMG/ZIP.
- Sparkle 2 EdDSA-signed appcast, Homebrew cask, install script and `SHA256SUMS.txt`.
- MIT licensed; no telemetry.

## Verification

- `scripts/lint.sh` — type/ownership checks, lint, workspace tests and version sync.
- `scripts/embed-smoke.sh` — C ABI lifecycle, snapshots, replies, XTWINOPS, clipboard, palette reset, print and locator bridge.
- `scripts/esctest.sh` — **614 passed, 26 known deviations, 0 failed**.
- `scripts/macos-window-smoke.py` — live AppKit window state, geometry, move, iconify/deiconify.

## Project status

Bloodtty is an early-stage, single-maintainer open-source project. Version `1.x` follows semantic versioning and is not a production-readiness or stability guarantee. See the README for limitations and update verification instructions.
