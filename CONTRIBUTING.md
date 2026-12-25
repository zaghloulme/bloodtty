# Contributing

Thanks for helping improve Bloodtty. Bug reports, platform testing, docs
improvements, and focused pull requests are welcome.

## Reporting bugs

Open a GitHub issue with:

- your operating system and version (macOS version/architecture, or Linux
  distribution/display server/Vulkan driver),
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
scripts/package-mac-release.sh --version 1.0.1

# macOS development bundle (host architecture)
scripts/package-mac.sh --dev --unsigned

# Linux x86_64 tar.gz and .deb
scripts/package-linux.sh --version 1.0.1

```

`.github/workflows/build.yml` runs lint and Linux smoke tests on every push and
pull request. Pushing a `vX.Y.Z` tag runs `.github/workflows/release.yml`, which
builds and signs the Linux repositories and AppImage, deploys them to Cloudflare
Pages, and publishes the GitHub release. `.github/workflows/macos.yml` is a
manual workflow for macOS packaging and Intel smoke tests.

## Platform notes

- **Core and CLI:** `core/` is platform-neutral Blood. `cli/main.blood` is the
  launcher; on POSIX it replaces itself with the GUI.
- **macOS:** vendored `pkg/ui` uses AppKit/Metal. The process entry also links
  `mac_launch_opt.m` (WritingTools/Siri popup suppression), `mac_update.m`
  (signed appcast update checks), and `bt_quit_posix.c`.
- **Linux:** `pkg/ui/linux` needs Wayland/X11, Vulkan/wgpu-native, FreeType,
  HarfBuzz, and Fontconfig development packages. The packaged build bundling
  `libwgpu_native.so` uses small wrapper launchers to set `LD_LIBRARY_PATH` and
  `BLOODTTY_RESOURCES_DIR`.

If you change a vendored file under `pkg/ui/**` or `pkg/vt/**`, note the local
change in `pkg/UPSTREAM.md` so it can be carried forward on the next sync.

## Pull request checklist

- `blood check` and `blood lint bloodtty core cli` pass.
- `scripts/lint.sh` passes.
- New platform-specific code compiles on that platform (CI tests macOS and
  Linux).
- Keep changes focused; avoid unrelated formatting churn and generated
  artifacts unless they are release assets.

## License

By contributing, you agree that your contributions are licensed under the MIT
License in [`LICENSE`](LICENSE).
