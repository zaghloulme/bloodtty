#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "bloodtty_embed.h"

static uint8_t reply_buf[16384];

static int64_t feed_str(uint64_t term, const char *s) {
    return bt_terminal_feed(term, (const uint8_t *)s, strlen(s));
}

static int64_t take_replies(uint64_t term, uint8_t *out, size_t cap) {
    uint64_t need = bt_terminal_pending_replies_len(term);
    assert(need > 0u && need <= cap);
    int64_t got = bt_terminal_take_replies(term, out, cap);
    assert(got == (int64_t)need);
    assert(bt_terminal_pending_replies_len(term) == 0u);
    return got;
}

static void expect_reply(uint64_t term, const char *needle) {
    int64_t got = take_replies(term, reply_buf, sizeof reply_buf);
    assert(memmem(reply_buf, (size_t)got, needle, strlen(needle)) != NULL);
}

static int32_t take_window_op(uint64_t term, int32_t op[4]) {
    return bt_terminal_take_window_op(term, op, 4u);
}

static void expect_window_op(uint64_t term, int32_t kind, int32_t a, int32_t b) {
    int32_t op[4] = { 0, 0, 0, 0 };
    assert(take_window_op(term, op) == 1);
    assert(op[0] == kind && op[1] == a && op[2] == b);
}

static void expect_clipboard_event(uint64_t term, uint8_t kind, uint8_t term_b,
                                   const char *token, const char *text) {
    uint8_t ev[512];
    uint64_t need = bt_terminal_next_clipboard_event_len(term);
    assert(need > 0u && need <= sizeof ev);
    int64_t got = bt_terminal_take_clipboard_event(term, ev, sizeof ev);
    assert(got == (int64_t)need);
    assert(ev[0] == kind && ev[1] == term_b && ev[2] == strlen(token));
    size_t text_len = (size_t)ev[4] | ((size_t)ev[5] << 8u)
        | ((size_t)ev[6] << 16u) | ((size_t)ev[7] << 24u);
    assert(text_len == strlen(text));
    assert(memcmp(ev + 8, token, strlen(token)) == 0);
    assert(memcmp(ev + 8 + strlen(token), text, text_len) == 0);
}

int main(void) {
    assert(bt_embed_abi_version() == 1u);
    assert(bt_embed_version() == 0x00010000u);

    uint64_t term = bt_terminal_new(80u, 25u);
    assert(term != 0u);
    assert(bt_terminal_set_xt_checksum(term, 23u) == 1);
    assert(bt_terminal_set_title_report(term, 1) == 1);
    assert(bt_terminal_set_theme(term, 2) == 1);

    const char *banner =
        "hello \x1b[1;32mworld\x1b[0m\r\n"
        "\x1b]0;Embed Demo\x07"
        "\x1b]7;file:///tmp/demo\x07";
    assert(feed_str(term, banner) == 1);
    assert(blood_last_trap_code() == 0);

    uint8_t screen[1024];
    int64_t screen_len = bt_terminal_snapshot_text(term, screen, sizeof screen);
    assert(screen_len > 0 && blood_last_trap_code() == 0);
    printf("screen (%lld bytes):\n%.*s\n", (long long)screen_len, (int)screen_len, screen);

    int64_t title_len = bt_terminal_title(term, screen, sizeof screen);
    assert(title_len == 10 && memcmp(screen, "Embed Demo", 10) == 0);

    int64_t cwd_len = bt_terminal_cwd(term, screen, sizeof screen);
    assert(cwd_len == 16 && memcmp(screen, "file:///tmp/demo", 16) == 0);

    /* XTWINOPS character resize: 30 rows x 90 columns. */
    assert(feed_str(term, "\x1b[8;30;90t") == 1);
    expect_window_op(term, 5, 90, 30);
    assert(bt_terminal_take_resize(term) == 0u);
    assert(feed_str(term, "\x1b[8;20;40t") == 1);
    assert(bt_terminal_take_resize(term) == ((20ull << 32u) | 40ull));
    assert(bt_terminal_resize_with_pixels(term, 90u, 30u, 900u, 600u, 1) == 1);
    uint64_t size = bt_terminal_size(term);
    assert((uint32_t)(size >> 32u) == 30u && (uint32_t)size == 90u);

    /* Geometry-driven XTWINOPS reports. */
    assert(bt_terminal_set_window_geometry(term, 120, 140, 900u, 600u,
                                           1280u, 800u, 10u, 20u) == 1);
    assert(feed_str(term, "\x1b[11t") == 1);
    expect_reply(term, "\x1b[1t");
    assert(feed_str(term, "\x1b[13t") == 1);
    expect_reply(term, "\x1b[3;120;140t");
    assert(feed_str(term, "\x1b[14t") == 1);
    expect_reply(term, "\x1b[4;600;900t");
    assert(feed_str(term, "\x1b[15t") == 1);
    expect_reply(term, "\x1b[5;800;1280t");
    assert(feed_str(term, "\x1b[16t") == 1);
    expect_reply(term, "\x1b[6;20;10t");
    assert(feed_str(term, "\x1b[19t") == 1);
    expect_reply(term, "\x1b[9;40;128t");

    assert(bt_terminal_set_window_iconified(term, 1) == 1);
    assert(feed_str(term, "\x1b[11t") == 1);
    expect_reply(term, "\x1b[2t");
    assert(bt_terminal_set_window_iconified(term, 0) == 1);

    /* Window operations reach the host through the embed ABI. */
    assert(feed_str(term, "\x1b[2t\x1b[1t\x1b[3;15;25t\x1b[4;650;1040t\x1b[4;;1040t\x1b[9;1t\x1b[10;1t") == 1);
    expect_window_op(term, 2, 0, 0);
    expect_window_op(term, 1, 0, 0);
    expect_window_op(term, 3, 15, 25);
    expect_window_op(term, 4, 1040, 650);
    expect_window_op(term, 4, 1040, -1);
    expect_window_op(term, 6, 1, 0);
    expect_window_op(term, 7, 1, 0);
    int32_t none[4] = { 0, 0, 0, 0 };
    assert(take_window_op(term, none) == 0);

    const char *title_query = "\x1b]2;Next Title\x07\x1b[21t";
    assert(feed_str(term, title_query) == 1);
    expect_reply(term, "\x1b]lNext Title\x1b\\");

    /* Theme and palette configuration via the C ABI. */
    assert(bt_terminal_set_theme(term, 2) == 1);
    assert(feed_str(term, "\x1b]10;?\x1b\\") == 1);
    expect_reply(term, "\x1b]10;rgb:0000/0000/0000\x1b\\");
    assert(feed_str(term, "\x1b]10;#aaaabbbbcccc\x1b\\\x1b]110\x1b\\\x1b]10;?\x1b\\") == 1);
    expect_reply(term, "\x1b]10;rgb:0000/0000/0000\x1b\\");
    assert(bt_terminal_set_theme(term, 0) == 1);
    assert(feed_str(term, "\x1b]10;#aaaabbbbcccc\x1b\\\x1b]110\x1b\\\x1b]10;?\x1b\\") == 1);
    expect_reply(term, "\x1b]10;rgb:e0e0/e4e4/ebeb\x1b\\");
    assert(bt_terminal_set_base_color(term, 256u, 0x12u, 0x34u, 0x56u) == 1);
    assert(feed_str(term, "\x1b]10;#aaaabbbbcccc\x1b\\\x1b]110\x1b\\\x1b]10;?\x1b\\") == 1);
    expect_reply(term, "\x1b]10;rgb:1212/3434/5656\x1b\\");

    /* OSC 52 clipboard write/query bridge. */
    assert(feed_str(term, "\x1b]52;c;aGVsbG8=\x1b\\") == 1);
    expect_clipboard_event(term, 1u, 0u, "c", "hello");
    assert(feed_str(term, "\x1b]52;c;?\x1b\\") == 1);
    expect_clipboard_event(term, 2u, 1u, "c", "");
    assert(bt_terminal_reply_clipboard(term, (const uint8_t *)"c", 1u,
                                       (const uint8_t *)"hello", 5u, 1) == 1);
    expect_reply(term, "\x1b]52;c;aGVsbG8=\x1b\\");
    assert(feed_str(term, "\x1b]52;;?\x1b\\") == 1);
    expect_clipboard_event(term, 2u, 1u, "s0", "");
    assert(bt_terminal_reply_clipboard(term, (const uint8_t *)"s0", 2u,
                                       (const uint8_t *)"hi", 2u, 1) == 1);
    expect_reply(term, "\x1b]52;s0;aGk=\x1b\\");

    const char *done = "done\r\n";
    assert(feed_str(term, done) == 1);

    /* Locator pointer state and Media Copy print bridge. */
    assert(bt_terminal_set_pointer(term, 3u, 5u, 120u, 240u, 4u, 1) == 1);
    assert(feed_str(term, "\x1b[1;0'z\x1b['|") == 1);
    expect_reply(term, "\x1b[1;4;3;5;0&w");
    assert(feed_str(term, "\x1b[0i") == 1);
    uint64_t print_need = bt_terminal_next_print_len(term);
    assert(print_need > 0u);
    uint8_t print_buf[4096];
    assert(print_need <= sizeof print_buf);
    int64_t print_got = bt_terminal_take_print(term, print_buf, sizeof print_buf);
    assert(print_got == (int64_t)print_need);
    assert(memmem(print_buf, (size_t)print_got, "done", 4) != NULL);
    assert(bt_terminal_next_print_len(term) == 0u);

    int64_t dump_len = bt_terminal_write_dump(term, 0u, 100u, screen, sizeof screen);
    assert(dump_len > 0 && blood_last_trap_code() == 0);
    printf("dump (%lld bytes):\n%.*s\n", (long long)dump_len, (int)dump_len, screen);

    assert(bt_terminal_free(term) == 1);
    assert(bt_terminal_free(term) == -1);
    assert(bt_terminal_feed(term, (const uint8_t *)"x", 1u) == -1);
    return 0;
}
