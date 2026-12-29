# Embedding Bloodtty

`embed/` exposes Bloodtty's terminal and session engine as a reusable library with a small C ABI. It is suitable for host applications written in C, C++, Swift, Rust, Go or any language with C interop.

The engine owns terminal state, VT parsing, scrollback, selection, clipboard/reply events and optional PTY sessions. The host application owns windows, rendering and input. The full Bloodtty app is not required.

## What is included

- `bt_terminal_*` C ABI exported from `libbloodtty_embed` (`embed/c_api.blood`).
- Generated header via `blood build --emit-header <path>`.
- Pure-Blood terminal and PTY session wrappers in `embed/terminal.blood` and `embed/session.blood`.
- Examples: [`examples/minimal.c`](examples/minimal.c) and [`examples/c_driver.c`](examples/c_driver.c).

## Build and run the minimal example

```sh
mkdir -p target/embed-minimal
cd embed
blood build --emit=cdylib --emit-header ../target/embed-minimal/bloodtty_embed.h \
  -o ../target/embed-minimal/libbloodtty_embed.dylib
cd ..
clang -O2 -Wall -Wextra -o target/embed-minimal/minimal \
  embed/examples/minimal.c -Itarget/embed-minimal \
  target/embed-minimal/libbloodtty_embed.dylib \
  -Wl,-rpath,target/embed-minimal
target/embed-minimal/minimal
```

The minimal example creates an 80×24 terminal, feeds styled text, prints the plain snapshot and frees the handle.

## Lifecycle

1. `bt_terminal_new(cols, rows)` creates a terminal and returns an opaque handle.
2. `bt_terminal_feed(handle, data, len)` feeds terminal output bytes.
3. `bt_terminal_resize(handle, cols, rows)` or `bt_terminal_resize_with_pixels(...)` updates the grid.
4. `bt_terminal_snapshot_text` / `bt_terminal_write_dump` read rendered state; `bt_terminal_title`, `bt_terminal_cwd` and `bt_terminal_size` query metadata.
5. Drain host work with `bt_terminal_take_replies`, `bt_terminal_take_window_op`, `bt_terminal_take_resize`, clipboard and print helpers as needed.
6. `bt_terminal_free(handle)` releases the terminal on the same thread that created it.

The generated header is authoritative for signatures and bounds. Returned byte buffers are length-delimited and may contain NUL or non-UTF-8 controller data. If a destination buffer is too small, `take_*`/snapshot helpers return the required length without overflowing the buffer.

## Threading

Call each handle from one foreign thread at a time. The library uses Blood's foreign-thread runtime: call `blood_thread_enter()` once on a new thread before using handles created or shared there, and call `blood_thread_leave()` when the thread exits. The generated header also documents the pointer-aliasing contract.

## Host events

- `bt_terminal_take_replies`: terminal replies (DA, DSR, DECRQM, XTWINOPS, OSC color queries, etc.).
- `bt_terminal_take_window_op`, `bt_terminal_take_resize`: window manipulation and resize requests.
- `bt_terminal_take_clipboard_event` / `bt_terminal_reply_clipboard`: OSC 52 clipboard requests.
- `bt_terminal_take_print`: Media Copy/controller/autoprint output.
- `bt_terminal_set_pointer`, `bt_terminal_set_window_geometry`, `bt_terminal_set_window_iconified`: host feedback for locator and XTWINOPS state.
- `bt_terminal_set_theme` / `bt_terminal_set_base_color`: Xterm/default palette selection.

## Limitations

- The C ABI exposes the terminal engine and metadata, not the AppKit window or Metal renderer. Hosts bring their own UI.
- Hosts poll for events and clipboard work; there is no background reader thread.
- The session wrapper is optional and uses POSIX PTYs on macOS.
- ABI-breaking changes follow semantic versioning after 1.0.
