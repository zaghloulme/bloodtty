# `bloodtty.embed`

Embeddable terminal core for Bloodtty v1.0, in the spirit of `libghostty`: a headless VT500/xterm terminal engine with a pure-Blood API, an optional local PTY session module, and a C ABI library. It depends only on `vt` and the locked `pty` package (plus `std`) and does not pull in the desktop UI, renderer, GPU stack, or config parser.

## Layout

| File | Purpose |
| --- | --- |
| `embed/package.blood` | Workspace package `bloodtty.embed` (version `1.0.0`, namespace `bloodtty.embed`) |
| `embed/terminal.blood` | `Config`, `Theme`, `Terminal`, `ClipboardEvent`, free functions (`terminal_new`, `terminal_feed`, ...) |
| `embed/session.blood` | Optional `Session` wrapper for spawning and driving a local PTY (`pty.Pty`) |
| `embed/c_api.blood` | `@export` C ABI with opaque handles (`bt_embed_*`, `bt_terminal_*`) |
| `embed/examples/headless.blood` | Headless feed/snapshot/clipboard/input example (`blood run embed`) |
| `embed/examples/c_driver.c` | Minimal C11 consumer of the generated header and static/shared library |
| `embed/terminal_tests.blood`, `embed/c_api_tests.blood` | Tests (`blood test embed`) |

## Blood API

```blood
let t: bloodtty.embed.Terminal =
    bloodtty.embed.Terminal.with_config(bloodtty.embed.Config.new(24u64, 80u64).with_theme(.Light))
t.feed_str("hello \x1b[1;32mworld\x1b[0m\r\n\x1b]0;My Terminal\x07")
let line: str = t.line(0u64)
let snap: vt.Snapshot = t.snapshot()
let cursor: vt.Cursor = t.cursor()
let title: str = t.title()
let cwd: str = t.cwd()
t.resize(30u64, 100u64)
bloodtty.embed.terminal_free(move t)
```

Rows/columns follow `vt` argument order (`rows, cols`) for Blood APIs. The C ABI follows the `bt_terminal_new(cols, rows)` / `bt_terminal_resize(handle, cols, rows)` order documented below.

### Creation and configuration

- `Config { rows, cols, scrollback, theme, color_scheme }` with `Config.new(rows, cols)`, `Config.default()`, `Config.with_scrollback(vt.Scrollback)`, `Config.with_theme(Theme)`, `Config.with_color_scheme(vt.ColorScheme)`.
- `Theme.Dark` and `Theme.Light` (`Theme.palette(theme) -> vt.Palette`, `Theme.named("dark"|"light")`). Custom palettes go through `Terminal.set_palette(move palette)` or `t.term.set_palette(...)`.
- `Terminal.new(rows, cols)`, `Terminal.default()`, `Terminal.with_config(cfg)`, plus free functions `terminal_new`, `terminal_with_config`, `terminal_free`.
- Scrollback is `vt`'s paged, byte-capped model: `.Disabled`, `.Lines(n)` (byte-budget target), or `.Bytes(n)`; default is 10,000 lines on native targets (2,000 on wasm32) with `vt`'s 1 GiB cell-storage cap.

### Feed, resize, read

- `feed(data: [u8])`, `feed_str(str)`, `feed_with_kitty_step(data)` / `complete_kitty_transfer(payload)` for non-direct Kitty `t=f/t=t/t=s` transfers.
- `resize(rows, cols)`, `resize_with_pixels(rows, cols, Option<vt.PixelSize>)`, `reset()`, `scroll(vt.ScrollTarget)`, `clear_scrollback()`.
- `snapshot() -> vt.Snapshot`, `snapshot_into(mut out)`, `size()`, `rows()`, `cols()`, `cursor()`, `is_alt_screen()`, `scrollback_len()`.
- `line(row) -> str`, `lines() -> Vec<str>` (visible viewport), `scrollback_line(index)`, `dump_plain(max_scrollback_rows)`, `dump_vt(max_scrollback_rows)`.
- `title()`, `icon_title()`, `cwd()`, `theme()`, `set_theme(Theme)`, `set_palette(vt.Palette)`, `set_color_scheme(vt.ColorScheme)`.
- The public `term: vt.Terminal` field is an escape hatch to the full `vt` API.

### Input and clipboard hooks

- `encode_key(vt.KeyEvent, vt.OptionAsAlt) -> std.bytes.Bytes`, `encode_mouse(vt.MouseEvent)`, `encode_paste(str)`, `encode_focus(bool)`, `check_paste(str) -> vt.PasteCheck`.
- On every `feed`, pending `vt` events are drained into an internal bounded queue (`MAX_PENDING_EVENTS = 4096`, oldest extras dropped). `drain_events(mut out)` returns non-clipboard events (`Bell`, `Title`, `Cwd`, `Reply`, `PromptMark`, ...).
- OSC 52 clipboard events are separated into `take_clipboard() -> Vec<ClipboardEvent>` (bounded to 64 per drain): `.Write { selection, text }` is base64-decoded to UTF-8 (max 1 MiB base64), `.Query { selection }`, `.Clear { selection }`, or `.Rejected { selection }` for invalid UTF-8/oversized payloads. Answer queries with `encode_clipboard_reply(selection, base64_text, term)`, which formats OSC 52 using `vt.osc_ext_format_osc52_reply`.
- Clipboard handling is event-queue based rather than a stored callback: call `take_clipboard()` after feeding and forward the results to the host clipboard (or wire the same calls into your own callback loop). `drain_events`/`take_clipboard` are the hooks; no `unsafe` or host dependency is required.

### Local PTY session (`embed/session.blood`)

```blood
let cfg = bloodtty.embed.Config.new(24u64, 80u64)
let t: bloodtty.embed.Terminal = bloodtty.embed.Terminal.with_config(cfg)
let s: bloodtty.embed.Session =
    bloodtty.embed.Session.spawn("/bin/sh", [], "", t.size())?
errdefer { let _ = bloodtty.embed.Session.kill_and_close(move s) }
let n: u64 = s.feed_terminal(mut t, 200i64)?
s.encode_key(t, vt.KeyEvent { key: .Char('l'), mods: vt.KeyMods { ctrl: true, ..vt.KeyMods.none() } }, .None)?
let status: pty.ExitStatus = bloodtty.embed.Session.close(move s)
```

`Session` is linear (it owns a `pty.Pty`; always consume it with `close` or `kill_and_close`). APIs: `spawn`, `spawn_with_env` (overlays `TERM=xterm-256color` and `COLORTERM=truecolor`), `read_within`, `feed_terminal`, `write`, `write_str`, `encode_key`, `encode_mouse`, `encode_paste`, `encode_focus`, `resize`, `try_wait`, `is_eof`, `wait_handle`, `process_id`, `signal`, `close`, `kill_and_close`. It needs `pty.PtySys` and `std.os.Libc`; on POSIX these come from the locked `pty` package's `pty.c`, on Windows from ConPTY, and Wasm fails with `ENOSYS`.

## C ABI

`embed/c_api.blood` exports C-callable functions using Blood `@export`; no C shim is needed. Generated header (`--emit-header`) declares them with `blood_last_trap_code()`, `blood_last_trap_msg()`, `blood_cdylib_last_trap()`, `blood_thread_enter()`, and `blood_thread_leave()`.

| Export | Semantics |
| --- | --- |
| `uint32_t bt_embed_version(void)` | Packed version `major<<16 \| minor<<8 \| patch`; `0x00010000` = `1.0.0` |
| `uint32_t bt_embed_abi_version(void)` | ABI version, currently `1` |
| `uint64_t bt_terminal_new(uint32_t cols, uint32_t rows)` | Creates a dark-theme terminal with default scrollback; dimensions clamp to `1..=4096`. Returns opaque handle, `0` on failure/trap |
| `int32_t bt_terminal_feed(uint64_t h, const uint8_t *data, size_t len)` | Feeds bytes (`len` up to `BT_MAX_FEED_BYTES` = 16 MiB). Returns `1` ok, `-1` bad handle, `-2` too large |
| `int32_t bt_terminal_resize(uint64_t h, uint32_t cols, uint32_t rows)` | Resizes and reflows; zero dimension returns `-3`; oversized dimensions clamp to `1..=4096`; returns `1` ok, `-1` bad handle |
| `int64_t bt_terminal_write_dump(uint64_t h, uint32_t format, uint64_t max_rows, uint8_t *out, size_t out_len)` | `format == 0` plain text, nonzero replayable VT. `max_rows` clamps to 10,000. Writes up to `out_len` bytes, returns full required byte length (`>= 0`), `-1` bad handle. Pass `(NULL, 0)` to measure |
| `int64_t bt_terminal_snapshot_text(uint64_t h, uint8_t *out, size_t out_len)` | Active viewport rows joined by `\n` (no trailing newline). Same buffer/return contract |
| `int64_t bt_terminal_title(uint64_t h, uint8_t *out, size_t out_len)` | UTF-8 title bytes, required length |
| `int64_t bt_terminal_cwd(uint64_t h, uint8_t *out, size_t out_len)` | UTF-8 current working directory bytes, required length |
| `uint64_t bt_terminal_size(uint64_t h)` | Packed `(rows << 32) \| cols`; `0` on bad handle/trap |
| `int32_t bt_terminal_free(uint64_t h)` | Drops the handle; returns `1` freed, `-1` invalid/stale/already freed |

### Return and safety conventions

- **`1` is success**, negative values are errors, and **`0` is the native library trap sentinel** (matching Blood's `--cdylib`/`--staticlib` firewall convention; Blood returns zero on a trapped entry). Check `blood_last_trap_code()` immediately on the same thread; `0` means no trap.
- Output buffers are length-delimited UTF-8, not NUL-terminated. They are written only within `out_len`; the return value reports the full byte count so callers can grow and retry. Add a NUL yourself if needed.
- Handles are opaque `uint64_t` values owned by Blood thread-local `std.hot` boxes. Use each handle and free it on the same thread that created it; do not share one handle across threads without external synchronization. Bad, stale, already-freed, or wrong-thread handles fail cleanly with `-1`/`0`; double free returns `-1`.
- `(NULL, 0)` is an empty slice (valid); `NULL` with nonzero length traps in the Blood boundary and returns the zero sentinel. Keep all pointer/length pairs valid for the duration of the call.
- Bound limits: feed `<= 16 MiB` per call; dump rows clamped to 10,000; terminal dimensions clamp to `1..=4096`; scrollback respects `vt`'s 1 GiB cell cap; pending events `<= 4096`; clipboard `<= 64` events and `<= 1 MiB` base64 decode.
- The C ABI intentionally stays small: it creates a dark terminal with default scrollback and exposes feed/resize/text queries/title/cwd/size/free/version. Use the pure-Blood API for light/custom themes, custom scrollback, key/mouse/paste encoding, clipboard extraction, snapshot structures, Kitty transfers, and PTY sessions.

## Build and test

```sh
blood check
blood test embed
blood run embed

blood build embed --emit staticlib --emit-header embed/bloodtty_embed.h -o libbloodtty_embed.a
blood build embed --emit cdylib --emit-header embed/bloodtty_embed.h -o libbloodtty_embed.dylib
```

- Verified on macOS arm64 with Blood `0.0.21`: both `--emit staticlib` and `--emit cdylib` succeed, `--emit-header` produces `bloodtty_embed.h`, and a C11 driver links and runs against both artifacts (`clang -std=c11 -I. ... -lpthread -lm`).
- Blood `0.0.21` `--emit staticlib` supports Linux x86-64/arm64 (glibc/musl; not Android) and Apple arm64 targets; `--emit cdylib` is the shared-library option (use `libbloodtty_embed.so` on Linux, `libbloodtty_embed.dylib` on macOS, `bloodtty_embed.dll` on Windows).
- C example:

```sh
clang -std=c11 -Wall -Wextra -Werror -I. embed/examples/c_driver.c libbloodtty_embed.a -lpthread -lm -o c_driver
./c_driver
```

- `blood run embed` runs the entry from `embed/examples/headless.blood` (`bloodtty.embed.main`).

## Integration notes and limitations

- **No desktop UI dependency:** this package does not depend on `ui`, `ui.terminal`, `ui.desktop`, `http`, `image`, or `core`. For a rendered pane/widget, continue to use `ui.terminal` on top of `pkg/vt`; `embed` is the headless core/session/C ABI surface for hosts embedding a terminal in another application.
- **C ABI limitations:** no C entry yet for theme/palette changes, custom scrollback, input encoding, clipboard extraction, or PTY spawning; those are pure-Blood APIs. The C ABI uses default scrollback (`10,000` lines native) and a dark palette.
- **Session limitations:** PTY behavior follows `pkg/pty` (POSIX PTY or Windows ConPTY; no Wasm support). `Session.spawn` overlays `TERM`/`COLORTERM`; no shell integration, URL link detection, Kitty graphics rendering, or IME is included here.
- **Host integration:** events and clipboard samples are delivered by polling (`drain_events`, `take_clipboard`); there is no background reader thread. Call `feed` from your event loop, then use `take_clipboard` / `encode_clipboard_reply` for host clipboard integration. Unconsumed queues are bounded and drop extras.
- **Wasm:** the pureBlood `vt` engine is portable, but the C ABI/library builds and `Session` are native-only in this package; Wasm builds were not validated for `embed`.
