# Vendored upstream Blood packages

The `pkg/ui` family (`ui`, `ui.authority`, `ui.desktop`, `ui.doc`, `ui.handoff`,
`ui.render_plan`, `ui.tokens`, `ui.terminal`) and `pkg/vt` are copied from Blood
`v0.0.19` (`2d107f137191b2c89b36998034017627a48fbf34`, tag `refs/tags/v0.0.19`).

Upstream source: <https://github.com/anomalyco/blood>
License: MIT (`Copyright (c) 2026 Anomaly`), see `pkg/UPSTREAM-LICENSE`.

## Local changes on top of upstream

- `pkg/ui/mac/metal_mac.m`: cap `CAMetalLayer.maximumDrawableCount` at 2, start
  the glyph atlas at 1024² with GPU-idle 2048² growth and glyph-map rehash,
  make the glyph map and label caches lazy/compact, and start glyph staging at
  64 KiB.
- `pkg/ui/mac/shell_mac.m`: lazy `NSVisualEffectView` creation, native window
  translucency (`blood_ui_set_translucent`), and right-click button events.
- `pkg/ui/{host/abi.blood,ui_host_abi_gen.h,window/shell.blood}`: add
  `Window.set_translucent`; `pkg/ui/linux/shell_linux.c` and
  `pkg/ui/win/shell_win.c` provide the matching host stub.
- `pkg/ui/linux/{shell_linux.c,shell_linux.h,wayland_linux.c,x11_linux.c}` and
  `pkg/ui/win/shell_win.c`: right/middle mouse button events for the context
  menu.
- `pkg/ui/linux/{a11y_linux.c,shell_linux.c,shell_linux.h,ui_linux.h,wayland_linux.c,x11_linux.c}`:
  enable AT-SPI2 accessibility over libdbus with the accessible tree, focus,
  actions, text, announcements, and cache registration.
- `pkg/ui/terminal/transport.blood`: Bloodtty demo banner and links.
- `pkg/vt/protocol/osc_ext.blood`, `pkg/vt/ops.blood`, `pkg/vt/protocol/dcs.blood`,
  `pkg/ui/terminal/session.blood`: OSC 52 clipboard parsing/actions and
  `xterm-bloodtty` terminal name.
- Production-only vendoring: upstream tests, smoke harnesses, test batches and
  test deps are pruned from this tree.

Upstream source: <https://github.com/anomalyco/blood>
License: MIT (`Copyright (c) 2026 Anomaly`), see `pkg/UPSTREAM-LICENSE`.
