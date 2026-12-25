# Bloodtty FAQ

### What is Bloodtty?

A native terminal emulator for macOS and Linux, written in [Blood](https://github.com/anomalyco/blood). It uses AppKit and Metal on macOS and Wayland/X11 with wgpu/Vulkan on Linux.

### Who maintains it?

Zaghloul ([@zaghloulme](https://github.com/zaghloulme)). It is an independent project built on Blood.

### What platforms are supported?

macOS 15+ (universal Apple Silicon and Intel) and Linux x86_64 with Wayland or X11 and a working Vulkan driver. Windows is not supported.

### Is it free?

Yes. MIT licensed, with no paid tier or feature gating.

### Does it collect telemetry?

No. There is no analytics, telemetry or crash reporting.

### How does configuration work?

Bloodtty reads TOML from `~/.config/bloodtty/config.toml` (or `$XDG_CONFIG_HOME/bloodtty/config.toml`). Native `snake_case` and hyphenated keys are accepted; saves reload live. `bloodtty --config <path>` selects another file. Commands: `+show-config`, `+validate-config`, `+explain-config`, `+edit-config`.

### How do updates work?

macOS builds check an EdDSA-signed Sparkle 2 appcast by default; delete `auto-update = "off"` in config to disable checks. Linux packages update through apt, RPM, Flatpak or AppImage tools. Release artifacts and `SHA256SUMS.txt` are on GitHub Releases.

### How is Quick Terminal supported on Linux?

Wayland uses a `zwlr_layer_shell_v1` drop-down when the compositor supports it and XDG Desktop Portal GlobalShortcuts where available. X11 uses `quick_terminal_hotkey` (XGrabKey). The `toggle_quick_terminal` action works as a fallback on both.

### Does Linux have accessibility?

Yes. AT-SPI2 is exposed over D-Bus for screen readers such as Orca when an accessibility bus is present.

### Why does Bloodtty warn about software Vulkan?

If the system only provides a CPU Vulkan driver (lavapipe/llvmpipe), Bloodtty switches to a reduced-effects 30 fps renderer. For full quality, install a GPU Vulkan driver. `BLOODTTY_GPU_INFO=1` prints the selected adapter.

### Can Bloodtty be embedded?

Yes. `embed/` exposes a pure-Blood terminal/session API and a small C ABI. See `EMBEDDING.md`.

### Where are release notes?

On the [releases page](https://bloodtty.org/releases/) and GitHub Releases.
