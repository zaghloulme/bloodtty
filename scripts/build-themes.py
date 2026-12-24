#!/usr/bin/env python3
"""Generate core/themes_bundled.blood from the Ghostty theme collection.

Usage: scripts/build-themes.py path/to/ghostty-themes-directory

The input directory is the `ghostty/` directory from Ghostty's release theme
archive (see `iterm2_themes` in ghostty's build.zig.zon). The themes are MIT
licensed; see THIRD_PARTY_NOTICES.md and licenses/ghostty-themes/LICENSE.
"""

import os
import re
import sys

OUT = os.path.join(os.path.dirname(__file__), "..", "core", "themes_bundled.blood")
THEMES_COUNT = 308
PACKED_LEN = 148

# Curated from the Ghostty themes release 20261214-150734-5783bad.
FAMILY_RE = re.compile(
    r"\b(catppuccin|dracula|gruvbox|tokyonight|tokyo night|rose pine|everforest|"
    r"kanagawa|ayu|nightfox|dayfox|dawnfox|flexoki|oxocarbon|solarized|github|"
    r"one dark|one light|monokai|nord|night owl|material|palenight|oceanic|"
    r"papercolor|synthwave|zenburn|adwaita|iceberg|snazzy|cobalt|tomorrow|"
    r"horizon|vesper|poimandres|atom|builtin|chalk|cyberpunk|espresso|"
    r"jellybeans|mellow|moonfly|neon|rapture|sakura|seoul|subliminal|tango|"
    r"ubuntu|xcode|zed|bluloco|chicago|duotone|embers|firefox|gotham|"
    r"hackerman|haxor|laser|lovelace|matrix|mirage|molokai|neopolitan|noctis|"
    r"obsidian|panda|paraiso|peppermint|pencil|purple|retro|rogue|rouge|"
    r"shades|shokunin|slate|spacegray|spring|summer|surfer|tinacious|"
    r"treehouse|twilight|winter|yousai)\b",
    re.IGNORECASE,
)

CURATED = [
    "3024 Day", "3024 Night", "Aardvark Blue", "Aardvark Ink", "Abernathy",
    "Abandoned", "Afterglow", "Agent Smith", "Alabaster", "Alien Blood",
    "Andromeda", "Argonaut", "Arthur", "Atelier Sulphurpool", "Aura",
    "Aurora", "Batman", "Belafonte Day", "Belafonte Night",
    "Birds of Paradise", "Black Metal", "Black Metal (Bathory)",
    "Blade Runner", "Blazer", "Broadcast", "C64", "Campbell",
    "Challenger Deep", "Ciapre", "Clownfish", "Cobalt Neon", "Cobalt2",
    "Crayon Ponyfish", "Dark Pastel", "Darkside", "Desert",
    "Dimmed Monokai", "Django", "DjangoRebornAgain", "Earthsong",
    "Elemental", "Elementary", "Espresso", "FishTank", "Flat", "Flatland",
    "Foxnightly", "Front End Delight", "Fun Forrest", "Galaxy", "Glacier",
    "Grass", "Grape", "Hardcore", "Highway", "Homebrew", "Hurtado",
    "IC Green PPL", "IR Black", "Jackie Brown", "Japanesque", "Jellybeans",
    "Kibble", "Kolorit", "Liquid Carbon", "Lunaria", "Man Page", "Marine",
    "Mathias", "Medallion", "Misterioso", "Molokai", "Mona Lisa",
    "Moonlight", "Neopolitan", "Nova", "Obsidian", "Ocean", "Ollie",
    "One Half Dark", "One Half Light", "Panda", "Paraiso Dark",
    "Paul Millr", "Peppermint", "Pencil Dark", "Pencil Light",
    "Piatto Light", "Pnevma", "Pro", "Red Alert", "Red Sands",
    "Rippedcasts", "Royal", "Sea Shells", "Seafoam Pastel", "Seti",
    "Shaman", "Slate", "SleepyHollow", "Smyck", "Soft Server",
    "Solarized Darcula", "Sourcery", "Spacegray", "Spacegray Eighties",
    "Spacegray Eighties Dull", "Spacedust", "Sparky", "Spiderman",
    "Spring", "Square", "Sundried", "Symfonic", "Teerb", "Terminal Basic",
    "Thayer Bright", "The Hulk", "Tinacious Design Dark",
    "Tinacious Design Light", "Toy Chest", "Treehouse", "Twilight",
    "Ubuntu", "Under The Sea", "Urple", "Vaughn", "Vibrant Ink",
    "Violet Dark", "Violet Light", "WarmNeon", "Wez", "Wild Cherry",
    "Wombat", "Wryan", "Zenburn", "iTerm2 Default", "iTerm2 Pasta",
    "iTerm2 Solarized Dark", "iTerm2 Solarized Light",
]

DARK_BASE = {
    "fg": (224, 228, 235),
    "bg": (15, 17, 22),
    "cursor": (230, 236, 245),
    "cursor_text": (15, 17, 22),
    "selection_bg": (52, 78, 120),
    "selection_alpha": 0.42,
    "match_bg": (88, 72, 24),
    "active_match_bg": (154, 122, 36),
    "link": (99, 169, 255),
    "ansi": [
        (24, 26, 33), (224, 108, 117), (152, 195, 121), (229, 192, 123),
        (97, 175, 239), (198, 120, 221), (86, 182, 194), (171, 178, 191),
        (74, 82, 97), (255, 127, 137), (186, 226, 154), (247, 214, 144),
        (130, 198, 255), (220, 148, 242), (116, 210, 222), (238, 242, 248),
    ],
}

LIGHT_BASE = {
    "fg": (31, 35, 40),
    "bg": (250, 251, 253),
    "cursor": (31, 35, 40),
    "cursor_text": (250, 251, 253),
    "selection_bg": (168, 201, 247),
    "selection_alpha": 0.48,
    "match_bg": (255, 235, 150),
    "active_match_bg": (255, 204, 64),
    "link": (18, 96, 214),
    "ansi": [
        (31, 35, 40), (207, 34, 46), (26, 127, 55), (154, 103, 0),
        (9, 105, 218), (130, 80, 223), (14, 116, 144), (175, 184, 193),
        (87, 96, 106), (164, 14, 38), (17, 99, 41), (125, 78, 0),
        (5, 80, 174), (102, 57, 186), (11, 94, 117), (234, 238, 242),
    ],
}

NAMED_COLORS = {
    "aliceblue": "#f0f8ff", "antiquewhite": "#faebd7", "aqua": "#00ffff",
    "aquamarine": "#7fffd4", "azure": "#f0ffff", "beige": "#f5f5dc",
    "bisque": "#ffe4c4", "black": "#000000", "blanchedalmond": "#ffebcd",
    "blue": "#0000ff", "blueviolet": "#8a2be2", "brown": "#a52a2a",
    "burlywood": "#deb887", "cadetblue": "#5f9ea0", "chartreuse": "#7fff00",
    "chocolate": "#d2691e", "coral": "#ff7f50", "cornflowerblue": "#6495ed",
    "cornsilk": "#fff8dc", "crimson": "#dc143c", "cyan": "#00ffff",
    "darkblue": "#00008b", "darkcyan": "#008b8b", "darkgoldenrod": "#b8860b",
    "darkgray": "#a9a9a9", "darkgreen": "#006400", "darkgrey": "#a9a9a9",
    "darkkhaki": "#bdb76b", "darkmagenta": "#8b008b",
    "darkolivegreen": "#556b2f", "darkorange": "#ff8c00",
    "darkorchid": "#9932cc", "darkred": "#8b0000", "darksalmon": "#e9967a",
    "darkseagreen": "#8fbc8f", "darkslateblue": "#483d8b",
    "darkslategray": "#2f4f4f", "darkslategrey": "#2f4f4f",
    "darkturquoise": "#00ced1", "darkviolet": "#9400d3",
    "deeppink": "#ff1493", "deepskyblue": "#00bfff", "dimgray": "#696969",
    "dimgrey": "#696969", "dodgerblue": "#1e90ff", "firebrick": "#b22222",
    "floralwhite": "#fffaf0", "forestgreen": "#228b22", "fuchsia": "#ff00ff",
    "gainsboro": "#dcdcdc", "ghostwhite": "#f8f8ff", "gold": "#ffd700",
    "goldenrod": "#daa520", "gray": "#808080", "green": "#008000",
    "greenyellow": "#adff2f", "grey": "#808080", "honeydew": "#f0fff0",
    "hotpink": "#ff69b4", "indianred": "#cd5c5c", "indigo": "#4b0082",
    "ivory": "#fffff0", "khaki": "#f0e68c", "lavender": "#e6e6fa",
    "lavenderblush": "#fff0f5", "lawngreen": "#7cfc00",
    "lemonchiffon": "#fffacd", "lightblue": "#add8e6", "lightcoral": "#f08080",
    "lightcyan": "#e0ffff", "lightgoldenrodyellow": "#fafad2",
    "lightgray": "#d3d3d3", "lightgreen": "#90ee90", "lightgrey": "#d3d3d3",
    "lightpink": "#ffb6c1", "lightsalmon": "#ffa07a",
    "lightseagreen": "#20b2aa", "lightskyblue": "#87cefa",
    "lightslategray": "#778899", "lightslategrey": "#778899",
    "lightsteelblue": "#b0c4de", "lightyellow": "#ffffe0", "lime": "#00ff00",
    "limegreen": "#32cd32", "linen": "#faf0e6", "magenta": "#ff00ff",
    "maroon": "#800000", "mediumaquamarine": "#66cdaa",
    "mediumblue": "#0000cd", "mediumorchid": "#ba55d3",
    "mediumpurple": "#9370db", "mediumseagreen": "#3cb371",
    "mediumslateblue": "#7b68ee", "mediumspringgreen": "#00fa9a",
    "mediumturquoise": "#48d1cc", "mediumvioletred": "#c71585",
    "midnightblue": "#191970", "mintcream": "#f5fffa", "mistyrose": "#ffe4e1",
    "moccasin": "#ffe4b5", "navajowhite": "#ffdead", "navy": "#000080",
    "oldlace": "#fdf5e6", "olive": "#808000", "olivedrab": "#6b8e23",
    "orange": "#ffa500", "orangered": "#ff4500", "orchid": "#da70d6",
    "palegoldenrod": "#eee8aa", "palegreen": "#98fb98",
    "paleturquoise": "#afeeee", "palevioletred": "#db7093",
    "papayawhip": "#ffefd5", "peachpuff": "#ffdab9", "peru": "#cd853f",
    "pink": "#ffc0cb", "plum": "#dda0dd", "powderblue": "#b0e0e6",
    "purple": "#800080", "rebeccapurple": "#663399", "red": "#ff0000",
    "rosybrown": "#bc8f8f", "royalblue": "#4169e1", "saddlebrown": "#8b4513",
    "salmon": "#fa8072", "sandybrown": "#f4a460", "seagreen": "#2e8b57",
    "seashell": "#fff5ee", "sienna": "#a0522d", "silver": "#c0c0c0",
    "skyblue": "#87ceeb", "slateblue": "#6a5acd", "slategray": "#708090",
    "slategrey": "#708090", "snow": "#fffafa", "springgreen": "#00ff7f",
    "steelblue": "#4682b4", "tan": "#d2b48c", "teal": "#008080",
    "thistle": "#d8bfd8", "tomato": "#ff6347", "turquoise": "#40e0d0",
    "violet": "#ee82ee", "wheat": "#f5deb3", "white": "#ffffff",
    "whitesmoke": "#f5f5f5", "yellow": "#ffff00", "yellowgreen": "#9acd32",
}


def parse_color(raw):
    t = raw.strip()
    if len(t) >= 2 and t[0] == '"' and t[-1] == '"':
        t = t[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if t.startswith("#"):
        t = t[1:]
    if len(t) == 6 and all(c in "0123456789abcdefABCDEF" for c in t):
        return tuple(int(t[i:i + 2], 16) for i in (0, 2, 4))
    named = NAMED_COLORS.get(t.replace(" ", "").replace("_", "").lower())
    if named:
        return tuple(int(named[i:i + 2], 16) for i in (1, 3, 5))
    return None


def luma_dark(c):
    return c[0] * 299 + c[1] * 587 + c[2] * 114 < 128000


def parse_theme(path):
    vals = {}
    palette = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip().lower()
            v = v.strip()
            if k == "palette":
                if "=" in v:
                    idx_s, col_s = v.split("=", 1)
                    try:
                        idx = int(idx_s.strip(), 0)
                    except ValueError:
                        continue
                    if 0 <= idx < 16:
                        c = parse_color(col_s)
                        if c:
                            palette[idx] = c
            elif k in ("background", "foreground", "cursor-color", "cursor-text",
                       "selection-background", "search-background",
                       "search-selected-background", "link-color", "link_color"):
                c = parse_color(v)
                if c:
                    vals[k] = c
    bg = vals.get("background")
    fg = vals.get("foreground")
    if bg is not None:
        dark = luma_dark(bg)
    elif fg is not None:
        dark = not luma_dark(fg)
    else:
        dark = True
    base = DARK_BASE if dark else LIGHT_BASE
    bg = bg or base["bg"]
    fg = fg or base["fg"]
    cursor = vals.get("cursor-color") or fg
    cursor_text = vals.get("cursor-text") or bg
    selection_bg = vals.get("selection-background")
    selection_alpha = 1.0 if selection_bg is not None else base["selection_alpha"]
    selection_bg = selection_bg or base["selection_bg"]
    match_bg = vals.get("search-background") or base["match_bg"]
    active_match_bg = vals.get("search-selected-background") or base["active_match_bg"]
    link = vals.get("link-color") or vals.get("link_color") or base["link"]
    ansi = [palette.get(i, base["ansi"][i]) for i in range(16)]
    return dark, [fg, bg, cursor, cursor_text, selection_bg, match_bg,
                  active_match_bg, link] + ansi, selection_alpha


def encode_theme(path):
    dark, colors, alpha = parse_theme(path)
    out = "".join(f"{r:02x}{g:02x}{b:02x}" for r, g, b in colors)
    out += f"{round(alpha * 65535.0):04x}"
    assert len(out) == PACKED_LEN, (path, len(out))
    return dark, out


def blood_str(s):
    assert '"' not in s and "\\" not in s and all(32 <= ord(c) < 127 for c in s), s
    return '"' + s + '"'


BASE_THEME_COUNT = 42


def parse_existing(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r"pub const BT_THEME_NAMES: \[str; (\d+)\] = \[(.*?)\n\]", text, re.S)
    if not m:
        bundled = os.path.join(os.path.dirname(path), "themes_bundled.blood")
        text = open(bundled, encoding="utf-8").read()
        m = re.search(r"pub const BT_THEME_NAMES: \[str; (\d+)\] = \[(.*?)\n\]", text, re.S)
    names = re.findall(r'"([^"\\]*)"', m.group(2))
    m2 = re.search(r"pub const BT_THEME_IS_DARK: \[bool; \d+\] = \[(.*?)\n\]", text, re.S)
    dark = [x.strip() == "true" for x in re.findall(r"(true|false)", m2.group(1))]
    assert len(names) == len(dark)
    return names[:BASE_THEME_COUNT], dark[:BASE_THEME_COUNT]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.casefold())


def pick_themes(themes_dir, existing_names):
    existing_norm = {norm(n) for n in existing_names}
    available = []
    for fn in sorted(os.listdir(themes_dir)):
        if not os.path.isfile(os.path.join(themes_dir, fn)):
            continue
        if not all(32 <= ord(c) < 127 for c in fn):
            continue
        if any(ch in fn for ch in '"\\/') or len(fn) > 64 or fn.startswith("."):
            continue
        if norm(fn) in existing_norm:
            continue
        available.append(fn)
    available_set = set(available)
    picked = []
    seen = set()

    def add(name):
        if name in available_set and name not in seen:
            seen.add(name)
            picked.append(name)

    for name in available:
        if FAMILY_RE.search(name):
            add(name)
    for name in CURATED:
        add(name)
    picked = picked[:THEMES_COUNT]
    if len(picked) < THEMES_COUNT:
        for name in available:
            add(name)
            if len(picked) >= THEMES_COUNT:
                break
    assert len(picked) == THEMES_COUNT, (len(picked), THEMES_COUNT)
    return picked


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    themes_dir = sys.argv[1]
    src_themes = os.path.join(os.path.dirname(__file__), "..", "core", "themes.blood")
    existing_names, existing_dark = parse_existing(src_themes)
    new_names = pick_themes(themes_dir, existing_names)
    names = list(existing_names) + new_names
    darks = list(existing_dark)
    packed = [""] * len(existing_names)
    for name in new_names:
        dark, data = encode_theme(os.path.join(themes_dir, name))
        darks.append(dark)
        packed.append(data)
    total = len(names)
    assert total == len(existing_names) + THEMES_COUNT
    sorted_indices = sorted(range(total), key=lambda i: names[i].lower())
    lines = [
        "namespace bloodtty",
        "",
        f"pub const BT_THEME_NAMES: [str; {total}] = [",
    ]
    for name in names:
        lines.append(f"    {blood_str(name)},")
    lines.append("]")
    lines.append("")
    lines.append(f"pub const BT_THEME_IS_DARK: [bool; {total}] = [")
    for i in range(0, total, 8):
        chunk = ", ".join("true" if d else "false" for d in darks[i:i + 8])
        lines.append(f"    {chunk},")
    lines.append("]")
    lines.append("")
    lines.append(f"pub const BT_THEME_PACKED: [str; {total}] = [")
    for data in packed:
        lines.append(f"    {blood_str(data)},")
    lines.append("]")
    lines.append("")
    lines.append(f"pub const BT_THEME_SORTED_INDICES: [u64; {total}] = [")
    for i in range(0, total, 10):
        chunk = ", ".join(f"{x}u64" for x in sorted_indices[i:i + 10])
        lines.append(f"    {chunk},")
    lines.append("]")
    lines.append("")
    out = os.path.abspath(os.path.join(OUT))
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"wrote {out}: {total} themes ({len(existing_names)} built-in + {len(new_names)} Ghostty)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
