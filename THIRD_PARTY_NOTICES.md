# Third-party notices

Bloodtty is licensed under the MIT License (see [`LICENSE`](LICENSE)).
It depends on and redistributes parts of the following open-source works.

## Blood

- **Project:** [anomalyco/blood](https://github.com/anomalyco/blood)
- **Used for:** compiler toolchain, standard library, locked packages
  (`abi`, `http`, `image`, `log`, `pty`, `schedule`, `tls`, `tls.io`, `toml`)
  and vendored `pkg/ui/**` and `pkg/vt/**` from Blood v0.0.19
- **License:** MIT, Copyright (c) 2026 Anomaly
- **Files:** `licenses/blood/LICENSE`, `licenses/blood/UPSTREAM-LICENSE`,
  `licenses/blood/THIRD-PARTY-NOTICES.md`, `licenses/blood/UNICODE-LICENSE.txt`
- **Vendored changes:** see [`pkg/UPSTREAM.md`](pkg/UPSTREAM.md)

The Blood toolchain's third-party notices cover Unicode data (Unicode License
V3), notcurses, Project Wycheproof, and other components used by the compiler
and standard library.

## Ghostty documentation and compatibility

- **Project:** [ghostty-org/ghostty](https://github.com/ghostty-org/ghostty)
- **Used for:** documentation text for Ghostty config options and actions used by
  `+explain-config` (`assets/ghostty_docs.jsonl`, `assets/ghostty_docs.z`), and
  compatibility with Ghostty's configuration, themes, keybindings and actions
- **License:** MIT, Copyright (c) 2024 Mitchell Hashimoto, Ghostty contributors
- **Files:** `licenses/ghostty/LICENSE`

Bloodtty is an independent project and is not affiliated with or endorsed by
Ghostty or Anomaly.

## wgpu-native

- **Project:** [gfx-rs/wgpu-native](https://github.com/gfx-rs/wgpu-native)
- **Used for:** Vulkan rendering backend bundled with Linux builds
  (`libwgpu_native.so`, version 29.0.1.1)
- **License:** MIT OR Apache-2.0, Copyright (c) 2021 The gfx-rs developers
- **Files:** `licenses/wgpu-native/LICENSE.MIT`,
  `licenses/wgpu-native/LICENSE.APACHE`

## Fonts and system libraries

Bloodtty does not bundle fonts. It uses the fonts installed on your system
through AppKit/CoreText on macOS, DirectWrite on Windows, and
Fontconfig/FreeType/HarfBuzz on Linux.
