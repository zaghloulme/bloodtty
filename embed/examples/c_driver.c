#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "bloodtty_embed.h"

int main(void) {
    assert(bt_embed_abi_version() == 1u);
    assert(bt_embed_version() == 0x00010000u);

    uint64_t term = bt_terminal_new(40u, 6u);
    assert(term != 0u);

    const char *banner =
        "hello \x1b[1;32mworld\x1b[0m\r\n"
        "\x1b]0;Embed Demo\x07"
        "\x1b]7;file:///tmp/demo\x07";
    assert(bt_terminal_feed(term, (const uint8_t *)banner, strlen(banner)) == 1);
    assert(blood_last_trap_code() == 0);

    uint8_t screen[1024];
    int64_t screen_len = bt_terminal_snapshot_text(term, screen, sizeof screen);
    assert(screen_len > 0 && blood_last_trap_code() == 0);
    printf("screen (%lld bytes):\n%.*s\n", (long long)screen_len, (int)screen_len, screen);

    int64_t title_len = bt_terminal_title(term, screen, sizeof screen);
    assert(title_len == 10 && memcmp(screen, "Embed Demo", 10) == 0);

    int64_t cwd_len = bt_terminal_cwd(term, screen, sizeof screen);
    assert(cwd_len == 16 && memcmp(screen, "file:///tmp/demo", 16) == 0);

    assert(bt_terminal_resize(term, 50u, 8u) == 1);
    uint64_t size = bt_terminal_size(term);
    assert((uint32_t)(size >> 32u) == 8u && (uint32_t)size == 50u);

    assert(bt_terminal_feed(term, (const uint8_t *)"done\r\n", 6u) == 1);
    int64_t dump_len = bt_terminal_write_dump(term, 0u, 100u, screen, sizeof screen);
    assert(dump_len > 0 && blood_last_trap_code() == 0);
    printf("dump (%lld bytes):\n%.*s\n", (long long)dump_len, (int)dump_len, screen);

    assert(bt_terminal_free(term) == 1);
    assert(bt_terminal_free(term) == -1);
    assert(bt_terminal_feed(term, (const uint8_t *)"x", 1u) == -1);
    return 0;
}
