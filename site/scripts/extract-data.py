#!/usr/bin/env python3
"""Generate site data from Bloodtty source assets.

Reads the built-in palette table, upstream Ghostty documentation resource,
and CLI action metadata from the repository and writes JSON files consumed by
the Astro build. Run from anywhere: python3 site/scripts/extract-data.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "src" / "data"
OUT.mkdir(parents=True, exist_ok=True)


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse_themes():
    src = (ROOT / "core" / "themes.blood").read_text(encoding="utf-8")
    types = (ROOT / "core" / "bt_core_types.blood").read_text(encoding="utf-8")

    names = re.findall(r'"([^"]+)"', re.search(r"BT_THEME_NAMES: \[str; 42\] = \[(.*?)\]", src, re.S).group(1))
    dark_flags = [x == "true" for x in re.findall(r"(true|false)", re.search(r"BT_THEME_IS_DARK: \[bool; 42\] = \[(.*?)\]", src, re.S).group(1))]
    assert len(names) == 42 and len(dark_flags) == 42

    body_start = src.index("pub fn bt_theme_by_name")
    body_end = src.index("pub fn bt_theme_spec_split") if "pub fn bt_theme_spec_split" in src else body_start + 60000
    body = src[body_start:body_end]

    parsed = {}
    for idx, args in re.findall(r"(\d+)u64 => \.Some\(bt_make_theme\((.*?)\)\),", body, re.S):
        head, tail = args.split("[", 1)
        nums = re.findall(r"0x([0-9a-fA-F]+)u32|(\d+\.\d+)", head)
        flat = [a if a else b for a, b in nums]
        ansi_raw = re.findall(r"0x([0-9a-fA-F]+)u32", tail)
        assert len(flat) == 9 and len(ansi_raw) == 16, (idx, len(flat), len(ansi_raw))
        parsed[int(idx)] = {
            "fg": "#" + flat[0],
            "bg": "#" + flat[1],
            "cursor": "#" + flat[2],
            "cursorText": "#" + flat[3],
            "selection": "#" + flat[4],
            "selectionAlpha": float(flat[5]),
            "match": "#" + flat[6],
            "activeMatch": "#" + flat[7],
            "link": "#" + flat[8],
            "ansi": ["#" + x for x in ansi_raw],
        }

    # Blood Light is defined as BtTheme.light() in core/bt_core_types.blood.
    light_sig = re.search(r"pub fn BtTheme\.light\(\) -> BtTheme \{(.*?)\n    \}\n\}", types, re.S).group(1)

    def rgb(field):
        m = re.search(rf"{field}: BtSrgb \{{ r: (\d+)u8, g: (\d+)u8, b: (\d+)u8 \}}", light_sig)
        return "#{:02x}{:02x}{:02x}".format(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    ansi_block = re.search(r"ansi: \[(.*?)\],\s*$", light_sig, re.S).group(1)
    ansi = [
        "#{:02x}{:02x}{:02x}".format(int(r), int(g), int(b))
        for r, g, b in re.findall(r"BtSrgb \{ r: (\d+)u8, g: (\d+)u8, b: (\d+)u8 \}", ansi_block)
    ]
    assert len(ansi) == 16
    parsed[1] = {
        "fg": rgb("fg"),
        "bg": rgb("bg"),
        "cursor": rgb("cursor"),
        "cursorText": rgb("cursor_text"),
        "selection": rgb("selection_bg"),
        "selectionAlpha": float(re.search(r"selection_alpha: ([0-9.]+)", light_sig).group(1)),
        "match": rgb("match_bg"),
        "activeMatch": rgb("active_match_bg"),
        "link": rgb("link_color"),
        "ansi": ansi,
    }
    assert len(parsed) == 42, sorted(set(range(42)) - set(parsed))

    themes = []
    for i, name in enumerate(names):
        data = parsed[i]
        themes.append({
            "name": name,
            "slug": slugify(name),
            **data,
            "dark": dark_flags[i],
            "builtin": True,
        })
    return themes


def option_group(key: str) -> str:
    appearance = {
        "background", "background-blur", "background-image", "background-image-fit", "background-image-opacity",
        "background-image-position", "background-image-repeat", "background-opacity", "background-opacity-cells",
        "foreground", "bold-color", "faint-opacity", "minimum-contrast", "alpha-blending", "cursor-color",
        "cursor-opacity", "cursor-text", "cursor-style", "cursor-style-blink", "cursor-click-to-move", "palette",
        "palette-generate", "palette-harmonious", "selection-background", "selection-foreground",
        "selection-clear-on-copy", "selection-clear-on-typing", "selection-word-chars", "search-background",
        "search-foreground", "search-selected-background", "search-selected-foreground", "split-divider-color",
        "unfocused-split-fill", "unfocused-split-opacity", "window-colorspace", "window-padding-balance",
        "window-padding-color", "window-padding-x", "window-padding-y", "window-theme", "window-titlebar-background",
        "window-titlebar-foreground", "window-inherit-font-size", "osc-color-report-format", "scrollbar",
    }
    if key in appearance:
        return "appearance"
    if key.startswith(("adjust-", "font-", "freetype-")) or key in {"grapheme-width-method", "window-title-font-family"}:
        return "fonts"
    if key.startswith("macos-"):
        return "macos"
    if key.startswith(("linux-", "gtk-")) or key == "x11-instance-name":
        return "linux"
    if key.startswith(("desktop-notifications", "notify-on-command-finish")) or key in {"app-notifications", "progress-style"}:
        return "desktop"
    if key.startswith(("bell-", "clipboard-", "mouse-", "key-remap", "command-palette-entry")) or key in {
        "keybind", "input", "copy-on-select", "middle-click-action", "right-click-action", "focus-follows-mouse",
        "mouse-hide-while-typing",
    }:
        return "input"
    if key.startswith(("quick-terminal-", "shell-integration")) or key in {"term", "command", "initial-command", "working-directory", "env"}:
        return "terminal"
    if key.startswith(("window-", "tab-", "split-")) or key in {
        "initial-window", "maximize", "fullscreen", "title", "title-report", "class", "confirm-close-surface",
        "quit-after-last-window-closed", "quit-after-last-window-closed-delay", "drag-handle", "resize-overlay",
        "resize-overlay-duration", "resize-overlay-position", "window-new-tab-position",
    }:
        return "windows"
    if key.startswith(("config-", "auto-update", "custom-shader", "vt-")) or key in {
        "theme", "async-backend", "enquiry-response", "scrollback-compression", "scrollback-limit-bytes",
        "scrollback-limit-lines", "scroll-to-bottom", "link-osc8", "link-previews", "link-url", "undo-timeout",
        "wait-after-command", "abnormal-command-exit-runtime",
    }:
        return "config"
    return "terminal"


GROUP_LABELS = {
    "appearance": "Appearance & colors",
    "fonts": "Fonts & text rendering",
    "windows": "Windows, tabs & splits",
    "terminal": "Terminal, shell & Quick Terminal",
    "input": "Input, mouse & clipboard",
    "desktop": "Notifications & desktop",
    "macos": "macOS",
    "linux": "Linux, GTK & X11",
    "config": "Config, updates & advanced",
}

# Ghostty options Bloodtty recognizes and round-trips but whose host feature is
# not applied in 1.0. Marked in the reference with a badge and short note.
RECOGNIZED_HOST_ONLY = {
    "background-image", "background-image-fit", "background-image-opacity", "background-image-position",
    "background-image-repeat", "custom-shader", "custom-shader-animation", "macos-titlebar-style",
    "macos-titlebar-proxy-icon", "macos-dock-drop-behavior", "macos-applescript", "macos-shortcuts",
    "macos-non-native-fullscreen", "gtk-custom-css", "gtk-opengl-debug", "gtk-titlebar",
    "gtk-titlebar-hide-when-maximized", "gtk-titlebar-style", "gtk-toolbar-style", "gtk-single-instance",
    "show-gtk-inspector",
}


def parse_docs():
    rows = [json.loads(line) for line in (ROOT / "assets" / "ghostty_docs.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    options, actions = [], []
    for row in rows:
        if row["kind"] == "option":
            options.append({
                "key": row["key"],
                "doc": row["doc"],
                "group": option_group(row["key"]),
                "groupLabel": GROUP_LABELS[option_group(row["key"])],
                "hostOnly": row["key"] in RECOGNIZED_HOST_ONLY,
            })
        elif row["kind"] == "action":
            actions.append({"key": row["key"], "doc": row["doc"]})
    assert len(options) == 211, len(options)
    assert len(actions) == 88, len(actions)
    return options, actions


ACTION_GROUPS = {
    "Key sequences & tables": [
        "ignore", "unbind", "csi", "esc", "text", "cursor_key", "end_key_sequence", "activate_key_table",
        "activate_key_table_once", "deactivate_key_table", "deactivate_all_key_tables",
    ],
    "Clipboard & selection": [
        "copy_to_clipboard", "paste_from_clipboard", "paste_from_selection", "copy_url_to_clipboard",
        "copy_title_to_clipboard", "select_all", "adjust_selection",
    ],
    "Font size": ["increase_font_size", "decrease_font_size", "reset_font_size", "set_font_size"],
    "Search": ["search", "search_selection", "navigate_search", "start_search", "end_search"],
    "Tabs & windows": [
        "new_window", "new_tab", "previous_tab", "next_tab", "last_tab", "goto_tab", "move_tab",
        "move_tab_to_new_window", "toggle_tab_overview", "prompt_surface_title", "prompt_tab_title",
        "prompt_window_title", "set_surface_title", "set_tab_title", "set_window_title", "goto_window",
        "reset_window_size", "close_surface", "close_tab", "close_window", "close_all_windows", "toggle_maximize",
        "toggle_fullscreen", "toggle_window_decorations", "toggle_window_float_on_top", "toggle_visibility",
        "toggle_background_opacity", "toggle_command_palette", "toggle_quick_terminal", "open_config",
        "reload_config", "quit",
    ],
    "Splits & panes": ["new_split", "goto_split", "toggle_split_zoom", "resize_split", "equalize_splits"],
    "Scrolling & prompts": [
        "clear_screen", "scroll_to_top", "scroll_to_bottom", "scroll_to_selection", "scroll_to_row",
        "scroll_page_up", "scroll_page_down", "scroll_page_fractional", "scroll_page_lines", "jump_to_prompt",
        "write_scrollback_file", "write_screen_file", "write_selection_file",
    ],
    "Terminal & debug": [
        "reset", "toggle_readonly", "toggle_mouse_reporting", "toggle_secure_input", "inspector",
        "show_gtk_inspector", "show_on_screen_keyboard", "check_for_updates", "undo", "redo", "crash",
    ],
}


def group_actions(actions):
    lookup = {a: g for g, names in ACTION_GROUPS.items() for a in names}
    missing = [a["key"] for a in actions if a["key"] not in lookup]
    extra = [a for a in lookup if a not in {x["key"] for x in actions}]
    assert not missing, f"unmapped actions: {missing}"
    assert not extra, f"unknown mapped actions: {extra}"
    for a in actions:
        a["group"] = lookup[a["key"]]
    return actions


def main():
    themes = parse_themes()
    options, actions = parse_docs()
    actions = group_actions(actions)
    (OUT / "themes.json").write_text(json.dumps(themes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (OUT / "options.json").write_text(json.dumps(options, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (OUT / "actions.json").write_text(json.dumps(actions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    from collections import Counter
    print(f"themes: {len(themes)} ({sum(1 for t in themes if t['dark'])} dark / {sum(1 for t in themes if not t['dark'])} light)")
    print("option groups:", dict(Counter(o["groupLabel"] for o in options)))
    print("action groups:", dict(Counter(a["group"] for a in actions)))
    print("host-only annotations:", sum(1 for o in options if o["hostOnly"]))


if __name__ == "__main__":
    main()
