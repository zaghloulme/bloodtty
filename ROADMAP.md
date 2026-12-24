# Bloodtty Roadmap

Bloodtty targets macOS and Linux. The 1.0 release focuses on Ghostty-class
performance, native platform feel, modern terminal protocols, and painless
installation and updates.

## 1.0 — shipping now

- **Performance:** Metal on macOS, wgpu/Vulkan on Linux, multithreaded PTY
  workers, synchronized rendering, efficient idle rendering.
- **Native macOS:** AppKit/Metal UI, native menus and conventions, window
  state restore, Quick Terminal, AppleScript/Shortcuts integration, Quick
  Look preview, Secure Keyboard Entry and automatic secure input.
- **Linux:** Wayland/X11 + Vulkan, custom titlebar/tabs, xdg-open/reveal,
  D-Bus notifications, accessibility, fractional scaling, Quick Terminal on
  Wayland where the compositor supports layer-shell/global shortcuts.
- **Tabs and splits:** multi-window, tabs, horizontal/vertical splits,
  resize, zoom/equalize, drag reorder, rename and color tabs, prompt titles.
- **Shell integration:** zsh, bash, fish, Nushell, Elvish — CWD tracking,
  prompt marks/jump, resize-safe prompts, new splits in current directory.
- **Customization:** full Ghostty config compatibility, hundreds of bundled
  themes, custom themes, live light/dark switching, fonts and ligatures,
  opacity/background effects, padding, cursor, scrollback, keybindings,
  live config reload.
- **Modern terminal protocols:** Kitty graphics, Kitty keyboard protocol,
  DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard, host
  dark/light notifications, Unicode grapheme handling.
- **Security & usability:** safe paste, password-prompt detection, secure
  input, configurable clipboard behavior, accessible UI, automatic shell
  detection.
- **Embeddable core:** documented terminal/session library and C ABI for
  embedding Bloodtty's terminal engine in other applications.
- **Distribution:** macOS signed/notarized DMG/zip, Homebrew cask, Sparkle
  auto-updates; Linux signed apt repository, AppImage, Flatpak, RPM and AUR,
  with automatic updates.
- **Compatibility:** Git, SSH, Docker, Node.js, Python, Vim/Neovim, tmux,
  Claude Code, Codex CLI, and standard xterm behavior.

## After 1.0

Sparkle/new protocol work, additional native integrations, performance
improvements, and community-requested features. Windows is not a supported
platform for 1.0.
