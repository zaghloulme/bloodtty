# I built a native macOS terminal in Blood — and it passes 614 xterm conformance checks

I built Bloodtty, a native macOS terminal emulator written in Blood with AppKit and Metal. It is not an Electron wrapper and it does not ship a web view: it is a universal Mac app with native menus, splits, SSH integration, AppleScript automation and an embeddable C core.

Install it in one line:

```sh
curl -fsSL https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh | bash
```

[Watch the 36-second launch film on bloodtty.org](https://bloodtty.org/) and read the launch post at [bloodtty.org/blog/bloodtty-1-0-4/](https://bloodtty.org/blog/bloodtty-1-0-4/).

## Why another terminal?

I wanted a macOS terminal that is native, scriptable and reusable in my own tools:

- **Native AppKit + Metal** — native windows, vibrancy, IME, accessibility and a Metal-rendered terminal grid.
- **Scriptable** — control windows, tabs and terminal input from AppleScript, Shortcuts or `osascript`.
- **Embeddable** — the terminal engine ships with a C ABI so other Mac apps can embed a terminal engine without bringing a browser stack.
- **Written in Blood** — the app, terminal engine, CLI and tests are written in Blood, a systems language. This is a real, working terminal built with it.

## Conformance and correctness

I care about the unglamorous terminal details. Bloodtty runs Ghostty's pinned esctest2 suite against its VT engine:

- **614 tests passed, 0 failed**
- **26 documented upstream xterm-profile deviations**

The Device Attributes reply only advertises features that are actually implemented: 132 columns, printer port/Media Copy, selective erase, national replacement character sets, DEC Technical charset, locator port/ANSI text locator, terminal state reports, windowing, horizontal scrolling, color and rectangular editing (`65;1;2;6;9;15;16;17;18;21;22;28;29`).

Also built in:

- Kitty graphics and keyboard protocols
- DEC 2026 synchronized output
- OSC 8 hyperlinks and OSC 52 clipboard policy
- Shell integration for zsh, bash, fish, Nushell and Elvish
- `bloodtty +ssh` with `xterm-bloodtty` terminfo, environment forwarding, optional mux persistence and a destination cache
- Quick Terminal, native notifications, Quick Look, Secure Keyboard Entry and headless PNG screenshots
- No telemetry, analytics or crash reporting (update checks are opt-in/disable-able and signed)
- Developer ID signed, notarized and stapled releases with SHA-256 checksums

## Try the automation and embedding paths

AppleScript:

```applescript
tell application "Bloodtty"
  activate
  new window
  delay 0.5
  send text "echo 'Hello from AppleScript'" & return
  set title "Bloodtty Automation"
  return get title
end tell
```

Embedding:

The engine exports a C ABI (`libbloodtty_embed`) with a minimal C example in `embed/examples/minimal.c` and documentation in `embed/README.md`.

## Honest limitations

Bloodtty is early-stage and maintained by one person. It is macOS 15+ only. A few host-specific configuration options are accepted but not applied yet. The esctest result is engine conformance evidence, not a claim that Bloodtty is identical to xterm in every renderer or GUI behavior. Compare the reproducible benchmark scripts on your own machine before trusting any performance claim.

## Links

- Website: https://bloodtty.org
- Source: https://github.com/zaghloulme/bloodtty
- Releases: https://github.com/zaghloulme/bloodtty/releases
- Press kit: https://bloodtty.org/press/
- Discussions: https://github.com/zaghloulme/bloodtty/discussions

If you try Bloodtty, tell me what breaks and what you automate with it. Issues and reproducible examples are especially useful.
