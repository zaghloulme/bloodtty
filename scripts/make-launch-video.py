#!/usr/bin/env python3
"""Render the Bloodtty launch film (28s, 1920x1080, 30fps)."""
import argparse
import math
import random
import struct
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
DUR = 28.0

BLACK = (7, 7, 9, 255)
RED = (239, 32, 56, 255)
CREAM = (244, 239, 231, 255)
DIM = (118, 113, 106, 255)
DARK = (10, 10, 12, 255)

REPO = Path(__file__).resolve().parents[1]
IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
MENLO = "/System/Library/Fonts/Menlo.ttc"
MONO = MENLO
SCREENS = REPO / "assets/screenshots"
MARK = REPO / "assets/logo/bloodtty-icon-rounded.png"


def clamp01(x):
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def smooth(x):
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)


def ease_out(x):
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def ease_out_back(x, s=1.8):
    x = clamp01(x)
    return 1.0 + (s + 1.0) * ((x - 1.0) ** 3) + s * ((x - 1.0) ** 2)


def lerp(a, b, t):
    return a + (b - a) * t


@lru_cache(maxsize=512)
def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


@lru_cache(maxsize=4096)
def text_sprite(text, path, size, color, tracking=0.0, index=0):
    f = font(path, size, index)
    if tracking == 0:
        bbox = f.getbbox(text)
        w = max(1, bbox[2] - bbox[0])
        h = max(1, bbox[3] - bbox[1])
        im = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((2 - bbox[0], 2 - bbox[1]), text, font=f, fill=color)
        return im
    advs = [f.getlength(ch) + tracking for ch in text]
    total = max(1.0, sum(advs) - tracking)
    bbox = f.getbbox(text)
    h = max(1, bbox[3] - bbox[1])
    im = Image.new("RGBA", (int(math.ceil(total)) + 4, h + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 2.0
    for ch, adv in zip(text, advs):
        d.text((x, 2 - bbox[1]), ch, font=f, fill=color)
        x += adv
    return im


def fit_size(text, path, max_w, max_h, start=500):
    size = start
    while size > 8:
        f = font(path, size)
        b = f.getbbox(text)
        if b[2] - b[0] <= max_w and b[3] - b[1] <= max_h:
            return size
        size -= 2
    return size


def fit_text(text, path, max_w, max_h, color, start=500, tracking=0.0):
    return text_sprite(text, path, fit_size(text, path, max_w, max_h, start), color, tracking)


@lru_cache(maxsize=128)
def resized_sprite(path, w, h=None):
    im = Image.open(path).convert("RGBA")
    if h is None:
        h = int(round(im.height * w / im.width))
    return im.resize((w, h), Image.LANCZOS)


def blit(base, sprite, x, y, alpha=1.0):
    if sprite is None or alpha <= 0.002:
        return
    x, y = int(round(x)), int(round(y))
    if alpha < 0.999:
        out = sprite.copy()
        out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
        sprite = out
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(base.width, x + sprite.width), min(base.height, y + sprite.height)
    if x1 <= x0 or y1 <= y0:
        return
    base.alpha_composite(sprite.crop((x0 - x, y0 - y, x1 - x, y1 - y)), dest=(x0, y0))


def blit_center(base, sprite, cx, cy, alpha=1.0, scale=1.0, angle=0.0):
    if sprite is None or alpha <= 0.002:
        return
    s = sprite
    if abs(scale - 1.0) > 0.002:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BILINEAR)
    if abs(angle) > 0.05:
        s = s.rotate(angle, resample=Image.BICUBIC, expand=True)
    blit(base, s, cx - s.width / 2, cy - s.height / 2, alpha)


def zoom_crop(im, zoom, cx=W / 2, cy=H / 2):
    if abs(zoom - 1.0) < 0.0005 and abs(cx - W / 2) < 0.2 and abs(cy - H / 2) < 0.2:
        return im
    cw, ch = W / zoom, H / zoom
    x0 = min(max(0.0, cx - cw / 2), W - cw)
    y0 = min(max(0.0, cy - ch / 2), H - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


def flat(red=False):
    return Image.new("RGBA", (W, H), RED if red else BLACK)


@lru_cache(maxsize=32)
def halftone_disc(size, fg=(239, 32, 56), bg=(7, 7, 9), invert=False):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    step = max(6, size // 100)
    cx = cy = size / 2
    rad = size * 0.46
    for y in range(0, size, step):
        for x in range(0, size, step):
            dx, dy = x - cx, y - cy
            dist = math.sqrt(dx * dx + dy * dy) / rad
            if dist > 1.0:
                continue
            # halftone density: denser toward rim, lighter center
            val = 0.18 + 0.82 * (dist ** 1.5)
            rr = step * 0.56 * math.sqrt(val) * (1.0 if not invert else 0.9)
            if rr > 0.4:
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=fg)
    return im


def label(im, text, x, y, color, size=24, tracking=1.2, alpha=1.0, index=0):
    blit(im, text_sprite(text, MONO, size, color, tracking, index), x, y, alpha)


@lru_cache(maxsize=64)
def screenshot(path, w, border=CREAM, bw=3):
    im = Image.open(path).convert("RGB")
    h = int(round(im.height * w / im.width))
    im = im.resize((w, h), Image.LANCZOS).convert("RGBA")
    ImageDraw.Draw(im).rectangle((1, 1, w - 2, h - 2), outline=border, width=bw)
    return im


def window_chrome(im, title="bloodtty", meta=""):
    barh = 34
    out = Image.new("RGBA", (im.width, im.height + barh), (10, 10, 12, 255))
    d = ImageDraw.Draw(out)
    d.rectangle((0, 0, im.width - 1, barh), fill=(20, 20, 24, 255))
    d.line((0, barh, im.width, barh), fill=(255, 255, 255, 40), width=1)
    for i in range(3):
        cx = 18 + i * 18
        d.ellipse((cx - 5, barh // 2 - 5, cx + 5, barh // 2 + 5), fill=RED if i == 0 else (76, 73, 68, 255))
    d.text((78, 9), title, font=font(MONO, 15), fill=(196, 190, 180, 255))
    if meta:
        d.text((im.width - 16 - font(MONO, 12).getlength(meta), 11), meta, font=font(MONO, 12), fill=(120, 115, 108, 255))
    out.alpha_composite(im, (0, barh))
    return out


def round_mask(im, radius=12):
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=radius, fill=255)
    out = im.copy(); out.putalpha(mask); return out


LOCKUP = None
SHAKE_HITS = []


def init_textures():
    global LOCKUP
    icon = resized_sprite(str(MARK), 300)
    sz = 210
    LOCKUP = (icon,
              text_sprite("blood", MONO, sz, CREAM, index=1),
              text_sprite("tty", MONO, sz, CREAM, index=1),
              text_sprite("_", MONO, sz, RED, index=1))


def build_shake_hits():
    global SHAKE_HITS
    starts = [0.5, 1.2, 2.2, 5.6, 9.0, 12.4, 15.8, 19.2, 23.8, 25.6]
    hits = [(x, 30.0 if x == 0.5 else 18.0) for x in starts]
    for s in (2.2, 5.6, 9.0, 12.4, 15.8):
        hits += [(s + 0.95, 18.0), (s + 1.65, 26.0)]
    for i in range(5):
        hits.append((19.2 + i * 0.92, 16.0))
    SHAKE_HITS = hits


def shake_amp(t):
    amp = 0.0
    for ht, a in SHAKE_HITS:
        if t >= ht:
            amp += a * math.exp(-(t - ht) * 15.0)
    return min(28.0, amp)


METRICS = {
    "size": dict(
        title="APP SIZE", method="on-disk app bundle · MB", unit="MB", decimals=1, color="black",
        rows=[("Bloodtty", 18.6, "18.6 MB"), ("Alacritty", 14.7, "14.7 MB"),
              ("Ghostty", 70.6, "70.6 MB"), ("kitty", 258.8, "258.8 MB")],
        max_val=258.8, hero="18.6 MB", hero_label="APP BUNDLE", hero_sub="14.7 / 70.6 / 258.8 MB · other terminals", layout="h"),
    "cli": dict(
        title="CLI STARTUP", method="warm --version p50 · n=30 · ms", unit="ms", decimals=1, color="red",
        rows=[("Bloodtty", 1.994, "2.0 ms"), ("Alacritty", 3.608, "3.6 ms"),
              ("kitty", 4.03, "4.0 ms"), ("Ghostty", 8.402, "8.4 ms")],
        max_val=8.402, hero="4.2×", hero_label="FASTER CLI", hero_sub="2.0 ms warm startup · fastest of four", layout="h"),
    "launch": dict(
        title="APP LAUNCH", method="launch to command marker p50 · n=5 · ms", unit="ms", decimals=0, color="black",
        rows=[("Bloodtty", 200.084, "200 ms"), ("Ghostty", 306.572, "307 ms"),
              ("Alacritty", 367.543, "368 ms"), ("kitty", 616.655, "617 ms")],
        max_val=616.655, hero="200 ms", hero_label="FASTEST LAUNCH", hero_sub="307 / 368 / 617 ms · other terminals", layout="v"),
    "tab": dict(
        title="LOADED NEW TAB", method="zsh + git status + ls · p50 · n=15 · ms", unit="ms", decimals=0, color="red",
        rows=[("Bloodtty", 100.99, "101 ms"), ("Ghostty", 150.9, "151 ms"), ("Alacritty", 165.78, "166 ms")],
        max_val=165.78, hero="101 ms", hero_label="FASTEST LOADED TAB", hero_sub="zsh + git status + ls · 151 / 166 ms · Alacritty has no tabs", layout="h"),
    "memory": dict(
        title="IDLE MEMORY", method="RSS after 1 s p50 · n=3 · MiB", unit="MiB", decimals=0, color="black",
        rows=[("Bloodtty", 73.36, "73 MiB"), ("Alacritty", 97.06, "97 MiB"),
              ("Ghostty", 116.12, "116 MiB"), ("kitty", 126.84, "127 MiB")],
        max_val=126.84, hero="73 MiB", hero_label="LEAST IDLE MEMORY", hero_sub="97 / 116 / 127 MiB · other terminals", layout="h"),
}

FOOT = "same host · Apple M5 · macOS 27.2.1 · release builds · p50"


def scene_ident(lt):
    im = flat()
    # red halftone disc sliding in behind
    p_disc = ease_out(lt / 0.5)
    disc = halftone_disc(760, (239, 32, 56), BLACK)
    blit_center(im, disc, 1180 + 260 * p_disc, 560 - 120 * p_disc, alpha=0.75 * p_disc)
    icon, blood, tty, cur = LOCKUP
    p = ease_out_back((lt - 0.24) / 0.24, 1.8)
    row_w = icon.width + 26 + blood.width + tty.width + cur.width - 16
    x0 = (W - row_w) // 2
    y0 = 330
    scale = 1.9 - 0.9 * p
    blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=clamp01((lt - 0.2) / 0.08), scale=scale)
    tp = ease_out((lt - 0.28) / 0.2)
    tx = x0 + icon.width + 10 + 130 * (1 - tp)
    blit(im, blood, tx, y0 + 64)
    blit(im, tty, tx + blood.width - 4, y0 + 64)
    blit(im, cur, tx + blood.width + tty.width - 8, y0 + 64, alpha=0.4 + 0.6 * (int(lt * 7) % 2))
    if lt > 0.62:
        tag = text_sprite("A NATIVE TERMINAL FOR MACOS", MONO, 25, (186, 180, 170, 240), 2.4)
        blit(im, tag, (W - tag.width) // 2, 730, alpha=smooth((lt - 0.62) / 0.2))
    if 0.22 <= lt < 0.44:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - (lt - 0.22) / 0.22)))))
    return zoom_crop(im, 1.01 + 0.03 * ease_out(lt / 1.2), W / 2, H / 2)


def scene_statement(lt):
    # one-second red type explosion, reference-style
    red = Image.new("RGBA", (W, H), RED)
    huge = fit_text("BENCHMARKED.", IMPACT, 1830, 420, BLACK, start=520)
    p = ease_out_back((lt - 0.02) / 0.3, 1.5)
    blit_center(red, huge, W / 2, 360, scale=1.25 - 0.25 * p, alpha=clamp01(lt / 0.08))
    line = fit_text("4 TERMINALS. SAME MAC.", IMPACT, 1700, 170, BLACK, start=250)
    blit(red, line, 98 - 140 * (1 - ease_out((lt - 0.12) / 0.25)), 650)
    label(red, "REAL KERNELS · REAL LOADS · REAL NUMBERS", 104, 880, (70, 4, 12, 240), 30, 2.0, smooth((lt - 0.2) / 0.2))
    return zoom_crop(red, 1.035 - 0.025 * ease_out(lt / 1.0), W / 2, H / 2)


def draw_hbars(im, lt, cfg, red_bg=False, start=0.16):
    rows = cfg["rows"]
    top = 350
    gap = 118 if len(rows) == 4 else 146
    max_val = cfg["max_val"]
    dec = cfg["decimals"]
    area_x, area_w = 560, 1020
    if red_bg:
        bt_col, oth_col, txt_col, dim_col, val_col = BLACK, (66, 4, 12, 255), BLACK, (86, 12, 20, 240), DARK
    else:
        bt_col, oth_col, txt_col, dim_col, val_col = RED, (66, 64, 60, 255), CREAM, (120, 115, 108, 235), CREAM
    for i, (name, val, disp) in enumerate(rows):
        is_bt = name == "Bloodtty"
        p = ease_out_back((lt - start - i * 0.06) / 0.62, 1.15)
        if p <= 0:
            continue
        y = top + i * gap
        la = clamp01((lt - 0.04 - i * 0.035) / 0.16)
        blit(im, text_sprite(name.upper(), MONO, 31, txt_col if is_bt else dim_col, 1.2, 1 if is_bt else 0), 104, y + 14, alpha=la)
        bw = area_w * (val / max_val)
        if red_bg:
            # white plate accent behind bloodtty on red
            if is_bt:
                blit(im, Image.new("RGBA", (W - 160, 86), CREAM), 80, y - 10, alpha=la)
                blit(im, text_sprite(name.upper(), MONO, 31, BLACK, 1.2, 1), 104, y + 14, alpha=la)
        else:
            if is_bt:
                blit(im, Image.new("RGBA", (W - 160, 86), (239, 32, 56, 24)), 80, y - 10, alpha=la)
        wp = max(0.0, min(1.0, p))
        bw_px = max(1, int(bw * wp))
        col = (CREAM if red_bg else RED) if is_bt else oth_col
        if is_bt and red_bg:
            col = BLACK
        im.paste(Image.new("RGBA", (bw_px, 64), col), (area_x, y), Image.new("RGBA", (bw_px, 64), col))
        shown = f"{val * wp:.{dec}f} {cfg['unit']}" if dec > 0 else f"{int(round(val * wp))} {cfg['unit']}"
        vs = text_sprite(shown, MONO, 35, val_col if is_bt else dim_col)
        blit(im, vs, 1604, y + 12, alpha=la)


def draw_vbars(im, lt, cfg, red_bg=False, start=0.16):
    rows = cfg["rows"]
    max_val = cfg["max_val"]
    base_y, max_h = 780, 420
    xs = [250, 650, 1050, 1450]
    bw = 210
    for i, (name, val, disp) in enumerate(rows):
        is_bt = name == "Bloodtty"
        p = ease_out_back((lt - start - i * 0.06) / 0.62, 1.15)
        if p <= 0:
            continue
        x = xs[i]
        bh = max_h * (val / max_val) * max(0.0, min(1.0, p))
        la = clamp01((lt - 0.04 - i * 0.035) / 0.16)
        col = (BLACK if red_bg else RED) if is_bt else ((66, 64, 60, 255) if not red_bg else CREAM)
        im.paste(Image.new("RGBA", (bw, max(1, int(bh))), col), (x, base_y - int(bh)), Image.new("RGBA", (bw, max(1, int(bh))), col))
        val_s = text_sprite(f"{val * max(0, min(1, p)):.0f} ms", MONO, 33, BLACK if red_bg else (CREAM if is_bt else DIM))
        blit(im, val_s, x + (bw - val_s.width) / 2, base_y - bh - 56, alpha=la)
        nm_s = text_sprite(name.upper(), MONO, 23, BLACK if red_bg else (RED if is_bt else DIM), 0.8, 1 if is_bt else 0)
        blit(im, nm_s, x + (bw - nm_s.width) / 2, base_y + 22, alpha=la)


def metric_scene(lt, cfg, start):
    red_bg = cfg["color"] == "red"
    if lt < 1.65:
        im = flat(red_bg)
        bg = RED if red_bg else BLACK
        fg = BLACK if red_bg else CREAM
        accent = BLACK if red_bg else RED
        # halftone disc accents on side
        disc_col = DARK if red_bg else RED
        blit_center(im, halftone_disc(640, disc_col, bg), 1770 - 30 * ease_out(lt / 1.65), 170 + 20 * math.sin(lt * 1.8), alpha=0.55)
        hp = ease_out_back((lt - 0.02) / 0.22, 1.5)
        head = fit_text(cfg["title"], IMPACT, 1480, 168, accent if not red_bg else BLACK, start=220)
        blit(im, head, 92 - 240 * (1 - clamp01((lt - 0.02) / 0.24)), 58)
        label(im, cfg["method"].upper(), 102, 236, (86, 12, 20, 240) if red_bg else (128, 123, 115, 240), 20, 1.25, smooth((lt - 0.05) / 0.2))
        if cfg["layout"] == "v":
            draw_vbars(im, lt, cfg, red_bg)
        else:
            draw_hbars(im, lt, cfg, red_bg)
        label(im, FOOT.upper(), 100, 1038, (86, 12, 20, 220) if red_bg else (96, 93, 88, 235), 17, 1.2, smooth((lt - 0.35) / 0.25))
        # fast punchy drift
        return zoom_crop(im, 1.0 + 0.025 * ease_out(lt / 1.65), W / 2 + 16 * math.sin(lt * 2.1), H / 2)
    # phase B: giant hero number on contrasting flat background
    hlt = lt - 1.65
    red_hero = not red_bg
    im = flat(red_hero)
    bg = RED if red_hero else BLACK
    fg = BLACK if red_hero else CREAM
    accent = BLACK if red_hero else RED
    hp = ease_out_back(hlt / 0.24, 1.45)
    hero = fit_text(cfg["hero"], IMPACT, 1730, 620, fg, start=720)
    cy = 430 + 20 * math.sin(hlt * 30) * max(0, 1 - hlt / 0.25)
    blit_center(im, hero, W / 2, cy, scale=1.35 - 0.35 * clamp01(hlt / 0.26))
    lab = fit_text(cfg["hero_label"], IMPACT, 1500, 140, accent if not red_hero else CREAM, start=200)
    blit(im, lab, 100 - 100 * (1 - ease_out((hlt - 0.12) / 0.22)), 770)
    label(im, cfg["hero_sub"].upper(), 106, 946, fg if red_hero else (168, 162, 153, 235), 25, 1.35, smooth((hlt - 0.25) / 0.2))
    # moving halftone disc for motion graphics feel
    disc = halftone_disc(560, DARK if red_hero else RED, bg)
    blit_center(im, disc, 260 + 420 * ease_out(hlt / 1.7), 250 + 40 * math.sin(hlt * 2.2), alpha=0.5)
    label(im, FOOT.upper(), 106, 1038, (70, 4, 12, 220) if red_hero else (96, 93, 88, 235), 17, 1.2, 0.9)
    if hlt < 0.10:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(65 * (1 - hlt / 0.10)))))
    return zoom_crop(im, 1.03 - 0.02 * ease_out(hlt / 1.75), W / 2, H / 2)


def scene_size(lt):
    return metric_scene(lt, METRICS["size"], 2.2)


def scene_cli(lt):
    return metric_scene(lt, METRICS["cli"], 5.6)


def scene_launch(lt):
    return metric_scene(lt, METRICS["launch"], 9.0)


def scene_tab(lt):
    return metric_scene(lt, METRICS["tab"], 12.4)


def scene_memory(lt):
    return metric_scene(lt, METRICS["memory"], 15.8)


FEATURES = [
    ("TABS", "SPLITS", "splits.png", "⌘T · ⌘D"),
    ("COMMAND", "PALETTE", "palette.png", "⌘⇧P"),
    ("TRUECOLOR", "UNICODE", "demo.png", "24-bit · grapheme aware"),
    ("KITTY", "GRAPHICS", "demo.png", "keyboard · images · sync output"),
    ("SSH + SHELLS", "INTEGRATION", "settings.png", "zsh · bash · fish · nu · elvish"),
]


def scene_features(lt):
    idx = min(4, int(lt / 0.92))
    sub = lt - idx * 0.92
    red_bg = idx % 2 == 1
    im = flat(red_bg)
    fg = BLACK if red_bg else CREAM
    accent = BLACK if red_bg else RED
    title_a, title_b, shot_name, tag = FEATURES[idx]
    # screenshot white/cream card plane motion
    shot = window_chrome(round_mask(screenshot(str(SCREENS / shot_name), 1080, border=BLACK if red_bg else CREAM, bw=3)), "bloodtty", tag)
    zp = ease_out(sub / 0.92)
    px = W / 2 + (240 if idx % 2 == 0 else -240) * (1 - zp)
    py = 600 + (idx - 2) * 25
    blit_center(im, shot, px, py, alpha=clamp01(sub / 0.06), scale=0.88 + 0.14 * zp, angle=(-4 if idx % 2 == 0 else 4) * (1 - 0.7 * zp))
    # giant label slabs
    tp = ease_out_back(sub / 0.17, 1.4)
    a = fit_text(title_a, IMPACT, 1500, 178, fg, start=230)
    b = fit_text(title_b, IMPACT, 1500, 178, accent if not red_bg else CREAM, start=230)
    yy = 68 if idx % 2 == 0 else 700
    blit(im, a, 88 - 180 * (1 - clamp01(sub / 0.17)), yy)
    blit(im, b, 92 + 180 * (1 - clamp01(sub / 0.17)), yy + 158)
    if sub < 0.055:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(90 * (1 - sub / 0.055)))))
    return zoom_crop(im, 1.015 + 0.04 * ease_out(sub / 0.92), W / 2 + (1 if idx % 2 == 0 else -1) * 28, H / 2)


def scene_install(lt):
    im = flat(True)
    red = im
    head = fit_text("INSTALL.", IMPACT, 1700, 260, BLACK, start=320)
    blit(im, head, 90 - 160 * (1 - ease_out(lt / 0.25)), 56)
    # black terminal strip
    strip = Image.new("RGBA", (1660, 360), DARK)
    d = ImageDraw.Draw(strip)
    d.rectangle((0, 0, 1659, 359), outline=BLACK, width=3)
    for i in range(3):
        d.ellipse((26 + i * 24, 20, 38 + i * 24, 32), fill=RED if i == 0 else (74, 70, 66, 255))
    f = font(MONO, 39)
    cmd1 = "brew trust zaghloulme/tap"
    cmd2 = "brew install --cask zaghloulme/tap/bloodtty"
    n1 = int(max(0, min(len(cmd1), (lt - 0.22) / 0.28 * len(cmd1))))
    n2 = int(max(0, min(len(cmd2), (lt - 0.62) / 0.7 * len(cmd2))))
    d.text((42, 100), "$", font=f, fill=RED)
    d.text((88, 100), cmd1[:n1], font=f, fill=CREAM)
    d.text((42, 194), "$", font=f, fill=RED)
    d.text((88, 194), cmd2[:n2], font=f, fill=CREAM)
    if n2 >= len(cmd2) and int(lt * 6) % 2 == 0:
        cx = 88 + int(f.getlength(cmd2)) + 6
        d.rectangle((cx, 198, cx + 20, 238), fill=RED)
    if lt > 1.42:
        d.text((88, 292), "installed", font=font(MONO, 28), fill=(170, 164, 154, 255))
    blit(im, strip, 130, 390 + 60 * (1 - ease_out(lt / 0.3)), alpha=clamp01(lt / 0.15))
    icon = resized_sprite(str(MARK), 220)
    ip = ease_out_back((lt - 0.38) / 0.38, 2.1)
    blit_center(im, icon, 1660, 830 - 180 * (1 - ip), alpha=clamp01((lt - 0.3) / 0.1), scale=0.8 + 0.2 * ip)
    label(im, "MACOS · DMG / ZIP / HOMEBREW", 96, 1008, (70, 4, 12, 235), 24, 1.5)
    return zoom_crop(im, 1.0 + 0.035 * ease_out(lt / 1.8), W / 2, H / 2)


def scene_final(lt):
    im = flat()
    disc = halftone_disc(940, RED, BLACK)
    blit_center(im, disc, 1440 + 140 * ease_out(lt / 2.5), 740 - 100 * ease_out(lt / 2.5), alpha=0.32)
    icon, blood, tty, cur = LOCKUP
    p = ease_out_back((lt - 0.0) / 0.28, 1.45)
    breath = 1.0 + 0.008 * math.sin(lt * 2.2)
    row_w = icon.width + 26 + blood.width + tty.width + cur.width - 16
    x0 = (W - row_w) // 2
    y0 = 300
    scale = (0.9 + 0.1 * clamp01(p)) * breath
    blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=clamp01(lt / 0.1), scale=scale)
    tx = x0 + icon.width + 12
    blit(im, blood, tx, y0 + 62)
    blit(im, tty, tx + blood.width - 4, y0 + 62)
    blit(im, cur, tx + blood.width + tty.width - 8, y0 + 62, alpha=0.35 + 0.65 * (int(lt * 4) % 2))
    if lt > 0.3:
        tag = text_sprite("A native terminal for macOS.", MONO, 36, (196, 190, 180, 245), 0.4)
        blit(im, tag, (W - tag.width) // 2, 690, alpha=smooth((lt - 0.3) / 0.22))
    if lt > 0.6:
        url = text_sprite("bloodtty.org  ·  github.com/zaghloulme/bloodtty", MONO, 29, RED, 0.8)
        blit(im, url, (W - url.width) // 2, 782, alpha=smooth((lt - 0.6) / 0.22))
        line = ImageDraw.Draw(im)
        line.rectangle((W // 2 - 220, 842, W // 2 - 220 + int(440 * ease_out((lt - 0.6) / 0.45)), 846), fill=RED)
    if lt > 0.95:
        foot = text_sprite("Benchmarks: same-host Apple M5 release builds · Ghostty · Alacritty · kitty · p50; results vary by machine.", MONO, 17, (100, 96, 90, 225), 0.2)
        blit(im, foot, (W - foot.width) // 2, 1016, alpha=smooth((lt - 0.95) / 0.25))
    if lt < 0.24:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (239, 32, 56, int(70 * (1 - lt / 0.24)))))
    return zoom_crop(im, 1.0 + 0.03 * ease_out(lt / 2.5), W / 2, H / 2)


SEGMENTS = [
    (0.0, 1.2, "ident"),
    (1.2, 2.2, "statement"),
    (2.2, 5.6, "size"),
    (5.6, 9.0, "cli"),
    (9.0, 12.4, "launch"),
    (12.4, 15.8, "tab"),
    (15.8, 19.2, "memory"),
    (19.2, 23.8, "features"),
    (23.8, 25.6, "install"),
    (25.6, 28.0, "final"),
]


def scene_for_time(t):
    for idx, (a, b, name) in enumerate(SEGMENTS):
        if a <= t < b:
            return idx, name, t - a, (SEGMENTS[idx - 1] if idx > 0 else None)
    idx = len(SEGMENTS) - 1
    a, b, name = SEGMENTS[-1]
    return idx, name, t - a, None


def render_scene(name, lt, t):
    return globals()["scene_" + name](lt)


def rgb_split(im, shift):
    r, g, b = im.convert("RGB").split()
    r = ImageChops.offset(r, shift, 0)
    b = ImageChops.offset(b, -shift, 0)
    return Image.merge("RGB", (r, g, b))


def render_frame(t, frame_idx=0):
    idx, name, lt, prev = scene_for_time(t)
    im = render_scene(name, lt, t)
    # whip-slide cuts between segments: 0.12s horizontal slide with flash + slice glitch
    if prev is not None and lt < 0.12:
        pa, pb, pname = prev
        prev_im = render_scene(pname, pb - pa, t)
        p = ease_out(lt / 0.12)
        dx = int(W * (1.0 - p))
        canvas = flat(False)
        canvas.paste(prev_im, (-int(W * p), 0))
        canvas.paste(im, (dx, 0))
        im = canvas
        if lt < 0.07:
            rnd = random.Random(frame_idx * 17 + idx * 5)
            out = im.copy()
            for _ in range(8):
                y0 = rnd.randrange(0, H - 90)
                h = rnd.randrange(14, 80)
                off = rnd.randrange(-42, 43)
                out.paste(im.crop((0, y0, W, y0 + h)), (off, y0))
            im = out
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(60 * (1 - lt / 0.07)))))
    # internal metric cut flash at 1.65s inside metric segments
    if name in ("size", "cli", "launch", "tab", "memory"):
        dt = lt - 1.65
        if 0 <= dt < 0.09:
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(70 * (1 - dt / 0.09)))))
    # global shake / punch
    amp = shake_amp(t)
    if amp > 0.3:
        dx = math.sin(t * 191.0) * amp
        dy = math.cos(t * 147.0) * amp
        im = zoom_crop(im, 1.06, W / 2 + dx, H / 2 + dy)
    else:
        im = zoom_crop(im, 1.005, W / 2 + math.sin(t * 1.9) * 1.5, H / 2 + math.cos(t * 1.4) * 1.0)
    rgb = im.convert("RGB")
    split = 0
    for ht, a in SHAKE_HITS:
        if 0 <= t - ht < 0.08:
            split = max(split, int(3 + a * 0.45))
    if split > 0:
        rgb = rgb_split(rgb, split)
    if t > DUR - 0.35:
        k = clamp01((t - (DUR - 0.35)) / 0.35)
        rgb = Image.blend(rgb, Image.new("RGB", (W, H), (7, 7, 9)), smooth(k))
    return rgb


# ------------------------------ audio ------------------------------

SR = 48000
N = int(DUR * SR)


def midi(note):
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def synth_audio(path):
    buf = [0.0] * N
    rnd = random.Random(4242)

    def add(samples, start_s, amp=1.0):
        i0 = int(start_s * SR)
        if i0 >= N:
            return
        n = min(len(samples), N - i0)
        for k in range(n):
            buf[i0 + k] += samples[k] * amp

    def kick(length=0.34, f0=155.0, f1=46.0):
        n = int(length * SR); out = [0.0] * n; phase = 0.0
        for i in range(n):
            x = i / n; f = f1 + (f0 - f1) * math.exp(-18.0 * x); phase += 2 * math.pi * f / SR
            env = math.exp(-9.0 * x) * min(1.0, i / (0.002 * SR))
            out[i] = math.sin(phase) * env + 0.3 * math.sin(phase * 2.0) * env * math.exp(-14 * x)
        return out

    def clap(length=0.22):
        n = int(length * SR); out = [0.0] * n; lp = hp = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1); lp += 0.16 * (noise - lp); hp += 0.05 * (lp - hp)
            out[i] = (lp - hp) * math.exp(-12 * x) * (0.6 if 0.04 < x < 0.12 else 1.0) * 1.8
        return out

    def hat(length=0.07, decay=26.0):
        n = int(length * SR); out = [0.0] * n; prev = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1); hp = noise - prev; prev = noise
            out[i] = hp * math.exp(-decay * x)
        return out

    def bass(note, length=0.24, decay=5.0):
        f = midi(note); n = int(length * SR); out = [0.0] * n
        for i in range(n):
            x = i / n; t = i / SR; env = math.exp(-decay * x) * min(1.0, i / 240)
            saw = 2.0 * ((f * t) % 1.0) - 1.0; sub = math.sin(2 * math.pi * f * t)
            out[i] = (0.45 * saw + 0.75 * sub) * env
        return out

    def pluck(note, length=0.22, decay=9.0, bright=0.4):
        f = midi(note); n = int(length * SR); out = [0.0] * n
        for i in range(n):
            x = i / n; t = i / SR; env = math.exp(-decay * x) * min(1.0, i / 96)
            s = math.sin(2 * math.pi * f * t) + bright * math.sin(2 * math.pi * f * 2 * t) * 0.5 + bright * 0.25 * math.sin(2 * math.pi * f * 3 * t)
            out[i] = math.tanh(1.7 * s) * env
        return out

    def impact(length=1.4):
        n = int(length * SR); out = [0.0] * n; phase = 0.0
        for i in range(n):
            x = i / n; f = 44.0 + 55.0 * math.exp(-10 * x); phase += 2 * math.pi * f / SR
            env = math.exp(-3.5 * x); noise = rnd.uniform(-1, 1) * math.exp(-9 * x) * 0.35
            out[i] = (math.sin(phase) + 0.35 * math.sin(phase * 0.5)) * env + noise
        return out

    def whoosh(length=0.5, reverse=True):
        n = int(length * SR); out = [0.0] * n; lp = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1); cut = 0.02 + 0.24 * (x if not reverse else 1 - x)
            lp += cut * (noise - lp); env = (x ** 2.2) if reverse else ((1 - x) ** 2.2); out[i] = lp * env * 1.2
        return out

    def tick(freq=1200.0, length=0.045):
        n = int(length * SR); out = [0.0] * n
        for i in range(n):
            x = i / n; t = i / SR
            out[i] = (math.sin(2 * math.pi * freq * t) + 0.5 * math.sin(2 * math.pi * freq * 2.1 * t)) * math.exp(-45 * x)
        return out

    def pad(notes, length=2.6, amp=0.2):
        n = int(length * SR); out = [0.0] * n
        for i in range(n):
            t = i / SR; x = i / n; env = min(1.0, i / (0.22 * SR)) * (1.0 - smooth((x - 0.72) / 0.28))
            s = sum(math.sin(2 * math.pi * midi(note) * t) + 0.2 * math.sin(2 * math.pi * midi(note) * 2 * t) for note in notes)
            out[i] = s / max(1, len(notes)) * env * amp
        return out

    K, C, H, H2 = kick(), clap(), hat(), hat(0.045, 34.0)
    add(bass(38, 0.95, 3.0), 0.0, 0.4)
    add(whoosh(0.95, True), 0.03, 0.28)
    add(impact(1.8), 0.5, 0.55)
    roots = [38, 38, 34, 36]
    chords = [[62, 65, 69], [62, 65, 69], [58, 62, 65], [60, 64, 67]]
    b = 0; bar_t = 1.2
    while bar_t < 25.4:
        deg = b % 4; root = roots[deg]
        for k in range(4):
            add(K, bar_t + k * 0.5, 0.66 if k in (0, 2) else 0.53)
        add(C, bar_t + 0.5, 0.34); add(C, bar_t + 1.5, 0.37)
        for k in range(8):
            add(H if k % 2 == 1 else H2, bar_t + k * 0.25, 0.18 if k % 2 == 1 else 0.07)
        add(bass(root, 0.34, 6.0), bar_t, 0.45); add(bass(root, 0.24, 7.0), bar_t + 0.5, 0.35)
        add(bass(root + 12, 0.22, 8.0), bar_t + 0.75, 0.25); add(bass(root, 0.32, 6.0), bar_t + 1.0, 0.39)
        add(bass(root + 7, 0.24, 7.0), bar_t + 1.5, 0.32); add(bass(root, 0.24, 7.0), bar_t + 1.75, 0.24)
        if b >= 1:
            arp = chords[deg]
            for k, note in enumerate([arp[0], arp[1], arp[2], arp[1], arp[0], arp[2], arp[1], arp[2]]):
                if k in (0, 3, 6):
                    add(pluck(note + 12, 0.18, 11.0, 0.5), bar_t + k * 0.25, 0.12)
        bar_t += 2.0; b += 1
    for ts, amp in [(1.2, 0.45), (2.2, 0.4), (5.6, 0.38), (9.0, 0.38), (12.4, 0.38), (15.8, 0.38),
                    (19.2, 0.42), (23.8, 0.4), (25.6, 0.55)]:
        add(impact(1.6), ts, amp); add(whoosh(0.32, True), ts - 0.28, 0.15)
    for s in (2.2, 5.6, 9.0, 12.4, 15.8):
        add(tick(1750, 0.035), s + 0.95, 0.2)
        add(impact(1.2), s + 1.65, 0.4)
        add(whoosh(0.24, True), s + 1.38, 0.16)
    for i in range(5):
        ts = 19.2 + i * 0.92
        add(whoosh(0.24, True), ts - 0.2, 0.18); add(tick(1500 + i * 120, 0.03), ts, 0.2)
    for i in range(8):
        add(tick(1900 + (i % 3) * 120, 0.02), 23.95 + i * 0.035, 0.05)
    add(pad([50, 57, 62, 65, 69], 2.6, 0.2), 25.6, 0.9)
    add(pad([38, 50, 57], 2.6, 0.2), 25.6, 0.7)
    add(whoosh(0.5, True), 25.15, 0.16)
    fade_start = int((DUR - 0.7) * SR)
    for i in range(N):
        x = math.tanh(buf[i] * 1.85)
        if i > fade_start:
            f = 1.0 - (i - fade_start) / (N - fade_start)
            x *= f * f
        buf[i] = x
    delay = int(0.006 * SR)
    w = wave.open(str(path), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    frames = bytearray()
    for i in range(N):
        l = buf[i]; j = i - delay
        r = buf[i] * 0.82 + (buf[j] * 0.18 if j >= 0 else 0.0)
        frames += struct.pack("<hh", int(max(-1.0, min(1.0, l)) * 32767), int(max(-1.0, min(1.0, r)) * 32767))
    w.writeframes(frames); w.close()


# ------------------------------ encoding ------------------------------

ENCODER_SWIFT = r"""
import AppKit
import AVFoundation
import CoreVideo
import Foundation

let args = CommandLine.arguments
guard args.count >= 6 else { fputs("usage: encode <framesdir> <count> <fps> <out.mp4> <bitrate>\n", stderr); exit(1) }
let dir = URL(fileURLWithPath: args[1])
let count = Int(args[2])!
let fps = Int32(args[3])!
let outURL = URL(fileURLWithPath: args[4])
let bitrate = Int(args[5])!
try? FileManager.default.removeItem(at: outURL)
let writer = try AVAssetWriter(outputURL: outURL, fileType: .mp4)
let settings: [String: Any] = [
    AVVideoCodecKey: AVVideoCodecType.h264,
    AVVideoWidthKey: 1920,
    AVVideoHeightKey: 1080,
    AVVideoCompressionPropertiesKey: [
        AVVideoAverageBitRateKey: bitrate,
        AVVideoMaxKeyFrameIntervalKey: 30,
        AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel,
        AVVideoAllowFrameReorderingKey: false,
    ],
]
let input = AVAssetWriterInput(mediaType: .video, outputSettings: settings)
input.expectsMediaDataInRealTime = false
let attrs: [String: Any] = [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
    kCVPixelBufferWidthKey as String: 1920,
    kCVPixelBufferHeightKey as String: 1080,
    kCVPixelBufferCGImageCompatibilityKey as String: true,
    kCVPixelBufferCGBitmapContextCompatibilityKey as String: true,
]
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: attrs)
writer.add(input)
writer.shouldOptimizeForNetworkUse = true
guard writer.startWriting() else { fputs("startWriting failed\n", stderr); exit(2) }
writer.startSession(atSourceTime: .zero)
var pool: CVPixelBufferPool?
for i in 0..<count {
    let name = String(format: "frame-%05d.jpg", i)
    let url = dir.appendingPathComponent(name)
    guard let img = NSImage(contentsOf: url) else { fputs("missing frame \(name)\n", stderr); exit(3) }
    var rect = CGRect(x: 0, y: 0, width: 1920, height: 1080)
    guard let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil) else { exit(4) }
    if adaptor.pixelBufferPool == nil { pool = adaptor.pixelBufferPool }
    var pb: CVPixelBuffer?
    if let p = pool { CVPixelBufferPoolCreatePixelBuffer(nil, p, &pb) }
    else { CVPixelBufferCreate(nil, 1920, 1080, kCVPixelFormatType_32BGRA, attrs as CFDictionary, &pb) }
    guard let pixelBuffer = pb else { fputs("no pixel buffer\n", stderr); exit(5) }
    CVPixelBufferLockBaseAddress(pixelBuffer, [])
    if let base = CVPixelBufferGetBaseAddress(pixelBuffer) {
        let cs = CGColorSpaceCreateDeviceRGB()
        if let ctx = CGContext(data: base, width: 1920, height: 1080, bitsPerComponent: 8,
                               bytesPerRow: CVPixelBufferGetBytesPerRow(pixelBuffer),
                               space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue) {
            ctx.draw(cg, in: CGRect(x: 0, y: 0, width: 1920, height: 1080))
        }
    }
    CVPixelBufferUnlockBaseAddress(pixelBuffer, [])
    while !input.isReadyForMoreMediaData { Thread.sleep(forTimeInterval: 0.003) }
    let pts = CMTime(value: CMTimeValue(i), timescale: fps)
    if !adaptor.append(pixelBuffer, withPresentationTime: pts) {
        fputs("append failed at \(i): \(String(describing: writer.error))\n", stderr); exit(6)
    }
}
input.markAsFinished()
let sem = DispatchSemaphore(value: 0)
writer.finishWriting { sem.signal() }
sem.wait()
if writer.status != .completed {
    fputs("writer status \(writer.status.rawValue): \(String(describing: writer.error))\n", stderr); exit(7)
}
fputs("video ok\n", stderr)
"""

MUX_SWIFT = r"""
import AVFoundation
import Foundation

let args = CommandLine.arguments
guard args.count >= 4 else { fputs("usage: mux <video.mp4> <audio.m4a> <out.mp4>\n", stderr); exit(1) }
let videoURL = URL(fileURLWithPath: args[1])
let audioURL = URL(fileURLWithPath: args[2])
let outURL = URL(fileURLWithPath: args[3])
try? FileManager.default.removeItem(at: outURL)
let composition = AVMutableComposition()
let vAsset = AVURLAsset(url: videoURL)
let aAsset = AVURLAsset(url: audioURL)
let sem0 = DispatchSemaphore(value: 0)
var vTrack: AVAssetTrack?
var aTrack: AVAssetTrack?
Task {
    vTrack = try? await vAsset.loadTracks(withMediaType: .video).first
    aTrack = try? await aAsset.loadTracks(withMediaType: .audio).first
    sem0.signal()
}
sem0.wait()
guard let vt = vTrack, let at = aTrack else { fputs("missing tracks\n", stderr); exit(2) }
let vDur = CMTime(seconds: 28.0, preferredTimescale: 600)
let compVideo = composition.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
let compAudio = composition.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
let sem1 = DispatchSemaphore(value: 0)
Task {
    try? compVideo.insertTimeRange(CMTimeRange(start: .zero, duration: vDur), of: vt, at: .zero)
    try? compAudio.insertTimeRange(CMTimeRange(start: .zero, duration: vDur), of: at, at: .zero)
    sem1.signal()
}
sem1.wait()
guard let session = AVAssetExportSession(asset: composition, presetName: AVAssetExportPresetPassthrough) else { fputs("no export session\n", stderr); exit(3) }
session.outputURL = outURL
session.outputFileType = .mp4
session.shouldOptimizeForNetworkUse = true
let sem2 = DispatchSemaphore(value: 0)
session.exportAsynchronously { sem2.signal() }
sem2.wait()
if session.status != .completed {
    fputs("export failed: \(String(describing: session.error))\n", stderr); exit(4)
}
fputs("mux ok\n", stderr)
"""


def encode_video(frames_dir, out_mp4, audio_wav, workdir, count, bitrate=4_600_000, audio_bitrate=128000, tag="launch"):
    swift_file = workdir / "encode.swift"
    swift_file.write_text(ENCODER_SWIFT)
    video_only = workdir / f"video-only-{tag}.mp4"
    subprocess.check_call(["swift", str(swift_file), str(frames_dir), str(count), str(FPS), str(video_only), str(bitrate)])
    aac = workdir / f"audio-{tag}.m4a"
    subprocess.check_call(["afconvert", "-f", "m4af", "-d", "aac", "-b", str(audio_bitrate), str(audio_wav), str(aac)])
    mux_file = workdir / "mux.swift"
    mux_file.write_text(MUX_SWIFT)
    subprocess.check_call(["swift", str(mux_file), str(video_only), str(aac), str(out_mp4)])
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"encoded {tag}: {out_mp4} ({size_mb:.1f} MiB, {bitrate / 1_000_000:.1f} Mbps)", flush=True)




def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--audio", action="store_true")
    ap.add_argument("--encode", action="store_true")
    ap.add_argument("--out", default=str(REPO / "assets/video/bloodtty-launch.mp4"))
    ap.add_argument("--poster", default=str(REPO / "assets/video/bloodtty-launch-poster.png"))
    ap.add_argument("--work", default=str(REPO / "target/launch-video"))
    args = ap.parse_args()
    init_textures(); build_shake_hits()
    work = Path(args.work); work.mkdir(parents=True, exist_ok=True)
    if args.stills:
        sd = work / "stills"; sd.mkdir(exist_ok=True)
        times = [0.55, 0.95, 1.55, 2.1, 2.9, 3.6, 4.6, 5.3, 6.3, 7.0, 7.9, 8.7, 9.7, 10.4, 11.3, 12.1,
                 13.1, 13.8, 14.7, 15.5, 16.5, 17.2, 18.1, 18.9, 19.8, 20.6, 21.4, 22.3, 23.2, 24.4, 25.1, 26.1, 27.2]
        thumbs = []
        for i, t in enumerate(times):
            im = render_frame(t, int(t * FPS))
            im.save(sd / f"still-{i:02d}-{t:05.1f}.jpg", quality=92)
            th = im.resize((480, 270), Image.LANCZOS)
            canvas = Image.new("RGB", (480, 294), (20, 20, 20)); canvas.paste(th, (0, 0))
            ImageDraw.Draw(canvas).text((8, 272), f"{t:.1f}s", fill=(240, 240, 240)); thumbs.append(canvas)
        cols = 4; rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 480, rows * 294), (24, 24, 24))
        for i, th in enumerate(thumbs): sheet.paste(th, ((i % cols) * 480, (i // cols) * 294))
        sheet.save(work / "stills-sheet.jpg", quality=86); print("stills", work / "stills-sheet.jpg")
    if args.audio:
        wav = work / "audio.wav"; synth_audio(wav); print("audio", wav)
    if args.render:
        fd = work / "frames"; fd.mkdir(exist_ok=True)
        total = int(DUR * FPS)
        for i in range(total):
            t = i / FPS
            render_frame(t, i).save(fd / f"frame-{i:05d}.jpg", quality=93, subsampling=1)
            if i % 90 == 0: print(f"frame {i}/{total}", flush=True)
        print("frames done", flush=True)
    if args.encode:
        wav = work / "audio.wav"
        if not wav.exists(): synth_audio(wav)
        count = int(DUR * FPS)
        out = Path(args.out)
        encode_video(work / "frames", out, wav, work, count, bitrate=4_600_000, audio_bitrate=128000, tag="launch")
        if out.stat().st_size > 25 * 1024 * 1024:
            raise SystemExit(f"launch video too large for web hosting: {out} ({out.stat().st_size} bytes)")
        init_textures(); build_shake_hits()
        render_frame(26.8, int(26.8 * FPS)).save(args.poster)
        print("poster", args.poster)


if __name__ == "__main__":
    main()
