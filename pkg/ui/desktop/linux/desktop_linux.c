#define _POSIX_C_SOURCE 200809L
#include "../desktop_abi.h"

#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <time.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#if defined(__has_include)
#  if __has_include(<dbus/dbus.h>)
#    define DESKTOP_LINUX_HAS_DBUS 1
#  endif
#endif
#ifndef DESKTOP_LINUX_HAS_DBUS
#  define DESKTOP_LINUX_HAS_DBUS 0
#endif

#if DESKTOP_LINUX_HAS_DBUS
#  if defined(__ELF__) && (defined(__clang__) || defined(__GNUC__))
#    define DESKTOP_LINUX_DEP_LIB(lib) \
       __asm__(".section .deplibs,\"MS\",%0x6fff4c04,1\n.asciz \"" lib "\"\n.previous")
#  else
#    define DESKTOP_LINUX_DEP_LIB(lib) extern int desktop_linux_deplib_unused(void)
#  endif
DESKTOP_LINUX_DEP_LIB("dbus-1");
#  include <dbus/dbus.h>
#endif

#define DESKTOP_SLOT_CAP 64u
#define NOTIF_CLICK_CAP BLOOD_DESKTOP_NOTIF_CLICK_CAP
#define NOTIF_MAP_CAP 256u

typedef struct {
    uint32_t gen;
    bool occupied;
    uint8_t *data;
    size_t len;
} DesktopSlot;

static pthread_mutex_t g_slots_mu = PTHREAD_MUTEX_INITIALIZER;
static DesktopSlot g_slots[DESKTOP_SLOT_CAP];

static bool desktop_slot_store(const uint8_t *data, size_t len, uint64_t max_len, uint64_t *out_token, uint64_t *out_len) {
    if (out_token != NULL) *out_token = 0u;
    if (out_len != NULL) *out_len = 0u;
    if (len == 0u) return true;
    if (data == NULL || (uint64_t)len > max_len) return false;
    uint8_t *copy = malloc(len);
    if (copy == NULL) return false;
    memcpy(copy, data, len);
    bool stored = false;
    uint64_t token = 0u;
    pthread_mutex_lock(&g_slots_mu);
    for (uint32_t i = 0u; i < DESKTOP_SLOT_CAP; i++) {
        if (!g_slots[i].occupied) {
            if (g_slots[i].gen == 0u) g_slots[i].gen = 1u;
            uint32_t gen = g_slots[i].gen;
            g_slots[i].occupied = true;
            g_slots[i].data = copy;
            g_slots[i].len = len;
            token = ((uint64_t)gen << 32u) | (uint64_t)i;
            stored = true;
            break;
        }
    }
    pthread_mutex_unlock(&g_slots_mu);
    if (!stored) {
        free(copy);
        return false;
    }
    if (out_token != NULL) *out_token = token;
    if (out_len != NULL) *out_len = (uint64_t)len;
    return true;
}

uint64_t blood_ui_desktop_result_copy(uint64_t token, uint8_t *out, uint64_t out_cap) {
    if (token == 0u || out == NULL || out_cap == 0u) return 0u;
    uint32_t idx = (uint32_t)(token & 0xffffffffu);
    uint32_t gen = (uint32_t)(token >> 32u);
    if (idx >= DESKTOP_SLOT_CAP || gen == 0u) return 0u;
    uint64_t written = 0u;
    pthread_mutex_lock(&g_slots_mu);
    const DesktopSlot *slot = &g_slots[idx];
    if (slot->occupied && slot->gen == gen && slot->data != NULL && (uint64_t)slot->len <= out_cap) {
        memcpy(out, slot->data, slot->len);
        written = (uint64_t)slot->len;
    }
    pthread_mutex_unlock(&g_slots_mu);
    return written;
}

void blood_ui_desktop_result_free(uint64_t token) {
    if (token == 0u) return;
    uint32_t idx = (uint32_t)(token & 0xffffffffu);
    uint32_t gen = (uint32_t)(token >> 32u);
    if (idx >= DESKTOP_SLOT_CAP || gen == 0u) return;
    uint8_t *to_free = NULL;
    pthread_mutex_lock(&g_slots_mu);
    DesktopSlot *slot = &g_slots[idx];
    if (slot->occupied && slot->gen == gen) {
        to_free = slot->data;
        slot->occupied = false;
        slot->data = NULL;
        slot->len = 0u;
        slot->gen++;
        if (slot->gen == 0u) slot->gen = 1u;
    }
    pthread_mutex_unlock(&g_slots_mu);
    free(to_free);
}

static bool desktop_valid_utf8(const uint8_t *p, size_t n) {
    size_t i = 0u;
    while (i < n) {
        uint8_t b0 = p[i];
        if (b0 < 0x80u) {
            i++;
            continue;
        }
        size_t need = 0u;
        uint32_t cp = 0u;
        uint32_t min_cp = 0u;
        if ((b0 & 0xe0u) == 0xc0u) { need = 2u; cp = (uint32_t)(b0 & 0x1fu); min_cp = 0x80u; }
        else if ((b0 & 0xf0u) == 0xe0u) { need = 3u; cp = (uint32_t)(b0 & 0x0fu); min_cp = 0x800u; }
        else if ((b0 & 0xf8u) == 0xf0u) { need = 4u; cp = (uint32_t)(b0 & 0x07u); min_cp = 0x10000u; }
        else return false;
        if (n - i < need) return false;
        for (size_t k = 1u; k < need; k++) {
            uint8_t bk = p[i + k];
            if ((bk & 0xc0u) != 0x80u) return false;
            cp = (cp << 6u) | (uint32_t)(bk & 0x3fu);
        }
        if (cp < min_cp || cp > 0x10ffffu || (cp >= 0xd800u && cp <= 0xdfffu)) return false;
        i += need;
    }
    return true;
}

static int32_t desktop_copy_utf8(const uint8_t *ptr, uint64_t len, uint64_t max_len, bool allow_empty, int32_t bad_code, char **out) {
    *out = NULL;
    if (len > max_len || len > (uint64_t)SIZE_MAX) return bad_code;
    if (len == 0u) {
        if (!allow_empty) return bad_code;
        char *s = calloc(1u, 1u);
        if (s == NULL) return BLOOD_DESKTOP_ERR_FAILED;
        *out = s;
        return BLOOD_DESKTOP_OK;
    }
    if (ptr == NULL || memchr(ptr, 0, (size_t)len) != NULL) return bad_code;
    if (!desktop_valid_utf8(ptr, (size_t)len)) return bad_code;
    char *s = malloc((size_t)len + 1u);
    if (s == NULL) return BLOOD_DESKTOP_ERR_FAILED;
    memcpy(s, ptr, (size_t)len);
    s[len] = '\0';
    *out = s;
    return BLOOD_DESKTOP_OK;
}

static bool desktop_scheme_prefix(const char *s, const char *prefix, size_t *prefix_len) {
    size_t n = strlen(prefix);
    if (strlen(s) < n) return false;
    for (size_t i = 0u; i < n; i++) {
        unsigned char c = (unsigned char)s[i];
        if (c >= 'A' && c <= 'Z') c = (unsigned char)(c - 'A' + 'a');
        if (c != (unsigned char)prefix[i]) return false;
    }
    *prefix_len = n;
    return true;
}

static bool desktop_url_valid(const char *url) {
    size_t n = strlen(url);
    size_t plen = 0u;
    bool http = desktop_scheme_prefix(url, "https://", &plen) || desktop_scheme_prefix(url, "http://", &plen);
    bool mailto = !http && desktop_scheme_prefix(url, "mailto:", &plen);
    if (!http && !mailto) return false;
    if (n <= plen) return false;
    if (mailto && url[plen] == '/') return false;
    if (http) {
        size_t host_end = plen;
        while (host_end < n && url[host_end] != '/' && url[host_end] != '?' && url[host_end] != '#') host_end++;
        if (host_end == plen) return false;
    }
    for (size_t i = 0u; i < n; i++) {
        unsigned char c = (unsigned char)url[i];
        if (c <= 0x20u || c == 0x7fu || c == '\\') return false;
    }
    return true;
}

static int desktop_run_wait(char *const argv[]) {
    pid_t pid = fork();
    if (pid < 0) return BLOOD_DESKTOP_ERR_FAILED;
    if (pid == 0) {
        int devnull = open("/dev/null", O_RDWR);
        if (devnull >= 0) {
            (void)dup2(devnull, STDIN_FILENO);
            (void)dup2(devnull, STDOUT_FILENO);
            (void)dup2(devnull, STDERR_FILENO);
            if (devnull > STDERR_FILENO) close(devnull);
        }
        execvp(argv[0], argv);
        _exit(127);
    }
    int status = 0;
    while (waitpid(pid, &status, 0) < 0) {
        if (errno != EINTR) return BLOOD_DESKTOP_ERR_FAILED;
    }
    if (WIFEXITED(status) && WEXITSTATUS(status) == 0) return BLOOD_DESKTOP_OK;
    if (WIFEXITED(status) && WEXITSTATUS(status) == 127) return BLOOD_DESKTOP_ERR_NO_APP;
    return BLOOD_DESKTOP_ERR_FAILED;
}

static int32_t desktop_open_path(const char *arg, bool url) {
    char *argv_xdg[3] = { (char *)"xdg-open", (char *)arg, NULL };
    int32_t rc = desktop_run_wait(argv_xdg);
    if (rc == BLOOD_DESKTOP_OK) return BLOOD_DESKTOP_OK;
    if (url) {
        char *argv_gio[4] = { (char *)"gio", (char *)"open", (char *)arg, NULL };
        int32_t rc2 = desktop_run_wait(argv_gio);
        if (rc2 == BLOOD_DESKTOP_OK) return BLOOD_DESKTOP_OK;
        if (rc == BLOOD_DESKTOP_ERR_NO_APP) rc = rc2;
    }
    return rc == BLOOD_DESKTOP_ERR_NO_APP ? BLOOD_DESKTOP_ERR_NO_APP : BLOOD_DESKTOP_ERR_FAILED;
}

static bool desktop_find_program(const char *name, char *out, size_t cap) {
    if (name == NULL || name[0] == '\0' || cap == 0u) return false;
    if (strchr(name, '/') != NULL) {
        if (access(name, X_OK) == 0) {
            int n = snprintf(out, cap, "%s", name);
            return n > 0 && (size_t)n < cap;
        }
        return false;
    }
    const char *path = getenv("PATH");
    if (path == NULL || path[0] == '\0') path = "/usr/local/bin:/usr/bin:/bin";
    const char *p = path;
    while (*p != '\0') {
        const char *sep = strchr(p, ':');
        size_t dlen = sep != NULL ? (size_t)(sep - p) : strlen(p);
        if (dlen > 0u && dlen + 1u + strlen(name) + 1u <= cap) {
            memcpy(out, p, dlen);
            out[dlen] = '/';
            memcpy(out + dlen + 1u, name, strlen(name) + 1u);
            if (access(out, X_OK) == 0) return true;
        }
        if (sep == NULL) break;
        p = sep + 1;
    }
    return false;
}

static int32_t desktop_spawn_detached(const char *path, char *const argv[]) {
    pid_t pid = fork();
    if (pid < 0) return BLOOD_DESKTOP_ERR_FAILED;
    if (pid == 0) {
        (void)setsid();
        pid_t grand = fork();
        if (grand < 0) _exit(1);
        if (grand > 0) _exit(0);
        int devnull = open("/dev/null", O_RDWR);
        if (devnull >= 0) {
            (void)dup2(devnull, STDIN_FILENO);
            (void)dup2(devnull, STDOUT_FILENO);
            (void)dup2(devnull, STDERR_FILENO);
            if (devnull > STDERR_FILENO) close(devnull);
        }
        (void)argv;
        execv(path, argv);
        _exit(127);
    }
    int status = 0;
    while (waitpid(pid, &status, 0) < 0) {
        if (errno != EINTR) return BLOOD_DESKTOP_ERR_FAILED;
    }
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) return BLOOD_DESKTOP_ERR_FAILED;
    return BLOOD_DESKTOP_OK;
}

static int32_t desktop_notify_send_fallback(const char *title, const char *body) {
    char path[4096];
    if (!desktop_find_program("notify-send", path, sizeof(path))) return BLOOD_DESKTOP_ERR_FAILED;
    char *argv[6] = {
        path,
        (char *)"--app-name=Bloodtty",
        (char *)"--",
        (char *)title,
        (char *)body,
        NULL,
    };
    return desktop_spawn_detached(path, argv);
}

typedef struct {
    uint32_t id;
    char *ident;
} NotifMapEntry;

static pthread_mutex_t g_notif_mu = PTHREAD_MUTEX_INITIALIZER;
static uint64_t g_ident_seq = 0u;

#if DESKTOP_LINUX_HAS_DBUS
static pthread_mutex_t g_call_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_once_t g_dbus_once = PTHREAD_ONCE_INIT;
static bool g_dbus_ready = false;
static DBusConnection *g_call_conn = NULL;
static DBusConnection *g_sig_conn = NULL;
static NotifMapEntry g_notes[NOTIF_MAP_CAP];
static uint32_t g_note_count = 0u;
static char *g_clicks[NOTIF_CLICK_CAP];
static uint32_t g_click_head = 0u;
static uint32_t g_click_count = 0u;

static void notif_drop_index_locked(uint32_t idx) {
    free(g_notes[idx].ident);
    g_notes[idx] = g_notes[g_note_count - 1u];
    g_note_count--;
    g_notes[g_note_count] = (NotifMapEntry){ 0 };
}

static void notif_drop_id_locked(uint32_t id) {
    for (uint32_t i = 0u; i < g_note_count; i++) {
        if (g_notes[i].id == id) {
            notif_drop_index_locked(i);
            return;
        }
    }
}

static uint32_t notif_take_ident_locked(const char *ident, bool *found) {
    *found = false;
    for (uint32_t i = 0u; i < g_note_count; i++) {
        if (strcmp(g_notes[i].ident, ident) == 0) {
            uint32_t id = g_notes[i].id;
            notif_drop_index_locked(i);
            *found = true;
            return id;
        }
    }
    return 0u;
}

static void notif_push_click_locked(char *ident) {
    if (g_click_count == NOTIF_CLICK_CAP) {
        free(g_clicks[g_click_head]);
        g_clicks[g_click_head] = NULL;
        g_click_head = (g_click_head + 1u) % NOTIF_CLICK_CAP;
        g_click_count--;
    }
    uint32_t idx = (g_click_head + g_click_count) % NOTIF_CLICK_CAP;
    g_clicks[idx] = ident;
    g_click_count++;
}

static char *notif_pop_click_locked(void) {
    if (g_click_count == 0u) return NULL;
    char *ident = g_clicks[g_click_head];
    g_clicks[g_click_head] = NULL;
    g_click_head = (g_click_head + 1u) % NOTIF_CLICK_CAP;
    g_click_count--;
    return ident;
}

static void notif_on_action(uint32_t id) {
    pthread_mutex_lock(&g_notif_mu);
    for (uint32_t i = 0u; i < g_note_count; i++) {
        if (g_notes[i].id == id) {
            char *ident = g_notes[i].ident;
            g_notes[i].ident = NULL;
            notif_drop_id_locked(id);
            notif_push_click_locked(ident);
            break;
        }
    }
    pthread_mutex_unlock(&g_notif_mu);
}

static void notif_on_closed(uint32_t id) {
    pthread_mutex_lock(&g_notif_mu);
    notif_drop_id_locked(id);
    pthread_mutex_unlock(&g_notif_mu);
}

static void *notif_reader_main(void *arg) {
    DBusConnection *conn = (DBusConnection *)arg;
    for (;;) {
        if (!dbus_connection_get_is_connected(conn)) break;
        if (!dbus_connection_read_write(conn, 100)) break;
        DBusMessage *msg = NULL;
        while ((msg = dbus_connection_pop_message(conn)) != NULL) {
            if (dbus_message_is_signal(msg, "org.freedesktop.Notifications", "ActionInvoked")) {
                DBusMessageIter it;
                if (dbus_message_iter_init(msg, &it) && dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_UINT32) {
                    dbus_uint32_t id = 0u;
                    dbus_message_iter_get_basic(&it, &id);
                    const char *action = NULL;
                    if (dbus_message_iter_next(&it) && dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_STRING) {
                        dbus_message_iter_get_basic(&it, &action);
                    }
                    if (action != NULL && (action[0] == '\0' || strcmp(action, "default") == 0)) {
                        notif_on_action((uint32_t)id);
                    }
                }
            } else if (dbus_message_is_signal(msg, "org.freedesktop.Notifications", "NotificationClosed")) {
                DBusMessageIter it;
                if (dbus_message_iter_init(msg, &it) && dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_UINT32) {
                    dbus_uint32_t id = 0u;
                    dbus_message_iter_get_basic(&it, &id);
                    notif_on_closed((uint32_t)id);
                }
            }
            dbus_message_unref(msg);
        }
    }
    return NULL;
}

static void dbus_init_once(void) {
    (void)dbus_threads_init_default();
    DBusError err;
    dbus_error_init(&err);
    DBusConnection *call = dbus_bus_get_private(DBUS_BUS_SESSION, &err);
    if (dbus_error_is_set(&err)) dbus_error_free(&err);
    if (call == NULL) return;
    dbus_connection_set_exit_on_disconnect(call, FALSE);
    dbus_error_init(&err);
    DBusConnection *sig = dbus_bus_get_private(DBUS_BUS_SESSION, &err);
    if (dbus_error_is_set(&err)) dbus_error_free(&err);
    if (sig == NULL) {
        dbus_connection_close(call);
        dbus_connection_unref(call);
        return;
    }
    dbus_connection_set_exit_on_disconnect(sig, FALSE);
    const char *rules[2] = {
        "type='signal',interface='org.freedesktop.Notifications',member='ActionInvoked'",
        "type='signal',interface='org.freedesktop.Notifications',member='NotificationClosed'",
    };
    for (size_t i = 0u; i < 2u; i++) {
        dbus_error_init(&err);
        dbus_bus_add_match(sig, rules[i], &err);
        bool failed = dbus_error_is_set(&err);
        if (failed) dbus_error_free(&err);
        if (failed) {
            dbus_connection_close(sig);
            dbus_connection_unref(sig);
            dbus_connection_close(call);
            dbus_connection_unref(call);
            return;
        }
    }
    pthread_t thread;
    if (pthread_create(&thread, NULL, notif_reader_main, sig) != 0) {
        dbus_connection_close(sig);
        dbus_connection_unref(sig);
        dbus_connection_close(call);
        dbus_connection_unref(call);
        return;
    }
    (void)pthread_detach(thread);
    g_call_conn = call;
    g_sig_conn = sig;
    g_dbus_ready = true;
}

static bool notif_dbus_available(void) {
    (void)pthread_once(&g_dbus_once, dbus_init_once);
    return g_dbus_ready;
}

static DBusMessage *notif_call(DBusMessage *msg, int timeout_ms) {
    if (msg == NULL || !g_dbus_ready) {
        if (msg != NULL) dbus_message_unref(msg);
        return NULL;
    }
    DBusError err;
    dbus_error_init(&err);
    pthread_mutex_lock(&g_call_mu);
    DBusMessage *reply = dbus_connection_send_with_reply_and_block(g_call_conn, msg, timeout_ms, &err);
    pthread_mutex_unlock(&g_call_mu);
    if (dbus_error_is_set(&err)) dbus_error_free(&err);
    dbus_message_unref(msg);
    if (reply == NULL) return NULL;
    return reply;
}

static void notif_dbus_close_id(uint32_t id) {
    if (id == 0u) return;
    DBusMessage *msg = dbus_message_new_method_call(
        "org.freedesktop.Notifications",
        "/org/freedesktop/Notifications",
        "org.freedesktop.Notifications",
        "CloseNotification"
    );
    if (msg == NULL) return;
    dbus_message_append_args(msg, DBUS_TYPE_UINT32, &id, DBUS_TYPE_INVALID);
    DBusMessage *reply = notif_call(msg, 1000);
    if (reply != NULL) dbus_message_unref(reply);
}

static int32_t notif_dbus_notify(const char *title, const char *body, const char *ident) {
    if (!notif_dbus_available()) return BLOOD_DESKTOP_ERR_UNSUPPORTED;
    bool had_old = false;
    pthread_mutex_lock(&g_notif_mu);
    uint32_t old_id = notif_take_ident_locked(ident, &had_old);
    pthread_mutex_unlock(&g_notif_mu);
    if (had_old) notif_dbus_close_id(old_id);

    DBusMessage *msg = dbus_message_new_method_call(
        "org.freedesktop.Notifications",
        "/org/freedesktop/Notifications",
        "org.freedesktop.Notifications",
        "Notify"
    );
    if (msg == NULL) return BLOOD_DESKTOP_ERR_FAILED;
    DBusMessageIter it;
    dbus_message_iter_init_append(msg, &it);
    const char *app = "Bloodtty";
    const char *icon = "";
    const char *summary = title;
    const char *bodytext = body;
    dbus_uint32_t replace_id = 0u;
    dbus_int32_t timeout = -1;
    if (!dbus_message_iter_append_basic(&it, DBUS_TYPE_STRING, &app) ||
        !dbus_message_iter_append_basic(&it, DBUS_TYPE_UINT32, &replace_id) ||
        !dbus_message_iter_append_basic(&it, DBUS_TYPE_STRING, &icon) ||
        !dbus_message_iter_append_basic(&it, DBUS_TYPE_STRING, &summary) ||
        !dbus_message_iter_append_basic(&it, DBUS_TYPE_STRING, &bodytext)) {
        dbus_message_unref(msg);
        return BLOOD_DESKTOP_ERR_FAILED;
    }
    DBusMessageIter actions;
    if (!dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "s", &actions)) {
        dbus_message_unref(msg);
        return BLOOD_DESKTOP_ERR_FAILED;
    }
    const char *act_id = "default";
    const char *act_label = "Open";
    bool ok = dbus_message_iter_append_basic(&actions, DBUS_TYPE_STRING, &act_id) &&
              dbus_message_iter_append_basic(&actions, DBUS_TYPE_STRING, &act_label) &&
              dbus_message_iter_close_container(&it, &actions);
    if (ok) {
        DBusMessageIter hints;
        ok = dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "{sv}", &hints) &&
             dbus_message_iter_close_container(&it, &hints);
    }
    if (ok) ok = dbus_message_iter_append_basic(&it, DBUS_TYPE_INT32, &timeout);
    if (!ok) {
        dbus_message_unref(msg);
        return BLOOD_DESKTOP_ERR_FAILED;
    }
    DBusMessage *reply = notif_call(msg, 1500);
    if (reply == NULL) return BLOOD_DESKTOP_ERR_FAILED;
    dbus_uint32_t id = 0u;
    bool parsed = false;
    DBusMessageIter rit;
    if (dbus_message_iter_init(reply, &rit) && dbus_message_iter_get_arg_type(&rit) == DBUS_TYPE_UINT32) {
        dbus_message_iter_get_basic(&rit, &id);
        parsed = id != 0u;
    }
    dbus_message_unref(reply);
    if (!parsed) return BLOOD_DESKTOP_ERR_FAILED;

    char *copy = strdup(ident);
    if (copy == NULL) {
        notif_dbus_close_id((uint32_t)id);
        return BLOOD_DESKTOP_ERR_FAILED;
    }
    pthread_mutex_lock(&g_notif_mu);
    bool dup_found = false;
    uint32_t dup_id = notif_take_ident_locked(copy, &dup_found);
    if (g_note_count == NOTIF_MAP_CAP) notif_drop_index_locked(0u);
    g_notes[g_note_count].id = (uint32_t)id;
    g_notes[g_note_count].ident = copy;
    g_note_count++;
    pthread_mutex_unlock(&g_notif_mu);
    if (dup_found) notif_dbus_close_id(dup_id);
    return BLOOD_DESKTOP_OK;
}

static int32_t notif_dbus_dismiss(const char *ident) {
    if (!notif_dbus_available()) return BLOOD_DESKTOP_ERR_UNSUPPORTED;
    bool found = false;
    pthread_mutex_lock(&g_notif_mu);
    uint32_t id = notif_take_ident_locked(ident, &found);
    pthread_mutex_unlock(&g_notif_mu);
    if (found) notif_dbus_close_id(id);
    return BLOOD_DESKTOP_OK;
}

static int32_t notif_dbus_poll(uint64_t *out_token, uint64_t *out_len) {
    if (out_token != NULL) *out_token = 0u;
    if (out_len != NULL) *out_len = 0u;
    if (!notif_dbus_available()) return BLOOD_DESKTOP_ERR_UNSUPPORTED;
    pthread_mutex_lock(&g_notif_mu);
    char *ident = notif_pop_click_locked();
    pthread_mutex_unlock(&g_notif_mu);
    if (ident == NULL) return BLOOD_DESKTOP_OK;
    size_t n = strlen(ident);
    bool stored = desktop_slot_store((const uint8_t *)ident, n, BLOOD_DESKTOP_MAX_INPUT_BYTES, out_token, out_len);
    free(ident);
    return stored ? BLOOD_DESKTOP_OK : BLOOD_DESKTOP_ERR_FAILED;
}
#endif


static void desktop_sleep_ms(unsigned ms) {
    struct timespec ts = { .tv_sec = (time_t)(ms / 1000u), .tv_nsec = (long)(ms % 1000u) * 1000000L };
    while (nanosleep(&ts, &ts) < 0 && errno == EINTR) {}
}

static const char *desktop_clip_program(const char *wl_name, const char *x_name, char out[4096]) {
    const char *wd = getenv("WAYLAND_DISPLAY");
    const char *disp = getenv("DISPLAY");
    if (wd && wd[0] && desktop_find_program(wl_name, out, 4096)) return "wl";
    if (disp && disp[0] && desktop_find_program(x_name, out, 4096)) return "x11";
    if (desktop_find_program(wl_name, out, 4096)) return "wl";
    if (desktop_find_program(x_name, out, 4096)) return "x11";
    return NULL;
}

static int32_t desktop_spawn_capture(
    const char *prog, char *const argv[], const uint8_t *input, size_t input_len,
    uint8_t **out, size_t *out_len, size_t max_out
) {
    if (out) *out = NULL;
    if (out_len) *out_len = 0u;
    if (!prog || !out || !out_len) return BLOOD_DESKTOP_ERR_FAILED;
    int inpipe[2] = { -1, -1 };
    int outpipe[2] = { -1, -1 };
    if (pipe(inpipe) != 0) return BLOOD_DESKTOP_ERR_FAILED;
    if (pipe(outpipe) != 0) { close(inpipe[0]); close(inpipe[1]); return BLOOD_DESKTOP_ERR_FAILED; }
    pid_t pid = fork();
    if (pid < 0) {
        close(inpipe[0]); close(inpipe[1]); close(outpipe[0]); close(outpipe[1]);
        return BLOOD_DESKTOP_ERR_FAILED;
    }
    if (pid == 0) {
        (void)dup2(inpipe[0], STDIN_FILENO);
        (void)dup2(outpipe[1], STDOUT_FILENO);
        int dn = open("/dev/null", O_WRONLY);
        if (dn >= 0) { (void)dup2(dn, STDERR_FILENO); if (dn > STDERR_FILENO) close(dn); }
        close(inpipe[0]); close(inpipe[1]); close(outpipe[0]); close(outpipe[1]);
        if (access(prog, X_OK) == 0) {
            execv(prog, argv);
        } else {
            execvp(prog, argv);
        }
        _exit(127);
    }
    close(inpipe[0]);
    close(outpipe[1]);
    uint8_t *buf = NULL;
    size_t len = 0u, cap = 0u;
    size_t in_off = 0u;
    bool in_open = input_len > 0u;
    if (!in_open) close(inpipe[1]);
    int out_fd = outpipe[0];
    (void)fcntl(inpipe[1], F_SETFL, fcntl(inpipe[1], F_GETFL, 0) | O_NONBLOCK);
    (void)fcntl(out_fd, F_SETFL, fcntl(out_fd, F_GETFL, 0) | O_NONBLOCK);
    int elapsed = 0;
    bool too_big = false;
    while (in_open || out_fd >= 0) {
        struct pollfd pfds[2];
        nfds_t nfds = 0u;
        int in_idx = -1, out_idx = -1;
        if (in_open) {
            pfds[nfds].fd = inpipe[1]; pfds[nfds].events = POLLOUT; pfds[nfds].revents = 0;
            in_idx = (int)nfds++;
        }
        if (out_fd >= 0) {
            pfds[nfds].fd = out_fd; pfds[nfds].events = POLLIN; pfds[nfds].revents = 0;
            out_idx = (int)nfds++;
        }
        int pr = poll(pfds, nfds, 200);
        elapsed += 200;
        if (pr < 0 && errno != EINTR) break;
        if (elapsed > 4000) break;
        if (in_idx >= 0 && (pfds[in_idx].revents & (POLLOUT | POLLERR | POLLHUP))) {
            ssize_t wr = write(inpipe[1], input + in_off, input_len - in_off);
            if (wr > 0) {
                in_off += (size_t)wr;
                if (in_off >= input_len) { close(inpipe[1]); in_open = false; }
            } else if (wr < 0 && errno != EAGAIN && errno != EWOULDBLOCK) {
                close(inpipe[1]); in_open = false;
            }
        }
        if (out_idx >= 0 && (pfds[out_idx].revents & (POLLIN | POLLHUP | POLLERR))) {
            uint8_t tmp[8192];
            ssize_t rd = read(out_fd, tmp, sizeof tmp);
            if (rd > 0) {
                if (len + (size_t)rd > max_out) {
                    too_big = true;
                    close(out_fd); out_fd = -1;
                    continue;
                }
                if (len + (size_t)rd > cap) {
                    size_t ncap = cap ? cap : 4096u;
                    while (ncap < len + (size_t)rd) ncap *= 2u;
                    if (ncap > max_out) ncap = max_out;
                    uint8_t *nb = realloc(buf, ncap);
                    if (!nb) { too_big = true; close(out_fd); out_fd = -1; continue; }
                    buf = nb; cap = ncap;
                }
                memcpy(buf + len, tmp, (size_t)rd);
                len += (size_t)rd;
            } else if (rd == 0 || (rd < 0 && errno != EAGAIN && errno != EWOULDBLOCK)) {
                close(out_fd); out_fd = -1;
            }
        }
        if ((out_fd >= 0) && (pfds[out_idx].revents & POLLNVAL)) { close(out_fd); out_fd = -1; }
    }
    if (in_open) close(inpipe[1]);
    if (out_fd >= 0) close(out_fd);
    int status = 0;
    bool exited = false;
    for (int i = 0; i < 30; i++) {
        pid_t w = waitpid(pid, &status, WNOHANG);
        if (w == pid) { exited = true; break; }
        if (w < 0 && errno != EINTR) break;
        desktop_sleep_ms(20);
    }
    if (!exited) { (void)kill(pid, SIGKILL); (void)waitpid(pid, &status, 0); }
    if (too_big || !exited) { free(buf); return BLOOD_DESKTOP_ERR_FAILED; }
    if (WIFEXITED(status) && WEXITSTATUS(status) == 127) { free(buf); return BLOOD_DESKTOP_ERR_NO_APP; }
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) { free(buf); return BLOOD_DESKTOP_ERR_FAILED; }
    *out = buf;
    *out_len = len;
    return BLOOD_DESKTOP_OK;
}

static bool desktop_uri_encode_path(const char *path, char **out) {
    if (!path || path[0] != '/') return false;
    size_t n = strlen(path);
    if (!desktop_valid_utf8((const uint8_t *)path, n)) return false;
    size_t need = 8u;
    for (size_t i = 0; i < n; i++) {
        unsigned char c = (unsigned char)path[i];
        bool plain = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')
            || c == '/' || c == '-' || c == '_' || c == '.' || c == '~';
        need += plain ? 1u : 3u;
    }
    char *buf = malloc(need + 1u);
    if (!buf) return false;
    memcpy(buf, "file://", 7u);
    size_t p = 7u;
    for (size_t i = 0; i < n; i++) {
        unsigned char c = (unsigned char)path[i];
        bool plain = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')
            || c == '/' || c == '-' || c == '_' || c == '.' || c == '~';
        if (plain) buf[p++] = (char)c;
        else { snprintf(buf + p, 4u, "%%%02X", c); p += 3u; }
    }
    buf[p] = '\0';
    *out = buf;
    return true;
}

static int desktop_hexv(unsigned char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static bool desktop_uri_decode_file(const char *uri, size_t len, char **out) {
    while (len > 0u && (uri[len - 1u] == '\r' || uri[len - 1u] == '\n' || uri[len - 1u] == ' ')) len--;
    if (len < 8u || strncmp(uri, "file://", 7u) != 0) return false;
    size_t start = 7u;
    if (len >= 16u && strncmp(uri + 7u, "localhost/", 10u) == 0) start = 16u;
    if (start >= len || uri[start] != '/') return false;
    char *buf = malloc(len - start + 1u);
    if (!buf) return false;
    size_t p = 0u;
    for (size_t i = start; i < len; i++) {
        unsigned char c = (unsigned char)uri[i];
        if (c == '%') {
            if (i + 2u >= len) { free(buf); return false; }
            int a = desktop_hexv((unsigned char)uri[i + 1u]);
            int b = desktop_hexv((unsigned char)uri[i + 2u]);
            if (a < 0 || b < 0) { free(buf); return false; }
            c = (unsigned char)((a << 4) | b);
            i += 2u;
        }
        if (c == 0u) { free(buf); return false; }
        buf[p++] = (char)c;
    }
    buf[p] = '\0';
    if (!desktop_valid_utf8((const uint8_t *)buf, p)) { free(buf); return false; }
    *out = buf;
    return true;
}

static int32_t desktop_clip_files_write_impl(const uint8_t *paths_nul, uint64_t paths_nul_len) {
    if (!paths_nul || paths_nul_len == 0u || paths_nul_len > BLOOD_DESKTOP_MAX_RESULT_BYTES) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    if (paths_nul[paths_nul_len - 1u] != 0u) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    size_t cap = (size_t)paths_nul_len * 4u + 16u;
    char *list = malloc(cap);
    if (!list) return BLOOD_DESKTOP_ERR_FAILED;
    size_t out_len = 0u;
    size_t off = 0u;
    bool any = false;
    while (off < paths_nul_len) {
        size_t seg = 0u;
        while (off + seg < paths_nul_len && paths_nul[off + seg] != 0u) seg++;
        if (seg == 0u) { free(list); return BLOOD_DESKTOP_ERR_INVALID_ARG; }
        char *path = malloc(seg + 1u);
        if (!path) { free(list); return BLOOD_DESKTOP_ERR_FAILED; }
        memcpy(path, paths_nul + off, seg); path[seg] = '\0';
        char *uri = NULL;
        if (!desktop_uri_encode_path(path, &uri)) { free(path); free(list); return BLOOD_DESKTOP_ERR_INVALID_ARG; }
        free(path);
        size_t ul = strlen(uri);
        if (out_len + ul + 2u > cap) {
            while (out_len + ul + 2u > cap) cap *= 2u;
            char *nl = realloc(list, cap);
            if (!nl) { free(uri); free(list); return BLOOD_DESKTOP_ERR_FAILED; }
            list = nl;
        }
        memcpy(list + out_len, uri, ul); out_len += ul;
        list[out_len++] = '\n';
        free(uri);
        any = true;
        off += seg + 1u;
    }
    if (!any) { free(list); return BLOOD_DESKTOP_ERR_INVALID_ARG; }
    char prog[4096];
    const char *kind = desktop_clip_program("wl-copy", "xclip", prog);
    if (!kind) { free(list); return BLOOD_DESKTOP_ERR_UNSUPPORTED; }
    int32_t rc;
    if (strcmp(kind, "wl") == 0) {
        char *argv[] = { prog, (char *)"--type", (char *)"text/uri-list", NULL };
        rc = desktop_spawn_capture(prog, argv, (const uint8_t *)list, out_len, &(uint8_t *){ 0 }, &(size_t){ 0 }, 1024u);
    } else {
        char *argv[] = { prog, (char *)"-selection", (char *)"clipboard", (char *)"-t", (char *)"text/uri-list", (char *)"-i", NULL };
        rc = desktop_spawn_capture(prog, argv, (const uint8_t *)list, out_len, &(uint8_t *){ 0 }, &(size_t){ 0 }, 1024u);
    }
    free(list);
    return rc == BLOOD_DESKTOP_OK ? BLOOD_DESKTOP_OK : (rc == BLOOD_DESKTOP_ERR_NO_APP ? BLOOD_DESKTOP_ERR_UNSUPPORTED : BLOOD_DESKTOP_ERR_FAILED);
}

static int32_t desktop_clip_files_read_impl(uint64_t *out_token, uint64_t *out_len) {
    if (!out_token || !out_len || out_token == out_len) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    *out_token = 0u; *out_len = 0u;
    char prog[4096];
    const char *kind = desktop_clip_program("wl-paste", "xclip", prog);
    if (!kind) return BLOOD_DESKTOP_ERR_UNSUPPORTED;
    uint8_t *data = NULL; size_t data_len = 0u;
    int32_t rc;
    if (strcmp(kind, "wl") == 0) {
        char *argv[] = { prog, (char *)"--type", (char *)"text/uri-list", NULL };
        rc = desktop_spawn_capture(prog, argv, NULL, 0u, &data, &data_len, (size_t)BLOOD_DESKTOP_MAX_RESULT_BYTES);
    } else {
        char *argv[] = { prog, (char *)"-selection", (char *)"clipboard", (char *)"-o", (char *)"-t", (char *)"text/uri-list", NULL };
        rc = desktop_spawn_capture(prog, argv, NULL, 0u, &data, &data_len, (size_t)BLOOD_DESKTOP_MAX_RESULT_BYTES);
    }
    if (rc != BLOOD_DESKTOP_OK || !data || data_len == 0u) { free(data); return rc == BLOOD_DESKTOP_OK ? BLOOD_DESKTOP_OK : (rc == BLOOD_DESKTOP_ERR_NO_APP ? BLOOD_DESKTOP_ERR_UNSUPPORTED : BLOOD_DESKTOP_ERR_FAILED); }
    uint8_t *result = malloc(data_len + 1u);
    if (!result) { free(data); return BLOOD_DESKTOP_ERR_FAILED; }
    size_t result_len = 0u;
    size_t pos = 0u;
    while (pos < data_len) {
        size_t eol = pos;
        while (eol < data_len && data[eol] != '\n') eol++;
        if (eol > pos && data[pos] != '#') {
            char *path = NULL;
            if (desktop_uri_decode_file((const char *)data + pos, eol - pos, &path)) {
                size_t pl = strlen(path);
                if (result_len + pl + 1u <= (size_t)BLOOD_DESKTOP_MAX_RESULT_BYTES) {
                    memcpy(result + result_len, path, pl); result_len += pl;
                    result[result_len++] = '\0';
                }
                free(path);
            }
        }
        pos = eol + 1u;
    }
    free(data);
    if (result_len == 0u) { free(result); return BLOOD_DESKTOP_OK; }
    bool stored = desktop_slot_store(result, result_len, BLOOD_DESKTOP_MAX_RESULT_BYTES, out_token, out_len);
    free(result);
    return stored ? BLOOD_DESKTOP_OK : BLOOD_DESKTOP_ERR_FAILED;
}

static int32_t desktop_clip_png_write_impl(const uint8_t *png, uint64_t png_len) {
    if (!png || png_len == 0u || png_len > BLOOD_DESKTOP_MAX_CLIPBOARD_PNG_BYTES) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    static const uint8_t sig[8] = { 0x89, 'P', 'N', 'G', '\r', '\n', 0x1a, '\n' };
    if (png_len < 8u || memcmp(png, sig, 8u) != 0) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    char prog[4096];
    const char *kind = desktop_clip_program("wl-copy", "xclip", prog);
    if (!kind) return BLOOD_DESKTOP_ERR_UNSUPPORTED;
    uint8_t *dummy = NULL; size_t dummy_len = 0u;
    int32_t rc;
    if (strcmp(kind, "wl") == 0) {
        char *argv[] = { prog, (char *)"--type", (char *)"image/png", NULL };
        rc = desktop_spawn_capture(prog, argv, png, (size_t)png_len, &dummy, &dummy_len, 1024u);
    } else {
        char *argv[] = { prog, (char *)"-selection", (char *)"clipboard", (char *)"-t", (char *)"image/png", (char *)"-i", NULL };
        rc = desktop_spawn_capture(prog, argv, png, (size_t)png_len, &dummy, &dummy_len, 1024u);
    }
    free(dummy);
    return rc == BLOOD_DESKTOP_OK ? BLOOD_DESKTOP_OK : (rc == BLOOD_DESKTOP_ERR_NO_APP ? BLOOD_DESKTOP_ERR_UNSUPPORTED : BLOOD_DESKTOP_ERR_FAILED);
}

static int32_t desktop_clip_png_read_impl(uint64_t *out_token, uint64_t *out_len) {
    if (!out_token || !out_len || out_token == out_len) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    *out_token = 0u; *out_len = 0u;
    char prog[4096];
    const char *kind = desktop_clip_program("wl-paste", "xclip", prog);
    if (!kind) return BLOOD_DESKTOP_ERR_UNSUPPORTED;
    uint8_t *data = NULL; size_t data_len = 0u;
    int32_t rc;
    if (strcmp(kind, "wl") == 0) {
        char *argv[] = { prog, (char *)"--type", (char *)"image/png", NULL };
        rc = desktop_spawn_capture(prog, argv, NULL, 0u, &data, &data_len, (size_t)BLOOD_DESKTOP_MAX_CLIPBOARD_PNG_BYTES);
    } else {
        char *argv[] = { prog, (char *)"-selection", (char *)"clipboard", (char *)"-o", (char *)"-t", (char *)"image/png", NULL };
        rc = desktop_spawn_capture(prog, argv, NULL, 0u, &data, &data_len, (size_t)BLOOD_DESKTOP_MAX_CLIPBOARD_PNG_BYTES);
    }
    if (rc != BLOOD_DESKTOP_OK || !data || data_len < 8u) { free(data); return rc == BLOOD_DESKTOP_OK ? BLOOD_DESKTOP_OK : (rc == BLOOD_DESKTOP_ERR_NO_APP ? BLOOD_DESKTOP_ERR_UNSUPPORTED : BLOOD_DESKTOP_ERR_FAILED); }
    static const uint8_t sig[8] = { 0x89, 'P', 'N', 'G', '\r', '\n', 0x1a, '\n' };
    if (memcmp(data, sig, 8u) != 0) { free(data); return BLOOD_DESKTOP_OK; }
    bool stored = desktop_slot_store(data, data_len, BLOOD_DESKTOP_MAX_CLIPBOARD_PNG_BYTES, out_token, out_len);
    free(data);
    return stored ? BLOOD_DESKTOP_OK : BLOOD_DESKTOP_ERR_FAILED;
}

static int32_t desktop_file_dialog_capture(char *argv[], uint8_t **out, size_t *out_len, size_t max_out) {
    char prog[4096];
    if (!desktop_find_program(argv[0], prog, sizeof prog)) return BLOOD_DESKTOP_ERR_NO_APP;
    argv[0] = prog;
    int32_t rc = desktop_spawn_capture(prog, argv, NULL, 0u, out, out_len, max_out);
    if (rc == BLOOD_DESKTOP_ERR_NO_APP) return BLOOD_DESKTOP_ERR_NO_APP;
    if (rc != BLOOD_DESKTOP_OK) return BLOOD_DESKTOP_CANCELLED;
    return BLOOD_DESKTOP_OK;
}

static int32_t desktop_open_files_impl(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *prompt, uint64_t prompt_len,
    const uint8_t *dir, uint64_t dir_len,
    const uint8_t *exts_nl, uint64_t exts_nl_len,
    uint32_t flags, uint64_t *out_token, uint64_t *out_len
) {
    (void)prompt; (void)prompt_len; (void)exts_nl; (void)exts_nl_len;
    if (!out_token || !out_len || out_token == out_len) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    *out_token = 0u; *out_len = 0u;
    if ((flags & (BLOOD_DESKTOP_OPEN_FILES | BLOOD_DESKTOP_OPEN_DIRS)) == 0u) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    char *title_s = NULL, *dir_s = NULL;
    int32_t rc = desktop_copy_utf8(title, title_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &title_s);
    if (rc != BLOOD_DESKTOP_OK) return rc;
    rc = desktop_copy_utf8(dir, dir_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &dir_s);
    if (rc != BLOOD_DESKTOP_OK) { free(title_s); return rc; }
    bool dirs = (flags & BLOOD_DESKTOP_OPEN_DIRS) != 0u && (flags & BLOOD_DESKTOP_OPEN_FILES) == 0u;
    bool multi = (flags & BLOOD_DESKTOP_OPEN_MULTI) != 0u;
    char title_arg[8192];
    snprintf(title_arg, sizeof title_arg, "--title=%s", title_s && title_s[0] ? title_s : "Select");
    char *argv[16];
    int ai = 0;
    const char *prog_name = NULL;
    char zpath[4096], kpath[4096];
    bool have_z = desktop_find_program("zenity", zpath, sizeof zpath);
    bool have_k = desktop_find_program("kdialog", kpath, sizeof kpath);
    if (have_z) prog_name = "zenity";
    else if (have_k) prog_name = "kdialog";
    else { free(title_s); free(dir_s); return BLOOD_DESKTOP_ERR_UNSUPPORTED; }
    argv[ai++] = (char *)prog_name;
    char *dir_arg_dup = NULL;
    if (have_z) {
        argv[ai++] = (char *)"--file-selection";
        argv[ai++] = title_arg;
        if (dir_s && dir_s[0]) {
            char df[8192]; snprintf(df, sizeof df, "--filename=%s", dir_s);
            dir_arg_dup = strdup(df); if (dir_arg_dup) argv[ai++] = dir_arg_dup;
        }
        if (dirs) argv[ai++] = (char *)"--directory";
        if (multi) argv[ai++] = (char *)"--multiple";
        argv[ai++] = (char *)"--separator=\n";
    } else {
        argv[ai++] = (char *)"--title"; argv[ai++] = title_s ? title_s : (char *)"Select";
        argv[ai++] = dirs ? (char *)"--getexistingdirectory" : (char *)"--getopenfilename";
        argv[ai++] = dir_s && dir_s[0] ? dir_s : (char *)"";
        if (!dirs && multi) { argv[ai++] = (char *)"--multiple"; argv[ai++] = (char *)"--separate-output"; }
    }
    argv[ai] = NULL;
    uint8_t *data = NULL; size_t data_len = 0u;
    rc = desktop_file_dialog_capture(argv, &data, &data_len, (size_t)BLOOD_DESKTOP_MAX_RESULT_BYTES);
    free(dir_arg_dup);
    free(title_s); free(dir_s);
    if (rc != BLOOD_DESKTOP_OK) { free(data); return rc; }
    if (!data || data_len == 0u) { free(data); return BLOOD_DESKTOP_CANCELLED; }
    uint8_t *nul = malloc(data_len + 1u);
    if (!nul) { free(data); return BLOOD_DESKTOP_ERR_FAILED; }
    size_t nul_len = 0u, pos = 0u;
    bool any = false;
    while (pos < data_len) {
        size_t eol = pos;
        while (eol < data_len && data[eol] != '\n') eol++;
        size_t end = eol;
        while (end > pos && (data[end - 1u] == '\r')) end--;
        if (end > pos && data[pos] == '/') {
            size_t sl = end - pos;
            if (nul_len + sl + 1u <= (size_t)BLOOD_DESKTOP_MAX_RESULT_BYTES) {
                memcpy(nul + nul_len, data + pos, sl);
                nul_len += sl;
                nul[nul_len++] = '\0';
                any = true;
            }
        }
        pos = eol + 1u;
    }
    free(data);
    if (!any) { free(nul); return BLOOD_DESKTOP_CANCELLED; }
    bool stored = desktop_slot_store(nul, nul_len, BLOOD_DESKTOP_MAX_RESULT_BYTES, out_token, out_len);
    free(nul);
    return stored ? BLOOD_DESKTOP_OK : BLOOD_DESKTOP_ERR_FAILED;
}

static int32_t desktop_save_file_impl(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *prompt, uint64_t prompt_len,
    const uint8_t *dir, uint64_t dir_len,
    const uint8_t *default_name, uint64_t default_name_len,
    const uint8_t *exts_nl, uint64_t exts_nl_len,
    uint64_t *out_token, uint64_t *out_len
) {
    (void)prompt; (void)prompt_len; (void)exts_nl; (void)exts_nl_len;
    if (!out_token || !out_len || out_token == out_len) return BLOOD_DESKTOP_ERR_INVALID_ARG;
    *out_token = 0u; *out_len = 0u;
    char *title_s = NULL, *dir_s = NULL, *name_s = NULL;
    int32_t rc = desktop_copy_utf8(title, title_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &title_s);
    if (rc != BLOOD_DESKTOP_OK) return rc;
    rc = desktop_copy_utf8(dir, dir_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &dir_s);
    if (rc != BLOOD_DESKTOP_OK) { free(title_s); return rc; }
    rc = desktop_copy_utf8(default_name, default_name_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &name_s);
    if (rc != BLOOD_DESKTOP_OK) { free(title_s); free(dir_s); return rc; }
    char full[8192];
    if (dir_s && dir_s[0]) snprintf(full, sizeof full, "%s/%s", dir_s, name_s && name_s[0] ? name_s : "Untitled");
    else snprintf(full, sizeof full, "%s", name_s ? name_s : "");
    char title_arg[8192]; snprintf(title_arg, sizeof title_arg, "--title=%s", title_s && title_s[0] ? title_s : "Save");
    char file_arg[8300]; snprintf(file_arg, sizeof file_arg, "--filename=%s", full);
    char zpath[4096], kpath[4096];
    bool have_z = desktop_find_program("zenity", zpath, sizeof zpath);
    bool have_k = desktop_find_program("kdialog", kpath, sizeof kpath);
    if (!have_z && !have_k) { free(title_s); free(dir_s); free(name_s); return BLOOD_DESKTOP_ERR_UNSUPPORTED; }
    char *argv[16]; int ai = 0;
    if (have_z) {
        argv[ai++] = (char *)"zenity";
        argv[ai++] = (char *)"--file-selection";
        argv[ai++] = (char *)"--save";
        argv[ai++] = (char *)"--confirm-overwrite";
        argv[ai++] = title_arg;
        argv[ai++] = file_arg;
    } else {
        argv[ai++] = (char *)"kdialog";
        argv[ai++] = (char *)"--title"; argv[ai++] = title_s ? title_s : (char *)"Save";
        argv[ai++] = (char *)"--getsavefilename";
        argv[ai++] = full;
    }
    argv[ai] = NULL;
    uint8_t *data = NULL; size_t data_len = 0u;
    rc = desktop_file_dialog_capture(argv, &data, &data_len, (size_t)BLOOD_DESKTOP_MAX_RESULT_BYTES);
    free(title_s); free(dir_s); free(name_s);
    if (rc != BLOOD_DESKTOP_OK) { free(data); return rc; }
    while (data_len > 0u && (data[data_len - 1u] == '\n' || data[data_len - 1u] == '\r')) data_len--;
    if (!data || data_len == 0u || data[0] != '/') { free(data); return BLOOD_DESKTOP_CANCELLED; }
    bool stored = desktop_slot_store(data, data_len, BLOOD_DESKTOP_MAX_RESULT_BYTES, out_token, out_len);
    free(data);
    return stored ? BLOOD_DESKTOP_OK : BLOOD_DESKTOP_ERR_FAILED;
}

int32_t blood_ui_desktop_open_files(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *prompt, uint64_t prompt_len,
    const uint8_t *dir, uint64_t dir_len,
    const uint8_t *exts_nl, uint64_t exts_nl_len,
    uint32_t flags,
    uint64_t *out_token,
    uint64_t *out_len
) {
    return desktop_open_files_impl(title, title_len, prompt, prompt_len, dir, dir_len, exts_nl, exts_nl_len, flags, out_token, out_len);
}

int32_t blood_ui_desktop_save_file(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *prompt, uint64_t prompt_len,
    const uint8_t *dir, uint64_t dir_len,
    const uint8_t *default_name, uint64_t default_name_len,
    const uint8_t *exts_nl, uint64_t exts_nl_len,
    uint64_t *out_token,
    uint64_t *out_len
) {
    return desktop_save_file_impl(title, title_len, prompt, prompt_len, dir, dir_len, default_name, default_name_len, exts_nl, exts_nl_len, out_token, out_len);
}

int32_t blood_ui_desktop_set_dock_badge(uint32_t has_label, const uint8_t *label, uint64_t label_len) {
    (void)has_label;
    (void)label;
    (void)label_len;
    return BLOOD_DESKTOP_ERR_UNSUPPORTED;
}

int32_t blood_ui_desktop_open_url(const uint8_t *url, uint64_t url_len) {
    char *copy = NULL;
    int32_t rc = desktop_copy_utf8(url, url_len, BLOOD_DESKTOP_MAX_URL_BYTES, false, BLOOD_DESKTOP_ERR_INVALID_URL, &copy);
    if (rc != BLOOD_DESKTOP_OK) return rc;
    if (!desktop_url_valid(copy)) {
        free(copy);
        return BLOOD_DESKTOP_ERR_INVALID_URL;
    }
    int32_t opened = desktop_open_path(copy, true);
    free(copy);
    return opened;
}

int32_t blood_ui_desktop_reveal_file(const uint8_t *path, uint64_t path_len) {
    char *copy = NULL;
    int32_t rc = desktop_copy_utf8(path, path_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, false, BLOOD_DESKTOP_ERR_INVALID_ARG, &copy);
    if (rc != BLOOD_DESKTOP_OK) return rc;
    if (copy[0] != '/') {
        free(copy);
        return BLOOD_DESKTOP_ERR_INVALID_ARG;
    }
    struct stat st;
    bool exists = stat(copy, &st) == 0;
    if (!exists) exists = lstat(copy, &st) == 0;
    if (!exists) {
        free(copy);
        return BLOOD_DESKTOP_ERR_FAILED;
    }
    int32_t opened = BLOOD_DESKTOP_ERR_FAILED;
    if (S_ISDIR(st.st_mode)) {
        opened = desktop_open_path(copy, false);
    } else {
        size_t n = strlen(copy);
        while (n > 1u && copy[n - 1u] == '/') copy[--n] = '\0';
        char *slash = strrchr(copy, '/');
        if (slash == NULL) {
            opened = BLOOD_DESKTOP_ERR_FAILED;
        } else {
            if (slash == copy) {
                copy[1] = '\0';
            } else {
                *slash = '\0';
            }
            opened = desktop_open_path(copy, false);
        }
    }
    free(copy);
    return opened;
}

int32_t blood_ui_desktop_notify(
    const uint8_t *title, uint64_t title_len,
    const uint8_t *body, uint64_t body_len,
    uint32_t has_subtitle, const uint8_t *subtitle, uint64_t subtitle_len,
    uint32_t has_identifier, const uint8_t *identifier, uint64_t identifier_len
) {
    char *title_s = NULL;
    char *body_s = NULL;
    char *sub_s = NULL;
    char *ident_s = NULL;
    int32_t rc = desktop_copy_utf8(title, title_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &title_s);
    if (rc != BLOOD_DESKTOP_OK) return rc;
    rc = desktop_copy_utf8(body, body_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &body_s);
    if (rc != BLOOD_DESKTOP_OK) { free(title_s); return rc; }
    if (has_subtitle != 0u) {
        rc = desktop_copy_utf8(subtitle, subtitle_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, true, BLOOD_DESKTOP_ERR_INVALID_ARG, &sub_s);
        if (rc != BLOOD_DESKTOP_OK) { free(title_s); free(body_s); return rc; }
    }
    if (has_identifier != 0u) {
        rc = desktop_copy_utf8(identifier, identifier_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, false, BLOOD_DESKTOP_ERR_INVALID_ARG, &ident_s);
        if (rc != BLOOD_DESKTOP_OK) { free(title_s); free(body_s); free(sub_s); return rc; }
    } else {
        pthread_mutex_lock(&g_notif_mu);
        uint64_t seq = ++g_ident_seq;
        pthread_mutex_unlock(&g_notif_mu);
        char gen[64];
        int gn = snprintf(gen, sizeof(gen), "bloodtty-%ld-%llu", (long)getpid(), (unsigned long long)seq);
        if (gn <= 0 || (size_t)gn >= sizeof(gen)) {
            free(title_s); free(body_s); free(sub_s);
            return BLOOD_DESKTOP_ERR_FAILED;
        }
        ident_s = strdup(gen);
        if (ident_s == NULL) {
            free(title_s); free(body_s); free(sub_s);
            return BLOOD_DESKTOP_ERR_FAILED;
        }
    }
    char *body_full = body_s;
    if (sub_s != NULL && sub_s[0] != '\0') {
        size_t slen = strlen(sub_s);
        size_t blen = strlen(body_s);
        bool need_nl = blen > 0u;
        if (slen > SIZE_MAX - blen - (need_nl ? 2u : 1u)) {
            free(title_s); free(body_s); free(sub_s); free(ident_s);
            return BLOOD_DESKTOP_ERR_FAILED;
        }
        char *joined = malloc(slen + (need_nl ? 1u : 0u) + blen + 1u);
        if (joined == NULL) {
            free(title_s); free(body_s); free(sub_s); free(ident_s);
            return BLOOD_DESKTOP_ERR_FAILED;
        }
        memcpy(joined, sub_s, slen);
        if (need_nl) {
            joined[slen] = '\n';
            memcpy(joined + slen + 1u, body_s, blen);
            joined[slen + 1u + blen] = '\0';
        } else {
            joined[slen] = '\0';
        }
        free(body_s);
        body_full = joined;
    }
    int32_t result = BLOOD_DESKTOP_ERR_FAILED;
#if DESKTOP_LINUX_HAS_DBUS
    result = notif_dbus_notify(title_s, body_full, ident_s);
    if (result == BLOOD_DESKTOP_ERR_UNSUPPORTED) {
        result = desktop_notify_send_fallback(title_s, body_full);
    }
#else
    result = desktop_notify_send_fallback(title_s, body_full);
#endif
    free(title_s);
    free(body_full);
    free(sub_s);
    free(ident_s);
    return result;
}

int32_t blood_ui_desktop_dismiss_notification(const uint8_t *identifier, uint64_t identifier_len) {
    char *ident = NULL;
    int32_t rc = desktop_copy_utf8(identifier, identifier_len, BLOOD_DESKTOP_MAX_INPUT_BYTES, false, BLOOD_DESKTOP_ERR_INVALID_ARG, &ident);
    if (rc != BLOOD_DESKTOP_OK) return rc;
#if DESKTOP_LINUX_HAS_DBUS
    int32_t done = notif_dbus_dismiss(ident);
#else
    int32_t done = BLOOD_DESKTOP_ERR_UNSUPPORTED;
#endif
    free(ident);
    return done;
}

int32_t blood_ui_desktop_poll_notification_click(uint64_t *out_token, uint64_t *out_len) {
    if (out_token == NULL || out_len == NULL || out_token == out_len) {
        if (out_token != NULL) *out_token = 0u;
        if (out_len != NULL) *out_len = 0u;
        return BLOOD_DESKTOP_ERR_INVALID_ARG;
    }
#if DESKTOP_LINUX_HAS_DBUS
    return notif_dbus_poll(out_token, out_len);
#else
    *out_token = 0u;
    *out_len = 0u;
    return BLOOD_DESKTOP_ERR_UNSUPPORTED;
#endif
}

int32_t blood_ui_desktop_clipboard_read_files(uint64_t *out_token, uint64_t *out_len) {
    return desktop_clip_files_read_impl(out_token, out_len);
}

int32_t blood_ui_desktop_clipboard_write_files(const uint8_t *paths_nul, uint64_t paths_nul_len) {
    return desktop_clip_files_write_impl(paths_nul, paths_nul_len);
}

int32_t blood_ui_desktop_clipboard_read_png(uint64_t *out_token, uint64_t *out_len) {
    return desktop_clip_png_read_impl(out_token, out_len);
}

int32_t blood_ui_desktop_clipboard_write_png(const uint8_t *png, uint64_t png_len) {
    return desktop_clip_png_write_impl(png, png_len);
}
