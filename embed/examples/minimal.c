#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "bloodtty_embed.h"

int main(void) {
    uint64_t term = bt_terminal_new(40u, 6u);
    if (term == 0u) {
        fprintf(stderr, "failed to create terminal\n");
        return 1;
    }

    const char *text = "\x1b[1;32mhello\x1b[0m from embedded Bloodtty\r\n";
    if (bt_terminal_feed(term, (const uint8_t *)text, strlen(text)) != 1) {
        fprintf(stderr, "feed failed\n");
        bt_terminal_free(term);
        return 1;
    }

    char out[4096];
    int64_t n = bt_terminal_snapshot_text(term, (uint8_t *)out, sizeof out - 1u);
    if (n < 0) {
        fprintf(stderr, "snapshot failed\n");
        bt_terminal_free(term);
        return 1;
    }
    out[n] = '\0';
    fputs(out, stdout);

    if (bt_terminal_free(term) != 1) {
        fprintf(stderr, "free failed\n");
        return 1;
    }
    return 0;
}
