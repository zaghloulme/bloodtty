# Embedding Bloodtty

Bloodtty ships an embeddable headless terminal core in [`embed/`](embed/README.md) (package `bloodtty.embed`, namespace `bloodtty.embed`, version `1.0.0`), analogous in purpose to `libghostty`: it wraps the pure-Blood `pkg/vt` VT500/xterm engine and the locked `pkg/pty` package without pulling in the desktop UI, GPU renderer, or config stack.

## What you get

- **Pure-Blood API** (`embed/terminal.blood`):
  - Create with size, scrollback, and theme: `Config`, `Theme` (`Dark`/`Light` plus custom palettes), `Terminal.new`, `Terminal.with_config`, `Terminal.default`.
  - Drive it headlessly: `feed` / `feed_str`, `resize` / `resize_with_pixels`, `scroll`, `reset`, `clear_scrollback`.
  - Read state: `snapshot` / `snapshot_into` (`vt.Snapshot` incremental renderer data), `line`, `lines`, `scrollback_line`, `dump_plain`, `dump_vt`, `cursor`, `size`, `title`, `icon_title`, `cwd`, `theme`, `is_alt_screen`.
  - Input encoding: `encode_key`, `encode_mouse`, `encode_paste`, `encode_focus`, `check_paste`, `encode_clipboard_reply`.
  - Clipboard hooks: OSC 52 events are separated into `ClipboardEvent` values (`Write { selection, text }` decoded from base64, `Query`, `Clear`, `Rejected`) retrievable with `take_clipboard`; all other events drain with `drain_events`.
  - Free-function aliases for C-style/headless use: `terminal_new`, `terminal_with_config`, `terminal_feed`, `terminal_resize`, `terminal_snapshot`, `terminal_line`, `terminal_title`, `terminal_cwd`, `terminal_encode_key`, `terminal_free`.
- **Optional local PTY session** (`embed/session.blood`): linear `Session` over `pty.Pty` with `spawn`/`spawn_with_env`, `read_within`, `feed_terminal`, `write`/`write_str`, `encode_key`/`encode_mouse`/`encode_paste`/`encode_focus`, `resize`, `try_wait`, `signal`, `wait_handle`, `process_id`, `is_eof`, `close`/`kill_and_close`.
- **C ABI** (`embed/c_api.blood`): `@export`-based library with opaque handles and a generated C header — `bt_embed_version`, `bt_embed_abi_version`, `bt_terminal_new`, `bt_terminal_feed`, `bt_terminal_resize`, `bt_terminal_write_dump`, `bt_terminal_snapshot_text`, `bt_terminal_title`, `bt_terminal_cwd`, `bt_terminal_size`, `bt_terminal_free`. No C shim is required; Blood `@export` works with Blood `0.0.21`.
- **Example**: `embed/examples/headless.blood` (`blood run embed`) and `embed/examples/c_driver.c` for the C library.

## Quick start (Blood)

```blood
let t: bloodtty.embed.Terminal =
    bloodtty.embed.Terminal.with_config(bloodtty.embed.Config.new(24u64, 80u64))
t.feed_str("hello \x1b[1;32mworld\x1b[0m\r\n\x1b]0;Embed Demo\x07")
let text: str = t.line(0u64)
let snap: vt.Snapshot = t.snapshot()
bloodtty.embed.terminal_free(move t)
```

A host process wires `t.feed(ptysession_bytes)` from its own event loop, then reads `snap`, `t.line(...)`, `t.title()`, `t.cwd()`, or `t.take_clipboard()`. For a local shell, pair it with `Session`:

```blood
let t = bloodtty.embed.Terminal.new(24u64, 80u64)
let s = bloodtty.embed.Session.spawn("/bin/sh", [], "", t.size())?
errdefer { let _ = bloodtty.embed.Session.kill_and_close(move s) }
let got = s.feed_terminal(mut t, 100i64)?
```

## Quick start (C)

```sh
blood build embed --emit staticlib --emit-header embed/bloodtty_embed.h -o libbloodtty_embed.a
clang -std=c11 -Wall -Wextra -Werror -I. embed/examples/c_driver.c libbloodtty_embed.a -lpthread -lm -o c_driver
./c_driver
```

```c
uint64_t term = bt_terminal_new(80u, 24u);
bt_terminal_feed(term, (const uint8_t *)"\x1b]0;Demo\x07hello\r\n", 16);
uint8_t buf[4096];
int64_t n = bt_terminal_snapshot_text(term, buf, sizeof buf);
bt_terminal_free(term);
```

Return conventions follow Blood's native library trap firewall: `1` = success, negative = error, `0` = trap sentinel (check `blood_last_trap_code()`); text buffers are length-delimited UTF-8, not NUL-terminated; byte-query functions return the full required length and write only the prefix fitting the buffer, so `(NULL, 0)` measures first. The C ABI uses `(cols, rows)` argument order, clamps dimensions to `1..=4096`, and bounds feed to 16 MiB, dump rows to 10,000, pending events to 4096, and clipboard to 64 events/1 MiB decode. Handles are thread-pinned: create, use, and free on the same thread.

## Build, test, and artifacts

```sh
blood pkg fetch
blood check
blood test embed
blood run embed

blood build embed --emit staticlib --emit-header embed/bloodtty_embed.h -o libbloodtty_embed.a
blood build embed --emit cdylib --emit-header embed/bloodtty_embed.h -o libbloodtty_embed.dylib
```

Verified on macOS arm64 with Blood `0.0.21`: workspace `blood check`, the 7 embed tests (including PTY session spawn and C ABI lifecycle/error tests), the headless example, and both `staticlib`/`cdylib` C ABI artifacts build and run against `embed/examples/c_driver.c`. `blood build --dev bloodtty.main` and `blood build --dev bloodtty.cli.main` are unaffected.

## Integration notes and limitations

- `embed` depends only on `vt` and the locked `pty` package; it intentionally excludes `ui`, `ui.terminal`, `ui.desktop`, `http`, `image`, and `core`. Hosts that need a rendered pane should compose `ui.terminal` above `pkg/vt`; hosts needing a headless emulator, local PTY, or C ABI should use `embed`.
- The C ABI is intentionally minimal (dark theme, default scrollback, no input encoding/clipboard/PTY exports yet); richer features are in the pure-Blood API. Theme changes via Blood `set_theme`/`set_palette`; custom scrollback via `Config.with_scrollback`.
- Session behavior inherits `pkg/pty`: POSIX PTY or Windows ConPTY, no Wasm support. No background I/O thread, IME, Kitty image rendering, URL detection, or shell integration is included; `feed` and `take_clipboard` are polling-based and queue extras are bounded/dropped.
- C ABI native libraries follow Blood `0.0.21` target support: `staticlib` on Apple arm64 and Linux x86-64/arm64 (glibc/musl), `cdylib` for shared libraries; Wasm builds of `embed` were not validated. Full details, API tables, bounds, and build instructions are in [`embed/README.md`](embed/README.md).
