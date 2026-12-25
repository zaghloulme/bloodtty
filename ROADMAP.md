# Bloodtty Roadmap

Bloodtty targets macOS and Linux. The 1.0 release focuses on fast native
performance, native platform feel, modern terminal protocols, and painless
installation and updates.

## 1.0 — shipping now

- **Performance:** Metal on macOS, wgpu/Vulkan on Linux, multithreaded PTY
  workers, synchronized rendering, efficient idle rendering.
- **Native macOS:** AppKit/Metal UI, native menus and conventions, window
  state restore, Quick Terminal, AppleScript automation, Quick
  Look preview, Secure Keyboard Entry and automatic secure input.
- **Linux:** Wayland/X11 + Vulkan, custom titlebar/tabs, xdg-open/reveal,
  D-Bus notifications, text input, fractional scaling, X11 global Quick Terminal
  hotkeys via `quick_terminal_hotkey`, and an in-app Toggle Quick Terminal action
  on Wayland and X11 (the layer-shell drop-down is macOS-only in 1.0).
- **Tabs and splits:** multi-window, tabs, horizontal/vertical splits,
  resize, zoom/equalize, drag reorder, rename and color tabs, prompt titles.
- **Shell integration:** zsh, bash, fish, Nushell, Elvish — CWD tracking,
  prompt marks/jump, resize-safe prompts, new splits in current directory.
- **Customization:** full config compatibility, hundreds of bundled
  themes, custom themes, live light/dark switching, fonts and ligatures,
  opacity/background effects, padding, cursor, scrollback, keybindings,
  live config reload.
- **Modern terminal protocols:** Kitty graphics, Kitty keyboard protocol,
  DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard, host
  dark/light notifications, Unicode grapheme handling.
- **Security & usability:** safe paste, password-prompt detection, macOS
  secure input, configurable clipboard behavior, native accessible UI on
  macOS, automatic shell detection.
- **Embeddable core:** documented terminal/session library and C ABI for
  embedding Bloodtty's terminal engine in other applications.
- **Distribution:** macOS signed/notarized DMG/zip, Homebrew cask, automatic
  update checks via a Sparkle 2 signed appcast; Linux signed apt
  repository, AppImage, Flatpak, RPM and AUR, with package-manager updates.
- **Compatibility:** Git, SSH, Docker, Node.js, Python, Vim/Neovim, tmux,
  Claude Code, Codex CLI, and standard xterm behavior.

## After 1.0

New protocol work, additional native integrations, performance improvements,
and community-requested features. Windows is not a supported platform.
