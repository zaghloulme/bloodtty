// Best-effort XDG Desktop Portal GlobalShortcuts client for Wayland global hotkeys
// (org.freedesktop.portal.GlobalShortcuts). Compiled only when libdbus headers exist.
#include "shell_linux.h"

#if !UI_LINUX_HAS_SHELL
typedef int ui_linux_portal_stub_t;
#elif UI_LINUX_HAS_DBUS
#ifndef UI_LINUX_SHELL_UNITY
UI_LINUX_DEP_LIB("dbus-1");
#endif
#include <ctype.h>
#include <dbus/dbus.h>
#include <stdio.h>

#define PORTAL_BUS_NAME      "org.freedesktop.portal.Desktop"
#define PORTAL_OBJECT_PATH   "/org/freedesktop/portal/desktop"
#define PORTAL_IFACE         "org.freedesktop.portal.GlobalShortcuts"
#define PORTAL_REQUEST_IFACE "org.freedesktop.portal.Request"
#define PORTAL_SHORTCUT_ID   "quick_terminal"
#define PORTAL_TIMEOUT_MS    2000
#define PORTAL_RESPONSE_NS   2500000000uLL

typedef struct UiPortalHotkey {
    LinuxShell    *shell;
    DBusConnection *conn;
    pthread_t      reader;
    atomic_bool    stop;
    bool           reader_started;
    uint64_t       hotkey_id;
    char           shortcut_id[64];
    char           session_handle[256];
} UiPortalHotkey;

static atomic_uint g_portal_seq;

static void portal_threads_once(void) {
    (void)dbus_threads_init_default();
}

static void portal_token(char *out, size_t cap, const char *prefix) {
    unsigned n = atomic_fetch_add_explicit(&g_portal_seq, 1u, memory_order_relaxed) + 1u;
    snprintf(out, cap, "%s_%llu_%u", prefix, (unsigned long long)getpid(), n);
}

static void portal_sender_token(DBusConnection *conn, char *out, size_t cap) {
    const char *unique = conn ? dbus_bus_get_unique_name(conn) : NULL;
    size_t o = 0u;
    if (unique) {
        for (size_t i = 0u; unique[i] && o + 1u < cap; i++) {
            unsigned char c = (unsigned char)unique[i];
            if (isalnum(c) || c == '_') out[o++] = (char)c;
            else out[o++] = '_';
        }
    }
    if (o == 0u) {
        const char *fallback = "client";
        while (fallback[o] && o + 1u < cap) {
            out[o] = fallback[o];
            o++;
        }
    }
    out[o] = '\0';
}

static bool portal_dict_find_string(DBusMessageIter *dict, const char *want_key, char *out, size_t cap) {
    DBusMessageIter it = *dict;
    while (dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_DICT_ENTRY) {
        DBusMessageIter entry;
        dbus_message_iter_recurse(&it, &entry);
        if (dbus_message_iter_get_arg_type(&entry) == DBUS_TYPE_STRING) {
            const char *key = NULL;
            dbus_message_iter_get_basic(&entry, &key);
            if (key && strcmp(key, want_key) == 0 && dbus_message_iter_next(&entry)
                && dbus_message_iter_get_arg_type(&entry) == DBUS_TYPE_VARIANT) {
                DBusMessageIter var;
                dbus_message_iter_recurse(&entry, &var);
                int t = dbus_message_iter_get_arg_type(&var);
                if (t == DBUS_TYPE_STRING || t == DBUS_TYPE_OBJECT_PATH) {
                    const char *val = NULL;
                    dbus_message_iter_get_basic(&var, &val);
                    if (val) {
                        size_t len = strlen(val);
                        if (len < cap) {
                            memcpy(out, val, len + 1u);
                            return true;
                        }
                    }
                }
            }
        }
        if (!dbus_message_iter_next(&it)) break;
    }
    return false;
}

static void portal_dict_append_str(DBusMessageIter *dict, const char *key, const char *val) {
    DBusMessageIter entry, var;
    dbus_message_iter_open_container(dict, DBUS_TYPE_DICT_ENTRY, NULL, &entry);
    dbus_message_iter_append_basic(&entry, DBUS_TYPE_STRING, &key);
    dbus_message_iter_open_container(&entry, DBUS_TYPE_VARIANT, "s", &var);
    dbus_message_iter_append_basic(&var, DBUS_TYPE_STRING, &val);
    dbus_message_iter_close_container(&entry, &var);
    dbus_message_iter_close_container(dict, &entry);
}

static DBusMessage *portal_call(DBusConnection *conn, DBusMessage *msg, int timeout_ms) {
    if (!conn || !msg) return NULL;
    DBusError err;
    dbus_error_init(&err);
    DBusMessage *reply = dbus_connection_send_with_reply_and_block(conn, msg, timeout_ms, &err);
    if (dbus_error_is_set(&err)) dbus_error_free(&err);
    dbus_message_unref(msg);
    return reply;
}

static bool portal_wait_create_response(DBusConnection *conn, const char *req_path, char *session_out, size_t cap) {
    uint64_t deadline = mono_ns() + PORTAL_RESPONSE_NS;
    while (mono_ns() < deadline) {
        DBusMessage *msg;
        while ((msg = dbus_connection_pop_message(conn)) != NULL) {
            bool matched = false;
            bool ok = false;
            if (dbus_message_is_signal(msg, PORTAL_REQUEST_IFACE, "Response")) {
                const char *path = dbus_message_get_path(msg);
                if (path && req_path && strcmp(path, req_path) == 0) {
                    matched = true;
                    DBusMessageIter it;
                    if (dbus_message_iter_init(msg, &it)
                        && dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_UINT32) {
                        dbus_uint32_t resp = 1u;
                        dbus_message_iter_get_basic(&it, &resp);
                        if (resp == 0u && dbus_message_iter_next(&it)
                            && dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_ARRAY) {
                            DBusMessageIter dict;
                            dbus_message_iter_recurse(&it, &dict);
                            ok = portal_dict_find_string(&dict, "session_handle", session_out, cap);
                        }
                    }
                }
            }
            dbus_message_unref(msg);
            if (matched) return ok;
        }
        if (!dbus_connection_read_write(conn, 25)) return false;
    }
    return false;
}

static void portal_build_trigger(uint64_t key_code, uint64_t mods, char *out, size_t cap) {
    out[0] = '\0';
    xkb_keysym_t ks = x11_keysym_for_mac_vk(key_code);
    if (ks == XKB_KEY_NoSymbol) return;
    char name[64];
    name[0] = '\0';
    if (xkb_keysym_get_name(ks, name, sizeof(name)) <= 0 || name[0] == '\0') return;
    size_t o = 0u;
    const char *parts[4];
    size_t np = 0u;
    if ((mods & 1u) != 0u) parts[np++] = "CTRL";
    if ((mods & 2u) != 0u) parts[np++] = "SHIFT";
    if ((mods & 4u) != 0u) parts[np++] = "ALT";
    if ((mods & 8u) != 0u) parts[np++] = "LOGO";
    for (size_t i = 0u; i < np; i++) {
        size_t pl = strlen(parts[i]);
        if (o + pl + 1u >= cap) return;
        memcpy(out + o, parts[i], pl);
        o += pl;
        out[o++] = '+';
    }
    size_t kl = strlen(name);
    if (o + kl >= cap) return;
    memcpy(out + o, name, kl);
    o += kl;
    out[o] = '\0';
}

static void *portal_reader_main(void *arg) {
    UiPortalHotkey *ph = arg;
    while (!atomic_load_explicit(&ph->stop, memory_order_acquire)) {
        if (!dbus_connection_read_write(ph->conn, 100)) break;
        DBusMessage *msg;
        while ((msg = dbus_connection_pop_message(ph->conn)) != NULL) {
            if (dbus_message_is_signal(msg, PORTAL_IFACE, "Activated")) {
                DBusMessageIter it;
                const char *sess = NULL;
                const char *sid = NULL;
                if (dbus_message_iter_init(msg, &it)) {
                    int t = dbus_message_iter_get_arg_type(&it);
                    if (t == DBUS_TYPE_OBJECT_PATH || t == DBUS_TYPE_STRING) {
                        dbus_message_iter_get_basic(&it, &sess);
                        if (dbus_message_iter_next(&it)
                            && dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_STRING) {
                            dbus_message_iter_get_basic(&it, &sid);
                            if (sess && sid && strcmp(sess, ph->session_handle) == 0
                                && strcmp(sid, ph->shortcut_id) == 0) {
                                LinuxShell *s = ph->shell;
                                if (s && !atomic_load_explicit(&s->dead, memory_order_acquire)) {
                                    ui_linux_push(s, (HostEvent){
                                        .kind = EV_HOTKEY,
                                        .a = (int32_t)ph->hotkey_id,
                                        .t_ns = mono_ns(),
                                    });
                                    signal_wake(s);
                                }
                            }
                        }
                    }
                }
            }
            dbus_message_unref(msg);
        }
    }
    return NULL;
}

static void portal_free(UiPortalHotkey *ph) {
    if (!ph) return;
    if (ph->reader_started) {
        atomic_store_explicit(&ph->stop, true, memory_order_release);
        (void)pthread_join(ph->reader, NULL);
        ph->reader_started = false;
    }
    if (ph->conn) {
        dbus_connection_close(ph->conn);
        dbus_connection_unref(ph->conn);
        ph->conn = NULL;
    }
    free(ph);
}

UI_LINUX_INTERNAL uint64_t portal_register_hotkey(LinuxShell *s, uint64_t id, uint64_t key_code, uint64_t mods) {
    if (!s) return 0u;
    (void)portal_unregister_hotkey(s, 0u);
    UiPortalHotkey *ph = calloc(1u, sizeof(*ph));
    if (!ph) return 0u;
    ph->shell = s;
    ph->hotkey_id = id;
    atomic_init(&ph->stop, false);
    snprintf(ph->shortcut_id, sizeof(ph->shortcut_id), "%s", PORTAL_SHORTCUT_ID);

    static pthread_once_t once = PTHREAD_ONCE_INIT;
    pthread_once(&once, portal_threads_once);

    DBusError err;
    dbus_error_init(&err);
    DBusConnection *conn = dbus_bus_get_private(DBUS_BUS_SESSION, &err);
    if (dbus_error_is_set(&err)) dbus_error_free(&err);
    if (!conn) {
        free(ph);
        return 0u;
    }
    dbus_connection_set_exit_on_disconnect(conn, FALSE);
    ph->conn = conn;
    dbus_error_init(&err);
    bool has_owner = dbus_bus_name_has_owner(conn, PORTAL_BUS_NAME, &err) != FALSE;
    if (dbus_error_is_set(&err)) dbus_error_free(&err);
    if (!has_owner) {
        portal_free(ph);
        return 0u;
    }
    const char *match_rules[2] = {
        "type='signal',interface='org.freedesktop.portal.Request',member='Response'",
        "type='signal',interface='org.freedesktop.portal.GlobalShortcuts',member='Activated'",
    };
    for (size_t i = 0u; i < 2u; i++) {
        dbus_error_init(&err);
        dbus_bus_add_match(conn, match_rules[i], &err);
        bool failed = dbus_error_is_set(&err);
        if (failed) dbus_error_free(&err);
        if (failed) {
            portal_free(ph);
            return 0u;
        }
    }

    char sender[128], handle_token[64], session_token[64];
    portal_sender_token(conn, sender, sizeof(sender));
    portal_token(handle_token, sizeof(handle_token), "bloodtty_h");
    portal_token(session_token, sizeof(session_token), "bloodtty_s");
    char req_path[384];
    snprintf(req_path, sizeof(req_path), "/org/freedesktop/portal/desktop/request/%s/%s", sender, handle_token);

    DBusMessage *msg = dbus_message_new_method_call(PORTAL_BUS_NAME, PORTAL_OBJECT_PATH, PORTAL_IFACE, "CreateSession");
    if (!msg) {
        portal_free(ph);
        return 0u;
    }
    DBusMessageIter args, dict;
    dbus_message_iter_init_append(msg, &args);
    dbus_message_iter_open_container(&args, DBUS_TYPE_ARRAY, "{sv}", &dict);
    portal_dict_append_str(&dict, "handle_token", handle_token);
    portal_dict_append_str(&dict, "session_handle_token", session_token);
    dbus_message_iter_close_container(&args, &dict);
    DBusMessage *reply = portal_call(conn, msg, PORTAL_TIMEOUT_MS);
    if (!reply) {
        portal_free(ph);
        return 0u;
    }
    bool create_ok = false;
    char req_path_buf[512];
    snprintf(req_path_buf, sizeof(req_path_buf), "%s", req_path);
    DBusMessageIter rit;
    if (dbus_message_iter_init(reply, &rit)
        && dbus_message_iter_get_arg_type(&rit) == DBUS_TYPE_OBJECT_PATH) {
        const char *handle = NULL;
        dbus_message_iter_get_basic(&rit, &handle);
        if (handle && handle[0] == '/' && strlen(handle) < sizeof(req_path_buf)) {
            snprintf(req_path_buf, sizeof(req_path_buf), "%s", handle);
            create_ok = true;
        }
    }
    dbus_message_unref(reply);
    if (!create_ok) {
        portal_free(ph);
        return 0u;
    }
    if (!portal_wait_create_response(conn, req_path_buf, ph->session_handle, sizeof(ph->session_handle))) {
        snprintf(ph->session_handle, sizeof(ph->session_handle),
                 "/org/freedesktop/portal/desktop/session/%s/%s", sender, session_token);
    }
    if (ph->session_handle[0] != '/') {
        portal_free(ph);
        return 0u;
    }

    char bind_token[64];
    portal_token(bind_token, sizeof(bind_token), "bloodtty_b");
    char trigger[160];
    portal_build_trigger(key_code, mods, trigger, sizeof(trigger));
    msg = dbus_message_new_method_call(PORTAL_BUS_NAME, PORTAL_OBJECT_PATH, PORTAL_IFACE, "BindShortcuts");
    if (!msg) {
        portal_free(ph);
        return 0u;
    }
    dbus_message_iter_init_append(msg, &args);
    const char *sess_arg = ph->session_handle;
    dbus_message_iter_append_basic(&args, DBUS_TYPE_OBJECT_PATH, &sess_arg);
    dbus_message_iter_open_container(&args, DBUS_TYPE_ARRAY, "(sa{sv})", &dict);
    DBusMessageIter st, props;
    dbus_message_iter_open_container(&dict, DBUS_TYPE_STRUCT, NULL, &st);
    const char *shortcut_arg = ph->shortcut_id;
    dbus_message_iter_append_basic(&st, DBUS_TYPE_STRING, &shortcut_arg);
    dbus_message_iter_open_container(&st, DBUS_TYPE_ARRAY, "{sv}", &props);
    portal_dict_append_str(&props, "description", "Toggle Quick Terminal");
    if (trigger[0] != '\0') portal_dict_append_str(&props, "preferred_trigger", trigger);
    dbus_message_iter_close_container(&st, &props);
    dbus_message_iter_close_container(&dict, &st);
    dbus_message_iter_close_container(&args, &dict);
    const char *parent = "";
    dbus_message_iter_append_basic(&args, DBUS_TYPE_STRING, &parent);
    dbus_message_iter_open_container(&args, DBUS_TYPE_ARRAY, "{sv}", &dict);
    portal_dict_append_str(&dict, "handle_token", bind_token);
    dbus_message_iter_close_container(&args, &dict);
    reply = portal_call(conn, msg, PORTAL_TIMEOUT_MS);
    if (!reply) {
        portal_free(ph);
        return 0u;
    }
    dbus_message_unref(reply);

    s->portal_hotkey = ph;
    if (pthread_create(&ph->reader, NULL, portal_reader_main, ph) != 0) {
        s->portal_hotkey = NULL;
        portal_free(ph);
        return 0u;
    }
    ph->reader_started = true;
    return 1u;
}

UI_LINUX_INTERNAL uint64_t portal_unregister_hotkey(LinuxShell *s, uint64_t id) {
    if (!s || !s->portal_hotkey) return 0u;
    UiPortalHotkey *ph = (UiPortalHotkey *)s->portal_hotkey;
    if (id != 0u && ph->hotkey_id != id) return 0u;
    s->portal_hotkey = NULL;
    portal_free(ph);
    return 1u;
}

UI_LINUX_INTERNAL void portal_teardown(LinuxShell *s) {
    if (!s) return;
    void *p = s->portal_hotkey;
    s->portal_hotkey = NULL;
    portal_free((UiPortalHotkey *)p);
}

#else

UI_LINUX_INTERNAL uint64_t portal_register_hotkey(LinuxShell *s, uint64_t id, uint64_t key_code, uint64_t mods) {
    (void)s; (void)id; (void)key_code; (void)mods;
    return 0u;
}
UI_LINUX_INTERNAL uint64_t portal_unregister_hotkey(LinuxShell *s, uint64_t id) {
    (void)s; (void)id;
    return 0u;
}
UI_LINUX_INTERNAL void portal_teardown(LinuxShell *s) {
    (void)s;
}

#endif
