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

#if defined(__APPLE__)
uint64_t blood_ui_linux_software_renderer(uint64_t host) {
    (void)host;
    return 0;
}
#else
int32_t bt_mac_check_for_updates(void) {
    return -1;
}

int32_t bt_mac_check_for_updates_quiet(void) {
    return -1;
}
#endif
