#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>
#include <util.h>

#include "bloodtty_embed.h"

typedef struct {
    uint32_t cols;
    uint32_t rows;
    uint32_t cell_w;
    uint32_t cell_h;
    uint32_t text_w;
    uint32_t text_h;
    uint32_t display_w;
    uint32_t display_h;
    int32_t x;
    int32_t y;
    int iconified;
    int max_active;
    uint32_t max_saved_cols;
    uint32_t max_saved_rows;
    int fullscreen;
    uint32_t fs_saved_cols;
    uint32_t fs_saved_rows;
} Host;

typedef struct {
    uint8_t *data;
    size_t len;
    size_t cap;
} Clipboard;

static int write_all(int fd, const uint8_t *buf, size_t len) {
    size_t off = 0;
    while (off < len) {
        ssize_t n = write(fd, buf + off, len - off);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        off += (size_t)n;
    }
    return 0;
}

static void drain_replies(uint64_t term, int master) {
    uint8_t out[65536];
    for (;;) {
        uint64_t need = bt_terminal_pending_replies_len(term);
        if (need == 0) break;
        if (need > sizeof(out)) {
            fprintf(stderr, "esctest-runner: reply burst too large (%llu bytes)\n",
                    (unsigned long long)need);
            break;
        }
        int64_t n = bt_terminal_take_replies(term, out, sizeof(out));
        if (n <= 0) break;
        if (write_all(master, out, (size_t)n) != 0) break;
    }
}

static void host_sync_geometry(uint64_t term, Host *h) {
    h->text_w = h->cols * h->cell_w;
    h->text_h = h->rows * h->cell_h;
    bt_terminal_set_window_geometry(
        term,
        h->x,
        h->y,
        h->text_w,
        h->text_h,
        h->display_w,
        h->display_h,
        h->cell_w,
        h->cell_h
    );
    bt_terminal_set_window_iconified(term, h->iconified);
}

static void host_set_grid(uint64_t term, Host *h, uint32_t cols, uint32_t rows) {
    if (cols < 1u) cols = 1u;
    if (rows < 1u) rows = 1u;
    if (cols > 2000u) cols = 2000u;
    if (rows > 2000u) rows = 2000u;
    h->cols = cols;
    h->rows = rows;
    h->text_w = cols * h->cell_w;
    h->text_h = rows * h->cell_h;
    (void)bt_terminal_resize_with_pixels(term, cols, rows, h->text_w, h->text_h, 1);
    host_sync_geometry(term, h);
}

static void host_maximize_enter(uint64_t term, Host *h, int mode) {
    if (!h->max_active) {
        h->max_saved_cols = h->cols;
        h->max_saved_rows = h->rows;
        h->max_active = 1;
    }
    uint32_t max_cols = h->display_w / h->cell_w;
    uint32_t max_rows = h->display_h / h->cell_h;
    if (max_cols < 1u) max_cols = 1u;
    if (max_rows < 1u) max_rows = 1u;
    uint32_t cols = h->cols;
    uint32_t rows = h->rows;
    if (mode == 1) {
        cols = max_cols;
        rows = max_rows;
    } else if (mode == 2) {
        rows = max_rows;
    } else if (mode == 3) {
        cols = max_cols;
    }
    host_set_grid(term, h, cols, rows);
}

static void host_fullscreen_enter(uint64_t term, Host *h) {
    if (h->fullscreen) return;
    h->fs_saved_cols = h->cols;
    h->fs_saved_rows = h->rows;
    h->fullscreen = 1;
    uint32_t max_cols = h->display_w / h->cell_w;
    uint32_t max_rows = h->display_h / h->cell_h;
    if (max_cols < 1u) max_cols = 1u;
    if (max_rows < 1u) max_rows = 1u;
    host_set_grid(term, h, max_cols, max_rows);
}

static void host_fullscreen_exit(uint64_t term, Host *h) {
    if (!h->fullscreen) return;
    h->fullscreen = 0;
    host_set_grid(term, h, h->fs_saved_cols, h->fs_saved_rows);
}

static void host_apply_window_op(uint64_t term, Host *h, const int32_t op[4]) {
    int32_t kind = op[0];
    int32_t a = op[1];
    int32_t b = op[2];
    switch (kind) {
        case 1: /* Deiconify */
            h->iconified = 0;
            host_sync_geometry(term, h);
            break;
        case 2: /* Iconify */
            h->iconified = 1;
            host_sync_geometry(term, h);
            break;
        case 3: /* Move */
            h->x = a;
            h->y = b;
            host_sync_geometry(term, h);
            break;
        case 4: { /* ResizePixels: a=width, b=height; -1 omitted, 0 maximize */
            uint32_t target_w = (a < 0) ? h->text_w : (a == 0 ? h->display_w : (uint32_t)a);
            uint32_t target_h = (b < 0) ? h->text_h : (b == 0 ? h->display_h : (uint32_t)b);
            uint32_t cols = target_w / h->cell_w;
            uint32_t rows = target_h / h->cell_h;
            if (cols < 1u) cols = 1u;
            if (rows < 1u) rows = 1u;
            host_set_grid(term, h, cols, rows);
            break;
        }
        case 5: { /* ResizeChars: a=cols, b=rows; -1 omitted, 0 maximize */
            uint32_t max_cols = h->display_w / h->cell_w;
            uint32_t max_rows = h->display_h / h->cell_h;
            if (max_cols < 1u) max_cols = 1u;
            if (max_rows < 1u) max_rows = 1u;
            uint32_t cols = (a < 0) ? h->cols : (a == 0 ? max_cols : (uint32_t)a);
            uint32_t rows = (b < 0) ? h->rows : (b == 0 ? max_rows : (uint32_t)b);
            host_set_grid(term, h, cols, rows);
            break;
        }
        case 6: /* Maximize: a=mode 0 exit,1 both,2 vertical,3 horizontal */
            if (a == 0) {
                if (h->max_active) {
                    h->max_active = 0;
                    host_set_grid(term, h, h->max_saved_cols, h->max_saved_rows);
                }
            } else {
                host_maximize_enter(term, h, a);
            }
            break;
        case 7: /* Fullscreen: a=action 0 exit,1 enter,2 toggle */
            if (a == 0) host_fullscreen_exit(term, h);
            else if (a == 1) host_fullscreen_enter(term, h);
            else if (h->fullscreen) host_fullscreen_exit(term, h);
            else host_fullscreen_enter(term, h);
            break;
        case 8: /* Raise */
        case 9: /* Lower */
        case 10: /* Refresh */
            break;
        default:
            break;
    }
}

static uint32_t read_le32(const uint8_t *p) {
    return (uint32_t)p[0]
        | ((uint32_t)p[1] << 8u)
        | ((uint32_t)p[2] << 16u)
        | ((uint32_t)p[3] << 24u);
}

static void apply_clipboard_events(uint64_t term, Clipboard *clip, uint8_t *ev_buf, size_t ev_cap) {
    for (;;) {
        uint64_t need = bt_terminal_next_clipboard_event_len(term);
        if (need == 0) break;
        if (need > ev_cap) {
            fprintf(stderr, "esctest-runner: clipboard event too large (%llu bytes)\n",
                    (unsigned long long)need);
            break;
        }
        int64_t n = bt_terminal_take_clipboard_event(term, ev_buf, ev_cap);
        if (n <= 0) break;
        uint8_t kind = ev_buf[0];
        uint8_t term_b = ev_buf[1];
        uint8_t sel_len = ev_buf[2];
        uint32_t text_len = read_le32(ev_buf + 4);
        const uint8_t *sel = ev_buf + 8;
        const uint8_t *text = sel + sel_len;
        if (kind == 1u) { /* Write */
            if ((size_t)text_len <= clip->cap) {
                if (text_len > 0u) memcpy(clip->data, text, text_len);
                clip->len = text_len;
            }
        } else if (kind == 2u) { /* Query */
            (void)bt_terminal_reply_clipboard(
                term,
                sel,
                (size_t)sel_len,
                clip->data,
                clip->len,
                (int32_t)term_b
            );
        } else if (kind == 3u) { /* Clear */
            clip->len = 0;
        }
    }
}

static void apply_host_events(uint64_t term, Host *h, int master, struct winsize *ws, Clipboard *clip, uint8_t *ev_buf, size_t ev_cap) {
    uint32_t old_cols = h->cols;
    uint32_t old_rows = h->rows;
    for (;;) {
        int32_t op[4] = { 0, 0, 0, 0 };
        int32_t got = bt_terminal_take_window_op(term, op, 4u);
        if (got != 1) {
            if (got < 0) {
                fprintf(stderr, "esctest-runner: take_window_op failed (%d)\n", (int)got);
            }
            break;
        }
        host_apply_window_op(term, h, op);
    }
    for (;;) {
        uint64_t packed = bt_terminal_take_resize(term);
        if (packed == 0) break;
        uint32_t rows = (uint32_t)(packed >> 32);
        uint32_t cols = (uint32_t)(packed & 0xFFFFFFFFu);
        if (rows == 0) rows = h->rows;
        if (cols == 0) cols = h->cols;
        host_set_grid(term, h, cols, rows);
    }
    if (h->cols != old_cols || h->rows != old_rows) {
        ws->ws_row = (unsigned short)h->rows;
        ws->ws_col = (unsigned short)h->cols;
        ioctl(master, TIOCSWINSZ, ws);
    }
    host_sync_geometry(term, h);
    apply_clipboard_events(term, clip, ev_buf, ev_cap);
}

int main(int argc, char **argv) {
    const char *esctest_dir = getenv("ESCTEST_DIR");
    if (esctest_dir == NULL || esctest_dir[0] == '\0') {
        fprintf(stderr, "esctest-runner: ESCTEST_DIR is not set\n");
        return 2;
    }

    const char *log_path = getenv("ESCTEST_LOG");
    char log_buf[512];
    if (log_path == NULL || log_path[0] == '\0') {
        snprintf(log_buf, sizeof(log_buf), "/tmp/bloodtty-esctest-%ld.log", (long)getpid());
        log_path = log_buf;
    }

    pid_t child = -1;
    struct winsize ws;
    memset(&ws, 0, sizeof(ws));
    ws.ws_row = 25;
    ws.ws_col = 80;

    int master = -1;
    child = forkpty(&master, NULL, NULL, &ws);
    if (child < 0) {
        perror("forkpty");
        return 1;
    }
    if (child == 0) {
        setenv("TERM", "xterm-256color", 1);
        if (chdir(esctest_dir) != 0) {
            perror("chdir esctest");
            _exit(127);
        }
        const char *fixed[] = {
            "python3", "esctest.py",
            "--expected-terminal=xterm",
            "--xterm-checksum=411",
            "--xterm-reverse-wrap=411",
            "--xterm-margin-opts=7",
            "--options",
            "xtermWinopsEnabled",
            "disableWideChars",
            "--timeout=0.2",
            NULL
        };
        char **args = calloc((size_t)argc + 16, sizeof(char *));
        if (args == NULL) _exit(127);
        size_t ai = 0;
        for (size_t i = 0; fixed[i] != NULL; i++) args[ai++] = (char *)fixed[i];
        char log_arg[600];
        snprintf(log_arg, sizeof(log_arg), "--logfile=%s", log_path);
        args[ai++] = log_arg;
        for (int i = 1; i < argc; i++) args[ai++] = argv[i];
        args[ai] = NULL;
        execvp("python3", args);
        perror("execvp python3");
        _exit(127);
    }

    uint64_t term = bt_terminal_new(80u, 25u);
    if (term == 0) {
        fprintf(stderr, "esctest-runner: could not create terminal\n");
        kill(child, SIGKILL);
        return 1;
    }
    if (bt_terminal_set_theme(term, 2) != 1) {
        fprintf(stderr, "esctest-runner: set xterm palette failed\n");
    }
    if (bt_terminal_set_xt_checksum(term, 23u) != 1) {
        fprintf(stderr, "esctest-runner: set checksum failed\n");
    }
    if (bt_terminal_set_title_report(term, 1) != 1) {
        fprintf(stderr, "esctest-runner: set title report failed\n");
    }

    Host host;
    memset(&host, 0, sizeof(host));
    host.cols = 80u;
    host.rows = 25u;
    host.cell_w = 10u;
    host.cell_h = 20u;
    host.display_w = 1280u;
    host.display_h = 800u;
    host.x = 100;
    host.y = 100;
    host.text_w = host.cols * host.cell_w;
    host.text_h = host.rows * host.cell_h;
    (void)bt_terminal_resize_with_pixels(term, host.cols, host.rows, host.text_w, host.text_h, 1);
    host_sync_geometry(term, &host);

    Clipboard clip;
    clip.cap = 1048576u;
    clip.len = 0u;
    clip.data = (uint8_t *)malloc(clip.cap);
    uint8_t *cb_buf = (uint8_t *)malloc(2097152u);
    if (clip.data == NULL || cb_buf == NULL) {
        fprintf(stderr, "esctest-runner: out of memory\n");
        bt_terminal_free(term);
        kill(child, SIGKILL);
        return 1;
    }

    uint8_t buf[8192];
    for (;;) {
        ssize_t n = read(master, buf, sizeof(buf));
        if (n > 0) {
            for (ssize_t i = 0; i < n; i++) {
                if (bt_terminal_feed(term, &buf[i], 1u) != 1) {
                    fprintf(stderr, "esctest-runner: feed trapped (code=%d msg=%s)\n",
                            blood_last_trap_code(), blood_last_trap_msg());
                    goto done;
                }
                apply_host_events(term, &host, master, &ws, &clip, cb_buf, 2097152u);
                drain_replies(term, master);
            }
            continue;
        }
        if (n == 0) break;
        if (errno == EINTR) continue;
        if (errno == EIO) break;
        perror("read pty");
        break;
    }

done:;
    int status = 0;
    waitpid(child, &status, 0);
    bt_terminal_free(term);
    free(clip.data);
    free(cb_buf);
    close(master);

    FILE *f = fopen(log_path, "rb");
    if (f != NULL) {
        uint8_t out[4096];
        size_t got;
        while ((got = fread(out, 1, sizeof(out), f)) > 0) {
            (void)fwrite(out, 1, got, stdout);
        }
        fclose(f);
        unlink(log_path);
    }
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    return 1;
}
