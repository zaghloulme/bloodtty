#!/usr/bin/env python3
"""Render the Bloodtty launch film (24s, 1920x1080, 30fps)."""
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
DUR = 24.0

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


def bar(im, x, y, w, h, color, p, alpha=255):
    if p <= 0:
        return
    ov = Image.new("RGBA", (max(1, int(w * p)), max(1, int(h))), color)
    if alpha < 255:
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * alpha / 255)))
    blit(im, ov, x, y)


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


CUTS = [0.5, 1.0, 2.0, 3.5, 5.0, 6.5, 8.0, 9.5, 11.0, 12.5, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0]


def build_shake_hits():
    global SHAKE_HITS
    hits = []
    for t in CUTS:
        amp = 24.0 if t in (1.0, 2.0, 21.0) else (28.0 if t in (3.5, 6.5, 9.5, 12.5) else 18.0)
        hits.append((t, amp))
    hits.append((0.23, 26.0))
    SHAKE_HITS = hits


def shake_amp(t):
    amp = 0.0
    for ht, a in SHAKE_HITS:
        if t >= ht:
            amp += a * math.exp(-(t - ht) * 17.0)
    return min(28.0, amp)


METRICS = {
    "size": dict(
        title="APP SIZE", method="App bundle on disk · MB", unit="MB", decimals=1, color="black",
        rows=[("Bloodtty", 12.29, "12.3 MB"), ("Alacritty", 14.67, "14.7 MB"),
              ("Ghostty", 70.57, "70.6 MB"), ("kitty", 258.77, "258.8 MB")],
        max_val=258.77, hero="12.3 MB", hero_label="SMALLEST APP BUNDLE",
        hero_sub="Alacritty 14.7 MB · Ghostty 70.6 MB · kitty 258.8 MB", layout="h"),
    "launch": dict(
        title="APP LAUNCH", method="Launch until a shell command runs · p50 (n=5)", unit="ms", decimals=0, color="red",
        rows=[("Bloodtty", 216.7, "217 ms"), ("Alacritty", 320.9, "321 ms"),
              ("Ghostty", 374.4, "374 ms"), ("kitty", 491.1, "491 ms")],
        max_val=491.1, hero="217 ms", hero_label="FASTEST APP LAUNCH",
        hero_sub="Alacritty 321 ms · Ghostty 374 ms · kitty 491 ms", layout="v"),
    "tab": dict(
        title="LOADED NEW TAB", method="New tab runs zsh, git status and ls · p50 (n=15)", unit="ms", decimals=0, color="black",
        rows=[("Bloodtty", 94.83, "95 ms"), ("Alacritty", 182.13, "182 ms"), ("Ghostty", 239.29, "239 ms")],
        max_val=239.29, hero="95 ms", hero_label="FASTEST LOADED TAB",
        hero_sub="Alacritty 182 ms (new window) · Ghostty 239 ms", layout="h"),
    "memory": dict(
        title="IDLE MEMORY", method="Memory after 1 s idle · p50 (n=3)", unit="MiB", decimals=0, color="red",
        rows=[("Bloodtty", 66.6, "67 MiB"), ("Alacritty", 93.3, "93 MiB"),
              ("Ghostty", 111.2, "111 MiB"), ("kitty", 120.9, "121 MiB")],
        max_val=120.9, hero="67 MiB", hero_label="LOWEST IDLE MEMORY",
        hero_sub="Alacritty 93 MiB · Ghostty 111 MiB · kitty 121 MiB", layout="h"),
}

FOOT = "same Apple M5 host · macOS 27.2.1 · release builds · median (p50)"


def scene_ident(lt):
    im = flat()
    # typing prompt, then mark slams in on the beat
    typed = "bloodtty"[: max(0, min(8, int(lt / 0.032)))]
    prompt = text_sprite("$ ", MONO, 58, RED)
    typed_sp = text_sprite(typed, MONO, 58, CREAM)
    px = (W - (prompt.width + typed_sp.width + 24)) // 2
    if lt < 0.34:
        blit(im, prompt, px, 510)
        blit(im, typed_sp, px + prompt.width, 510)
        if int(lt * 8) % 2 == 0:
            blit(im, Image.new("RGBA", (16, 54), RED), px + prompt.width + typed_sp.width + 6, 522)
    if lt >= 0.23:
        icon, blood, tty, cur = LOCKUP
        p = ease_out_back((lt - 0.23) / 0.2, 1.8)
        scale = 2.4 - 1.4 * p
        row_w = icon.width + 26 + blood.width + tty.width + cur.width - 16
        x0 = (W - row_w) // 2
        y0 = 322
        blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=clamp01((lt - 0.22) / 0.05), scale=scale)
        tp = ease_out((lt - 0.25) / 0.18)
        tx = x0 + icon.width + 8 + 180 * (1 - tp)
        blit(im, blood, tx, y0 + 64)
        blit(im, tty, tx + blood.width - 4, y0 + 64)
        blit(im, cur, tx + blood.width + tty.width - 8, y0 + 64)
        if lt > 0.5:
            tag = text_sprite("A NATIVE TERMINAL FOR MACOS", MONO, 25, (190, 184, 174, 240), 2.4)
            blit(im, tag, (W - tag.width) // 2, 730, alpha=smooth((lt - 0.5) / 0.15))
            bar(im, (W - 340) // 2, 782, 340, 3, RED, ease_out((lt - 0.54) / 0.25))
    if 0.23 <= lt < 0.39:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - (lt - 0.23) / 0.16)))))
    return zoom_crop(im, 1.01 + 0.035 * ease_out(lt / 1.0), W / 2, H / 2)


def scene_statement(lt):
    red = Image.new("RGBA", (W, H), RED)
    huge = fit_text("BENCHMARKED.", IMPACT, 1830, 420, BLACK, start=540)
    p = ease_out_back((lt - 0.01) / 0.22, 1.5)
    blit_center(red, huge, W / 2, 360, scale=1.22 - 0.22 * clamp01(p), alpha=clamp01(lt / 0.08))
    line = fit_text("4 TERMINALS. ONE MAC.", IMPACT, 1700, 170, CREAM, start=260)
    blit(red, line, 98 - 140 * (1 - ease_out((lt - 0.1) / 0.22)), 650)
    label(red, "SAME HOST · SAME LOAD · RELEASE BUILDS", 104, 880, (70, 4, 12, 240), 30, 2.0, smooth((lt - 0.15) / 0.18))
    if lt < 0.07:
        red = Image.alpha_composite(red, Image.new("RGBA", (W, H), (255, 255, 255, int(80 * (1 - lt / 0.07)))))
    return zoom_crop(red, 1.03 - 0.02 * ease_out(lt / 1.0), W / 2, H / 2)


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
        p = ease_out_back((lt - start - i * 0.055) / 0.5, 1.15)
        if p <= 0:
            continue
        y = top + i * gap
        la = clamp01((lt - 0.03 - i * 0.03) / 0.14)
        if red_bg and is_bt:
            blit(im, Image.new("RGBA", (W - 160, 86), CREAM), 80, y - 10, alpha=la)
        elif not red_bg and is_bt:
            blit(im, Image.new("RGBA", (W - 160, 86), (239, 32, 56, 24)), 80, y - 10, alpha=la)
        blit(im, text_sprite(name.upper(), MONO, 31, (BLACK if red_bg else RED) if is_bt else dim_col, 1.2, 1 if is_bt else 0), 104, y + 14, alpha=la)
        col = (BLACK if red_bg else RED) if is_bt else (CREAM if red_bg else oth_col)
        bw = int(area_w * (val / max_val) * max(0.0, min(1.0, p)))
        if bw > 0:
            im.paste(Image.new("RGBA", (bw, 64), col), (area_x, y), Image.new("RGBA", (bw, 64), col))
        shown = f"{val * max(0.0, min(1.0, p)):.{dec}f} {cfg['unit']}" if dec > 0 else f"{int(round(val * max(0.0, min(1.0, p))))} {cfg['unit']}"
        vs = text_sprite(shown, MONO, 35, (BLACK if red_bg else CREAM) if is_bt else dim_col)
        blit(im, vs, 1604, y + 12, alpha=la)


def draw_vbars(im, lt, cfg, red_bg=False, start=0.16):
    rows = cfg["rows"]
    max_val = cfg["max_val"]
    base_y, max_h = 780, 420
    xs = [250, 650, 1050, 1450]
    bw = 210
    for i, (name, val, disp) in enumerate(rows):
        is_bt = name == "Bloodtty"
        p = ease_out_back((lt - start - i * 0.055) / 0.5, 1.15)
        if p <= 0:
            continue
        x = xs[i]
        bh = max(1, int(max_h * (val / max_val) * max(0.0, min(1.0, p))))
        la = clamp01((lt - 0.03 - i * 0.03) / 0.14)
        col = (BLACK if red_bg else RED) if is_bt else ((CREAM if red_bg else (66, 64, 60, 255)))
        im.paste(Image.new("RGBA", (bw, bh), col), (x, base_y - bh), Image.new("RGBA", (bw, bh), col))
        val_s = text_sprite(f"{int(round(val * max(0.0, min(1.0, p))))} ms", MONO, 33, (BLACK if red_bg else (CREAM if is_bt else DIM)))
        blit(im, val_s, x + (bw - val_s.width) / 2, base_y - bh - 54, alpha=la)
        nm_s = text_sprite(name.upper(), MONO, 23, (BLACK if red_bg else (RED if is_bt else DIM)), 0.8, 1 if is_bt else 0)
        blit(im, nm_s, x + (bw - nm_s.width) / 2, base_y + 22, alpha=la)


def metric_scene(lt, cfg, start):
    red_bg = cfg["color"] == "red"
    if lt < 1.5:
        im = flat(red_bg)
        fg = BLACK if red_bg else CREAM
        accent = BLACK if red_bg else RED
        hp = ease_out_back((lt - 0.01) / 0.2, 1.5)
        head = fit_text(cfg["title"], IMPACT, 1480, 168, accent, start=220)
        blit(im, head, 126 - 220 * (1 - clamp01((lt - 0.01) / 0.2)), 64)
        label(im, cfg["method"].upper(), 132, 242, (86, 12, 20, 240) if red_bg else (140, 134, 126, 240), 20, 1.25, smooth((lt - 0.04) / 0.18))
        if cfg["layout"] == "v":
            draw_vbars(im, lt, cfg, red_bg)
        else:
            draw_hbars(im, lt, cfg, red_bg)
        label(im, FOOT.upper(), 132, 1038, (86, 12, 20, 220) if red_bg else (100, 96, 90, 235), 17, 1.2, smooth((lt - 0.3) / 0.2))
        return zoom_crop(im, 1.0 + 0.028 * ease_out(lt / 1.5), W / 2 + 16 * math.sin(lt * 2.2), H / 2)
    # phase B: giant hero number on contrasting flat background
    hlt = lt - 1.5
    red_hero = not red_bg
    im = flat(red_hero)
    fg = BLACK if red_hero else CREAM
    accent = BLACK if red_hero else RED
    hero = fit_text(cfg["hero"], IMPACT, 1700, 640, fg, start=760)
    cy = 420 + 16 * math.sin(hlt * 34) * max(0, 1 - hlt / 0.2)
    blit_center(im, hero, W / 2, cy, scale=1.34 - 0.34 * clamp01(hlt / 0.22))
    lab = fit_text(cfg["hero_label"], IMPACT, 1510, 140, accent if not red_hero else CREAM, start=210)
    blit(im, lab, 104 - 120 * (1 - ease_out((hlt - 0.1) / 0.2)), 770)
    label(im, cfg["hero_sub"].upper(), 110, 946, fg if red_hero else (176, 170, 161, 235), 25, 1.35, smooth((hlt - 0.2) / 0.18))
    label(im, FOOT.upper(), 110, 1038, (70, 4, 12, 220) if red_hero else (100, 96, 90, 235), 17, 1.2, 0.9)
    if hlt < 0.08:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(70 * (1 - hlt / 0.08)))))
    return zoom_crop(im, 1.025 - 0.02 * ease_out(hlt / 1.5), W / 2, H / 2)


def scene_size(lt):
    return metric_scene(lt, METRICS["size"], 2.0)


def scene_launch(lt):
    return metric_scene(lt, METRICS["launch"], 5.0)


def scene_tab(lt):
    return metric_scene(lt, METRICS["tab"], 8.0)


def scene_memory(lt):
    return metric_scene(lt, METRICS["memory"], 11.0)


FEATURES = [
    ("TABS", "SPLITS", "splits.png", "⌘T new tab · ⌘D split"),
    ("COMMAND", "PALETTE", "palette.png", "⌘⇧P"),
    ("TRUECOLOR", "UNICODE", "demo.png", "24-bit color · Unicode graphemes"),
    ("KITTY", "GRAPHICS", "demo.png", "Inline images · enhanced keys · sync output"),
    ("SHELL + SSH", "INTEGRATION", "settings.png", "zsh · bash · fish · nushell · elvish"),
]


def scene_features(lt):
    idx = min(4, int(lt / 1.0))
    sub = lt - idx * 1.0
    red_bg = idx % 2 == 1
    im = flat(red_bg)
    fg = BLACK if red_bg else CREAM
    accent = CREAM if red_bg else RED
    title_a, title_b, shot_name, tag = FEATURES[idx]
    text_left = idx % 2 == 0

    # text column
    tx = 96 if text_left else 1016
    ty = 286
    sp = ease_out_back(sub / 0.18, 1.35)
    a = fit_text(title_a, IMPACT, 780, 190, accent, start=300)
    b = fit_text(title_b, IMPACT, 780, 190, fg, start=300)
    off = (-120 if text_left else 120) * (1 - clamp01(sub / 0.18))
    blit(im, a, tx + off, ty, alpha=clamp01(sub / 0.06))
    blit(im, b, tx + off, ty + a.height + 14, alpha=clamp01(sub / 0.06))
    tag_sp = text_sprite(tag.upper(), MONO, 22, fg if not red_bg else (70, 4, 12, 240), 1.15)
    blit(im, tag_sp, tx + 4, ty + a.height + b.height + 52, alpha=smooth((sub - 0.12) / 0.16))

    # screenshot column
    shot = window_chrome(round_mask(screenshot(str(SCREENS / shot_name), 880, border=BLACK if red_bg else CREAM, bw=3)), "bloodtty", "")
    scx = 1402 if text_left else 522
    scy = 548
    slide = ease_out(sub / 0.2)
    px = scx + (90 if text_left else -90) * (1 - slide)
    py = scy + 18 * math.sin(sub * math.pi)
    # simple offset backing slab
    slab_col = (BLACK if red_bg else RED)
    d = ImageDraw.Draw(im)
    sw, sh = shot.width, shot.height
    d.rectangle((int(px - sw / 2 + 18), int(py - sh / 2 + 18), int(px + sw / 2 + 18), int(py + sh / 2 + 18)), fill=slab_col)
    blit_center(im, shot, px, py, alpha=clamp01(sub / 0.08), scale=0.94 + 0.06 * slide)

    # thin frame accent line on outer edge
    if text_left:
        d.rectangle((0, 0, 16, H), fill=accent)
    else:
        d.rectangle((W - 16, 0, W, H), fill=accent)
    if sub < 0.04:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(80 * (1 - sub / 0.04)))))
    return zoom_crop(im, 1.01 + 0.025 * ease_out(sub / 1.0), W / 2 + (24 if text_left else -24) * ease_out(sub / 1.0), H / 2)


def scene_install(lt):
    if lt < 1.0:
        im = flat(True)
        head = fit_text("INSTALL.", IMPACT, 1700, 260, BLACK, start=320)
        blit(im, head, 90 - 150 * (1 - ease_out(lt / 0.18)), 54)
        strip = Image.new("RGBA", (1660, 330), DARK)
        d = ImageDraw.Draw(strip)
        d.rectangle((0, 0, 1659, 329), outline=BLACK, width=3)
        for i in range(3):
            d.ellipse((26 + i * 24, 20, 38 + i * 24, 32), fill=RED if i == 0 else (74, 70, 66, 255))
        f = font(MONO, 38)
        cmd1 = "brew trust zaghloulme/tap"
        cmd2 = "brew install --cask zaghloulme/tap/bloodtty"
        n1 = int(max(0, min(len(cmd1), (lt - 0.08) / 0.18 * len(cmd1))))
        n2 = int(max(0, min(len(cmd2), (lt - 0.34) / 0.5 * len(cmd2))))
        d.text((42, 88), "$", font=f, fill=RED); d.text((88, 88), cmd1[:n1], font=f, fill=CREAM)
        d.text((42, 182), "$", font=f, fill=RED); d.text((88, 182), cmd2[:n2], font=f, fill=CREAM)
        if n2 >= len(cmd2) and int(lt * 10) % 2 == 0:
            cx = 88 + int(f.getlength(cmd2)) + 6
            d.rectangle((cx, 186, cx + 20, 224), fill=RED)
        blit(im, strip, 130, 390 + 60 * (1 - ease_out(lt / 0.25)), alpha=clamp01(lt / 0.12))
        label(im, "HOMEBREW · DMG · ZIP", 96, 1008, (70, 4, 12, 235), 24, 1.5)
        return zoom_crop(im, 1.0 + 0.03 * ease_out(lt / 1.0), W / 2, H / 2)
    hlt = lt - 1.0
    im = flat()
    big = fit_text("INSTALLED.", IMPACT, 1720, 380, CREAM, start=460)
    blit_center(im, big, W / 2, 430, scale=1.3 - 0.3 * ease_out(hlt / 0.22), alpha=clamp01(hlt / 0.06))
    bar(im, 110, 690, int(1700 * ease_out(hlt / 0.35)), 14, RED, 1.0)
    label(im, "brew install --cask zaghloulme/tap/bloodtty", 112, 742, (176, 170, 161, 235), 25, 1.35, smooth((hlt - 0.18) / 0.18))
    icon = resized_sprite(str(MARK), 230)
    ip = ease_out_back((hlt - 0.1) / 0.3, 2.0)
    blit_center(im, icon, 1660, 860 - 140 * (1 - ip), alpha=clamp01((hlt - 0.08) / 0.08), scale=0.8 + 0.2 * ip)
    if hlt < 0.07:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(70 * (1 - hlt / 0.07)))))
    return zoom_crop(im, 1.02 + 0.035 * ease_out(hlt / 1.0), W / 2, H / 2)


def scene_final(lt):
    im = flat()
    icon, blood, tty, cur = LOCKUP
    p = ease_out_back(lt / 0.28, 1.45)
    breath = 1.0 + 0.008 * math.sin(lt * 2.4)
    row_w = icon.width + 26 + blood.width + tty.width + cur.width - 16
    x0 = (W - row_w) // 2
    y0 = 300
    scale = (0.9 + 0.1 * clamp01(p)) * breath
    blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=clamp01(lt / 0.1), scale=scale)
    tx = x0 + icon.width + 12
    blit(im, blood, tx, y0 + 62)
    blit(im, tty, tx + blood.width - 4, y0 + 62)
    blit(im, cur, tx + blood.width + tty.width - 8, y0 + 62)
    if lt > 0.3:
        tag = text_sprite("A native terminal for macOS.", MONO, 36, (196, 190, 180, 245), 0.4)
        blit(im, tag, (W - tag.width) // 2, 690, alpha=smooth((lt - 0.3) / 0.2))
    if lt > 0.55:
        url = text_sprite("bloodtty.org  ·  github.com/zaghloulme/bloodtty", MONO, 29, RED, 0.8)
        blit(im, url, (W - url.width) // 2, 782, alpha=smooth((lt - 0.55) / 0.2))
        ImageDraw.Draw(im).rectangle((W // 2 - 220, 842, W // 2 - 220 + int(440 * ease_out((lt - 0.55) / 0.4)), 846), fill=RED)
    if lt > 0.85:
        foot = text_sprite("Measured on one Apple M5 vs Ghostty, Alacritty and kitty release builds · median (p50) · results vary by machine.", MONO, 17, (100, 96, 90, 225), 0.2)
        blit(im, foot, (W - foot.width) // 2, 1016, alpha=smooth((lt - 0.85) / 0.22))
    if lt < 0.22:
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (239, 32, 56, int(75 * (1 - lt / 0.22)))))
    return zoom_crop(im, 1.0 + 0.03 * ease_out(lt / 3.0), W / 2, H / 2)


SEGMENTS = [
    (0.0, 1.0, "ident"),
    (1.0, 2.0, "statement"),
    (2.0, 5.0, "size"),
    (5.0, 8.0, "launch"),
    (8.0, 11.0, "tab"),
    (11.0, 14.0, "memory"),
    (14.0, 19.0, "features"),
    (19.0, 21.0, "install"),
    (21.0, 24.0, "final"),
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
    # snappy beat-synced whip cuts (0.08s) on segment boundaries
    if prev is not None and lt < 0.08:
        pa, pb, pname = prev
        prev_im = render_scene(pname, pb - pa, t)
        p = ease_out(lt / 0.08)
        canvas = flat(False)
        canvas.paste(prev_im, (-int(W * p), 0))
        canvas.paste(im, (int(W * (1.0 - p)), 0))
        im = canvas
        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(55 * (1 - lt / 0.08)))))
    # metric internal cut at 1.5s: hard cut flash + slice glitch
    if name in ("size", "launch", "tab", "memory"):
        dt = lt - 1.5
        if 0 <= dt < 0.055:
            rnd = random.Random(frame_idx * 23 + 7)
            out = im.copy()
            for _ in range(7):
                y0 = rnd.randrange(0, H - 70)
                h = rnd.randrange(12, 60)
                dx = rnd.randrange(-36, 37)
                out.paste(im.crop((0, y0, W, y0 + h)), (dx, y0))
            im = out
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(70 * (1 - dt / 0.055)))))
    # global beat shake + punch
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
        if 0 <= t - ht < 0.06:
            split = max(split, int(3 + a * 0.45))
    if split > 0 and name not in ("ident", "final"):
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
        if i0 >= N or i0 < 0:
            return
        n = min(len(samples), N - i0)
        for k in range(n):
            buf[i0 + k] += samples[k] * amp

    def kick(length=0.3, f0=160.0, f1=46.0, click=0.35, decay=8.0):
        n = int(length * SR); out = [0.0] * n; phase = 0.0
        for i in range(n):
            x = i / n; f = f1 + (f0 - f1) * math.exp(-19.0 * x)
            phase += 2 * math.pi * f / SR
            env = math.exp(-decay * 10.0 * x) * min(1.0, i / (0.0015 * SR))
            out[i] = math.sin(phase) * env + 0.25 * math.sin(phase * 2.0) * env * math.exp(-16 * x) + click * math.exp(-60 * x) * rnd.uniform(-1, 1)
        return out

    def snare(length=0.2, tone=170.0):
        n = int(length * SR); out = [0.0] * n; lp = 0.0; ph = 0.0
        for i in range(n):
            x = i / n; t = i / SR; noise = rnd.uniform(-1, 1)
            lp += 0.33 * (noise - lp)
            body = math.sin(2 * math.pi * tone * t) * math.exp(-30 * x)
            out[i] = (noise - lp * 0.45) * math.exp(-15 * x) * 0.9 + body * 0.55
        return out

    def clap(length=0.24):
        n = int(length * SR); out = [0.0] * n; lp = hp = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1); lp += 0.18 * (noise - lp); hp += 0.05 * (lp - hp)
            burst = 1.0
            if x < 0.08: burst = 0.5
            elif x < 0.16: burst = 0.75
            out[i] = (lp - hp) * math.exp(-11 * x) * burst * 1.7
        return out

    def hat(length=0.06, decay=55.0, open_=False):
        n = int(length * SR); out = [0.0] * n; prev = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1); hp = noise - prev; prev = noise
            env = math.exp(-decay * x) * (0.55 if not open_ else 1.0)
            out[i] = hp * env
        return out

    def rim(length=0.055):
        n = int(length * SR); out = [0.0] * n
        for i in range(n):
            x = i / n; t = i / SR
            out[i] = (math.sin(2 * math.pi * 1900 * t) + 0.5 * math.sin(2 * math.pi * 2600 * t)) * math.exp(-58 * x)
        return out

    def bass(note, length=0.28, decay=5.0, bright=0.42, slide=0.0):
        f = midi(note); n = int(length * SR); out = [0.0] * n; phase = 0.0
        for i in range(n):
            x = i / n; t = i / SR
            freq = f * (2.0 ** (slide * (1 - x)))
            phase += 2 * math.pi * freq / SR
            saw = 2.0 * ((phase / (2 * math.pi)) % 1.0) - 1.0
            square = 1.0 if math.sin(phase) >= 0 else -1.0
            sub = math.sin(phase)
            env = math.exp(-decay * x) * min(1.0, i / (0.004 * SR))
            out[i] = math.tanh((0.55 * saw + 0.20 * square + 0.8 * sub) * (0.8 + 0.25 * bright) * 1.3) * env
        return out

    def pluck(note, length=0.22, decay=9.0, bright=0.5, detune=0.003):
        f = midi(note); n = int(length * SR); out = [0.0] * n
        for i in range(n):
            x = i / n; t = i / SR; env = math.exp(-decay * x) * min(1.0, i / 80)
            s = math.sin(2 * math.pi * f * t) + 0.5 * bright * math.sin(2 * math.pi * f * (1 + detune) * 2 * t)
            s += 0.3 * bright * math.sin(2 * math.pi * f * 3 * t) + 0.2 * math.sin(2 * math.pi * f * 0.5 * t)
            out[i] = math.tanh(1.6 * s) * env
        return out

    def stab(notes, length=0.35, bright=0.75, decay=6.5):
        n = int(length * SR); out = [0.0] * n
        freqs = [midi(x) for x in notes]
        for i in range(n):
            x = i / n; t = i / SR; env = math.exp(-decay * x) * (1 - math.exp(-x * 180))
            s = 0.0
            for idx, f in enumerate(freqs):
                for d in (-0.004, 0.0, 0.004):
                    ph = 2 * math.pi * f * (1 + d) * t
                    s += math.sin(ph) * 0.33
                s += bright * 0.18 * math.sin(2 * math.pi * f * 2 * t)
            out[i] = math.tanh(1.1 * s / max(1, len(freqs))) * env
        return out

    def pad(notes, length=3.0, amp=0.16, attack=0.3, release=0.28):
        n = int(length * SR); out = [0.0] * n
        freqs = [midi(x) for x in notes]
        for i in range(n):
            t = i / SR; x = i / n
            env = min(1.0, i / (attack * SR)) * (1.0 - smooth((x - (1 - release)) / release))
            s = 0.0
            for f in freqs:
                s += math.sin(2 * math.pi * f * t) * 0.5 + math.sin(2 * math.pi * f * 1.003 * t) * 0.25 + 0.16 * math.sin(2 * math.pi * f * 2 * t)
            out[i] = s / max(1, len(freqs)) * env * amp
        return out

    def impact(length=1.4, sub=58.0):
        n = int(length * SR); out = [0.0] * n; phase = 0.0
        for i in range(n):
            x = i / n; f = 42.0 + sub * math.exp(-11 * x); phase += 2 * math.pi * f / SR
            env = math.exp(-3.8 * x)
            noise = rnd.uniform(-1, 1) * math.exp(-11 * x) * 0.4
            out[i] = (math.sin(phase) + 0.35 * math.sin(phase * 0.5)) * env + noise
        return out

    def crash(length=1.2):
        n = int(length * SR); out = [0.0] * n; prev = 0.0; lp = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1); hp = noise - prev; prev = noise
            lp += 0.08 * (hp - lp)
            out[i] = lp * math.exp(-4.5 * x) * 0.8
        return out

    def riser(length=0.8):
        n = int(length * SR); out = [0.0] * n; lp = 0.0; ph = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1)
            cutoff = 0.015 + 0.28 * (x ** 2.0)
            lp += cutoff * (noise - lp)
            ph += 2 * math.pi * (180 + 1100 * x * x) / SR
            out[i] = (lp * 0.7 + 0.12 * math.sin(ph)) * (x ** 2.1)
        return out

    def whoosh(length=0.35, rev=True):
        n = int(length * SR); out = [0.0] * n; lp = 0.0
        for i in range(n):
            x = i / n; noise = rnd.uniform(-1, 1)
            cut = 0.02 + 0.26 * (x if not rev else 1 - x)
            lp += cut * (noise - lp)
            env = (x ** 2.2) if rev else ((1 - x) ** 2.2)
            out[i] = lp * env * 1.1
        return out

    def tick(freq=1500.0, length=0.035):
        n = int(length * SR); out = [0.0] * n
        for i in range(n):
            x = i / n; t = i / SR
            out[i] = (math.sin(2 * math.pi * freq * t) + 0.4 * math.sin(2 * math.pi * freq * 2.21 * t)) * math.exp(-52 * x)
        return out

    def tom(freq=120.0, length=0.25):
        n = int(length * SR); out = [0.0] * n; ph = 0.0
        for i in range(n):
            x = i / n; f = freq * (1.0 + 0.55 * math.exp(-8 * x)); ph += 2 * math.pi * f / SR
            out[i] = math.sin(ph) * math.exp(-8.5 * x) * min(1.0, i / 90)
        return out

    def bell(note, length=0.9, amp=0.4):
        f = midi(note); n = int(length * SR); out = [0.0] * n
        for i in range(n):
            x = i / n; t = i / SR
            env = math.exp(-4.5 * x) * min(1.0, i / 100)
            out[i] = (math.sin(2 * math.pi * f * t) + 0.45 * math.sin(2 * math.pi * f * 2.01 * t) + 0.2 * math.sin(2 * math.pi * f * 3.98 * t)) * env * amp
        return out

    K = kick()
    K2 = kick(0.26, 170.0, 52.0, 0.42, 9.5)
    SN = snare()
    CL = clap()
    HH = hat()
    OH = hat(0.16, 18.0, True)
    RM = rim()
    CR = crash()

    def beats(start, end, pattern, step=0.25, offset=0.0):
        t = start + offset
        for j, code in enumerate(pattern):
            if code == 'k': add(K, t, 0.8)
            elif code == 'K': add(K2, t, 0.7)
            elif code == 's': add(SN, t, 0.58)
            elif code == 'c': add(CL, t, 0.55)
            elif code == 'h': add(HH, t, 0.22)
            elif code == 'o': add(OH, t, 0.22)
            elif code == 'r': add(RM, t, 0.3)
            elif code == 't1': add(tom(150), t, 0.5)
            elif code == 't2': add(tom(105), t, 0.55)
            t += step
            if t >= end:
                break

    # ---- Intro (0.0-1.0): sub swell, riser, pickup clicks ----
    add(bass(38, 0.85, 2.8, 0.35, 0.35), 0.0, 0.34)
    add(pad([50, 57, 62], 1.0, 0.09, 0.05, 0.3), 0.0, 0.9)
    add(riser(0.75), 0.18, 0.34)
    for i, tt in enumerate((0.05, 0.17, 0.28)):
        add(tick(1200 + i * 180), tt, 0.12)
    add(impact(0.7, 64), 0.23, 0.46)
    add(K2, 0.5, 0.62)
    add(SN, 0.72, 0.3); add(SN, 0.84, 0.38); add(SN, 0.93, 0.44)
    # ---- Statement (1.0-2.0) ----
    add(impact(1.2, 60), 1.0, 0.6); add(CR, 1.0, 0.35)
    add(stab([50, 57, 62, 65], 0.65, 0.8, 4.0), 1.0, 0.5)
    add(K, 1.0, 0.8); add(CL, 1.5, 0.6); add(K, 1.5, 0.5)
    add(stab([53, 60, 65, 69], 0.45, 0.7, 5.0), 1.5, 0.34)
    for tt in (1.0, 1.25, 1.5, 1.75): add(HH, tt, 0.18)
    for i in range(7): add(SN, 1.62 + i * 0.052, 0.26 + i * 0.03)
    add(riser(0.42), 1.58, 0.32)
    # ---- Size (2.0-5.0) groove, cut at 3.5 ----
    add(impact(1.4, 58), 2.0, 0.66); add(CR, 2.0, 0.38)
    pat = ['k','h','o','h','k','h','o','h','k','h','o','h']
    for bar in range(2):
        base_t = 2.0 + bar * 2.0
        for j, c in enumerate(['k','h','o','h','k','h','o','h','k','h','o','h']):
            pass
    # manual patterns with syncopated claps/bass
    for b in range(2):
        st = 2.0 + b * 2.0
        for j in range(8):
            tt = st + j * 0.25
            if j in (0, 3, 4, 6): add(K, tt, 0.78 if j in (0,4) else 0.55)
            if j == 2 or j == 6: add(CL, tt, 0.5)
            add(HH if j % 2 == 0 else OH, tt + 0.125, 0.18 if j % 2 == 0 else 0.1)
        add(bass(38, 0.3, 5.0, 0.5), st, 0.42); add(bass(38, 0.22, 7.0), st + 0.25, 0.3)
        add(bass(41, 0.22, 7.0), st + 0.75, 0.28); add(bass(36, 0.28, 6.0), st + 1.0, 0.36)
        add(bass(38, 0.22, 7.0), st + 1.5, 0.3); add(bass(45, 0.18, 8.0), st + 1.75, 0.24)
        for k, nt in enumerate([62, 65, 69, 74, 69, 65, 62, 67] if b == 0 else [62, 67, 70, 74, 70, 67, 65, 69]):
            add(pluck(nt + 12, 0.17, 12.0, 0.5), st + k * 0.25, 0.13)
    # size hero cut at 3.5
    add(impact(1.0, 64), 3.5, 0.5); add(CR, 3.5, 0.24); add(SN, 3.5, 0.35)
    add(stab([53, 60, 65, 69], 0.42, 0.8, 5.5), 3.5, 0.34)
    # fill into launch
    for i, (f, a) in enumerate([(160, 0.35), (130, 0.4), (100, 0.45)]):
        add(tom(f), 4.62 + i * 0.1, a)
    add(riser(0.45), 4.55, 0.32)
    # ---- Launch (5.0-8.0): add arps and rising chords, cut at 6.5 ----
    add(impact(1.4, 58), 5.0, 0.66); add(CR, 5.0, 0.4)
    for b in range(2):
        st = 5.0 + b * 2.0
        for j in range(8):
            tt = st + j * 0.25
            if j in (0, 2, 4, 5, 7): add(K, tt, 0.76 if j in (0,4) else 0.55)
            if j in (2, 6): add(SN, tt, 0.55)
            add(HH if j % 2 == 0 else OH, tt + 0.125, 0.2 if j % 2 == 0 else 0.12)
        roots = [46, 41] if b == 0 else [48, 43]
        for k, root in enumerate((roots[0], roots[1])):
            rt = st + k * 1.0
            add(bass(root, 0.34, 5.2, 0.5), rt, 0.42); add(bass(root, 0.2, 7.0), rt + 0.5, 0.3)
            add(bass(root + 12, 0.18, 8.0), rt + 0.75, 0.24)
            add(stab([root + 12, root + 19, root + 24], 0.35, 0.65, 6.0), rt + 0.5, 0.22)
        for k, nt in enumerate([74, 77, 81, 86, 81, 77, 74, 79] if b == 0 else [72, 76, 79, 84, 79, 76, 72, 74]):
            add(pluck(nt + 12, 0.15, 11.0, 0.55), st + k * 0.25, 0.12)
    add(impact(1.0, 64), 6.5, 0.5); add(CR, 6.5, 0.24); add(SN, 6.5, 0.35)
    add(stab([55, 62, 67, 70], 0.45, 0.85, 5.0), 6.5, 0.32)
    for i in range(6): add(SN, 7.55 + i * 0.06, 0.24 + i * 0.04)
    add(riser(0.42), 7.55, 0.32)
    # ---- Tab (8.0-11.0): bouncy arp + syncopation, cut at 9.5 ----
    add(impact(1.4, 58), 8.0, 0.66); add(CR, 8.0, 0.38)
    for b in range(2):
        st = 8.0 + b * 2.0
        for j in range(8):
            tt = st + j * 0.25
            if j in (0, 3, 4, 7): add(K, tt, 0.74 if j in (0,4) else 0.52)
            if j in (2, 6): add(CL, tt, 0.52)
            add(HH if j % 2 else OH, tt + 0.125, 0.17 if j % 2 else 0.1)
        add(bass(43, 0.3, 5.0, 0.5), st, 0.4); add(bass(43, 0.2, 7.0), st + 0.5, 0.3)
        add(bass(48, 0.22, 7.0), st + 1.0, 0.32); add(bass(46, 0.22, 7.0), st + 1.5, 0.3)
        arp = [74, 79, 82, 86, 82, 79, 74, 77] if b == 0 else [76, 79, 84, 88, 84, 79, 76, 79]
        for k, nt in enumerate(arp):
            add(pluck(nt, 0.14, 12.5, 0.55), st + k * 0.25, 0.14)
    add(impact(1.0, 64), 9.5, 0.5); add(CR, 9.5, 0.25); add(SN, 9.5, 0.35)
    add(stab([57, 64, 69, 72], 0.4, 0.8, 5.5), 9.5, 0.3)
    for i in range(4): add(tom(175 - i * 25), 10.55 + i * 0.08, 0.35)
    add(riser(0.44), 10.55, 0.34)
    # ---- Memory (11.0-14.0): half-time pad tension, cut at 12.5 ----
    add(impact(1.5, 54), 11.0, 0.7); add(CR, 11.0, 0.3)
    add(pad([50, 57, 62, 65], 2.0, 0.17, 0.25, 0.2), 11.0, 0.9)
    add(pad([46, 53, 58, 62], 1.0, 0.18, 0.15, 0.25), 13.0, 0.9)
    for b in range(2):
        st = 11.0 + b * 1.0
        add(K, st, 0.82); add(K, st + 0.5, 0.45)
        add(SN, st + 0.5, 0.62)
        for j in range(4): add(HH, st + j * 0.25 + 0.125, 0.12 + 0.04 * j)
    add(bass(38, 0.5, 4.0, 0.3, 0.2), 11.0, 0.38); add(bass(38, 0.3, 5.0, 0.3), 11.5, 0.28)
    add(bass(36, 0.5, 4.0, 0.3, 0.2), 12.0, 0.38); add(bass(36, 0.3, 5.0, 0.3), 12.5, 0.28)
    add(impact(1.0, 62), 12.5, 0.5); add(CR, 12.5, 0.26)
    add(stab([58, 65, 70, 74], 0.55, 0.85, 4.5), 12.5, 0.4)
    for i in range(10): add(SN, 13.0 + i * 0.09, 0.2 + i * 0.035)
    add(riser(0.65), 13.3, 0.38)
    # ---- Features (14.0-19.0): one musical hit per clip, rising chords ----
    for i, root in enumerate([50, 53, 55, 57, 60]):
        tt = 14.0 + i * 1.0
        add(impact(0.9, 60 + i * 2), tt, 0.52); add(CR, tt, 0.28 + i * 0.02)
        add(stab([root, root + 7, root + 12, root + 16], 0.55, 0.85, 4.2), tt, 0.38)
        add(K, tt, 0.8); add(K, tt + 0.5, 0.52)
        add(SN, tt + 0.5, 0.58); add(CL, tt + 0.75, 0.4)
        for j in range(4): add(HH, tt + j * 0.25 + 0.125, 0.15 if j % 2 else 0.09)
        add(bass(root - 12 if root - 12 >= 28 else root, 0.35, 5.0, 0.5), tt, 0.4)
        add(bass(root - 12 if root - 12 >= 28 else root, 0.25, 7.0), tt + 0.5, 0.3)
        add(pluck(root + 24, 0.15, 12.0, 0.55), tt + 0.25, 0.14)
        add(pluck(root + 28, 0.15, 12.0, 0.55), tt + 0.5, 0.14)
        add(pluck(root + 31, 0.15, 12.0, 0.55), tt + 0.75, 0.14)
    add(riser(0.55), 18.45, 0.32)
    # ---- Install (19.0-21.0): sparse groove, cut at 20.0 ----
    add(impact(1.2, 58), 19.0, 0.62); add(K, 19.0, 0.78); add(CL, 19.5, 0.56)
    for j in range(4): add(HH, 19.25 + j * 0.25, 0.13)
    add(bass(41, 0.36, 5.5, 0.35), 19.0, 0.36); add(bass(41, 0.24, 7.0, 0.35), 19.5, 0.28)
    add(riser(0.42), 19.55, 0.28)
    add(impact(1.4, 62), 20.0, 0.66); add(CR, 20.0, 0.32)
    add(stab([55, 62, 67, 71], 0.5, 0.85, 4.5), 20.0, 0.4)
    add(K, 20.0, 0.8); add(SN, 20.5, 0.5); add(K, 20.5, 0.45)
    for j in range(4): add(HH, 20.125 + j * 0.25, 0.14)
    add(bass(43, 0.38, 5.0, 0.4), 20.0, 0.36)
    for i in range(8): add(SN, 20.55 + i * 0.055, 0.2 + i * 0.04)
    add(riser(0.45), 20.55, 0.36)
    # ---- Final (21.0-24.0): chord drop, pad, bells ----
    add(impact(1.8, 56), 21.0, 0.82); add(CR, 21.0, 0.42)
    add(stab([50, 57, 62, 65, 69], 1.2, 0.7, 2.6), 21.0, 0.5)
    add(pad([50, 57, 62, 65, 69], 3.0, 0.2, 0.15, 0.35), 21.0, 1.0)
    add(pad([38, 50, 57], 3.0, 0.2, 0.15, 0.35), 21.0, 0.8)
    for i, tt in enumerate((21.0, 22.0, 23.0)):
        add(K, tt, 0.75)
        if i < 2: add(SN, tt + 0.5, 0.5)
        add(HH, tt + 0.25, 0.18); add(HH, tt + 0.75, 0.12)
    add(bass(50, 0.8, 3.0, 0.35), 21.0, 0.35); add(bass(45, 0.8, 3.0, 0.35), 22.0, 0.32)
    add(bass(50, 0.8, 3.0, 0.35), 23.0, 0.3)
    for k, (tt, nt) in enumerate([(21.25, 74), (21.75, 77), (22.25, 81), (22.75, 86), (23.25, 81), (23.6, 74)]):
        add(bell(nt, 0.9, 0.24), tt, 0.75)
    add(riser(0.4), 20.6, 0.2)  # subtle extra pre-drop air (safe overlap)
    # ---- mix, gentle bus glue, fades ----
    fade_start = int((DUR - 0.75) * SR)
    for i in range(N):
        x = math.tanh(buf[i] * 1.55)
        if i > fade_start:
            f = 1.0 - (i - fade_start) / (N - fade_start)
            x *= f * f
        buf[i] = x
    delay = int(0.0055 * SR)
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
let vDur = CMTime(seconds: 24.0, preferredTimescale: 600)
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
        times = [0.2, 0.55, 0.85, 1.5, 2.6, 3.3, 4.1, 4.8, 5.9, 6.9, 7.7, 8.6, 9.9, 10.7, 11.6, 12.9, 13.7, 14.5, 15.5, 16.5, 17.5, 18.5, 19.4, 19.8, 20.4, 20.8, 21.4, 22.4, 23.5]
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
        render_frame(22.7, int(22.7 * FPS)).save(args.poster)
        print("poster", args.poster)


if __name__ == "__main__":
    main()
