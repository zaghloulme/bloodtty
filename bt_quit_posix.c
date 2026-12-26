#include <signal.h>
#include <stdint.h>

static volatile sig_atomic_t bt_quit_flag = 0;

static void bt_signal_quit(int sig) {
    (void)sig;
    bt_quit_flag = 1;
}

__attribute__((constructor)) static void bt_quit_install(void) {
    signal(SIGTERM, bt_signal_quit);
}

int bt_quit_requested(void) {
    return bt_quit_flag != 0 ? 1 : 0;
}
