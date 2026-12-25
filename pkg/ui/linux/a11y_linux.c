// AT-SPI2 D-Bus accessibility adapter for Linux (pkg/ui/linux/a11y_linux.c).
// Uses libdbus directly: connects to the accessibility bus, exposes the application and
// accessible tree on /org/a11y/atspi/accessible/*, registers with org.a11y.atspi.Registry,
// serves org.a11y.atspi.{Accessible,Application,Component,Action,Text,Cache}, and emits
// org.a11y.atspi.Event.Object signals with the AT-SPI siiva{sv} wire payload.
#define _POSIX_C_SOURCE 200809L
#include "ui_linux.h"
#include <errno.h>

#if UI_LINUX_HAS_ATSPI
UI_LINUX_DEP_LIB("dbus-1");
#include <dbus/dbus.h>
#include <limits.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../ui_ime.h"

#define A11Y_ACCESSIBLE_PREFIX "/org/a11y/atspi/accessible"
#define A11Y_PATH_PREFIX       "/org/a11y/atspi/accessible/"
#define A11Y_ROOT_PATH         "/org/a11y/atspi/accessible/root"
#define A11Y_NULL_PATH         "/org/a11y/atspi/null"
#define A11Y_CACHE_PATH        "/org/a11y/atspi/cache"
#define A11Y_REGISTRY_NAME     "org.a11y.atspi.Registry"
#define A11Y_IFACE_EVENT       "org.a11y.atspi.Event.Object"

#define A11Y_IFACE_ACCESSIBLE  "org.a11y.atspi.Accessible"
#define A11Y_IFACE_APPLICATION "org.a11y.atspi.Application"
#define A11Y_IFACE_ACTION      "org.a11y.atspi.Action"
#define A11Y_IFACE_COMPONENT   "org.a11y.atspi.Component"
#define A11Y_IFACE_TEXT        "org.a11y.atspi.Text"
#define A11Y_IFACE_CACHE       "org.a11y.atspi.Cache"
#define A11Y_IFACE_SOCKET      "org.a11y.atspi.Socket"

#define A11Y_ROLE_LABEL        29u
#define A11Y_ROLE_LIST         31u
#define A11Y_ROLE_LIST_ITEM    32u
#define A11Y_ROLE_PANEL        39u
#define A11Y_ROLE_BUTTON       43u
#define A11Y_ROLE_SCROLL_PANE  49u
#define A11Y_ROLE_TABLE        55u
#define A11Y_ROLE_APPLICATION  75u
#define A11Y_ROLE_EMBEDDED     78u
#define A11Y_ROLE_ENTRY        79u
#define A11Y_ROLE_HEADING      83u
#define A11Y_ROLE_DIALOG       16u
#define A11Y_ROLE_CHECK_BOX    7u

#define A11Y_STATE_CHECKED     4u
#define A11Y_STATE_EDITABLE    7u
#define A11Y_STATE_ENABLED     8u
#define A11Y_STATE_EXPANDED    10u
#define A11Y_STATE_FOCUSABLE   11u
#define A11Y_STATE_FOCUSED     12u
#define A11Y_STATE_MULTI_LINE  17u
#define A11Y_STATE_SELECTABLE  22u
#define A11Y_STATE_SELECTED    23u
#define A11Y_STATE_SENSITIVE   24u
#define A11Y_STATE_SHOWING     25u
#define A11Y_STATE_SINGLE_LINE 26u
#define A11Y_STATE_VISIBLE     30u
#define A11Y_STATE_INDETERMINATE 32u
#define A11Y_STATE_CHECKABLE   41u
#define A11Y_STATE_READ_ONLY   43u

#define A11Y_COORD_SCREEN 0u
#define A11Y_COORD_WINDOW 1u
#define A11Y_COORD_PARENT 2u

#define A11Y_LAYER_WIDGET 3u
#define A11Y_LAYER_WINDOW 7u

#define A11Y_PATH_CAP 64

typedef struct UiLinuxA11yEntry {
    UiA11yNode node;
    char      *label;
    char      *value;
    uint32_t   seen_seq;
    uint32_t   order_seq;
} UiLinuxA11yEntry;

typedef struct {
    uint64_t id;
    bool     added;
    uint64_t old_parent;
    int32_t  old_index;
    uint8_t  old_role;
    uint8_t  old_flags;
    float    old_x, old_y, old_w, old_h;
    char    *old_name;
    char    *old_desc;
    char    *old_text;
} UiLinuxA11yChange;

typedef struct {
    uint64_t id;
    uint64_t parent;
    int32_t  index;
} UiLinuxA11yRemoved;

struct UiLinuxA11y {
    DBusConnection   *bus;
    DBusPendingCall  *embed_pending;
    UiLinuxA11yEntry *entries;
    uint32_t          len;
    uint32_t          cap;
    uint64_t          focus_id;
    char              title[256];
    char              unique_name[256];
    char              desktop_name[256];
    char              desktop_path[512];
    dbus_int32_t      app_id;
    uint32_t          seq;
    bool              cache_ready;
    UiLinuxA11yActionCb action_cb;
    void             *action_ctx;
};

static DBusHandlerResult a11y_message_handler(DBusConnection *bus, DBusMessage *message, void *user_data);
static DBusHandlerResult a11y_cache_handler(DBusConnection *bus, DBusMessage *message, void *user_data);

static DBusObjectPathVTable a11y_vtable = {
    .message_function = a11y_message_handler,
};

static DBusObjectPathVTable a11y_cache_vtable = {
    .message_function = a11y_cache_handler,
};

static bool ui_utf8_valid(const char *s, size_t len) {
    if (!s && len > 0u) return false;
    return ui_utf8_clamp((const uint8_t *)s, len, len) == len;
}

static char *dup_utf8_slice(const uint8_t *bytes, uint64_t total, uint32_t at, uint32_t len) {
    if (!bytes || len == 0u) return NULL;
    uint64_t start = (uint64_t)at;
    uint64_t span = (uint64_t)len;
    if (start > total || span > total - start || span >= (uint64_t)SIZE_MAX) return NULL;
    const uint8_t *p = bytes + start;
    const uint8_t *nul = memchr(p, 0, (size_t)span);
    size_t raw = nul ? (size_t)(nul - p) : (size_t)span;
    size_t valid = ui_utf8_clamp(p, raw, raw);
    if (valid == 0u) return NULL;
    char *out = malloc(valid + 1u);
    if (!out) return NULL;
    memcpy(out, p, valid);
    out[valid] = '\0';
    return out;
}

static char *dup_utf8_cstr(const char *src) {
    if (!src) return NULL;
    size_t n = strnlen(src, 4096u);
    const uint8_t *p = (const uint8_t *)src;
    const uint8_t *nul = memchr(p, 0, n);
    if (nul) n = (size_t)(nul - p);
    size_t valid = ui_utf8_clamp(p, n, n);
    if (valid == 0u) {
        char *empty = malloc(1u);
        if (empty) empty[0] = '\0';
        return empty;
    }
    char *out = malloc(valid + 1u);
    if (!out) return NULL;
    memcpy(out, p, valid);
    out[valid] = '\0';
    return out;
}

static void copy_text_utf8(char *dst, size_t cap, const char *src, const char *fallback) {
    if (!dst || cap == 0u) return;
    if (!src || !*src) src = fallback ? fallback : "";
    size_t n = strlen(src);
    if (n > cap - 1u) n = cap - 1u;
    size_t valid = ui_utf8_clamp((const uint8_t *)src, n, n);
    if (valid == 0u) valid = 0u;
    memcpy(dst, src, valid);
    dst[valid] = '\0';
}

static const char *a11y_locale(void) {
    const char *v = getenv("LC_ALL");
    if (!v || !*v) v = getenv("LC_MESSAGES");
    if (!v || !*v) v = getenv("LANG");
    if (!v || !*v) v = "C";
    return v;
}

static void format_node_path(uint64_t id, char *buf, size_t cap) {
    snprintf(buf, cap, A11Y_PATH_PREFIX "%llu", (unsigned long long)id);
}

static bool parse_accessible_path(const char *path, uint64_t *id_out, bool *is_root_out) {
    if (!path) return false;
    if (strcmp(path, A11Y_ROOT_PATH) == 0) {
        *id_out = 0uLL;
        *is_root_out = true;
        return true;
    }
    size_t plen = strlen(A11Y_PATH_PREFIX);
    if (strncmp(path, A11Y_PATH_PREFIX, plen) != 0) return false;
    const char *p = path + plen;
    if (!*p) return false;
    uint64_t v = 0uLL;
    for (; *p; p++) {
        if (*p < '0' || *p > '9') return false;
        uint64_t d = (uint64_t)(*p - '0');
        if (v > (UINT64_MAX - d) / 10uLL) return false;
        v = v * 10uLL + d;
    }
    if (v == 0uLL) return false;
    *id_out = v;
    *is_root_out = false;
    return true;
}

static UiLinuxA11yEntry *find_entry_mut(UiLinuxA11y *a, uint64_t id) {
    if (!a || id == 0uLL) return NULL;
    for (uint32_t i = 0; i < a->len; i++) {
        if (a->entries[i].node.id == id) return &a->entries[i];
    }
    return NULL;
}

static const UiLinuxA11yEntry *find_entry(const UiLinuxA11y *a, uint64_t id) {
    if (!a || id == 0uLL) return NULL;
    for (uint32_t i = 0; i < a->len; i++) {
        if (a->entries[i].node.id == id) return &a->entries[i];
    }
    return NULL;
}

static uint64_t effective_parent(const UiLinuxA11y *a, const UiLinuxA11yEntry *e) {
    if (!a || !e) return 0uLL;
    uint64_t p = e->node.parent;
    if (p == 0uLL || p == e->node.id) return 0uLL;
    if (!find_entry(a, p)) return 0uLL;
    return p;
}

static uint32_t child_count_of(const UiLinuxA11y *a, uint64_t parent_id) {
    if (!a) return 0u;
    uint32_t n = 0u;
    for (uint32_t i = 0; i < a->len; i++) {
        if (effective_parent(a, &a->entries[i]) == parent_id) n++;
    }
    return n;
}

static int32_t child_index_of(const UiLinuxA11y *a, uint64_t id) {
    const UiLinuxA11yEntry *target = find_entry(a, id);
    if (!target) return -1;
    uint64_t parent = effective_parent(a, target);
    int32_t idx = 0;
    for (uint32_t i = 0; i < a->len; i++) {
        if (a->entries[i].node.id == id) return idx;
        if (effective_parent(a, &a->entries[i]) == parent) idx++;
    }
    return -1;
}

static uint64_t child_id_at(const UiLinuxA11y *a, uint64_t parent_id, int32_t index) {
    if (!a || index < 0) return 0uLL;
    int32_t k = 0;
    for (uint32_t i = 0; i < a->len; i++) {
        if (effective_parent(a, &a->entries[i]) == parent_id) {
            if (k == index) return a->entries[i].node.id;
            k++;
        }
    }
    return 0uLL;
}

static bool is_descendant_of(const UiLinuxA11y *a, const UiLinuxA11yEntry *e, uint64_t ancestor_id) {
    if (!a || !e) return false;
    uint64_t cur = e->node.id;
    for (uint32_t depth = 0; depth <= a->len; depth++) {
        const UiLinuxA11yEntry *ce = find_entry(a, cur);
        if (!ce) return false;
        uint64_t p = effective_parent(a, ce);
        if (p == ancestor_id) return true;
        if (p == 0uLL) return false;
        cur = p;
    }
    return false;
}

static uint32_t node_role(uint8_t role) {
    switch (role) {
        case UI_A11Y_ROLE_GROUP:       return A11Y_ROLE_PANEL;
        case UI_A11Y_ROLE_GRID:        return A11Y_ROLE_TABLE;
        case UI_A11Y_ROLE_SCROLL_VIEW: return A11Y_ROLE_SCROLL_PANE;
        case UI_A11Y_ROLE_LIST:        return A11Y_ROLE_LIST;
        case UI_A11Y_ROLE_LIST_ITEM:   return A11Y_ROLE_LIST_ITEM;
        case UI_A11Y_ROLE_HEADING:     return A11Y_ROLE_HEADING;
        case UI_A11Y_ROLE_LABEL:       return A11Y_ROLE_LABEL;
        case UI_A11Y_ROLE_BUTTON:      return A11Y_ROLE_BUTTON;
        case UI_A11Y_ROLE_TEXT_FIELD:  return A11Y_ROLE_ENTRY;
        case UI_A11Y_ROLE_SWITCH:      return A11Y_ROLE_CHECK_BOX;
        case UI_A11Y_ROLE_DIALOG:      return A11Y_ROLE_DIALOG;
        case UI_A11Y_ROLE_EMBED:       return A11Y_ROLE_EMBEDDED;
        default:                       return A11Y_ROLE_PANEL;
    }
}

static const char *node_role_name(uint8_t role) {
    switch (role) {
        case UI_A11Y_ROLE_GROUP:       return "panel";
        case UI_A11Y_ROLE_GRID:        return "table";
        case UI_A11Y_ROLE_SCROLL_VIEW: return "scroll pane";
        case UI_A11Y_ROLE_LIST:        return "list";
        case UI_A11Y_ROLE_LIST_ITEM:   return "list item";
        case UI_A11Y_ROLE_HEADING:     return "heading";
        case UI_A11Y_ROLE_LABEL:       return "label";
        case UI_A11Y_ROLE_BUTTON:      return "push button";
        case UI_A11Y_ROLE_TEXT_FIELD:  return "entry";
        case UI_A11Y_ROLE_SWITCH:      return "check box";
        case UI_A11Y_ROLE_DIALOG:      return "dialog";
        case UI_A11Y_ROLE_EMBED:       return "embedded";
        default:                       return "panel";
    }
}

static bool entry_has_action(const UiLinuxA11yEntry *e) {
    if (!e) return false;
    return e->node.role == UI_A11Y_ROLE_BUTTON || e->node.role == UI_A11Y_ROLE_SWITCH;
}

static bool entry_has_text(const UiLinuxA11yEntry *e) {
    if (!e) return false;
    switch (e->node.role) {
        case UI_A11Y_ROLE_LABEL:
        case UI_A11Y_ROLE_HEADING:
        case UI_A11Y_ROLE_TEXT_FIELD:
        case UI_A11Y_ROLE_BUTTON:
        case UI_A11Y_ROLE_SWITCH:
        case UI_A11Y_ROLE_LIST_ITEM:
        case UI_A11Y_ROLE_EMBED:
            return true;
        default:
            return false;
    }
}

static const char *entry_name(const UiLinuxA11yEntry *e) {
    if (!e) return "";
    if (e->node.role == UI_A11Y_ROLE_LABEL || e->node.role == UI_A11Y_ROLE_HEADING) {
        if (e->label && e->label[0]) return e->label;
        if (e->value && e->value[0]) return e->value;
        return "";
    }
    if (e->label && e->label[0]) return e->label;
    if (e->value && e->value[0]) return e->value;
    return "";
}

static const char *entry_desc(const UiLinuxA11yEntry *e) {
    if (!e) return "";
    if (e->node.role == UI_A11Y_ROLE_TEXT_FIELD) return "";
    const char *name = entry_name(e);
    if (e->value && e->value[0] && strcmp(e->value, name) != 0) return e->value;
    return "";
}

static const char *entry_text(const UiLinuxA11yEntry *e) {
    if (!e) return "";
    if (e->node.role == UI_A11Y_ROLE_TEXT_FIELD) return e->value ? e->value : "";
    if (e->value && e->value[0]) return e->value;
    return e->label ? e->label : "";
}

static void set_state_bit(uint32_t states[2], unsigned bit) {
    if (bit < 64u) states[bit >> 5] |= (1u << (bit & 31u));
}

static void root_states(const UiLinuxA11y *a, uint32_t states[2]) {
    (void)a;
    states[0] = 0u;
    states[1] = 0u;
    set_state_bit(states, A11Y_STATE_ENABLED);
    set_state_bit(states, A11Y_STATE_SENSITIVE);
    set_state_bit(states, A11Y_STATE_SHOWING);
    set_state_bit(states, A11Y_STATE_VISIBLE);
}

static void entry_states(const UiLinuxA11y *a, const UiLinuxA11yEntry *e, uint32_t states[2]) {
    states[0] = 0u;
    states[1] = 0u;
    if (!a || !e) return;
    uint8_t flags = e->node.flags;
    bool disabled = (flags & UI_A11Y_FLAG_DISABLED) != 0u;
    if (!disabled) {
        set_state_bit(states, A11Y_STATE_ENABLED);
        set_state_bit(states, A11Y_STATE_SENSITIVE);
    }
    set_state_bit(states, A11Y_STATE_SHOWING);
    set_state_bit(states, A11Y_STATE_VISIBLE);
    bool focusable = e->node.role == UI_A11Y_ROLE_BUTTON || e->node.role == UI_A11Y_ROLE_SWITCH ||
                     e->node.role == UI_A11Y_ROLE_TEXT_FIELD || e->node.role == UI_A11Y_ROLE_LIST_ITEM ||
                     (flags & UI_A11Y_FLAG_SELECTABLE) != 0u;
    if (focusable) set_state_bit(states, A11Y_STATE_FOCUSABLE);
    if (a->focus_id != 0uLL && a->focus_id == e->node.id) set_state_bit(states, A11Y_STATE_FOCUSED);
    if ((flags & UI_A11Y_FLAG_SELECTABLE) != 0u) set_state_bit(states, A11Y_STATE_SELECTABLE);
    if ((flags & UI_A11Y_FLAG_SELECTED) != 0u) set_state_bit(states, A11Y_STATE_SELECTED);
    if ((flags & UI_A11Y_FLAG_CHECKED) != 0u) set_state_bit(states, A11Y_STATE_CHECKED);
    if (e->node.role == UI_A11Y_ROLE_SWITCH || (flags & UI_A11Y_FLAG_CHECKED) != 0u) {
        set_state_bit(states, A11Y_STATE_CHECKABLE);
    }
    if (e->node.role == UI_A11Y_ROLE_SWITCH && (flags & UI_A11Y_FLAG_CHECKED) == 0u &&
        e->value && strcmp(e->value, "mixed") == 0) {
        set_state_bit(states, A11Y_STATE_INDETERMINATE);
    }
    if ((flags & UI_A11Y_FLAG_EXPANDED) != 0u) set_state_bit(states, A11Y_STATE_EXPANDED);
    if ((flags & UI_A11Y_FLAG_READ_ONLY) != 0u) set_state_bit(states, A11Y_STATE_READ_ONLY);
    if (e->node.role == UI_A11Y_ROLE_TEXT_FIELD) {
        if ((flags & UI_A11Y_FLAG_READ_ONLY) == 0u) set_state_bit(states, A11Y_STATE_EDITABLE);
        const char *txt = e->value ? e->value : "";
        if (strchr(txt, '\n')) set_state_bit(states, A11Y_STATE_MULTI_LINE);
        else set_state_bit(states, A11Y_STATE_SINGLE_LINE);
    }
}

static void append_basic_string(DBusMessageIter *it, const char *s) {
    const char *v = s ? s : "";
    dbus_message_iter_append_basic(it, DBUS_TYPE_STRING, &v);
}

static void append_basic_object_path(DBusMessageIter *it, const char *p) {
    const char *v = p ? p : A11Y_NULL_PATH;
    dbus_message_iter_append_basic(it, DBUS_TYPE_OBJECT_PATH, &v);
}

static void append_basic_int32(DBusMessageIter *it, dbus_int32_t v) {
    dbus_message_iter_append_basic(it, DBUS_TYPE_INT32, &v);
}

static void append_basic_uint32(DBusMessageIter *it, dbus_uint32_t v) {
    dbus_message_iter_append_basic(it, DBUS_TYPE_UINT32, &v);
}

static void append_basic_int16(DBusMessageIter *it, dbus_int16_t v) {
    dbus_message_iter_append_basic(it, DBUS_TYPE_INT16, &v);
}

static void append_basic_bool(DBusMessageIter *it, bool v) {
    dbus_bool_t b = v ? TRUE : FALSE;
    dbus_message_iter_append_basic(it, DBUS_TYPE_BOOLEAN, &b);
}

static void append_basic_double(DBusMessageIter *it, double v) {
    dbus_message_iter_append_basic(it, DBUS_TYPE_DOUBLE, &v);
}

static void append_ref(DBusMessageIter *it, const char *bus_name, const char *path) {
    DBusMessageIter st;
    if (!dbus_message_iter_open_container(it, DBUS_TYPE_STRUCT, NULL, &st)) return;
    append_basic_string(&st, bus_name ? bus_name : "");
    append_basic_object_path(&st, path ? path : A11Y_NULL_PATH);
    dbus_message_iter_close_container(it, &st);
}

static void append_node_ref(UiLinuxA11y *a, DBusMessageIter *it, uint64_t id) {
    if (id == 0uLL) {
        append_ref(it, a->unique_name, A11Y_ROOT_PATH);
        return;
    }
    char path[A11Y_PATH_CAP];
    format_node_path(id, path, sizeof(path));
    append_ref(it, a->unique_name, path);
}

static void append_null_ref(UiLinuxA11y *a, DBusMessageIter *it) {
    append_ref(it, a->unique_name, A11Y_NULL_PATH);
}

static void append_parent_ref(UiLinuxA11y *a, DBusMessageIter *it, bool is_root, uint64_t id) {
    if (is_root) {
        append_ref(it, a->desktop_name, a->desktop_path);
        return;
    }
    const UiLinuxA11yEntry *e = find_entry(a, id);
    uint64_t p = e ? effective_parent(a, e) : 0uLL;
    if (p == 0uLL) append_ref(it, a->unique_name, A11Y_ROOT_PATH);
    else append_node_ref(a, it, p);
}

static void append_interfaces_array(UiLinuxA11y *a, DBusMessageIter *parent, bool is_root, uint64_t id) {
    DBusMessageIter arr;
    if (!dbus_message_iter_open_container(parent, DBUS_TYPE_ARRAY, "s", &arr)) return;
    append_basic_string(&arr, A11Y_IFACE_ACCESSIBLE);
    if (is_root) append_basic_string(&arr, A11Y_IFACE_APPLICATION);
    append_basic_string(&arr, A11Y_IFACE_COMPONENT);
    if (!is_root) {
        const UiLinuxA11yEntry *e = find_entry(a, id);
        if (entry_has_action(e)) append_basic_string(&arr, A11Y_IFACE_ACTION);
        if (entry_has_text(e)) append_basic_string(&arr, A11Y_IFACE_TEXT);
    }
    dbus_message_iter_close_container(parent, &arr);
}

static void append_empty_str_dict(DBusMessageIter *it) {
    DBusMessageIter arr;
    if (!dbus_message_iter_open_container(it, DBUS_TYPE_ARRAY, "{ss}", &arr)) return;
    dbus_message_iter_close_container(it, &arr);
}

static void dict_append_str(DBusMessageIter *arr, const char *k, const char *v) {
    DBusMessageIter entry;
    if (!dbus_message_iter_open_container(arr, DBUS_TYPE_DICT_ENTRY, NULL, &entry)) return;
    append_basic_string(&entry, k);
    append_basic_string(&entry, v);
    dbus_message_iter_close_container(arr, &entry);
}

static void append_attributes_dict(const UiLinuxA11yEntry *e, DBusMessageIter *it) {
    DBusMessageIter arr;
    if (!dbus_message_iter_open_container(it, DBUS_TYPE_ARRAY, "{ss}", &arr)) return;
    if (e && e->node.pos_in_set > 0u && e->node.set_size > 0u) {
        char a[32], b[32];
        snprintf(a, sizeof(a), "%u", (unsigned)e->node.pos_in_set);
        snprintf(b, sizeof(b), "%u", (unsigned)e->node.set_size);
        dict_append_str(&arr, "posinset", a);
        dict_append_str(&arr, "setsize", b);
    }
    dbus_message_iter_close_container(it, &arr);
}

static void append_states_array(DBusMessageIter *it, const uint32_t states[2]) {
    DBusMessageIter arr;
    if (!dbus_message_iter_open_container(it, DBUS_TYPE_ARRAY, "u", &arr)) return;
    append_basic_uint32(&arr, states[0]);
    append_basic_uint32(&arr, states[1]);
    dbus_message_iter_close_container(it, &arr);
}

static int32_t round_i32(double v) {
    if (!isfinite(v)) return 0;
    if (v <= -2147483648.0) return INT32_MIN;
    if (v >= 2147483647.0) return INT32_MAX;
    return (int32_t)llround(v);
}

static double fnum(float v) {
    return isfinite(v) ? (double)v : 0.0;
}

static void entry_window_rect(const UiLinuxA11y *a, const UiLinuxA11yEntry *e, double out[4]) {
    out[0] = out[1] = out[2] = out[3] = 0.0;
    if (!a || !e) return;
    double x = 0.0, y = 0.0;
    const UiLinuxA11yEntry *cur = e;
    for (uint32_t depth = 0; depth <= a->len && cur; depth++) {
        x += fnum(cur->node.x);
        y += fnum(cur->node.y);
        uint64_t p = effective_parent(a, cur);
        if (p == 0uLL) break;
        cur = find_entry(a, p);
    }
    double w = fnum(e->node.w);
    double h = fnum(e->node.h);
    if (w < 0.0) w = 0.0;
    if (h < 0.0) h = 0.0;
    out[0] = x;
    out[1] = y;
    out[2] = w;
    out[3] = h;
}

static void root_window_rect(const UiLinuxA11y *a, double out[4]) {
    out[0] = out[1] = out[2] = out[3] = 0.0;
    if (!a) return;
    bool any = false;
    double x0 = 0.0, y0 = 0.0, x1 = 0.0, y1 = 0.0;
    for (uint32_t i = 0; i < a->len; i++) {
        if (effective_parent(a, &a->entries[i]) != 0uLL) continue;
        double r[4];
        entry_window_rect(a, &a->entries[i], r);
        if (r[2] <= 0.0 || r[3] <= 0.0) continue;
        double ex = r[0] + r[2];
        double ey = r[1] + r[3];
        if (!any) {
            x0 = r[0]; y0 = r[1]; x1 = ex; y1 = ey;
            any = true;
        } else {
            if (r[0] < x0) x0 = r[0];
            if (r[1] < y0) y0 = r[1];
            if (ex > x1) x1 = ex;
            if (ey > y1) y1 = ey;
        }
    }
    if (any) {
        out[0] = x0;
        out[1] = y0;
        out[2] = x1 - x0;
        out[3] = y1 - y0;
    }
}

static void node_extents_i32(const UiLinuxA11y *a, bool is_root, uint64_t id, uint32_t coord_type, int32_t out[4]) {
    out[0] = out[1] = out[2] = out[3] = 0;
    if (!a) return;
    const UiLinuxA11yEntry *e = is_root ? NULL : find_entry(a, id);
    if (!is_root && !e) return;
    if (!is_root && coord_type == A11Y_COORD_PARENT) {
        out[0] = round_i32(fnum(e->node.x));
        out[1] = round_i32(fnum(e->node.y));
        double w = fnum(e->node.w), h = fnum(e->node.h);
        if (w < 0.0) w = 0.0;
        if (h < 0.0) h = 0.0;
        out[2] = round_i32(w);
        out[3] = round_i32(h);
        return;
    }
    double r[4];
    if (is_root) root_window_rect(a, r);
    else entry_window_rect(a, e, r);
    out[0] = round_i32(r[0]);
    out[1] = round_i32(r[1]);
    out[2] = round_i32(r[2]);
    out[3] = round_i32(r[3]);
}

static bool rect_contains_i(double rx, double ry, double rw, double rh, double px, double py) {
    return px >= rx && py >= ry && px < rx + rw && py < ry + rh;
}

static uint32_t utf8_char_count(const char *s) {
    if (!s) return 0u;
    uint32_t n = 0u;
    for (const unsigned char *p = (const unsigned char *)s; *p; p++) {
        if ((*p & 0xC0u) != 0x80u) n++;
    }
    return n;
}

static size_t utf8_byte_of_char(const char *s, int32_t char_idx) {
    if (!s || char_idx <= 0) return 0u;
    size_t len = strlen(s);
    size_t i = 0u;
    int32_t seen = 0;
    while (i < len) {
        if (seen >= char_idx) return i;
        unsigned char b = (unsigned char)s[i];
        size_t step = 1u;
        if ((b & 0xE0u) == 0xC0u) step = 2u;
        else if ((b & 0xF0u) == 0xE0u) step = 3u;
        else if ((b & 0xF8u) == 0xF0u) step = 4u;
        if (i + step > len) step = len - i;
        i += step;
        seen++;
    }
    return len;
}

static uint32_t utf8_cp_at(const char *s, int32_t char_idx) {
    if (!s || char_idx < 0) return 0u;
    size_t i = utf8_byte_of_char(s, char_idx);
    if (i >= strlen(s)) return 0u;
    const uint8_t *p = (const uint8_t *)s + i;
    size_t rem = strlen(s) - i;
    uint32_t cp = ui_utf8_first_scalar(p, rem);
    return cp ? cp : 0xFFFDu;
}

static char *text_range_dup(const char *s, int32_t start, int32_t end) {
    if (!s) s = "";
    int32_t count = (int32_t)utf8_char_count(s);
    if (start < 0) start = 0;
    if (end < 0 || end > count) end = count;
    if (end < start) end = start;
    size_t b0 = utf8_byte_of_char(s, start);
    size_t b1 = utf8_byte_of_char(s, end);
    if (b1 < b0) b1 = b0;
    size_t n = b1 - b0;
    char *out = malloc(n + 1u);
    if (!out) return NULL;
    memcpy(out, s + b0, n);
    out[n] = '\0';
    return out;
}

static bool cp_is_space(uint32_t cp) {
    return cp == ' ' || cp == '\t' || cp == '\n' || cp == '\r' || cp == 0x00A0u;
}

static bool cp_is_sentence_end(uint32_t cp) {
    return cp == '.' || cp == '!' || cp == '?' || cp == '\n';
}

static void text_span_at(const char *s, int32_t count, int32_t offset, int mode, int32_t *out_start, int32_t *out_end) {
    *out_start = 0;
    *out_end = 0;
    if (!s || count <= 0) return;
    if (offset < 0) offset = 0;
    if (mode == 4) {
        *out_start = 0;
        *out_end = count;
        return;
    }
    if (mode == 0) {
        if (offset >= count) { *out_start = count; *out_end = count; return; }
        *out_start = offset;
        *out_end = offset + 1;
        return;
    }
    if (offset >= count) offset = count - 1;
    if (mode == 3) {
        int32_t start = offset;
        while (start > 0 && utf8_cp_at(s, start - 1) != '\n') start--;
        int32_t end = offset;
        while (end < count && utf8_cp_at(s, end) != '\n') end++;
        *out_start = start;
        *out_end = end;
        return;
    }
    if (mode == 1) {
        uint32_t cp = utf8_cp_at(s, offset);
        if (cp_is_space(cp)) {
            while (offset < count && cp_is_space(utf8_cp_at(s, offset))) offset++;
            if (offset >= count) { *out_start = count; *out_end = count; return; }
        }
        int32_t start = offset;
        while (start > 0 && !cp_is_space(utf8_cp_at(s, start - 1))) start--;
        int32_t end = offset;
        while (end < count && !cp_is_space(utf8_cp_at(s, end))) end++;
        *out_start = start;
        *out_end = end;
        return;
    }
    int32_t start = offset;
    while (start > 0 && !cp_is_sentence_end(utf8_cp_at(s, start - 1))) start--;
    int32_t end = offset;
    while (end < count) {
        uint32_t cp = utf8_cp_at(s, end);
        end++;
        if (cp_is_sentence_end(cp)) break;
    }
    *out_start = start;
    *out_end = end;
}

static int32_t text_boundary_mode(uint32_t boundary) {
    switch (boundary) {
        case 1u:
        case 2u:
            return 1;
        case 3u:
        case 4u:
            return 2;
        case 5u:
        case 6u:
            return 3;
        default:
            return 0;
    }
}

static int32_t text_granularity_mode(uint32_t gran) {
    switch (gran) {
        case 1u: return 1;
        case 2u: return 2;
        case 3u: return 3;
        case 4u: return 4;
        default: return 0;
    }
}

static bool a11y_connected(const UiLinuxA11y *a) {
    return a && a->bus && dbus_connection_get_is_connected(a->bus);
}

static DBusMessage *begin_object_signal(
    UiLinuxA11y *a, const char *path, const char *member, const char *detail,
    int32_t d1, int32_t d2, DBusMessageIter *iter
) {
    if (!a11y_connected(a)) return NULL;
    const char *det = detail ? detail : "";
    size_t dl = strlen(det);
    if (ui_utf8_clamp((const uint8_t *)det, dl, dl) != dl) det = "";
    DBusMessage *msg = dbus_message_new_signal(path, A11Y_IFACE_EVENT, member);
    if (!msg) return NULL;
    dbus_message_iter_init_append(msg, iter);
    append_basic_string(iter, det);
    append_basic_int32(iter, d1);
    append_basic_int32(iter, d2);
    return msg;
}

static void finish_object_signal(UiLinuxA11y *a, DBusMessage *msg, DBusMessageIter *iter) {
    DBusMessageIter arr;
    if (dbus_message_iter_open_container(iter, DBUS_TYPE_ARRAY, "{sv}", &arr)) {
        dbus_message_iter_close_container(iter, &arr);
    }
    if (msg) {
        if (a11y_connected(a)) dbus_connection_send(a->bus, msg, NULL);
        dbus_message_unref(msg);
    }
}

static void emit_state_changed(UiLinuxA11y *a, const char *path, const char *state, bool on) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, path, "StateChanged", state, on ? 1 : 0, 0, &it);
    if (!msg) return;
    DBusMessageIter v;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "i", &v)) {
        append_basic_int32(&v, 0);
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_property_change_string(UiLinuxA11y *a, const char *path, const char *prop, const char *value) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, path, "PropertyChange", prop, 0, 0, &it);
    if (!msg) return;
    DBusMessageIter v;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "s", &v)) {
        append_basic_string(&v, value ? value : "");
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_property_change_uint(UiLinuxA11y *a, const char *path, const char *prop, uint32_t value) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, path, "PropertyChange", prop, 0, 0, &it);
    if (!msg) return;
    DBusMessageIter v;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "u", &v)) {
        append_basic_uint32(&v, value);
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_property_change_parent(UiLinuxA11y *a, const char *path, const char *bus_name, const char *parent_path) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, path, "PropertyChange", "accessible-parent", 0, 0, &it);
    if (!msg) return;
    DBusMessageIter v;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "(so)", &v)) {
        append_ref(&v, bus_name, parent_path);
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_children_changed(UiLinuxA11y *a, const char *path, const char *op, int32_t index, uint64_t child_id) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, path, "ChildrenChanged", op, index, 0, &it);
    if (!msg) return;
    DBusMessageIter v;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "(so)", &v)) {
        append_node_ref(a, &v, child_id);
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_bounds_changed(UiLinuxA11y *a, const char *path, int32_t x, int32_t y, int32_t w, int32_t h) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, path, "BoundsChanged", "", 0, 0, &it);
    if (!msg) return;
    DBusMessageIter v, st;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "(iiii)", &v)) {
        if (dbus_message_iter_open_container(&v, DBUS_TYPE_STRUCT, NULL, &st)) {
            append_basic_int32(&st, x);
            append_basic_int32(&st, y);
            append_basic_int32(&st, w);
            append_basic_int32(&st, h);
            dbus_message_iter_close_container(&v, &st);
        }
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_text_changed(UiLinuxA11y *a, const char *path, const char *detail, int32_t start, int32_t len, const char *text) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, path, "TextChanged", detail, start, len, &it);
    if (!msg) return;
    DBusMessageIter v;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "s", &v)) {
        append_basic_string(&v, text ? text : "");
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_announcement(UiLinuxA11y *a, const char *text, bool polite) {
    DBusMessageIter it;
    DBusMessage *msg = begin_object_signal(a, A11Y_ROOT_PATH, "Announcement", "", polite ? 1 : 2, 0, &it);
    if (!msg) return;
    DBusMessageIter v;
    if (dbus_message_iter_open_container(&it, DBUS_TYPE_VARIANT, "s", &v)) {
        append_basic_string(&v, text ? text : "");
        dbus_message_iter_close_container(&it, &v);
    }
    finish_object_signal(a, msg, &it);
}

static void emit_cache_ready(UiLinuxA11y *a) {
    if (!a11y_connected(a)) return;
    DBusMessage *msg = dbus_message_new_signal(A11Y_CACHE_PATH, A11Y_IFACE_CACHE, "Ready");
    if (!msg) return;
    dbus_connection_send(a->bus, msg, NULL);
    dbus_message_unref(msg);
}

static void emit_cache_remove(UiLinuxA11y *a, uint64_t id) {
    if (!a11y_connected(a)) return;
    DBusMessage *msg = dbus_message_new_signal(A11Y_CACHE_PATH, A11Y_IFACE_CACHE, "RemoveAccessible");
    if (!msg) return;
    DBusMessageIter it;
    dbus_message_iter_init_append(msg, &it);
    append_node_ref(a, &it, id);
    dbus_connection_send(a->bus, msg, NULL);
    dbus_message_unref(msg);
}

static void append_cache_item(UiLinuxA11y *a, DBusMessageIter *array_iter, bool is_root, uint64_t id) {
    DBusMessageIter st;
    if (!dbus_message_iter_open_container(array_iter, DBUS_TYPE_STRUCT, NULL, &st)) return;
    if (is_root) append_ref(&st, a->unique_name, A11Y_ROOT_PATH);
    else append_node_ref(a, &st, id);
    append_ref(&st, a->unique_name, A11Y_ROOT_PATH);
    append_parent_ref(a, &st, is_root, id);
    append_basic_int32(&st, is_root ? -1 : child_index_of(a, id));
    append_basic_int32(&st, (int32_t)(is_root ? child_count_of(a, 0uLL) : child_count_of(a, id)));
    append_interfaces_array(a, &st, is_root, id);
    const UiLinuxA11yEntry *e = is_root ? NULL : find_entry(a, id);
    append_basic_string(&st, is_root ? a->title : entry_name(e));
    append_basic_uint32(&st, is_root ? A11Y_ROLE_APPLICATION : node_role(e ? e->node.role : UI_A11Y_ROLE_GROUP));
    append_basic_string(&st, is_root ? "Bloodtty" : entry_desc(e));
    uint32_t states[2];
    if (is_root) root_states(a, states);
    else entry_states(a, e, states);
    append_states_array(&st, states);
    dbus_message_iter_close_container(array_iter, &st);
}

static void emit_cache_add(UiLinuxA11y *a, uint64_t id) {
    if (!a11y_connected(a) || !find_entry(a, id)) return;
    DBusMessage *msg = dbus_message_new_signal(A11Y_CACHE_PATH, A11Y_IFACE_CACHE, "AddAccessible");
    if (!msg) return;
    DBusMessageIter it;
    dbus_message_iter_init_append(msg, &it);
    append_cache_item(a, &it, false, id);
    dbus_connection_send(a->bus, msg, NULL);
    dbus_message_unref(msg);
}

static DBusMessage *reply_new(DBusMessage *request) {
    return dbus_message_new_method_return(request);
}

static DBusHandlerResult send_message(DBusConnection *bus, DBusMessage *request, DBusMessage *reply) {
    if (reply) {
        if (!request || !dbus_message_get_no_reply(request)) {
            if (bus) dbus_connection_send(bus, reply, NULL);
        }
        dbus_message_unref(reply);
    }
    return DBUS_HANDLER_RESULT_HANDLED;
}

static DBusHandlerResult reply_error(DBusConnection *bus, DBusMessage *request, const char *name, const char *text) {
    if (!request) return DBUS_HANDLER_RESULT_HANDLED;
    if (dbus_message_get_no_reply(request)) return DBUS_HANDLER_RESULT_HANDLED;
    DBusMessage *err = dbus_message_new_error(request, name, text ? text : name);
    if (err) {
        if (bus) dbus_connection_send(bus, err, NULL);
        dbus_message_unref(err);
    }
    return DBUS_HANDLER_RESULT_HANDLED;
}

static bool open_prop_variant_with_sig(DBusMessageIter *it, const char *sig, DBusMessageIter *v) {
    return dbus_message_iter_open_container(it, DBUS_TYPE_VARIANT, sig, v) != FALSE;
}

static bool add_prop_string(DBusMessageIter *it, const char *s) {
    DBusMessageIter v;
    if (!open_prop_variant_with_sig(it, "s", &v)) return false;
    append_basic_string(&v, s);
    return dbus_message_iter_close_container(it, &v) != FALSE;
}

static bool add_prop_uint32(DBusMessageIter *it, uint32_t val) {
    DBusMessageIter v;
    if (!open_prop_variant_with_sig(it, "u", &v)) return false;
    append_basic_uint32(&v, val);
    return dbus_message_iter_close_container(it, &v) != FALSE;
}

static bool add_prop_int32(DBusMessageIter *it, int32_t val) {
    DBusMessageIter v;
    if (!open_prop_variant_with_sig(it, "i", &v)) return false;
    append_basic_int32(&v, val);
    return dbus_message_iter_close_container(it, &v) != FALSE;
}

static bool add_prop_attributes(DBusMessageIter *it, const UiLinuxA11yEntry *e) {
    DBusMessageIter v;
    if (!open_prop_variant_with_sig(it, "a{ss}", &v)) return false;
    append_attributes_dict(e, &v);
    return dbus_message_iter_close_container(it, &v) != FALSE;
}

static bool object_has_interface(const UiLinuxA11y *a, bool is_cache, bool is_root, uint64_t id, const char *iface) {
    if (is_cache) return iface && strcmp(iface, A11Y_IFACE_CACHE) == 0;
    if (!iface) return false;
    if (strcmp(iface, A11Y_IFACE_ACCESSIBLE) == 0 || strcmp(iface, A11Y_IFACE_COMPONENT) == 0) return true;
    if (strcmp(iface, A11Y_IFACE_APPLICATION) == 0) return is_root;
    if (strcmp(iface, A11Y_IFACE_ACTION) == 0 || strcmp(iface, A11Y_IFACE_TEXT) == 0) {
        if (is_root) return false;
        const UiLinuxA11yEntry *e = find_entry(a, id);
        if (strcmp(iface, A11Y_IFACE_ACTION) == 0) return entry_has_action(e);
        return entry_has_text(e);
    }
    return false;
}

static bool append_property_variant(
    UiLinuxA11y *a, DBusMessageIter *out, bool is_cache, bool is_root, uint64_t id,
    const char *iface, const char *prop
) {
    if (!a || !iface || !prop) return false;
    if (is_cache) {
        if (strcmp(iface, A11Y_IFACE_CACHE) != 0) return false;
        if (strcmp(prop, "version") == 0) return add_prop_uint32(out, 2u);
        return false;
    }
    const UiLinuxA11yEntry *e = is_root ? NULL : find_entry(a, id);
    if (strcmp(iface, A11Y_IFACE_ACCESSIBLE) == 0) {
        if (strcmp(prop, "version") == 0) return add_prop_uint32(out, 1u);
        if (strcmp(prop, "Name") == 0) return add_prop_string(out, is_root ? a->title : entry_name(e));
        if (strcmp(prop, "Description") == 0) return add_prop_string(out, is_root ? "Bloodtty" : entry_desc(e));
        if (strcmp(prop, "Parent") == 0) {
            if (is_root) {
                DBusMessageIter v;
                if (!open_prop_variant_with_sig(out, "(so)", &v)) return false;
                append_ref(&v, a->desktop_name, a->desktop_path);
                return dbus_message_iter_close_container(out, &v) != FALSE;
            }
            if (!e) return false;
            DBusMessageIter v;
            if (!open_prop_variant_with_sig(out, "(so)", &v)) return false;
            uint64_t p = effective_parent(a, e);
            if (p == 0uLL) append_ref(&v, a->unique_name, A11Y_ROOT_PATH);
            else append_node_ref(a, &v, p);
            return dbus_message_iter_close_container(out, &v) != FALSE;
        }
        if (strcmp(prop, "ChildCount") == 0) {
            int32_t cnt = (int32_t)(is_root ? child_count_of(a, 0uLL) : child_count_of(a, id));
            return add_prop_int32(out, cnt);
        }
        if (strcmp(prop, "Locale") == 0) return add_prop_string(out, a11y_locale());
        if (strcmp(prop, "AccessibleId") == 0) return add_prop_string(out, "");
        if (strcmp(prop, "HelpText") == 0) return add_prop_string(out, "");
        if (strcmp(prop, "Attributes") == 0) return add_prop_attributes(out, e);
        return false;
    }
    if (strcmp(iface, A11Y_IFACE_APPLICATION) == 0) {
        if (!is_root) return false;
        if (strcmp(prop, "ToolkitName") == 0) return add_prop_string(out, "Blood");
        if (strcmp(prop, "Version") == 0) return add_prop_string(out, "1.0");
        if (strcmp(prop, "ToolkitVersion") == 0) return add_prop_string(out, "1.0");
        if (strcmp(prop, "AtspiVersion") == 0) return add_prop_string(out, "2.1");
        if (strcmp(prop, "InterfaceVersion") == 0) return add_prop_uint32(out, 1u);
        if (strcmp(prop, "Id") == 0) return add_prop_int32(out, a->app_id);
        return false;
    }
    if (strcmp(iface, A11Y_IFACE_ACTION) == 0) {
        if (is_root || !entry_has_action(e)) return false;
        if (strcmp(prop, "version") == 0) return add_prop_uint32(out, 1u);
        if (strcmp(prop, "NActions") == 0) return add_prop_int32(out, 1);
        return false;
    }
    if (strcmp(iface, A11Y_IFACE_COMPONENT) == 0) {
        if (strcmp(prop, "version") == 0) return add_prop_uint32(out, 1u);
        if (strcmp(prop, "ScreenExtents") == 0) {
            DBusMessageIter v, st;
            if (!open_prop_variant_with_sig(out, "(iiii)", &v)) return false;
            int32_t r[4];
            node_extents_i32(a, is_root, id, A11Y_COORD_SCREEN, r);
            if (dbus_message_iter_open_container(&v, DBUS_TYPE_STRUCT, NULL, &st)) {
                append_basic_int32(&st, r[0]);
                append_basic_int32(&st, r[1]);
                append_basic_int32(&st, r[2]);
                append_basic_int32(&st, r[3]);
                dbus_message_iter_close_container(&v, &st);
            }
            return dbus_message_iter_close_container(out, &v) != FALSE;
        }
        return false;
    }
    if (strcmp(iface, A11Y_IFACE_TEXT) == 0) {
        if (is_root || !entry_has_text(e)) return false;
        if (strcmp(prop, "version") == 0) return add_prop_uint32(out, 1u);
        if (strcmp(prop, "CharacterCount") == 0) return add_prop_int32(out, (int32_t)utf8_char_count(entry_text(e)));
        if (strcmp(prop, "CaretOffset") == 0) return add_prop_int32(out, 0);
        return false;
    }
    return false;
}

static const char *const ACCESSIBLE_PROPERTIES[] = {
    "version", "Name", "Description", "Parent", "ChildCount", "Locale",
    "AccessibleId", "HelpText", "Attributes", NULL
};
static const char *const APPLICATION_PROPERTIES[] = {
    "ToolkitName", "Version", "ToolkitVersion", "AtspiVersion", "InterfaceVersion", "Id", NULL
};
static const char *const ACTION_PROPERTIES[] = { "version", "NActions", NULL };
static const char *const COMPONENT_PROPERTIES[] = { "version", "ScreenExtents", NULL };
static const char *const TEXT_PROPERTIES[] = { "version", "CharacterCount", "CaretOffset", NULL };
static const char *const CACHE_PROPERTIES[] = { "version", NULL };

static const char *const *properties_for_interface(const char *iface) {
    if (!iface) return NULL;
    if (strcmp(iface, A11Y_IFACE_ACCESSIBLE) == 0) return ACCESSIBLE_PROPERTIES;
    if (strcmp(iface, A11Y_IFACE_APPLICATION) == 0) return APPLICATION_PROPERTIES;
    if (strcmp(iface, A11Y_IFACE_ACTION) == 0) return ACTION_PROPERTIES;
    if (strcmp(iface, A11Y_IFACE_COMPONENT) == 0) return COMPONENT_PROPERTIES;
    if (strcmp(iface, A11Y_IFACE_TEXT) == 0) return TEXT_PROPERTIES;
    if (strcmp(iface, A11Y_IFACE_CACHE) == 0) return CACHE_PROPERTIES;
    return NULL;
}

static DBusHandlerResult handle_properties_get(
    DBusConnection *bus, DBusMessage *msg, UiLinuxA11y *a, bool is_cache, bool is_root, uint64_t id
) {
    DBusError err;
    const char *iface = NULL, *prop = NULL;
    dbus_error_init(&err);
    if (!dbus_message_get_args(msg, &err, DBUS_TYPE_STRING, &iface, DBUS_TYPE_STRING, &prop, DBUS_TYPE_INVALID)) {
        dbus_error_free(&err);
        return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid property arguments");
    }
    if (!object_has_interface(a, is_cache, is_root, id, iface)) {
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_PROPERTY, "Property unavailable");
    }
    DBusMessage *reply = reply_new(msg);
    if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
    DBusMessageIter it;
    dbus_message_iter_init_append(reply, &it);
    if (!append_property_variant(a, &it, is_cache, is_root, id, iface, prop)) {
        dbus_message_unref(reply);
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_PROPERTY, "Property unavailable");
    }
    return send_message(bus, msg, reply);
}

static DBusHandlerResult handle_properties_getall(
    DBusConnection *bus, DBusMessage *msg, UiLinuxA11y *a, bool is_cache, bool is_root, uint64_t id
) {
    DBusError err;
    const char *iface = NULL;
    dbus_error_init(&err);
    if (!dbus_message_get_args(msg, &err, DBUS_TYPE_STRING, &iface, DBUS_TYPE_INVALID)) {
        dbus_error_free(&err);
        return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid interface argument");
    }
    if (!object_has_interface(a, is_cache, is_root, id, iface)) {
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_PROPERTY, "Interface unavailable");
    }
    const char *const *props = properties_for_interface(iface);
    if (!props) return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_PROPERTY, "Interface unavailable");
    DBusMessage *reply = reply_new(msg);
    if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
    DBusMessageIter it, arr;
    dbus_message_iter_init_append(reply, &it);
    if (!dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "{sv}", &arr)) {
        dbus_message_unref(reply);
        return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
    }
    for (size_t i = 0; props[i]; i++) {
        DBusMessageIter entry;
        if (!dbus_message_iter_open_container(&arr, DBUS_TYPE_DICT_ENTRY, NULL, &entry)) continue;
        append_basic_string(&entry, props[i]);
        if (!append_property_variant(a, &entry, is_cache, is_root, id, iface, props[i])) {
            DBusMessageIter v;
            if (dbus_message_iter_open_container(&entry, DBUS_TYPE_VARIANT, "s", &v)) {
                append_basic_string(&v, "");
                dbus_message_iter_close_container(&entry, &v);
            }
        }
        dbus_message_iter_close_container(&arr, &entry);
    }
    dbus_message_iter_close_container(&it, &arr);
    return send_message(bus, msg, reply);
}

static DBusHandlerResult handle_properties_set(
    DBusConnection *bus, DBusMessage *msg, UiLinuxA11y *a, bool is_cache, bool is_root, uint64_t id
) {
    DBusMessageIter it;
    if (!dbus_message_iter_init(msg, &it)) return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Missing arguments");
    if (dbus_message_iter_get_arg_type(&it) != DBUS_TYPE_STRING) {
        return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid interface");
    }
    const char *iface = NULL;
    dbus_message_iter_get_basic(&it, &iface);
    dbus_message_iter_next(&it);
    if (dbus_message_iter_get_arg_type(&it) != DBUS_TYPE_STRING) {
        return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid property");
    }
    const char *prop = NULL;
    dbus_message_iter_get_basic(&it, &prop);
    dbus_message_iter_next(&it);
    if (dbus_message_iter_get_arg_type(&it) != DBUS_TYPE_VARIANT) {
        return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid value");
    }
    DBusMessageIter vit;
    dbus_message_iter_recurse(&it, &vit);
    if (!is_cache && is_root && iface && strcmp(iface, A11Y_IFACE_APPLICATION) == 0 &&
        prop && strcmp(prop, "Id") == 0) {
        if (dbus_message_iter_get_arg_type(&vit) != DBUS_TYPE_INT32) {
            return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Id must be int32");
        }
        dbus_int32_t v = 0;
        dbus_message_iter_get_basic(&vit, &v);
        a->app_id = v;
        return send_message(bus, msg, reply_new(msg));
    }
    const char *const *props = properties_for_interface(iface);
    if (props && object_has_interface(a, is_cache, is_root, id, iface)) {
        for (const char *const *p = props; *p; p++) {
            if (strcmp(*p, prop) == 0) {
                return reply_error(bus, msg, DBUS_ERROR_PROPERTY_READ_ONLY, "Property is read-only");
            }
        }
    }
    return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_PROPERTY, "Property unavailable");
}

static DBusHandlerResult handle_properties(
    DBusConnection *bus, DBusMessage *msg, UiLinuxA11y *a, bool is_cache, bool is_root, uint64_t id
) {
    const char *member = dbus_message_get_member(msg);
    if (!member) return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Missing member");
    if (strcmp(member, "Get") == 0) return handle_properties_get(bus, msg, a, is_cache, is_root, id);
    if (strcmp(member, "GetAll") == 0) return handle_properties_getall(bus, msg, a, is_cache, is_root, id);
    if (strcmp(member, "Set") == 0) return handle_properties_set(bus, msg, a, is_cache, is_root, id);
    return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown properties method");
}

static DBusHandlerResult handle_introspect(DBusConnection *bus, DBusMessage *msg, bool is_cache) {
    const char *xml = is_cache
        ? "<?xml version=\"1.0\"?><node><interface name=\"org.a11y.atspi.Cache\"/></node>"
        : "<?xml version=\"1.0\"?><node>"
          "<interface name=\"org.a11y.atspi.Accessible\"/>"
          "<interface name=\"org.a11y.atspi.Application\"/>"
          "<interface name=\"org.a11y.atspi.Component\"/>"
          "<interface name=\"org.a11y.atspi.Action\"/>"
          "<interface name=\"org.a11y.atspi.Text\"/>"
          "</node>";
    DBusMessage *reply = reply_new(msg);
    if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
    DBusMessageIter it;
    dbus_message_iter_init_append(reply, &it);
    append_basic_string(&it, xml);
    return send_message(bus, msg, reply);
}

static DBusHandlerResult handle_peer(DBusConnection *bus, DBusMessage *msg) {
    const char *member = dbus_message_get_member(msg);
    if (!member) return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown peer method");
    if (strcmp(member, "Ping") == 0) return send_message(bus, msg, reply_new(msg));
    if (strcmp(member, "GetMachineId") == 0) {
        char id[64] = "00000000000000000000000000000000";
        const char *paths[2] = { "/var/lib/dbus/machine-id", "/etc/machine-id" };
        for (int i = 0; i < 2; i++) {
            FILE *f = fopen(paths[i], "rb");
            if (!f) continue;
            char buf[64];
            size_t n = fread(buf, 1, sizeof(buf) - 1u, f);
            fclose(f);
            buf[n] = '\0';
            while (n > 0 && (buf[n - 1] == '\n' || buf[n - 1] == '\r')) buf[--n] = '\0';
            if (n > 0 && ui_utf8_valid(buf, n)) {
                snprintf(id, sizeof(id), "%.*s", (int)(n < sizeof(id) - 1u ? n : sizeof(id) - 1u), buf);
                break;
            }
        }
        DBusMessage *reply = reply_new(msg);
        if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
        DBusMessageIter it;
        dbus_message_iter_init_append(reply, &it);
        append_basic_string(&it, id);
        return send_message(bus, msg, reply);
    }
    return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown peer method");
}

static DBusHandlerResult handle_accessible(
    DBusConnection *bus, DBusMessage *msg, UiLinuxA11y *a, bool is_root, uint64_t id,
    const char *iface, const char *member
) {
    const UiLinuxA11yEntry *e = is_root ? NULL : find_entry(a, id);
    if (!is_root && !e) return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_OBJECT, "Unknown object");
    if (strcmp(iface, A11Y_IFACE_ACCESSIBLE) == 0) {
        if (strcmp(member, "GetChildAtIndex") == 0) {
            DBusError err;
            dbus_int32_t idx = 0;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &idx, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid index");
            }
            uint64_t child = child_id_at(a, is_root ? 0uLL : id, idx);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            if (child) append_node_ref(a, &it, child);
            else append_null_ref(a, &it);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetChildren") == 0) {
            uint64_t parent = is_root ? 0uLL : id;
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it, arr;
            dbus_message_iter_init_append(reply, &it);
            if (dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "(so)", &arr)) {
                for (uint32_t i = 0; i < a->len; i++) {
                    if (effective_parent(a, &a->entries[i]) != parent) continue;
                    append_node_ref(a, &arr, a->entries[i].node.id);
                }
                dbus_message_iter_close_container(&it, &arr);
            }
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetIndexInParent") == 0) {
            int32_t idx = is_root ? -1 : child_index_of(a, id);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, idx);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetRelationSet") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it, arr;
            dbus_message_iter_init_append(reply, &it);
            if (dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "(ua(so))", &arr)) {
                dbus_message_iter_close_container(&it, &arr);
            }
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetRole") == 0) {
            uint32_t role = is_root ? A11Y_ROLE_APPLICATION : node_role(e->node.role);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_uint32(&it, role);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetRoleName") == 0 || strcmp(member, "GetLocalizedRoleName") == 0) {
            const char *name = is_root ? "application" : node_role_name(e->node.role);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, name);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetState") == 0) {
            uint32_t states[2];
            if (is_root) root_states(a, states);
            else entry_states(a, e, states);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_states_array(&it, states);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetAttributes") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_attributes_dict(e, &it);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetApplication") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_ref(&it, a->unique_name, A11Y_ROOT_PATH);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetInterfaces") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_interfaces_array(a, &it, is_root, id);
            return send_message(bus, msg, reply);
        }
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown Accessible method");
    }
    if (is_root && strcmp(iface, A11Y_IFACE_APPLICATION) == 0) {
        if (strcmp(member, "GetLocale") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, a11y_locale());
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetApplicationBusAddress") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, "");
            return send_message(bus, msg, reply);
        }
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown Application method");
    }
    if (strcmp(iface, A11Y_IFACE_COMPONENT) == 0) {
        if (strcmp(member, "Contains") == 0) {
            DBusError err;
            dbus_int32_t x = 0, y = 0;
            dbus_uint32_t ctype = 0u;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &x, DBUS_TYPE_INT32, &y,
                                       DBUS_TYPE_UINT32, &ctype, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid point");
            }
            double rx = 0.0, ry = 0.0, rw = 0.0, rh = 0.0;
            if (ctype == A11Y_COORD_PARENT && !is_root && e) {
                rx = fnum(e->node.x); ry = fnum(e->node.y);
                rw = fnum(e->node.w); rh = fnum(e->node.h);
            } else {
                double r[4];
                if (is_root) root_window_rect(a, r);
                else entry_window_rect(a, e, r);
                rx = r[0]; ry = r[1]; rw = r[2]; rh = r[3];
            }
            bool hit = rect_contains_i(rx, ry, rw, rh, (double)x, (double)y);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_bool(&it, hit);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetAccessibleAtPoint") == 0) {
            DBusError err;
            dbus_int32_t x = 0, y = 0;
            dbus_uint32_t ctype = 0u;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &x, DBUS_TYPE_INT32, &y,
                                       DBUS_TYPE_UINT32, &ctype, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid point");
            }
            double px = (double)x, py = (double)y;
            if (ctype == A11Y_COORD_PARENT && !is_root && e) {
                uint64_t p = effective_parent(a, e);
                if (p != 0uLL) {
                    const UiLinuxA11yEntry *pe = find_entry(a, p);
                    if (pe) {
                        double pr[4];
                        entry_window_rect(a, pe, pr);
                        px += pr[0];
                        py += pr[1];
                    }
                }
            }
            uint64_t hit = 0uLL;
            for (uint32_t i = a->len; i > 0; i--) {
                const UiLinuxA11yEntry *cand = &a->entries[i - 1u];
                if (!is_root && !is_descendant_of(a, cand, id)) continue;
                double r[4];
                entry_window_rect(a, cand, r);
                if (rect_contains_i(r[0], r[1], r[2], r[3], px, py)) {
                    hit = cand->node.id;
                    break;
                }
            }
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            if (hit) append_node_ref(a, &it, hit);
            else append_null_ref(a, &it);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetExtents") == 0) {
            DBusError err;
            dbus_uint32_t ctype = 0u;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_UINT32, &ctype, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid coord type");
            }
            int32_t r[4];
            node_extents_i32(a, is_root, id, ctype, r);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it, st;
            dbus_message_iter_init_append(reply, &it);
            if (dbus_message_iter_open_container(&it, DBUS_TYPE_STRUCT, NULL, &st)) {
                append_basic_int32(&st, r[0]);
                append_basic_int32(&st, r[1]);
                append_basic_int32(&st, r[2]);
                append_basic_int32(&st, r[3]);
                dbus_message_iter_close_container(&it, &st);
            }
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetPosition") == 0) {
            DBusError err;
            dbus_uint32_t ctype = 0u;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_UINT32, &ctype, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid coord type");
            }
            int32_t r[4];
            node_extents_i32(a, is_root, id, ctype, r);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, r[0]);
            append_basic_int32(&it, r[1]);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetSize") == 0) {
            int32_t r[4];
            node_extents_i32(a, is_root, id, A11Y_COORD_WINDOW, r);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, r[2]);
            append_basic_int32(&it, r[3]);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetLayer") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_uint32(&it, is_root ? A11Y_LAYER_WINDOW : A11Y_LAYER_WIDGET);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetMDIZOrder") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int16(&it, -1);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetAlpha") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_double(&it, 1.0);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GrabFocus") == 0) {
            bool ok = false;
            if (!is_root && e) {
                bool disabled = (e->node.flags & UI_A11Y_FLAG_DISABLED) != 0u;
                bool focusable = e->node.role == UI_A11Y_ROLE_BUTTON || e->node.role == UI_A11Y_ROLE_SWITCH ||
                                 e->node.role == UI_A11Y_ROLE_TEXT_FIELD || e->node.role == UI_A11Y_ROLE_LIST_ITEM ||
                                 (e->node.flags & UI_A11Y_FLAG_SELECTABLE) != 0u;
                if (!disabled && focusable && a->action_cb) {
                    a->action_cb(a->action_ctx, UI_A11Y_ACT_FOCUS, e->node.id);
                    ok = true;
                }
            }
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_bool(&it, ok);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "SetExtents") == 0 || strcmp(member, "SetPosition") == 0 ||
            strcmp(member, "SetSize") == 0 || strcmp(member, "ScrollTo") == 0 ||
            strcmp(member, "ScrollToPoint") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_bool(&it, false);
            return send_message(bus, msg, reply);
        }
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown Component method");
    }
    if (strcmp(iface, A11Y_IFACE_ACTION) == 0) {
        bool actionable = !is_root && entry_has_action(e);
        const char *aname = (e && e->node.role == UI_A11Y_ROLE_SWITCH) ? "toggle" : "click";
        const char *alocal = (e && e->node.role == UI_A11Y_ROLE_SWITCH) ? "Toggle" : "Click";
        if (strcmp(member, "GetActions") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it, arr;
            dbus_message_iter_init_append(reply, &it);
            if (dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "(sss)", &arr)) {
                if (actionable) {
                    DBusMessageIter st;
                    if (dbus_message_iter_open_container(&arr, DBUS_TYPE_STRUCT, NULL, &st)) {
                        append_basic_string(&st, alocal);
                        append_basic_string(&st, alocal);
                        append_basic_string(&st, "");
                        dbus_message_iter_close_container(&arr, &st);
                    }
                }
                dbus_message_iter_close_container(&it, &arr);
            }
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetName") == 0 || strcmp(member, "GetLocalizedName") == 0 ||
            strcmp(member, "GetDescription") == 0 || strcmp(member, "GetKeyBinding") == 0) {
            DBusError err;
            dbus_int32_t idx = 0;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &idx, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid action index");
            }
            const char *val = "";
            if (actionable && idx == 0) {
                if (strcmp(member, "GetName") == 0) val = aname;
                else if (strcmp(member, "GetLocalizedName") == 0 || strcmp(member, "GetDescription") == 0) val = alocal;
            }
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, val);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "DoAction") == 0) {
            DBusError err;
            dbus_int32_t idx = 0;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &idx, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid action index");
            }
            bool ok = false;
            if (actionable && idx == 0 && (e->node.flags & UI_A11Y_FLAG_DISABLED) == 0u && a->action_cb) {
                a->action_cb(a->action_ctx, UI_A11Y_ACT_PRESS, e->node.id);
                ok = true;
            }
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_bool(&it, ok);
            return send_message(bus, msg, reply);
        }
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown Action method");
    }
    if (strcmp(iface, A11Y_IFACE_TEXT) == 0) {
        const char *text = (!is_root && e) ? entry_text(e) : "";
        int32_t count = (int32_t)utf8_char_count(text);
        if (strcmp(member, "GetText") == 0) {
            DBusError err;
            dbus_int32_t start = 0, end = 0;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &start, DBUS_TYPE_INT32, &end, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid text range");
            }
            char *sub = text_range_dup(text, start, end);
            DBusMessage *reply = reply_new(msg);
            if (!reply) { free(sub); return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory"); }
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, sub ? sub : "");
            free(sub);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetTextBeforeOffset") == 0 || strcmp(member, "GetTextAtOffset") == 0 ||
            strcmp(member, "GetTextAfterOffset") == 0) {
            bool before = strcmp(member, "GetTextBeforeOffset") == 0;
            bool after = strcmp(member, "GetTextAfterOffset") == 0;
            DBusError err;
            dbus_int32_t offset = 0;
            dbus_uint32_t boundary = 0u;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &offset, DBUS_TYPE_UINT32, &boundary, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid text offset");
            }
            int32_t start = 0, end = 0;
            if (count > 0) {
                int32_t probe = offset;
                if (before) {
                    if (offset <= 0) { start = end = 0; }
                    else { probe = offset - 1; text_span_at(text, count, probe, text_boundary_mode(boundary), &start, &end); }
                } else if (after) {
                    if (offset >= count) { start = end = count; }
                    else { text_span_at(text, count, offset, text_boundary_mode(boundary), &start, &end); }
                } else {
                    text_span_at(text, count, probe, text_boundary_mode(boundary), &start, &end);
                }
            }
            char *sub = text_range_dup(text, start, end);
            DBusMessage *reply = reply_new(msg);
            if (!reply) { free(sub); return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory"); }
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, sub ? sub : "");
            append_basic_int32(&it, start);
            append_basic_int32(&it, end);
            free(sub);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetStringAtOffset") == 0) {
            DBusError err;
            dbus_int32_t offset = 0;
            dbus_uint32_t gran = 0u;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &offset, DBUS_TYPE_UINT32, &gran, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid text offset");
            }
            int32_t start = 0, end = 0;
            text_span_at(text, count, offset, text_granularity_mode(gran), &start, &end);
            char *sub = text_range_dup(text, start, end);
            DBusMessage *reply = reply_new(msg);
            if (!reply) { free(sub); return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory"); }
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, sub ? sub : "");
            append_basic_int32(&it, start);
            append_basic_int32(&it, end);
            free(sub);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetCharacterAtOffset") == 0) {
            DBusError err;
            dbus_int32_t offset = 0;
            dbus_error_init(&err);
            if (!dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &offset, DBUS_TYPE_INVALID)) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid text offset");
            }
            int32_t cp = (offset >= 0 && offset < count) ? (int32_t)utf8_cp_at(text, offset) : -1;
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, cp);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetAttributeValue") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_string(&it, "");
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetAttributes") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_empty_str_dict(&it);
            append_basic_int32(&it, 0);
            append_basic_int32(&it, count);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetDefaultAttributes") == 0 || strcmp(member, "GetDefaultAttributeSet") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_empty_str_dict(&it);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetCharacterExtents") == 0 || strcmp(member, "GetRangeExtents") == 0) {
            bool range = strcmp(member, "GetRangeExtents") == 0;
            DBusError err;
            dbus_int32_t a1 = 0, a2 = 0;
            dbus_uint32_t ctype = 0u;
            dbus_error_init(&err);
            bool ok;
            if (range) ok = dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &a1, DBUS_TYPE_INT32, &a2,
                                                   DBUS_TYPE_UINT32, &ctype, DBUS_TYPE_INVALID);
            else ok = dbus_message_get_args(msg, &err, DBUS_TYPE_INT32, &a1, DBUS_TYPE_UINT32, &ctype, DBUS_TYPE_INVALID);
            if (!ok) {
                dbus_error_free(&err);
                return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Invalid text extents arguments");
            }
            int32_t r[4];
            node_extents_i32(a, is_root, id, ctype, r);
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, r[0]);
            append_basic_int32(&it, r[1]);
            append_basic_int32(&it, r[2]);
            append_basic_int32(&it, r[3]);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetOffsetAtPoint") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, 0);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetNSelections") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, 0);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetSelection") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_int32(&it, 0);
            append_basic_int32(&it, 0);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "AddSelection") == 0 || strcmp(member, "RemoveSelection") == 0 ||
            strcmp(member, "SetSelection") == 0 || strcmp(member, "SetCaretOffset") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_bool(&it, false);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetBoundedRanges") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it, arr;
            dbus_message_iter_init_append(reply, &it);
            if (dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "(iisv)", &arr)) {
                dbus_message_iter_close_container(&it, &arr);
            }
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetAttributeRun") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_empty_str_dict(&it);
            append_basic_int32(&it, 0);
            append_basic_int32(&it, count);
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "ScrollSubstringTo") == 0 || strcmp(member, "ScrollSubstringToPoint") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_basic_bool(&it, false);
            return send_message(bus, msg, reply);
        }
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown Text method");
    }
    return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_INTERFACE, "Unknown interface");
}

static DBusHandlerResult handle_cache_message(DBusConnection *bus, DBusMessage *msg, UiLinuxA11y *a) {
    const char *iface = dbus_message_get_interface(msg);
    const char *member = dbus_message_get_member(msg);
    if (!iface || !member) return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Missing interface or member");
    if (strcmp(iface, DBUS_INTERFACE_PROPERTIES) == 0) {
        return handle_properties(bus, msg, a, true, false, 0uLL);
    }
    if (strcmp(iface, DBUS_INTERFACE_INTROSPECTABLE) == 0) {
        if (strcmp(member, "Introspect") == 0) return handle_introspect(bus, msg, true);
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown introspection method");
    }
    if (strcmp(iface, DBUS_INTERFACE_PEER) == 0) return handle_peer(bus, msg);
    if (strcmp(iface, A11Y_IFACE_CACHE) == 0) {
        if (strcmp(member, "GetItems") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it, arr;
            dbus_message_iter_init_append(reply, &it);
            if (dbus_message_iter_open_container(&it, DBUS_TYPE_ARRAY, "((so)(so)(so)iiassusau)", &arr)) {
                append_cache_item(a, &arr, true, 0uLL);
                for (uint32_t i = 0; i < a->len; i++) {
                    append_cache_item(a, &arr, false, a->entries[i].node.id);
                }
                dbus_message_iter_close_container(&it, &arr);
            }
            return send_message(bus, msg, reply);
        }
        if (strcmp(member, "GetRoot") == 0) {
            DBusMessage *reply = reply_new(msg);
            if (!reply) return reply_error(bus, msg, DBUS_ERROR_FAILED, "Out of memory");
            DBusMessageIter it;
            dbus_message_iter_init_append(reply, &it);
            append_ref(&it, a->unique_name, A11Y_ROOT_PATH);
            return send_message(bus, msg, reply);
        }
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown Cache method");
    }
    return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_INTERFACE, "Unknown interface");
}

static DBusHandlerResult handle_accessible_message(DBusConnection *bus, DBusMessage *msg, UiLinuxA11y *a) {
    const char *path = dbus_message_get_path(msg);
    bool is_root = false;
    uint64_t id = 0uLL;
    if (!parse_accessible_path(path, &id, &is_root)) {
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_OBJECT, "Unknown object");
    }
    if (!is_root && !find_entry(a, id)) {
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_OBJECT, "Unknown object");
    }
    const char *iface = dbus_message_get_interface(msg);
    const char *member = dbus_message_get_member(msg);
    if (!iface || !member) return reply_error(bus, msg, DBUS_ERROR_INVALID_ARGS, "Missing interface or member");
    if (strcmp(iface, DBUS_INTERFACE_PROPERTIES) == 0) {
        return handle_properties(bus, msg, a, false, is_root, id);
    }
    if (strcmp(iface, DBUS_INTERFACE_INTROSPECTABLE) == 0) {
        if (strcmp(member, "Introspect") == 0) return handle_introspect(bus, msg, false);
        return reply_error(bus, msg, DBUS_ERROR_UNKNOWN_METHOD, "Unknown introspection method");
    }
    if (strcmp(iface, DBUS_INTERFACE_PEER) == 0) return handle_peer(bus, msg);
    return handle_accessible(bus, msg, a, is_root, id, iface, member);
}

static DBusHandlerResult a11y_message_handler(DBusConnection *bus, DBusMessage *message, void *user_data) {
    UiLinuxA11y *a = (UiLinuxA11y *)user_data;
    if (!message || dbus_message_get_type(message) != DBUS_MESSAGE_TYPE_METHOD_CALL) {
        return DBUS_HANDLER_RESULT_NOT_YET_HANDLED;
    }
    return handle_accessible_message(bus, message, a);
}

static DBusHandlerResult a11y_cache_handler(DBusConnection *bus, DBusMessage *message, void *user_data) {
    UiLinuxA11y *a = (UiLinuxA11y *)user_data;
    if (!message || dbus_message_get_type(message) != DBUS_MESSAGE_TYPE_METHOD_CALL) {
        return DBUS_HANDLER_RESULT_NOT_YET_HANDLED;
    }
    return handle_cache_message(bus, message, a);
}

static void process_embed_reply(UiLinuxA11y *a) {
    if (!a || !a->embed_pending) return;
    if (!dbus_pending_call_get_completed(a->embed_pending)) return;
    DBusMessage *reply = dbus_pending_call_steal_reply(a->embed_pending);
    if (reply) {
        if (dbus_message_get_type(reply) == DBUS_MESSAGE_TYPE_METHOD_RETURN) {
            DBusMessageIter it;
            if (dbus_message_iter_init(reply, &it) && dbus_message_iter_get_arg_type(&it) == DBUS_TYPE_STRUCT) {
                DBusMessageIter st;
                dbus_message_iter_recurse(&it, &st);
                if (dbus_message_iter_get_arg_type(&st) == DBUS_TYPE_STRING) {
                    const char *name = NULL;
                    dbus_message_iter_get_basic(&st, &name);
                    dbus_message_iter_next(&st);
                    if (dbus_message_iter_get_arg_type(&st) == DBUS_TYPE_OBJECT_PATH) {
                        const char *path = NULL;
                        dbus_message_iter_get_basic(&st, &path);
                        if (name && *name && path && *path) {
                            copy_text_utf8(a->desktop_name, sizeof(a->desktop_name), name, A11Y_REGISTRY_NAME);
                            copy_text_utf8(a->desktop_path, sizeof(a->desktop_path), path, A11Y_ROOT_PATH);
                        }
                    }
                }
            }
        }
        dbus_message_unref(reply);
    }
    dbus_pending_call_unref(a->embed_pending);
    a->embed_pending = NULL;
}

static void change_clear(UiLinuxA11yChange *ch) {
    if (!ch) return;
    free(ch->old_name);
    free(ch->old_desc);
    free(ch->old_text);
    ch->old_name = NULL;
    ch->old_desc = NULL;
    ch->old_text = NULL;
}

static bool a11y_ensure_capacity(UiLinuxA11y *a, uint32_t need) {
    if (!a) return false;
    if (need <= a->cap) return true;
    uint32_t next = a->cap ? a->cap : 32u;
    while (next < need) {
        if (next > UINT32_MAX / 2u) { next = need; break; }
        next *= 2u;
    }
    if (next < need || (size_t)next > SIZE_MAX / sizeof(UiLinuxA11yEntry)) return false;
    UiLinuxA11yEntry *grown = realloc(a->entries, (size_t)next * sizeof(UiLinuxA11yEntry));
    if (!grown) return false;
    a->entries = grown;
    a->cap = next;
    return true;
}

bool ui_linux_a11y_update(
    UiLinuxA11y *a,
    const UiA11yNode *nodes, uint64_t node_count,
    const uint64_t *removed, uint64_t removed_count,
    const uint8_t *text_bytes, uint64_t text_len,
    uint64_t focus_id, bool focus_changed
) {
    if (!a11y_connected(a)) { errno = ENOSYS; return false; }
    if (node_count > 0u && !nodes) return false;
    if (removed_count > 0u && !removed) return false;
    if (node_count > (uint64_t)UINT32_MAX || removed_count > (uint64_t)UINT32_MAX) return false;
    if (node_count > 0u && node_count > (uint64_t)SIZE_MAX / sizeof(UiLinuxA11yChange)) return false;
    if (removed_count > 0u && removed_count > (uint64_t)SIZE_MAX / sizeof(UiLinuxA11yRemoved)) return false;
    if (node_count > 0u) {
        if (node_count > (uint64_t)(UINT32_MAX - a->len)) return false;
        if (!a11y_ensure_capacity(a, a->len + (uint32_t)node_count)) return false;
    }

    UiLinuxA11yChange *changes = node_count ? calloc((size_t)node_count, sizeof(UiLinuxA11yChange)) : NULL;
    UiLinuxA11yRemoved *removes = removed_count ? calloc((size_t)removed_count, sizeof(UiLinuxA11yRemoved)) : NULL;
    if ((node_count && !changes) || (removed_count && !removes)) {
        free(changes);
        free(removes);
        return false;
    }
    uint32_t seq = ++a->seq;
    if (seq == 0u) {
        seq = ++a->seq;
        for (uint32_t i = 0; i < a->len; i++) {
            a->entries[i].seen_seq = 0u;
            a->entries[i].order_seq = 0u;
        }
    }
    size_t removed_n = 0u;

    for (uint64_t i = 0; i < removed_count; i++) {
        uint64_t rid = removed[i];
        if (rid == 0uLL) continue;
        const UiLinuxA11yEntry *e = find_entry(a, rid);
        if (!e) continue;
        uint64_t parent = effective_parent(a, e);
        int32_t index = child_index_of(a, rid);
        bool dup = false;
        for (size_t k = 0; k < removed_n; k++) {
            if (removes[k].id == rid) { dup = true; break; }
        }
        if (!dup) {
            removes[removed_n].id = rid;
            removes[removed_n].parent = parent;
            removes[removed_n].index = index;
            removed_n++;
        }
    }
    for (size_t r = 0; r < removed_n; r++) {
        UiLinuxA11yEntry *e = find_entry_mut(a, removes[r].id);
        if (!e) continue;
        free(e->label);
        free(e->value);
        uint32_t at = (uint32_t)(e - a->entries);
        if (at + 1u < a->len) {
            memmove(&a->entries[at], &a->entries[at + 1u], (size_t)(a->len - at - 1u) * sizeof(UiLinuxA11yEntry));
        }
        a->len--;
    }

    size_t change_n = 0u;
    for (uint64_t i = 0; i < node_count; i++) {
        const UiA11yNode *n = &nodes[i];
        if (n->id == 0uLL) continue;
        UiLinuxA11yEntry *e = find_entry_mut(a, n->id);
        if (e && e->seen_seq == seq) continue;
        UiLinuxA11yChange *ch = &changes[change_n];
        ch->id = n->id;
        if (e) {
            ch->old_parent = effective_parent(a, e);
            ch->old_index = child_index_of(a, n->id);
            ch->old_role = e->node.role;
            ch->old_flags = e->node.flags;
            ch->old_x = e->node.x;
            ch->old_y = e->node.y;
            ch->old_w = e->node.w;
            ch->old_h = e->node.h;
            ch->old_name = dup_utf8_cstr(entry_name(e));
            ch->old_desc = dup_utf8_cstr(entry_desc(e));
            ch->old_text = dup_utf8_cstr(entry_text(e));
            free(e->label);
            free(e->value);
            e->node = *n;
            e->label = dup_utf8_slice(text_bytes, text_len, n->label_at, n->label_len);
            e->value = dup_utf8_slice(text_bytes, text_len, n->value_at, n->value_len);
            e->seen_seq = seq;
        } else {
            size_t pos = a->len;
            for (uint64_t j = i + 1u; j < node_count; j++) {
                if (nodes[j].id == 0uLL) continue;
                const UiLinuxA11yEntry *anchor = find_entry(a, nodes[j].id);
                if (anchor) {
                    ptrdiff_t diff = anchor - a->entries;
                    if (diff >= 0 && (uint32_t)diff <= a->len) pos = (size_t)diff;
                    break;
                }
            }
            if (!a11y_ensure_capacity(a, a->len + 1u)) {
                for (size_t k = 0; k < change_n; k++) change_clear(&changes[k]);
                free(changes);
                free(removes);
                return false;
            }
            if (pos < a->len) {
                memmove(&a->entries[pos + 1u], &a->entries[pos], (size_t)(a->len - pos) * sizeof(UiLinuxA11yEntry));
            }
            e = &a->entries[pos];
            memset(e, 0, sizeof(*e));
            e->node = *n;
            e->label = dup_utf8_slice(text_bytes, text_len, n->label_at, n->label_len);
            e->value = dup_utf8_slice(text_bytes, text_len, n->value_at, n->value_len);
            e->seen_seq = seq;
            a->len++;
            ch->added = true;
        }
        change_n++;
    }

    uint32_t seen = 0u;
    for (uint32_t i = 0; i < a->len; i++) {
        if (a->entries[i].seen_seq == seq) seen++;
    }
    if (seen == a->len && a->len > 0u && node_count > 0u) {
        UiLinuxA11yEntry *tmp = malloc((size_t)a->len * sizeof(UiLinuxA11yEntry));
        if (tmp) {
            uint32_t out_n = 0u;
            for (uint64_t i = 0; i < node_count; i++) {
                if (nodes[i].id == 0uLL) continue;
                UiLinuxA11yEntry *e = find_entry_mut(a, nodes[i].id);
                if (!e || e->order_seq == seq) continue;
                e->order_seq = seq;
                tmp[out_n++] = *e;
            }
            if (out_n == a->len) memcpy(a->entries, tmp, (size_t)a->len * sizeof(UiLinuxA11yEntry));
            free(tmp);
        }
    }

    for (uint32_t i = 0; i < a->len; i++) {
        UiLinuxA11yEntry *e = &a->entries[i];
        uint64_t p = e->node.parent;
        if (p == 0uLL) continue;
        if (p == e->node.id || !find_entry(a, p)) {
            e->node.parent = 0uLL;
            continue;
        }
        uint64_t cur = p;
        bool cycle = false;
        for (uint32_t steps = 0; steps <= a->len; steps++) {
            const UiLinuxA11yEntry *ce = find_entry(a, cur);
            if (!ce) break;
            if (ce->node.id == e->node.id) { cycle = true; break; }
            cur = ce->node.parent;
            if (cur == 0uLL) break;
        }
        if (cycle) e->node.parent = 0uLL;
    }

    for (size_t r = removed_n; r > 0u; r--) {
        const UiLinuxA11yRemoved *rm = &removes[r - 1u];
        char parent_path[A11Y_PATH_CAP];
        if (rm->parent == 0uLL) snprintf(parent_path, sizeof(parent_path), "%s", A11Y_ROOT_PATH);
        else format_node_path(rm->parent, parent_path, sizeof(parent_path));
        emit_children_changed(a, parent_path, "remove", rm->index, rm->id);
        if (a->cache_ready) emit_cache_remove(a, rm->id);
    }

    for (size_t c = 0; c < change_n; c++) {
        UiLinuxA11yChange *ch = &changes[c];
        UiLinuxA11yEntry *e = find_entry_mut(a, ch->id);
        if (!e) { change_clear(ch); continue; }
        char path[A11Y_PATH_CAP];
        format_node_path(ch->id, path, sizeof(path));
        if (ch->added) {
            uint64_t parent = effective_parent(a, e);
            char parent_path[A11Y_PATH_CAP];
            if (parent == 0uLL) snprintf(parent_path, sizeof(parent_path), "%s", A11Y_ROOT_PATH);
            else format_node_path(parent, parent_path, sizeof(parent_path));
            emit_children_changed(a, parent_path, "add", child_index_of(a, ch->id), ch->id);
            if (a->cache_ready) emit_cache_add(a, ch->id);
            change_clear(ch);
            continue;
        }
        const char *new_name = entry_name(e);
        const char *new_desc = entry_desc(e);
        const char *new_text = entry_text(e);
        if ((ch->old_name || new_name[0]) && strcmp(ch->old_name ? ch->old_name : "", new_name) != 0) {
            emit_property_change_string(a, path, "accessible-name", new_name);
        }
        if ((ch->old_desc || new_desc[0]) && strcmp(ch->old_desc ? ch->old_desc : "", new_desc) != 0) {
            emit_property_change_string(a, path, "accessible-description", new_desc);
        }
        if (ch->old_role != e->node.role) {
            emit_property_change_uint(a, path, "accessible-role", node_role(e->node.role));
        }
        uint64_t new_parent = effective_parent(a, e);
        if (ch->old_parent != new_parent) {
            char old_parent_path[A11Y_PATH_CAP];
            if (ch->old_parent == 0uLL) snprintf(old_parent_path, sizeof(old_parent_path), "%s", A11Y_ROOT_PATH);
            else format_node_path(ch->old_parent, old_parent_path, sizeof(old_parent_path));
            char new_parent_path[A11Y_PATH_CAP];
            if (new_parent == 0uLL) snprintf(new_parent_path, sizeof(new_parent_path), "%s", A11Y_ROOT_PATH);
            else format_node_path(new_parent, new_parent_path, sizeof(new_parent_path));
            emit_children_changed(a, old_parent_path, "remove", ch->old_index, ch->id);
            emit_children_changed(a, new_parent_path, "add", child_index_of(a, ch->id), ch->id);
            emit_property_change_parent(a, path, a->unique_name,
                                        new_parent == 0uLL ? A11Y_ROOT_PATH : new_parent_path);
            if (a->cache_ready) {
                emit_cache_remove(a, ch->id);
                emit_cache_add(a, ch->id);
            }
        }
        if (ch->old_flags != e->node.flags) {
            bool old_dis = (ch->old_flags & UI_A11Y_FLAG_DISABLED) != 0u;
            bool new_dis = (e->node.flags & UI_A11Y_FLAG_DISABLED) != 0u;
            if (old_dis != new_dis) {
                emit_state_changed(a, path, "enabled", !new_dis);
                emit_state_changed(a, path, "sensitive", !new_dis);
            }
            bool old_checked = (ch->old_flags & UI_A11Y_FLAG_CHECKED) != 0u;
            bool new_checked = (e->node.flags & UI_A11Y_FLAG_CHECKED) != 0u;
            if (old_checked != new_checked) emit_state_changed(a, path, "checked", new_checked);
            bool old_exp = (ch->old_flags & UI_A11Y_FLAG_EXPANDED) != 0u;
            bool new_exp = (e->node.flags & UI_A11Y_FLAG_EXPANDED) != 0u;
            if (old_exp != new_exp) emit_state_changed(a, path, "expanded", new_exp);
            bool old_sel = (ch->old_flags & UI_A11Y_FLAG_SELECTED) != 0u;
            bool new_sel = (e->node.flags & UI_A11Y_FLAG_SELECTED) != 0u;
            if (old_sel != new_sel) emit_state_changed(a, path, "selected", new_sel);
            bool old_ro = (ch->old_flags & UI_A11Y_FLAG_READ_ONLY) != 0u;
            bool new_ro = (e->node.flags & UI_A11Y_FLAG_READ_ONLY) != 0u;
            if (old_ro != new_ro) emit_state_changed(a, path, "read-only", new_ro);
            bool old_selable = (ch->old_flags & UI_A11Y_FLAG_SELECTABLE) != 0u;
            bool new_selable = (e->node.flags & UI_A11Y_FLAG_SELECTABLE) != 0u;
            if (old_selable != new_selable) emit_state_changed(a, path, "selectable", new_selable);
        }
        if (e->node.role == UI_A11Y_ROLE_SWITCH) {
            bool old_mixed = ch->old_text && strcmp(ch->old_text, "mixed") == 0;
            bool new_mixed = e->value && strcmp(e->value, "mixed") == 0;
            if (old_mixed != new_mixed) emit_state_changed(a, path, "indeterminate", new_mixed);
        }
        if (fnum(ch->old_x) != fnum(e->node.x) || fnum(ch->old_y) != fnum(e->node.y) ||
            fnum(ch->old_w) != fnum(e->node.w) || fnum(ch->old_h) != fnum(e->node.h)) {
            int32_t r[4];
            node_extents_i32(a, false, ch->id, A11Y_COORD_WINDOW, r);
            emit_bounds_changed(a, path, r[0], r[1], r[2], r[3]);
        }
        if (entry_has_text(e) && strcmp(ch->old_text ? ch->old_text : "", new_text) != 0) {
            int32_t new_count = (int32_t)utf8_char_count(new_text);
            if (!new_text[0]) {
                int32_t old_count = (int32_t)utf8_char_count(ch->old_text ? ch->old_text : "");
                emit_text_changed(a, path, "delete", 0, old_count, "");
            } else {
                emit_text_changed(a, path, "insert", 0, new_count, new_text);
            }
        }
        change_clear(ch);
    }

    uint64_t old_focus = a->focus_id;
    uint64_t new_focus = old_focus;
    if (focus_changed) {
        new_focus = (focus_id != 0uLL && find_entry(a, focus_id)) ? focus_id : 0uLL;
    } else if (new_focus != 0uLL && !find_entry(a, new_focus)) {
        new_focus = 0uLL;
    }
    if (new_focus != old_focus) {
        if (old_focus != 0uLL) {
            char old_path[A11Y_PATH_CAP];
            format_node_path(old_focus, old_path, sizeof(old_path));
            emit_state_changed(a, old_path, "focused", false);
        }
        a->focus_id = new_focus;
        if (new_focus != 0uLL) {
            char new_path[A11Y_PATH_CAP];
            format_node_path(new_focus, new_path, sizeof(new_path));
            emit_state_changed(a, new_path, "focused", true);
        }
    }

    if (!a->cache_ready) {
        emit_cache_ready(a);
        a->cache_ready = true;
    }
    if (a11y_connected(a)) dbus_connection_flush(a->bus);
    free(changes);
    free(removes);
    return true;
}

bool ui_linux_a11y_announce(UiLinuxA11y *a, const uint8_t *text, uint64_t text_len, bool polite) {
    if (!a11y_connected(a) || !text || text_len == 0u) {
        if (!a11y_connected(a)) errno = ENOSYS;
        return false;
    }
    size_t max_len = text_len > 4096uLL ? 4096u : (size_t)text_len;
    const uint8_t *nul = memchr(text, 0, max_len);
    if (nul) max_len = (size_t)(nul - text);
    size_t clamped = ui_utf8_clamp(text, max_len, max_len);
    if (clamped == 0u) return false;
    char *msg = dup_utf8_slice(text, (uint64_t)clamped, 0u, (uint32_t)clamped);
    if (!msg) return false;
    emit_announcement(a, msg, polite);
    if (a11y_connected(a)) dbus_connection_flush(a->bus);
    free(msg);
    return true;
}

void ui_linux_a11y_set_title(UiLinuxA11y *a, const char *title) {
    if (!a) return;
    char next[256];
    copy_text_utf8(next, sizeof(next), title, "Bloodtty");
    if (strcmp(a->title, next) == 0) return;
    snprintf(a->title, sizeof(a->title), "%s", next);
    emit_property_change_string(a, A11Y_ROOT_PATH, "accessible-name", a->title);
    if (a11y_connected(a)) dbus_connection_flush(a->bus);
}

int ui_linux_a11y_get_fd(UiLinuxA11y *a) {
    if (!a11y_connected(a)) return -1;
    int fd = -1;
    if (dbus_connection_get_unix_fd(a->bus, &fd) && fd >= 0) return fd;
    return -1;
}

void ui_linux_a11y_dispatch(UiLinuxA11y *a) {
    if (!a11y_connected(a)) return;
    dbus_connection_read_write(a->bus, 0);
    process_embed_reply(a);
    DBusDispatchStatus st = DBUS_DISPATCH_DATA_REMAINS;
    while (st == DBUS_DISPATCH_DATA_REMAINS) {
        st = dbus_connection_dispatch(a->bus);
    }
    if (a11y_connected(a)) dbus_connection_flush(a->bus);
}

static char *query_a11y_bus_address(void) {
    const char *sess = getenv("DBUS_SESSION_BUS_ADDRESS");
    if (!sess || !*sess) return NULL;
    DBusError err;
    dbus_error_init(&err);
    DBusConnection *session = dbus_bus_get_private(DBUS_BUS_SESSION, &err);
    if (!session) {
        if (dbus_error_is_set(&err)) dbus_error_free(&err);
        return NULL;
    }
    dbus_connection_set_exit_on_disconnect(session, FALSE);
    DBusMessage *msg = dbus_message_new_method_call("org.a11y.Bus", "/org/a11y/bus", "org.a11y.Bus", "GetAddress");
    if (!msg) {
        dbus_connection_close(session);
        dbus_connection_unref(session);
        return NULL;
    }
    DBusMessage *reply = dbus_connection_send_with_reply_and_block(session, msg, 1000, &err);
    dbus_message_unref(msg);
    char *address = NULL;
    if (reply) {
        const char *tmp = NULL;
        if (dbus_message_get_args(reply, &err, DBUS_TYPE_STRING, &tmp, DBUS_TYPE_INVALID) &&
            tmp && *tmp) {
            address = strdup(tmp);
        }
        dbus_message_unref(reply);
    }
    if (dbus_error_is_set(&err)) dbus_error_free(&err);
    dbus_connection_close(session);
    dbus_connection_unref(session);
    return address;
}

UiLinuxA11y *ui_linux_a11y_create(const char *title, UiLinuxA11yActionCb cb, void *ctx) {
    UiLinuxA11y *a = calloc(1, sizeof(UiLinuxA11y));
    if (!a) return NULL;
    copy_text_utf8(a->title, sizeof(a->title), title, "Bloodtty");
    copy_text_utf8(a->desktop_name, sizeof(a->desktop_name), A11Y_REGISTRY_NAME, A11Y_REGISTRY_NAME);
    copy_text_utf8(a->desktop_path, sizeof(a->desktop_path), A11Y_ROOT_PATH, A11Y_ROOT_PATH);
    a->action_cb = cb;
    a->action_ctx = ctx;
    a->app_id = 0;

    char *address = NULL;
    const char *env = getenv("AT_SPI_BUS_ADDRESS");
    if (env && *env) address = strdup(env);
    else address = query_a11y_bus_address();
    if (!address) {
        free(a);
        errno = ENOSYS;
        return NULL;
    }

    DBusError err;
    dbus_error_init(&err);
    DBusConnection *conn = dbus_connection_open_private(address, &err);
    free(address);
    if (!conn) {
        if (dbus_error_is_set(&err)) dbus_error_free(&err);
        free(a);
        errno = ENOSYS;
        return NULL;
    }
    dbus_connection_set_exit_on_disconnect(conn, FALSE);
    if (!dbus_bus_register(conn, &err)) {
        if (dbus_error_is_set(&err)) dbus_error_free(&err);
        dbus_connection_close(conn);
        dbus_connection_unref(conn);
        free(a);
        errno = ENOSYS;
        return NULL;
    }
    const char *unique = dbus_bus_get_unique_name(conn);
    if (!unique || !*unique) {
        dbus_connection_close(conn);
        dbus_connection_unref(conn);
        free(a);
        errno = ENOSYS;
        return NULL;
    }
    copy_text_utf8(a->unique_name, sizeof(a->unique_name), unique, "");
    if (!a->unique_name[0]) {
        dbus_connection_close(conn);
        dbus_connection_unref(conn);
        free(a);
        errno = ENOSYS;
        return NULL;
    }
    a->bus = conn;

    if (!dbus_connection_register_fallback(conn, A11Y_ACCESSIBLE_PREFIX, &a11y_vtable, a) ||
        !dbus_connection_register_object_path(conn, A11Y_CACHE_PATH, &a11y_cache_vtable, a)) {
        dbus_connection_close(conn);
        dbus_connection_unref(conn);
        free(a);
        errno = ENOSYS;
        return NULL;
    }

    DBusMessage *embed = dbus_message_new_method_call(
        A11Y_REGISTRY_NAME, A11Y_ROOT_PATH, A11Y_IFACE_SOCKET, "Embed"
    );
    if (embed) {
        DBusMessageIter it;
        dbus_message_iter_init_append(embed, &it);
        append_ref(&it, a->unique_name, A11Y_ROOT_PATH);
        if (!dbus_connection_send_with_reply(conn, embed, &a->embed_pending, 2000) && a->embed_pending) {
            dbus_pending_call_unref(a->embed_pending);
            a->embed_pending = NULL;
        }
        dbus_message_unref(embed);
    }
    dbus_connection_flush(conn);
    return a;
}

void ui_linux_a11y_destroy(UiLinuxA11y *a) {
    if (!a) return;
    if (a->embed_pending) {
        dbus_pending_call_cancel(a->embed_pending);
        dbus_pending_call_unref(a->embed_pending);
        a->embed_pending = NULL;
    }
    for (uint32_t i = 0; i < a->len; i++) {
        free(a->entries[i].label);
        free(a->entries[i].value);
    }
    free(a->entries);
    if (a->bus) {
        dbus_connection_close(a->bus);
        dbus_connection_unref(a->bus);
    }
    free(a);
}

#else
UiLinuxA11y *ui_linux_a11y_create(const char *title, UiLinuxA11yActionCb cb, void *ctx) {
    (void)title; (void)cb; (void)ctx;
    errno = ENOSYS;
    return NULL;
}

bool ui_linux_a11y_update(
    UiLinuxA11y *a,
    const UiA11yNode *nodes, uint64_t node_count,
    const uint64_t *removed, uint64_t removed_count,
    const uint8_t *text_bytes, uint64_t text_len,
    uint64_t focus_id, bool focus_changed
) {
    (void)a; (void)nodes; (void)node_count; (void)removed; (void)removed_count;
    (void)text_bytes; (void)text_len; (void)focus_id; (void)focus_changed;
    errno = ENOSYS;
    return false;
}

bool ui_linux_a11y_announce(UiLinuxA11y *a, const uint8_t *text, uint64_t text_len, bool polite) {
    (void)a; (void)text; (void)text_len; (void)polite;
    errno = ENOSYS;
    return false;
}

void ui_linux_a11y_set_title(UiLinuxA11y *a, const char *title) {
    (void)a; (void)title;
}

int ui_linux_a11y_get_fd(UiLinuxA11y *a) {
    (void)a;
    return -1;
}

void ui_linux_a11y_dispatch(UiLinuxA11y *a) {
    (void)a;
}

void ui_linux_a11y_destroy(UiLinuxA11y *a) {
    (void)a;
}
#endif
