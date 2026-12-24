#include <windows.h>

static volatile LONG bt_quit_flag = 0;

static BOOL WINAPI bt_quit_handler(DWORD kind) {
    if (kind == CTRL_C_EVENT || kind == CTRL_BREAK_EVENT || kind == CTRL_CLOSE_EVENT) {
        InterlockedExchange(&bt_quit_flag, 1);
        return TRUE;
    }
    return FALSE;
}

int bt_quit_requested(void) {
    static volatile LONG bt_installed = 0;
    if (InterlockedCompareExchange(&bt_installed, 1, 0) == 0) {
        SetConsoleCtrlHandler(bt_quit_handler, TRUE);
    }
    return InterlockedCompareExchange(&bt_quit_flag, 0, 0) != 0 ? 1 : 0;
}
