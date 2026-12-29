# Contributing to Bloodtty

Thanks for helping make Bloodtty a better native macOS terminal.

## Quick checks

Before opening a pull request, run:

```sh
scripts/lint.sh
scripts/embed-smoke.sh
```

When changing the VT engine, also run:

```sh
scripts/esctest.sh --expected-terminal=xterm --xterm-checksum=411 --xterm-reverse-wrap=411 --xterm-margin-opts=7 --options xtermWinopsEnabled disableWideChars --timeout=0.2
```

When changing the macOS app/window host, run:

```sh
blood build --dev bloodtty.main -o target/check-gui
python3 scripts/macos-window-smoke.py --bloodtty-gui target/check-gui
```

## Good contribution areas

- Reproducible bug reports with a minimal command, config snippet and `bloodtty +version` output.
- Documentation fixes, especially in `docs/` on the website repository.
- AppleScript recipes and examples under `examples/applescript/`.
- Embedding examples using the C ABI under `embed/examples/`.
- VT conformance tests and fixes; keep advertised Device Attributes limited to features that are actually implemented.
- Native macOS UI, accessibility and performance improvements with measured before/after results.

## Expectations

- Keep changes focused and explain the user-visible effect.
- Add or update tests for behavior changes.
- Never claim superiority over another terminal without reproducible, same-host measurements.
- Keep Bloodtty macOS-only and preserve the no-telemetry promise.
- Be respectful in issues, discussions and reviews.

## Reporting bugs

Use the bug report template and include:

- Bloodtty version (`bloodtty +version`)
- macOS version and Apple Silicon / Intel
- exact steps or control sequence to reproduce
- expected vs actual behavior
- logs or a screenshot when useful

## Security

Please report security issues privately through GitHub security advisories instead of public issues. See `.github/SECURITY.md`.
