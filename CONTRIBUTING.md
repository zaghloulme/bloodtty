# Contributing

Thanks for helping improve Bloodtty. Bug reports, platform testing, docs
improvements, and focused pull requests are welcome.

## Reporting bugs

Open a GitHub issue with:

- your operating system and version (macOS version/architecture, Linux
  distribution/display server/Vulkan driver, or Windows version),
- the Bloodtty version (`bloodtty +version`),
- the exact configuration if relevant (`bloodtty +show-config --changes-only`),
- steps to reproduce and what you expected instead.

For terminal rendering or input issues, include the program running inside the
terminal and a minimal escape sequence or command if possible.

## Development

Bloodtty is written in [Blood](https://github.com/anomalyco/blood) and pins
compiler `0.0.21` in `workspace.blood`.

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.21
export PATH="$HOME/.blood/bin:$PATH"
```

On macOS and Linux, Blood installs prebuilt toolchains. On Windows, install
LLVM/Clang, Visual Studio Build Tools with the Windows SDK, and the Blood
Windows archive as described in Blood's Windows guide.

Common commands:

```sh
blood pkg fetch
blood check
blood lint bloodtty core cli
scripts/lint.sh
```

Build and package locally:

```sh
# macOS universal app, zip, and DMG
scripts/package-mac-release.sh --version 0.1.0

# macOS development bundle (host architecture)
scripts/package-mac.sh --dev --unsigned

# Linux x86_64 tar.gz and .deb
scripts/package-linux.sh --version 0.1.0

# Windows x86_64 zip
pwsh scripts/package-windows.ps1 -Version 0.1.0
```

The CI workflow in `.github/workflows/build.yml` builds and smoke-tests all
three platforms for every change. Releases are cut by pushing a `vX.Y.Z` tag;
the workflow uploads the platform archives and `SHA256SUMS.txt` to the GitHub
Release.

## Platform notes

- **Core and CLI:** `core/` is platform-neutral Blood. `cli/main.blood` is the
  launcher; on POSIX it replaces itself with the GUI, and on Windows it runs
  the sibling `bloodtty-gui.exe` and forwards the exit code.
- **macOS:** vendored `pkg/ui` uses AppKit/Metal. The process entry also links
  `mac_launch_opt.m` (WritingTools/Siri popup suppression) and
  `bt_quit_posix.c`.
- **Linux:** `pkg/ui/linux` needs Wayland/X11, Vulkan/wgpu-native, FreeType,
  HarfBuzz, and Fontconfig development packages. The packaged build bundling
  `libwgpu_native.so` uses small wrapper launchers to set `LD_LIBRARY_PATH` and
  `BLOODTTY_RESOURCES_DIR`.
- **Windows:** `pkg/ui/win` uses Direct3D 12, DirectComposition, DirectWrite,
  IMM32, and UIA. `pkg/pty` uses ConPTY. Right-click context menus are wired
  in all three host shells.

If you change a vendored file under `pkg/ui/**` or `pkg/vt/**`, note the local
change in `pkg/UPSTREAM.md` so it can be carried forward on the next sync.

## Pull request checklist

- `blood check` and `blood lint bloodtty core cli` pass.
- `scripts/lint.sh` passes.
- New platform-specific code compiles on that platform (CI will test macOS,
  Linux, and Windows).
- Keep changes focused; avoid unrelated formatting churn and generated
  artifacts unless they are release assets.

## License

By contributing, you agree that your contributions are licensed under the MIT
License in [`LICENSE`](LICENSE).
