#!/usr/bin/env python3
"""Render the Bloodtty launch video (36s, 1920x1080, 30fps)."""
import argparse
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
DUR = 36.0
VERSION = "1.0.4"

BG = (6, 6, 7, 255)
INK = (10, 10, 11, 255)
RED = (247, 32, 58, 255)
WHITE = (245, 240, 232, 255)
GREY = (126, 122, 116, 255)
DIM = (74, 72, 68, 255)
DEEP = (14, 14, 16, 255)

REPO = Path(__file__).resolve().parents[1]

IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
DIN = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
MENLO = "/System/Library/Fonts/Menlo.ttc"
MONO = MENLO

SCREENS = REPO / "assets/screenshots"


def screen_path(name):
    p = SCREENS / name
    if p.exists():
        return p
    if name == "terminal.png":
        alt = SCREENS / "demo.png"
        if alt.exists():
            return alt
    return p


def clamp01(x):
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def smooth(x):
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)


def ease_out(x):
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def ease_in(x):
    x = clamp01(x)
    return x ** 3


def ease_out_back(x, s=1.45):
    x = clamp01(x)
    return 1.0 + (s + 1.0) * ((x - 1.0) ** 3) + s * ((x - 1.0) ** 2)


@lru_cache(maxsize=512)
def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


@lru_cache(maxsize=2048)
def text_sprite(text, path, size, color, tracking=0.0):
    """Tight RGBA text sprite. color is (r,g,b,a)."""
    f = font(path, size)
    if tracking == 0:
        bbox = f.getbbox(text)
        w = max(1, bbox[2] - bbox[0])
        h = max(1, bbox[3] - bbox[1])
        im = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((2 - bbox[0], 2 - bbox[1]), text, font=f, fill=color)
        return im
    # Manual tracking for mono-ish labels.
    advances = [f.getlength(ch) + tracking for ch in text]
    total = max(1.0, sum(advances) - tracking)
    bbox = f.getbbox(text)
    h = max(1, bbox[3] - bbox[1])
    im = Image.new("RGBA", (int(math.ceil(total)) + 4, h + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 2.0
    for ch, adv in zip(text, advances):
        d.text((x, 2 - bbox[1]), ch, font=f, fill=color)
        x += adv
    return im


def fit_size(text, path, max_w, max_h, start=420):
    size = start
    while size > 8:
        f = font(path, size)
        bbox = f.getbbox(text)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        if w <= max_w and h <= max_h:
            return size
        size -= 2
    return size


def fit_text(text, path, max_w, max_h, color, start=420):
    size = fit_size(text, path, max_w, max_h, start)
    return text_sprite(text, path, size, color)


@lru_cache(maxsize=64)
def resized_sprite(img_path, w, h=None):
    im = Image.open(img_path).convert("RGBA")
    if h is None:
        h = int(round(im.height * w / im.width))
    return im.resize((w, h), Image.LANCZOS)


def scale_sprite(sprite, scale):
    if abs(scale - 1.0) < 0.002:
        return sprite
    w = max(1, int(round(sprite.width * scale)))
    h = max(1, int(round(sprite.height * scale)))
    return sprite.resize((w, h), Image.BILINEAR)


def alpha_sprite(sprite, alpha):
    if alpha >= 0.999:
        return sprite
    if alpha <= 0.001:
        return None
    out = sprite.copy()
    a = out.getchannel("A")
    a = a.point(lambda v, f=alpha: int(v * f))
    out.putalpha(a)
    return out


def blit(base, sprite, x, y, alpha=1.0):
    if sprite is None:
        return
    if alpha < 0.999:
        sprite = alpha_sprite(sprite, alpha)
        if sprite is None:
            return
    x = int(round(x))
    y = int(round(y))
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(base.width, x + sprite.width)
    y1 = min(base.height, y + sprite.height)
    if x1 <= x0 or y1 <= y0:
        return
    crop = sprite.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    base.alpha_composite(crop, dest=(x0, y0))


def blit_center(base, sprite, cx, cy, alpha=1.0, scale=1.0):
    if sprite is None:
        return
    s = scale_sprite(sprite, scale) if abs(scale - 1.0) >= 0.002 else sprite
    blit(base, s, cx - s.width / 2, cy - s.height / 2, alpha)


def slide_x(base, sprite, x, y, lt, delay=0.0, dur=0.24, dx=-140.0, alpha=1.0):
    p = ease_out((lt - delay) / dur)
    if p <= 0.0:
        return
    blit(base, sprite, x + dx * (1.0 - p), y, alpha * min(1.0, p * 2.0))


def slide_y(base, sprite, x, y, lt, delay=0.0, dur=0.24, dy=90.0, alpha=1.0):
    p = ease_out((lt - delay) / dur)
    if p <= 0.0:
        return
    blit(base, sprite, x, y + dy * (1.0 - p), alpha * min(1.0, p * 2.0))


def fade(base, sprite, x, y, lt, delay=0.0, dur=0.25, alpha=1.0):
    p = smooth((lt - delay) / dur)
    if p <= 0.0:
        return
    blit(base, sprite, x, y, alpha * p)


def make_grain(seed):
    rnd = random.Random(seed)
    # Downsample noise to keep it cheap and chunky.
    n = Image.effect_noise((W // 2, H // 2), 72).convert("L")
    n = n.resize((W, H), Image.NEAREST)
    r, g, b = Image.new("RGB", (W, H), (255, 255, 255)).split()
    black = Image.new("RGB", (W, H), (0, 0, 0))
    mix = Image.blend(black, Image.merge("RGB", (n, n, n)), 0.55)
    return mix


GRAINS = None
BAYER4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


TRANSITION_MASKS = []


def init_textures():
    global GRAINS, DITHER_RED, MICROGRID, APPGRID, SPLATTER, SCANLINES, VIGNETTE, TRANSITION_MASKS
    GRAINS = [make_grain(i * 17 + 3) for i in range(6)]

    # Ordered-dither red field for a slightly dirty CRT/print feel.
    ht = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ht)
    for yy in range(0, H, 2):
        for xx in range(0, W, 2):
            b = BAYER4[(yy // 2) % 4][(xx // 2) % 4]
            if b <= 3:
                fill = (92, 0, 15, 30)
            elif b >= 12:
                fill = (255, 104, 112, 24)
            else:
                continue
            d.rectangle((xx, yy, xx + 1, yy + 1), fill=fill)
    DITHER_RED = ht

    # CRT scanlines and gentle tube vignette.
    sl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dsl = ImageDraw.Draw(sl)
    for yy in range(2, H, 4):
        dsl.line((0, yy, W, yy), fill=(0, 0, 0, 22), width=1)
    SCANLINES = sl

    vg_small = Image.new("L", (240, 135), 0)
    px = vg_small.load()
    for y in range(135):
        for x in range(240):
            nx = (x + 0.5) / 240.0 * 2.0 - 1.0
            ny = (y + 0.5) / 135.0 * 2.0 - 1.0
            r = math.sqrt((nx * nx + ny * ny) / 2.0)
            a = max(0.0, min(1.0, (r - 0.48) / 0.52))
            px[x, y] = int(88 * (a ** 1.5))
    vg = vg_small.resize((W, H), Image.BICUBIC)
    v = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    v.putalpha(vg)
    VIGNETTE = v

    # Micro grid for black scenes.
    mg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(mg)
    for xx in range(0, W + 1, 64):
        d.line((xx, 0, xx, H), fill=(255, 255, 255, 6), width=1)
    for yy in range(0, H + 1, 64):
        d.line((0, yy, W, yy), fill=(255, 255, 255, 6), width=1)
    MICROGRID = mg

    # Repeating tiny window/file outlines for the app-size scene.
    ag = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ag)
    for row, yy in enumerate(range(80, H + 60, 58)):
        for col, xx in enumerate(range(-20, W + 40, 76)):
            c = (255, 255, 255, 16)
            d.rectangle((xx, yy, xx + 42, yy + 26), outline=c, width=1)
            if (row + col) % 7 == 0:
                d.rectangle((xx, yy, xx + 42, yy + 26), fill=(247, 32, 58, 24))
    APPGRID = ag

    # Deterministic splatter for the end card.
    sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(sp)
    rnd = random.Random(1337)
    for _ in range(85):
        x = rnd.gauss(260, 190)
        y = rnd.gauss(690, 110)
        if 20 < x < 720 and 520 < y < 920:
            r = rnd.choice([2, 2, 3, 3, 4, 5, 7])
            d.ellipse((x - r, y - r * 0.75, x + r, y + r * 0.75), fill=(247, 32, 58, rnd.randint(120, 230)))
    for _ in range(16):
        x = rnd.randint(60, 620)
        y = rnd.randint(580, 890)
        d.polygon([(x, y), (x + 8, y - 4), (x + 3, y + 5)], fill=(247, 32, 58, 190))
    SPLATTER = sp

    # Slanted wipe masks + crimson edge flashes for fast scene-to-scene cuts.
    masks = []
    steps = 12
    for i in range(steps):
        p = i / (steps - 1)
        small = Image.new("L", (W // 4, H // 4), 0)
        dsm = ImageDraw.Draw(small)
        x_edge = -int(0.38 * W / 4) + int(p * 1.78 * W / 4)
        slant = int(0.34 * H / 4)
        dsm.polygon([(0, 0), (x_edge + slant, 0), (x_edge - slant, H // 4), (0, H // 4)], fill=255)
        # thin trailing speed bars
        for k, off in enumerate((22, 48)):
            xb = x_edge - off
            dsm.polygon([(max(0, xb - 6 + slant), 0), (max(0, xb + slant), 0),
                         (max(0, xb - slant), H // 4), (max(0, xb - 6 - slant), H // 4)],
                        fill=(255 - k * 80))
        mask = small.resize((W, H), Image.BILINEAR)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dov = ImageDraw.Draw(ov)
        xe = -int(0.38 * W) + int(p * 1.78 * W)
        sl = int(0.34 * H)
        edge_poly = [(xe + sl - 34, 0), (xe + sl + 8, 0), (xe - sl + 8, H), (xe - sl - 34, H)]
        fade = 1.0 - 0.55 * p
        dov.polygon(edge_poly, fill=(247, 32, 58, int(210 * fade)))
        if p < 0.45:
            dov.polygon([(xe + sl - 120, 0), (xe + sl - 34, 0),
                         (xe - sl - 34, H), (xe - sl - 120, H)],
                        fill=(245, 240, 232, int(90 * (0.45 - p) / 0.45)))
        masks.append((mask, ov))
    TRANSITION_MASKS = masks


def base_black(use_grid=True):
    im = Image.new("RGBA", (W, H), BG)
    if use_grid:
        im.alpha_composite(MICROGRID)
    return im


def base_red():
    im = Image.new("RGBA", (W, H), RED)
    im.alpha_composite(DITHER_RED)
    return im


@lru_cache(maxsize=8)
def mark_glow(path, size):
    m = resized_sprite(path, size)
    a = m.getchannel("A").point(lambda v: int(v * 0.58))
    g = Image.new("RGBA", m.size, (247, 32, 58, 255))
    g.putalpha(a)
    return g.filter(ImageFilter.GaussianBlur(max(6, int(size * 0.045))))


MARK_DITHER = str(REPO / "assets/logo/bloodtty-icon-rounded.png")


def meta(im, idx, total=14, dark=False):
    col = (10, 10, 11, 220) if dark else (150, 146, 140, 210)
    # Top-left brand / chapter, top-right counter.
    s1 = text_sprite(f"BLOODTTY · {VERSION}", MONO, 22, col, 1.0)
    blit(im, s1, 64, 40)
    s2 = text_sprite(f"{idx:02d} / {total:02d}", MONO, 22, col, 1.0)
    blit(im, s2, W - 64 - s2.width, 40)


def label(im, text, x, y, color, size=26, tracking=1.2, alpha=1.0):
    blit(im, text_sprite(text, MONO, size, color, tracking), x, y, alpha)


def shifted_block(im, x, y, w, h, color, alpha=120):
    ov = Image.new("RGBA", (int(w), int(h)), color)
    if alpha < 255:
        ov = alpha_sprite(ov, alpha / 255.0)
    blit(im, ov, x, y)


def screenshot(path, w, border=WHITE, bw=3, red_shadow=True):
    im = Image.open(path).convert("RGB")
    h = int(round(im.height * w / im.width))
    im = im.resize((w, h), Image.LANCZOS).convert("RGBA")
    pad = 0
    out = Image.new("RGBA", (w + pad, h + pad), (0, 0, 0, 255))
    out.alpha_composite(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.rectangle((1, 1, w - 2, h - 2), outline=border, width=bw)
    return out


def draw_wrapped_lines(im, lines, x, y, color, path=MONO, size=28, gap=10):
    yy = y
    for line in lines:
        s = text_sprite(line, path, size, color)
        blit(im, s, x, yy)
        yy += s.height + gap
    return yy


# --------------------------- scenes ---------------------------

def scene_intro(lt):
    im = base_black()
    p = ease_out(lt / 0.45)
    mark = resized_sprite(MARK_DITHER, 520)
    glow = mark_glow(MARK_DITHER, 520)
    scale = 0.78 + 0.22 * ease_out_back(lt / 0.36, 1.15)
    pulse = 1.0 + 0.012 * math.sin(lt * 4.2)
    blit_center(im, glow, 960, 505, alpha=0.62 * p, scale=scale * pulse)
    blit_center(im, mark, 960, 505, alpha=min(1.0, lt / 0.18), scale=scale * pulse)
    meta(im, 1, dark=False)
    s = text_sprite("A NATIVE TERMINAL EMULATOR", MONO, 24, (180, 175, 168, 220), 2.0)
    blit(im, s, (W - s.width) // 2, 835, alpha=smooth((lt - 0.72) / 0.3))
    s2 = text_sprite("WRITTEN IN BLOOD", MONO, 26, RED, 2.5)
    blit(im, s2, (W - s2.width) // 2, 885, alpha=smooth((lt - 0.9) / 0.3))
    return im


def scene_hook(lt):
    im = base_red()
    meta(im, 2, dark=True)
    lines = ["WE BUILT", "A TERMINAL", "IN BLOOD."]
    sprites = [fit_text(t, IMPACT, 1770, 286, INK) for t in lines]
    total_h = sum(s.height + 14 for s in sprites) - 14
    y = max(95, (H - total_h) // 2 + 4)
    xs = [84, 82, 80]
    for i, s in enumerate(sprites):
        p = ease_out((lt - i * 0.105) / 0.23)
        dx = (-220 if i % 2 == 0 else 260) * (1.0 - p)
        if i == 2:
            dy = 100 * (1.0 - p)
            blit(im, s, xs[i] + dx, y + dy, alpha=min(1.0, p * 2.0))
        else:
            blit(im, s, xs[i] + dx, y, alpha=min(1.0, p * 2.0))
        y += s.height + 14
    # Small edge labels.
    label(im, f"BLOODTTY {VERSION} · MACOS 15+", 80, 995, (10, 10, 11, 210), 24, 1.6)
    return im


def scene_size(lt):
    im = base_black(use_grid=False)
    im.alpha_composite(APPGRID)
    meta(im, 3)
    icon = resized_sprite(MARK_DITHER, 430)
    glow = mark_glow(MARK_DITHER, 430)
    p_icon = ease_out(lt / 0.3)
    if p_icon > 0:
        ox = 112 - 180 * (1.0 - p_icon)
        blit(im, glow, ox, 330, alpha=0.55 * p_icon)
        blit(im, icon, ox, 330, alpha=p_icon)
    label(im, "THE WHOLE APP", 570, 235, RED, 28, 2.0, smooth((lt - 0.12) / 0.25))
    big = fit_text("6.8 MB", IMPACT, 1230, 340, RED)
    slide_x(im, big, 552, 292, lt, 0.06, 0.28, 180)
    lines = ["NO ELECTRON.", "NO CHROMIUM.", "NO WEB VIEW."]
    yy = 656
    for i, t in enumerate(lines):
        s = text_sprite(t, IMPACT, 94, WHITE)
        slide_x(im, s, 558, yy, lt, 0.15 + i * 0.07, 0.22, -120)
        yy += 94
    label(im, "10× SMALLER THAN GHOSTTY 1.4.0 (67 MB)", 560, 942, WHITE, 25, 1.5,
          smooth((lt - 0.34) / 0.25))
    label(im, "6.8 MB RELEASE APP BUNDLE · APPKIT + METAL · UNIVERSAL · MEASURED 2026-12-29",
          560, 988, DIM, 21, 1.25, 0.9)
    return im


def bar(im, x, y, w, h, color, p, alpha=255):
    if p <= 0:
        return
    ov = Image.new("RGBA", (max(1, int(w * p)), int(h)), color)
    if alpha < 255:
        ov = alpha_sprite(ov, alpha / 255.0)
    blit(im, ov, x, y)


def scene_cli(lt):
    im = base_black()
    meta(im, 4)
    label(im, "CLI +VERSION · WARM · N=30", 100, 110, RED, 27, 1.6, smooth(lt / 0.2))
    big = fit_text("4.1×", IMPACT, 900, 440, RED)
    p = ease_out((lt - 0.02) / 0.3)
    blit(im, big, 92 + 160 * (1 - p), 205, alpha=min(1.0, p * 2))
    fast = fit_text("FASTER CLI", IMPACT, 820, 170, WHITE)
    slide_x(im, fast, 100, 642, lt, 0.12, 0.24, -120)
    label(im, "THAN GHOSTTY 1.4.0", 108, 826, (179, 173, 165, 235), 28, 1.8,
          smooth((lt - 0.26) / 0.25))

    # Right-hand comparison bars.
    bx, bw = 1090, 720
    label(im, "BLOODTTY", bx, 272, RED, 28, 1.8, smooth((lt - 0.06) / 0.2))
    v1 = text_sprite("2.03 ms", MONO, 38, WHITE)
    blit(im, v1, bx + bw - v1.width, 264, alpha=smooth((lt - 0.1) / 0.22))
    p1 = ease_out((lt - 0.08) / 0.46)
    bar(im, bx, 322, bw * (2.03 / 8.34), 92, RED, p1)
    label(im, "GHOSTTY 1.4.0", bx, 486, GREY, 28, 1.8, smooth((lt - 0.2) / 0.22))
    v2 = text_sprite("8.34 ms", MONO, 38, GREY)
    blit(im, v2, bx + bw - v2.width, 478, alpha=smooth((lt - 0.22) / 0.22))
    p2 = ease_out((lt - 0.22) / 0.55)
    bar(im, bx, 536, bw, 92, (86, 83, 78, 255), p2)
    label(im, "APPLE M5 · RELEASE BUILD · GHOSTTY 1.4.0 · MEDIAN", bx, 702, DIM, 22, 1.4, 0.95)
    # little tick marks
    for i in range(5):
        xx = bx + int(bw * i / 4)
        ov = Image.new("RGBA", (1, 18), (255, 255, 255, 24))
        blit(im, ov, xx, 650)
    return im


def scene_memory(lt):
    im = base_red()
    meta(im, 5, dark=True)
    label(im, "IDLE RSS · AFTER 1 SECOND · P50", 100, 104, (10, 10, 11, 220), 27, 1.6,
          smooth(lt / 0.2))
    big = fit_text("1.6× LESS", IMPACT, 1770, 330, INK)
    p = ease_out((lt - 0.02) / 0.28)
    blit(im, big, 84, 148 + 70 * (1 - p), alpha=min(1.0, p * 2))
    sub = fit_text("MEMORY THAN GHOSTTY", IMPACT, 1560, 118, WHITE)
    slide_x(im, sub, 94, 482, lt, 0.12, 0.24, -160)
    # bars
    bx, maxw = 100, 1440
    label(im, "BLOODTTY", bx, 640, (10, 10, 11, 235), 28, 1.8, smooth((lt - 0.12) / 0.2))
    v1 = text_sprite("72.9 MiB", MONO, 38, (10, 10, 11, 255))
    blit(im, v1, bx + maxw - v1.width, 632, alpha=smooth((lt - 0.14) / 0.2))
    p1 = ease_out((lt - 0.1) / 0.45)
    bar(im, bx, 692, maxw * (72.9 / 117.0), 54, INK, p1)
    label(im, "GHOSTTY 1.4.0", bx, 786, (10, 10, 11, 210), 28, 1.8, smooth((lt - 0.22) / 0.22))
    v2 = text_sprite("117.0 MiB", MONO, 38, (10, 10, 11, 230))
    blit(im, v2, bx + maxw - v2.width, 778, alpha=smooth((lt - 0.24) / 0.22))
    p2 = ease_out((lt - 0.18) / 0.5)
    bar(im, bx, 838, maxw, 54, INK, p2, alpha=165)
    label(im, "APPLE M5 · RELEASE BUILD · GHOSTTY 1.4.0 · MEDIAN N=3", 100, 1004, (10, 10, 11, 180), 22, 1.4)
    return im


def scene_themes(lt):
    im = base_black()
    meta(im, 6)
    redlbl = text_sprite("350 BUNDLED THEMES", MONO, 26, RED, 1.8)
    slide_x(im, redlbl, 96, 150, lt, 0.0, 0.22, -80)
    three = fit_text("350", IMPACT, 660, 315, RED)
    slide_x(im, three, 88, 202, lt, 0.04, 0.26, -140)
    themes = fit_text("THEMES", IMPACT, 710, 225, WHITE)
    slide_x(im, themes, 84, 548, lt, 0.12, 0.25, -140)
    names = ["CATPPUCCIN MOCHA / LATTE", "TOKYO NIGHT · ROSE PINE", "GRUVBOX · DRACULA"]
    yy = 820
    for i, n in enumerate(names):
        fade(im, text_sprite(n, MONO, 23, (184, 179, 171, 235), 1.2), 96, yy, lt,
             0.22 + i * 0.07, 0.22)
        yy += 42
    # screenshot with red offset block
    pic = screenshot(screen_path("settings.png"), 960, border=WHITE, bw=3)
    x, y = 856, 190
    p = ease_out((lt - 0.06) / 0.32)
    ox = 160 * (1 - p)
    if p > 0:
        sh = Image.new("RGBA", (pic.width, pic.height), (247, 32, 58, 255))
        blit(im, sh, x + 16 + ox, y + 16, alpha=0.95 * p)
        blit(im, pic, x + ox, y, alpha=p)
    label(im, "13.4× FASTER +LIST-THEMES THAN GHOSTTY 1.4.0", 858, 892, RED, 25, 1.5,
          smooth((lt - 0.3) / 0.25))
    label(im, "LIVE SWITCH · 350 THEMES · 191 CONFIG OPTIONS · 86 ACTIONS", 858, 934, DIM, 22, 1.35, 0.95)
    return im


def scene_workspace(lt):
    im = base_black()
    meta(im, 7)
    a = fit_text("TABS. SPLITS.", IMPACT, 1000, 165, RED)
    b = fit_text("PALETTE.", IMPACT, 650, 165, WHITE)
    total = a.width + 34 + b.width
    x0 = max(80, (W - total) // 2) if total > 1500 else 86
    slide_x(im, a, x0, 64, lt, 0.0, 0.22, -120)
    slide_x(im, b, x0 + a.width + 34, 64, lt, 0.08, 0.22, 120)
    label(im, "⌘T NEW TAB · ⌘D SPLIT · ⌘⇧P COMMAND PALETTE", 92, 230, (162, 156, 148, 225), 23, 1.4,
          smooth((lt - 0.15) / 0.22))
    sp = screenshot(screen_path("splits.png"), 1040, border=(224, 218, 208, 255), bw=3)
    pa = screenshot(screen_path("palette.png"), 860, border=RED, bw=4)
    p1 = ease_out((lt - 0.05) / 0.32)
    if p1 > 0:
        sh = Image.new("RGBA", (sp.width, sp.height), (247, 32, 58, 255))
        blit(im, sh, 76 + 18 - 180 * (1 - p1), 286 + 18, alpha=0.9 * p1)
        blit(im, sp, 76 - 180 * (1 - p1), 286, alpha=p1)
    p2 = ease_out((lt - 0.18) / 0.34)
    if p2 > 0:
        blit(im, pa, 958 + 180 * (1 - p2), 420 + 80 * (1 - p2), alpha=p2)
    label(im, "SHELL INTEGRATION · QUICK TERMINAL · RIGHT-CLICK MENUS · DRAG TO REORDER",
          96, 1012, (145, 141, 134, 220), 22, 1.35, smooth((lt - 0.35) / 0.25))
    return im


def dot_matrix(im, count, x, y, cols=205, total=614, sz=7, gap=2):
    for i in range(total):
        col = i % cols
        row = i // cols
        xx = x + col * (sz + gap)
        yy = y + row * (sz + gap + 2)
        if i < count:
            fill = INK
        else:
            fill = (10, 10, 11, 55)
        ov = Image.new("RGBA", (sz, sz), fill)
        blit(im, ov, xx, yy)


def scene_tests(lt):
    im = base_red()
    meta(im, 8, dark=True)
    label(im, "XTERM CONFORMANCE · ESCTEST2", 100, 104, (10, 10, 11, 220), 27, 1.6,
          smooth(lt / 0.2))
    n = int(round(614 * smooth((lt - 0.08) / 0.82)))
    num = fit_text(str(n), IMPACT, 860, 500, INK)
    p = ease_out((lt - 0.0) / 0.22)
    blit(im, num, 84, 170 + 60 * (1 - p), alpha=min(1.0, p * 2))
    passed = fit_text("PASSED", IMPACT, 720, 155, INK)
    slide_x(im, passed, 94, 704, lt, 0.08, 0.22, -120)
    # 0 failed punches in when count completes.
    p0 = ease_out_back((lt - 0.9) / 0.24, 1.25)
    if lt > 0.86:
        zero = fit_text("0", IMPACT, 470, 520, WHITE)
        sc = 0.55 + 0.45 * p0
        blit_center(im, zero, 1535, 430, alpha=min(1.0, (lt - 0.86) / 0.12), scale=sc)
        failed = fit_text("FAILED", IMPACT, 520, 145, WHITE)
        slide_x(im, failed, 1300, 704, lt, 1.0, 0.2, 120)
    dot_matrix(im, n, 100, 888, 205, 614, 7, 2)
    label(im, "26 EXPECTED XTERM-PROFILE DEVIATIONS", 100, 1008, (10, 10, 11, 190), 22, 1.35)
    return im


def scene_protocols(lt):
    im = base_black()
    meta(im, 9)
    red = fit_text("MODERN", IMPACT, 760, 205, RED)
    wht = fit_text("PROTOCOLS.", IMPACT, 760, 205, WHITE)
    slide_x(im, red, 90, 124, lt, 0.0, 0.22, -110)
    slide_x(im, wht, 90, 328, lt, 0.08, 0.22, -110)
    items = ["KITTY GRAPHICS", "KITTY KEYBOARD", "TRUECOLOR + 256 COLORS",
             "OSC 8 HYPERLINKS", "OSC 52 CLIPBOARD", "SYNC OUTPUT + IME"]
    yy = 588
    for i, t in enumerate(items):
        p = smooth((lt - 0.16 - i * 0.07) / 0.18)
        if p > 0:
            sq = Image.new("RGBA", (14, 14), RED)
            blit(im, sq, 94 + 60 * (1 - p), yy + 13, alpha=p)
            s = text_sprite(t, MONO, 30, WHITE, 1.2)
            blit(im, s, 132 + 60 * (1 - p), yy, alpha=p)
        yy += 58
    pic = screenshot(screen_path("terminal.png"), 960, border=RED, bw=4)
    p = ease_out((lt - 0.04) / 0.32)
    if p > 0:
        blit(im, pic, 870 + 150 * (1 - p), 255, alpha=p)
    label(im, "REAL TERMINAL · REAL OUTPUT", 874, 212, RED, 24, 1.6, smooth((lt - 0.15) / 0.22))
    label(im, "SHELL INTEGRATION: ZSH · BASH · FISH · NUSHELL · ELVISH", 874, 934,
          (166, 161, 153, 225), 22, 1.25, smooth((lt - 0.32) / 0.25))
    label(im, "PLUS SSH WRAPPER · TERMINFO CACHE · NOTIFICATIONS", 874, 976,
          DIM, 21, 1.25, 0.9)
    return im


def draw_code_segments(d, x, y, segments, fnt, alpha=1.0):
    for text, color in segments:
        c = color if alpha >= 0.999 else (color[0], color[1], color[2], int(color[3] * alpha))
        d.text((x, y), text, font=fnt, fill=c)
        x += fnt.getlength(text)


def code_card(lt):
    card = Image.new("RGBA", (880, 610), (13, 13, 15, 255))
    d = ImageDraw.Draw(card)
    d.rectangle((1, 1, 878, 608), outline=(210, 204, 194, 255), width=2)
    d.rectangle((0, 0, 879, 50), fill=(247, 32, 58, 255))
    d.text((26, 12), "c_driver.c", font=font(MONO, 24), fill=INK)
    fnt = font(MONO, 24)
    lines = [
        ([("uint64_t", RED), (" term = ", WHITE), ("bt_terminal_new", RED), ("(80, 25);", WHITE)], 78, 0.04),
        ([("bt_terminal_feed", RED), ("(term, bytes, len);", WHITE)], 122, 0.07),
        ([("int64_t", RED), (" n = ", WHITE), ("bt_terminal_snapshot_text", RED), ("(", WHITE)], 166, 0.10),
        ([("    term, screen, sizeof screen);", WHITE)], 210, 0.13),
        ([("bt_terminal_set_theme", RED), ("(term, 2);", WHITE)], 276, 0.18),
        ([("bt_terminal_resize", RED), ("(term, 120, 40);", WHITE)], 320, 0.21),
        ([("bt_terminal_take_window_op", RED), ("(term, op, 4);", WHITE)], 364, 0.24),
        ([("bt_terminal_take_replies", RED), ("(term, buf, cap);", WHITE)], 408, 0.27),
        ([("bt_terminal_free", RED), ("(term);", (198, 192, 182, 255))], 452, 0.30),
    ]
    for segs, yy, delay in lines:
        a = smooth((lt - delay) / 0.14)
        if a > 0:
            draw_code_segments(d, 24, yy, segs, fnt, a)
    if int(lt * 2.2) % 2 == 0:
        d.rectangle((24, 506, 38, 533), fill=RED)
    return card


def scene_embed(lt):
    im = base_black()
    meta(im, 10)
    label(im, "EMBEDDABLE TERMINAL CORE", 94, 132, RED, 27, 1.7, smooth(lt / 0.2))
    l1 = fit_text("EMBED THE", IMPACT, 760, 195, WHITE)
    l2 = fit_text("TERMINAL.", IMPACT, 760, 205, RED)
    slide_x(im, l1, 88, 194, lt, 0.02, 0.24, -120)
    slide_x(im, l2, 88, 410, lt, 0.1, 0.24, -120)
    label(im, "C ABI · 1.1 MB DYLIB", 96, 676, (188, 183, 174, 235), 30, 1.5,
          smooth((lt - 0.22) / 0.2))
    label(im, "FEED BYTES · READ SNAPSHOTS", 96, 740, WHITE, 25, 1.2, smooth((lt - 0.26) / 0.2))
    label(im, "TITLE + CWD · CLIPBOARD EVENTS", 96, 786, (178, 173, 165, 235), 25, 1.2,
          smooth((lt - 0.3) / 0.2))
    label(im, "KITTY GRAPHICS · WINDOW OPS · THEMES", 96, 832, (178, 173, 165, 235), 25, 1.2,
          smooth((lt - 0.34) / 0.2))
    p = ease_out((lt - 0.04) / 0.3)
    if p > 0:
        card = code_card(lt)
        blit(im, card, 950 + 160 * (1 - p), 220, alpha=p)
        label(im, "ABI v1 · MIT · C HEADER INCLUDED", 956, 894, DIM, 22, 1.4,
              smooth((lt - 0.34) / 0.2))
    return im


def scene_blood(lt):
    im = base_red()
    meta(im, 11, dark=True)
    lines = [("PTY. VT. LAYOUT.", INK), ("FONTS. GPU. UI.", INK), ("ALL IN BLOOD.", WHITE)]
    sprites = [fit_text(t, IMPACT, 1760, 266, c) for t, c in lines]
    total = sum(s.height + 22 for s in sprites) - 22
    y = (H - total) // 2 + 10
    for i, s in enumerate(sprites):
        p = ease_out((lt - i * 0.1) / 0.24)
        dx = -180 if i % 2 == 0 else 180
        blit(im, s, 82 + dx * (1 - p), y + 60 * (1 - p), alpha=min(1.0, p * 2))
        y += s.height + 22
    label(im, "APPKIT + METAL + BLOOD · MACOS 15+ · UNIVERSAL", 86, 1004, (10, 10, 11, 200), 23, 1.5)
    return im


def scene_install(lt):
    im = base_black()
    meta(im, 12)
    head = text_sprite("ONE COMMAND.", IMPACT, 178, WHITE)
    # "ONE" white, "COMMAND." red
    one = fit_text("ONE ", IMPACT, 420, 178, WHITE)
    cmd = fit_text("COMMAND.", IMPACT, 1280, 178, RED)
    x = 92
    slide_x(im, one, x, 96, lt, 0.0, 0.22, -100)
    slide_x(im, cmd, x + one.width - 8, 96, lt, 0.06, 0.22, -100)
    label(im, "HOMEBREW · SIGNED + NOTARIZED · AUTO-UPDATES", 96, 292, (170, 165, 157, 235), 24, 1.5,
          smooth((lt - 0.15) / 0.22))
    # terminal card
    card_w, card_h = 1640, 340
    c = Image.new("RGBA", (card_w, card_h), (11, 11, 13, 255))
    d = ImageDraw.Draw(c)
    d.rectangle((1, 1, card_w - 2, card_h - 2), outline=(200, 194, 184, 255), width=2)
    d.rectangle((0, 0, card_w - 1, 50), fill=(22, 22, 25, 255))
    for i, col in enumerate([(247, 32, 58, 255), (92, 88, 82, 255), (92, 88, 82, 255)]):
        d.ellipse((24 + i * 26, 18, 38 + i * 26, 32), fill=col)
    d.text((120, 13), "zsh — bloodtty", font=font(MONO, 22), fill=(158, 153, 145, 255))
    cmd1 = "brew trust zaghloulme/tap"
    cmd2 = "brew install --cask zaghloulme/tap/bloodtty"
    n1 = int(max(0, min(len(cmd1), (lt - 0.14) / 0.42 * len(cmd1))))
    n2 = int(max(0, min(len(cmd2), (lt - 0.64) / 0.78 * len(cmd2))))
    y1, y2 = 108, 206
    d.text((52, y1), "$", font=font(MONO, 38), fill=RED)
    d.text((92, y1), cmd1[:n1], font=font(MONO, 38), fill=WHITE)
    if n1 >= len(cmd1) and n2 == 0 and int(lt * 2.5) % 2 == 0:
        d.rectangle((92 + int(font(MONO, 38).getlength(cmd1)) + 4, y1 + 4,
                     92 + int(font(MONO, 38).getlength(cmd1)) + 22, y1 + 46), fill=RED)
    d.text((52, y2), "$", font=font(MONO, 38), fill=RED)
    d.text((92, y2), cmd2[:n2], font=font(MONO, 38), fill=WHITE)
    if n2 >= len(cmd2) and int(lt * 2.5) % 2 == 0:
        d.rectangle((92 + int(font(MONO, 38).getlength(cmd2)) + 4, y2 + 4,
                     92 + int(font(MONO, 38).getlength(cmd2)) + 22, y2 + 46), fill=RED)
    p = ease_out((lt - 0.04) / 0.3)
    if p > 0:
        blit(im, c, 140, 356 + 80 * (1 - p), alpha=p)
    label(im, "OR DOWNLOAD THE DMG / ZIP FROM GITHUB RELEASES", 144, 770, (183, 178, 169, 235), 25, 1.4,
          smooth((lt - 0.34) / 0.25))
    label(im, "MACOS 15+ · APPLE SILICON + INTEL · MIT", 144, 820, DIM, 23, 1.4, 0.95)
    return im


def scene_privacy(lt):
    im = base_black()
    meta(im, 13)
    label(im, "LOCAL-FIRST · NO ACCOUNTS · OPEN SOURCE", 100, 108, RED, 27, 1.6,
          smooth(lt / 0.2))
    zero = fit_text("0", IMPACT, 520, 560, RED)
    p = ease_out_back((lt - 0.02) / 0.3, 1.2)
    blit_center(im, zero, 126 + zero.width / 2, 214 + zero.height / 2,
                alpha=min(1.0, lt / 0.15), scale=0.72 + 0.28 * p)
    lines = ["TELEMETRY.", "ANALYTICS.", "CRASH REPORTS."]
    yy = 236
    for i, t in enumerate(lines):
        s = fit_text(t, IMPACT, 1080, 168, WHITE)
        slide_x(im, s, 672, yy, lt, 0.1 + i * 0.09, 0.23, 150)
        yy += 192
    label(im, "OPEN SOURCE · MIT LICENSED · YOUR TERMINAL STAYS YOURS", 678, 858,
          (172, 167, 159, 235), 25, 1.4, smooth((lt - 0.38) / 0.25))
    label(im, "NO ACCOUNT. NO CLOUD. NO TRACKING SDK.", 678, 908, DIM, 23, 1.4, 0.95)
    return im


def tagline_sprite():
    phrase1 = "A native terminal emulator for macOS, written in "
    phrase2 = "BLOOD."
    s1 = text_sprite(phrase1, MONO, 38, WHITE, 0.4)
    s2 = text_sprite(phrase2, MONO, 38, INK, 0.4)
    pad_x, pad_y = 18, 8
    box_w = s2.width + pad_x * 2
    box_h = s2.height + pad_y * 2
    total_h = max(s1.height, box_h)
    out = Image.new("RGBA", (s1.width + 18 + box_w, total_h), (0, 0, 0, 0))
    blit(out, s1, 0, (total_h - s1.height) // 2)
    box = Image.new("RGBA", (box_w, box_h), RED)
    blit(out, box, s1.width + 18, (total_h - box_h) // 2)
    blit(out, s2, s1.width + 18 + pad_x, (total_h - box_h) // 2 + pad_y)
    return out


def scene_final(lt, t):
    im = base_black(use_grid=False)
    mark = resized_sprite(MARK_DITHER, 345)
    glow = mark_glow(MARK_DITHER, 345)
    # Row: mark + BLOODTTY
    blood = text_sprite("BLOOD", IMPACT, 315, RED)
    tty = text_sprite("TTY", IMPACT, 315, WHITE)
    gap = 8
    row_w = mark.width + 52 + blood.width + gap + tty.width
    start_x = max(86, (W - row_w) // 2)
    p = ease_out(lt / 0.24)
    # Put mark and type on same baseline; scale lockup in.
    lock = Image.new("RGBA", (row_w + 20, 390), (0, 0, 0, 0))
    blit(lock, glow, -8, 18, alpha=0.55)
    blit(lock, mark, 0, 24)
    blit(lock, blood, mark.width + 52, 46)
    blit(lock, tty, mark.width + 52 + blood.width + gap, 46)
    breath = 1.0 + 0.006 * math.sin(lt * 2.0)
    blit_center(im, lock, W / 2, 470, alpha=min(1.0, lt / 0.12),
                scale=(0.9 + 0.1 * p) * breath)
    # splatter appears shortly after impact
    blit(im, SPLATTER, 0, 0, alpha=0.82 * smooth((lt - 0.12) / 0.25))
    # tagline
    tag = tagline_sprite()
    tx = start_x + 4
    fade(im, tag, tx, 700, lt, 0.62, 0.28)
    if lt > 0.62 and int(lt * 2.4) % 2 == 0:
        blit(im, Image.new("RGBA", (18, 42), RED), tx + tag.width + 14, 706, alpha=0.9)
    # expanding accent rule under the tagline
    rule_p = ease_out((lt - 0.48) / 0.55)
    if rule_p > 0:
        blit(im, Image.new("RGBA", (max(1, int(520 * rule_p)), 3), RED), tx, 770, alpha=0.85)
    # URLs
    url = text_sprite("github.com/zaghloulme/bloodtty  ·  bloodtty.org", MONO, 38, RED, 0.8)
    slide_x(im, url, tx, 800, lt, 0.86, 0.28, -80)
    # footnote
    foot = text_sprite(
        "macOS 15+ · Universal · MIT. Benchmarks on Apple M5 vs Ghostty 1.4.0, release build; results vary by machine.",
        MONO, 21, (92, 89, 84, 235), 0.5)
    fade(im, foot, 100, 1014, lt, 1.15, 0.3)
    return im


CHAPTERS = [
    (0.0, 2.0, "intro"),
    (2.0, 4.0, "hook"),
    (4.0, 6.0, "size"),
    (6.0, 8.0, "cli"),
    (8.0, 10.0, "memory"),
    (10.0, 12.0, "themes"),
    (12.0, 14.0, "workspace"),
    (14.0, 16.0, "tests"),
    (16.0, 18.0, "protocols"),
    (18.0, 20.0, "embed"),
    (20.0, 22.0, "blood"),
    (22.0, 24.0, "install"),
    (24.0, 26.0, "privacy"),
    (26.0, 36.0, "final"),
]


def scene_for_time(t):
    if t >= 26.0:
        return "final", t - 26.0, None
    for idx, (start, end, name) in enumerate(CHAPTERS):
        if start <= t < end:
            prev = CHAPTERS[idx - 1] if idx > 0 else None
            return name, t - start, prev
    return "final", t - 26.0, None


def render_scene(name, lt, t):
    fn = globals()["scene_" + name]
    return fn(lt) if name != "final" else fn(lt, t)


def zoom_crop(im, zoom):
    if abs(zoom - 1.0) < 0.001:
        return im
    cw, ch = W / zoom, H / zoom
    x0 = (W - cw) / 2.0
    y0 = (H - ch) / 2.0
    return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def render_frame(t, frame_idx=0):
    name, lt, prev_ch = scene_for_time(t)
    im = render_scene(name, lt, t)
    # Wipe from the previous chapter for the first ~0.13s of every cut.
    if prev_ch is not None and lt < 0.135 and TRANSITION_MASKS:
        p_start, p_end, p_name = prev_ch
        prev_im = render_scene(p_name, p_end - p_start, t)
        idx = min(len(TRANSITION_MASKS) - 1, int((lt / 0.135) * (len(TRANSITION_MASKS) - 1)))
        mask, edge = TRANSITION_MASKS[idx]
        im = Image.composite(im, prev_im, mask)
        im = Image.alpha_composite(im, edge)
        # subtle zoom punch on the reveal
        im = zoom_crop(im, 1.045 - 0.045 * ease_out(lt / 0.135))
    # Pre-cut pull-in so cuts feel driven rather than slide-dissolved.
    elif prev_ch is None or (lt > 0.1):
        if t < 26.0:
            for start, end, ch_name in CHAPTERS:
                if ch_name == name and end < 26.0:
                    remain = end - t
                    if 0.0 <= remain < 0.085:
                        z = 1.0 + 0.032 * (1.0 - remain / 0.085)
                        im = zoom_crop(im, z)
                        if remain < 0.045:
                            flash = Image.new("RGBA", (W, H), (247, 32, 58, int(38 * (1 - remain / 0.045))))
                            im = Image.alpha_composite(im, flash)
                    break
    im = Image.alpha_composite(im, VIGNETTE)
    im = Image.alpha_composite(im, SCANLINES)
    rgb = im.convert("RGB")
    grain = GRAINS[frame_idx % len(GRAINS)]
    rgb = Image.blend(rgb, grain, 0.052)
    # final fade to ink over the last 0.55s
    if t > DUR - 0.55:
        k = clamp01((t - (DUR - 0.55)) / 0.55)
        ink = Image.new("RGB", (W, H), (6, 6, 7))
        rgb = Image.blend(rgb, ink, smooth(k))
    return rgb


# --------------------------- audio ---------------------------

SR = 48000
N = int(DUR * SR)


def midi(note):
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def synth_audio(path):
    # Mono float buffer, then duplicate to stereo with slight widening.
    buf = [0.0] * N
    rnd = random.Random(4242)

    def add(samples, start_s, amp=1.0):
        i0 = int(start_s * SR)
        if i0 >= N:
            return
        n = min(len(samples), N - i0)
        for k in range(n):
            buf[i0 + k] += samples[k] * amp

    def env_exp(length_s, decay=8.0, attack=0.003):
        n = int(length_s * SR)
        out = [0.0] * n
        a = max(1, int(attack * SR))
        for i in range(n):
            x = i / n
            e = (min(1.0, i / a)) * math.exp(-decay * x)
            out[i] = e
        return out

    def kick(length=0.34, f0=150.0, f1=48.0):
        n = int(length * SR)
        out = [0.0] * n
        phase = 0.0
        for i in range(n):
            x = i / n
            f = f1 + (f0 - f1) * (math.exp(-18.0 * x))
            phase += 2 * math.pi * f / SR
            env = math.exp(-9.0 * x) * min(1.0, i / (0.002 * SR))
            out[i] = math.sin(phase) * env + 0.3 * math.sin(phase * 2.0) * env * math.exp(-14 * x)
        return out

    def clap(length=0.22):
        n = int(length * SR)
        out = [0.0] * n
        lp = 0.0
        hp = 0.0
        for i in range(n):
            x = i / n
            noise = rnd.uniform(-1, 1)
            # crudely band-limited noise
            lp += 0.16 * (noise - lp)
            hp += 0.05 * (lp - hp)
            band = lp - hp
            env = math.exp(-12 * x)
            if 0.04 < x < 0.12:
                env *= 0.6
            out[i] = band * env * 1.8
        return out

    def hat(length=0.07, decay=26.0):
        n = int(length * SR)
        out = [0.0] * n
        prev = 0.0
        for i in range(n):
            x = i / n
            noise = rnd.uniform(-1, 1)
            hp = noise - prev
            prev = noise
            out[i] = hp * math.exp(-decay * x)
        return out

    def pluck(note, length=0.22, decay=9.0, bright=0.4):
        f = midi(note)
        n = int(length * SR)
        out = [0.0] * n
        for i in range(n):
            x = i / n
            t = i / SR
            env = math.exp(-decay * x) * min(1.0, i / 96)
            s = math.sin(2 * math.pi * f * t)
            s += bright * math.sin(2 * math.pi * f * 2 * t) * 0.5
            s += bright * 0.25 * math.sin(2 * math.pi * f * 3 * t)
            # square-ish fold
            out[i] = math.tanh(1.7 * s) * env
        return out

    def bass(note, length=0.24, decay=5.0):
        f = midi(note)
        n = int(length * SR)
        out = [0.0] * n
        for i in range(n):
            x = i / n
            t = i / SR
            env = math.exp(-decay * x) * min(1.0, i / 240)
            saw = 2.0 * ((f * t) % 1.0) - 1.0
            sub = math.sin(2 * math.pi * f * t)
            out[i] = (0.45 * saw + 0.75 * sub) * env
        return out

    def impact(length=1.6):
        n = int(length * SR)
        out = [0.0] * n
        phase = 0.0
        for i in range(n):
            x = i / n
            f = 44.0 + 55.0 * math.exp(-10 * x)
            phase += 2 * math.pi * f / SR
            env = math.exp(-3.5 * x)
            noise = rnd.uniform(-1, 1) * math.exp(-9 * x) * 0.35
            out[i] = (math.sin(phase) + 0.35 * math.sin(phase * 0.5)) * env + noise
        return out

    def whoosh(length=0.75, reverse=True):
        n = int(length * SR)
        out = [0.0] * n
        lp = 0.0
        for i in range(n):
            x = i / n
            noise = rnd.uniform(-1, 1)
            cut = 0.02 + 0.24 * (x if not reverse else 1 - x)
            lp += cut * (noise - lp)
            env = (x ** 2.2) if reverse else ((1 - x) ** 2.2)
            out[i] = lp * env * 1.2
        return out

    def tick(freq=1200.0, length=0.045):
        n = int(length * SR)
        out = [0.0] * n
        for i in range(n):
            x = i / n
            t = i / SR
            out[i] = (math.sin(2 * math.pi * freq * t) + 0.5 * math.sin(2 * math.pi * freq * 2.1 * t)) * math.exp(-45 * x)
        return out

    def chord_pad(notes, length=8.0, amp=0.15):
        n = int(length * SR)
        out = [0.0] * n
        for i in range(n):
            t = i / SR
            x = i / n
            env = min(1.0, i / (0.5 * SR)) * (1.0 - smooth((x - 0.82) / 0.18))
            s = 0.0
            for note in notes:
                f = midi(note)
                s += math.sin(2 * math.pi * f * t) + 0.2 * math.sin(2 * math.pi * f * 2 * t)
            out[i] = s / max(1, len(notes)) * env * amp
        return out

    # Pre-build reusable drum hits.
    K = kick()
    C = clap()
    H = hat()
    H2 = hat(0.045, 34.0)

    # Sidechain-ish section envelopes for pad/bass handled per bar.
    # Intro 0-2: sub pulse + riser.
    add(bass(38, 1.85, 3.0), 0.0, 0.35)
    add(whoosh(1.95, True), 0.02, 0.25)
    add(impact(1.8), 1.95, 0.45)

    # Main groove 2.0-26.0 (12 bars = 24s), 120 BPM.
    # Chord progression: Dm / Dm / Bb / C-ish, simple and driving.
    roots = [38, 38, 34, 36]  # D2, D2, Bb1, C2
    chords = [
        [62, 65, 69],  # D F A
        [62, 65, 69],
        [58, 62, 65],  # Bb D F
        [60, 64, 67],  # C E G
    ]
    beats_per_bar = 4
    beat = 0.5
    start_main = 2.0
    num_bars = 12
    for b in range(num_bars):
        bar_t = start_main + b * 2.0
        deg = b % 4
        root = roots[deg]
        # four-on-floor kick, with occasional pickup
        for k in range(4):
            add(K, bar_t + k * beat, 0.62 if k in (0, 2) else 0.5)
        # clap/snare on 2 and 4
        add(C, bar_t + 1 * beat, 0.34)
        add(C, bar_t + 3 * beat, 0.36)
        # hats offbeat + 16th ghost
        for k in range(8):
            t = bar_t + k * 0.25
            if k % 2 == 1:
                add(H, t, 0.18)
            else:
                add(H2, t, 0.07)
        # bass line: root on 1, root on 2.5, fifth-ish movement
        add(bass(root, 0.34, 6.0), bar_t, 0.42)
        add(bass(root, 0.24, 7.0), bar_t + 0.5, 0.34)
        add(bass(root + 12, 0.22, 8.0), bar_t + 0.75, 0.25)
        add(bass(root, 0.32, 6.0), bar_t + 1.0, 0.38)
        add(bass(root + 7, 0.24, 7.0), bar_t + 1.5, 0.32)
        add(bass(root, 0.24, 7.0), bar_t + 1.75, 0.24)
        # pluck arpeggio, enters after first 2 bars
        if b >= 2:
            arp = chords[deg]
            seq = [arp[0], arp[1], arp[2], arp[1], arp[0], arp[2], arp[1], arp[2]]
            for k, note in enumerate(seq):
                if k in (0, 3, 6):
                    add(pluck(note + 12, 0.18, 11.0, 0.5), bar_t + k * 0.25, 0.12)
        # scene-change accents every 2s (one bar)
        if b % 2 == 0 and b > 0:
            add(tick(1450, 0.04), bar_t, 0.2)
            add(whoosh(0.45, True), bar_t - 0.44, 0.11)
    # Big impacts on key scenes.
    for ts, amp in [(2.0, 0.42), (8.0, 0.38), (14.0, 0.38), (20.0, 0.38), (26.0, 0.55)]:
        add(impact(1.8), ts, amp)

    # Transition scene tick pops (subtle, sync to 2s cuts).
    for ts in [4.0, 6.0, 10.0, 12.0, 16.0, 18.0, 22.0, 24.0]:
        add(tick(980, 0.05), ts, 0.15)
        add(whoosh(0.32, True), ts - 0.3, 0.08)

    # Install scene typing clicks 22-24.
    for i in range(14):
        tt = 22.25 + i * 0.085
        if tt < 23.9:
            add(tick(1900 + (i % 3) * 130, 0.022), tt, 0.055)

    # Final end-card pad 26-36.
    add(chord_pad([50, 57, 62, 65, 69], 10.0, 0.19), 26.0, 0.85)
    add(chord_pad([38, 50, 57], 10.0, 0.20), 26.0, 0.7)
    # sparse pulses under end card
    for k in range(5):
        add(K, 26.0 + k * 2.0, 0.34)
        add(H2, 26.0 + k * 2.0 + 0.25, 0.08)
    add(whoosh(0.7, True), 25.25, 0.16)

    # Soft limiter and fade out final 1.6s. Drive into tanh for a loud, dense mix.
    fade_start = int((DUR - 1.6) * SR)
    for i in range(N):
        x = math.tanh(buf[i] * 1.8)
        if i > fade_start:
            f = 1.0 - (i - fade_start) / (N - fade_start)
            x *= f * f
        buf[i] = x

    # Write stereo 16-bit WAV with slight stereo width (Haas-ish delay on right).
    delay = int(0.006 * SR)
    w = wave.open(str(path), "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    frames = bytearray()
    for i in range(N):
        l = buf[i]
        j = i - delay
        r = buf[i] * 0.82 + (buf[j] * 0.18 if j >= 0 else 0.0)
        l = max(-1.0, min(1.0, l))
        r = max(-1.0, min(1.0, r))
        frames += struct.pack("<hh", int(l * 32767), int(r * 32767))
    w.writeframes(frames)
    w.close()


# --------------------------- encoding ---------------------------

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
let colorSpace = CGColorSpaceCreateDeviceRGB()
var pool: CVPixelBufferPool?
for i in 0..<count {
    let name = String(format: "frame-%05d.jpg", i)
    let url = dir.appendingPathComponent(name)
    guard let img = NSImage(contentsOf: url) else { fputs("missing frame \(name)\n", stderr); exit(3) }
    var rect = CGRect(x: 0, y: 0, width: 1920, height: 1080)
    guard let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil) else { exit(4) }
    if adaptor.pixelBufferPool == nil { pool = adaptor.pixelBufferPool }
    var pb: CVPixelBuffer?
    if let p = pool {
        CVPixelBufferPoolCreatePixelBuffer(nil, p, &pb)
    } else {
        CVPixelBufferCreate(nil, 1920, 1080, kCVPixelFormatType_32BGRA, attrs as CFDictionary, &pb)
    }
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
    while !input.isReadyForMoreMediaData {
        Thread.sleep(forTimeInterval: 0.003)
    }
    let pts = CMTime(value: CMTimeValue(i), timescale: fps)
    if !adaptor.append(pixelBuffer, withPresentationTime: pts) {
        fputs("append failed at \(i): \(String(describing: writer.error))\n", stderr); exit(6)
    }
    if i % 90 == 0 { fputs("encoded \(i)/\(count)\n", stderr) }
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
guard args.count >= 5 else { fputs("usage: mux <video.mp4> <audio.m4a> <out.mp4> <poster.png>\n", stderr); exit(1) }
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
let vDur = CMTime(seconds: 36.0, preferredTimescale: 600)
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


def encode_video(frames_dir, out_mp4, audio_wav, workdir, count, bitrate=11_500_000,
                 audio_bitrate=192000, tag="master"):
    swift_file = workdir / "encode.swift"
    swift_file.write_text(ENCODER_SWIFT)
    video_only = workdir / f"video-only-{tag}.mp4"
    subprocess.check_call(["swift", str(swift_file), str(frames_dir), str(count), str(FPS),
                           str(video_only), str(bitrate)])
    # Encode AAC audio with afconvert.
    aac = workdir / f"audio-{tag}.m4a"
    subprocess.check_call([
        "afconvert", "-f", "m4af", "-d", "aac", "-b", str(audio_bitrate), str(audio_wav), str(aac)
    ])
    mux_file = workdir / "mux.swift"
    mux_file.write_text(MUX_SWIFT)
    subprocess.check_call(["swift", str(mux_file), str(video_only), str(aac), str(out_mp4), ""])
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"encoded {tag}: {out_mp4} ({size_mb:.1f} MiB, {bitrate / 1_000_000:.1f} Mbps)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--audio", action="store_true")
    ap.add_argument("--encode", action="store_true")
    ap.add_argument("--out", default=str(REPO / "press/media/bloodtty-launch.mp4"))
    ap.add_argument("--master-out", default="", help="optional high-bitrate master MP4 path")
    ap.add_argument("--poster", default=str(REPO / "press/media/bloodtty-launch-poster.png"))
    ap.add_argument("--work", default=str(REPO / "target/launch-video"))
    ap.add_argument("--screens-dir", default=str(REPO / "assets/screenshots"))
    args = ap.parse_args()
    global SCREENS
    SCREENS = Path(args.screens_dir)
    init_textures()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    if args.stills:
        sd = work / "stills"
        sd.mkdir(exist_ok=True)
        times = [0.9, 2.8, 4.9, 6.9, 8.9, 10.9, 12.9, 14.9, 16.9, 18.9, 20.9, 22.9, 24.9, 26.7, 29.5, 34.0]
        thumbs = []
        for i, t in enumerate(times):
            im = render_frame(t, int(t * FPS))
            p = sd / f"still-{i:02d}-{t:05.1f}.jpg"
            im.save(p, quality=92)
            th = im.resize((640, 360), Image.LANCZOS)
            canvas = Image.new("RGB", (640, 390), (20, 20, 20))
            canvas.paste(th, (0, 0))
            ImageDraw.Draw(canvas).text((8, 366), f"{t:.1f}s", fill=(240, 240, 240))
            thumbs.append(canvas)
        cols = 3
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 640, rows * 390), (24, 24, 24))
        for i, th in enumerate(thumbs):
            sheet.paste(th, ((i % cols) * 640, (i // cols) * 390))
        sheet.save(work / "stills-sheet.jpg", quality=86)
        print("stills", work / "stills-sheet.jpg")
    if args.audio:
        wav = work / "audio.wav"
        synth_audio(wav)
        print("audio", wav)
    if args.render:
        fd = work / "frames"
        fd.mkdir(exist_ok=True)
        total = int(DUR * FPS)
        for i in range(total):
            t = i / FPS
            im = render_frame(t, i)
            im.save(fd / f"frame-{i:05d}.jpg", quality=93, subsampling=1)
            if i % 90 == 0:
                print(f"frame {i}/{total}", flush=True)
        print("frames done", flush=True)
    if args.encode:
        wav = work / "audio.wav"
        if not wav.exists():
            synth_audio(wav)
        count = int(DUR * FPS)
        out = Path(args.out)
        encode_video(work / "frames", out, wav, work, count,
                     bitrate=4_600_000, audio_bitrate=128000, tag="launch")
        if out.stat().st_size > 25 * 1024 * 1024:
            raise SystemExit(f"launch video too large for web hosting: {out} ({out.stat().st_size} bytes)")
        if args.master_out:
            encode_video(work / "frames", Path(args.master_out), wav, work, count,
                         bitrate=11_500_000, audio_bitrate=192000, tag="master")
        # poster from the final card with tagline
        init_textures()
        im = render_frame(31.0, 0)
        im.save(args.poster)
        print("poster", args.poster)


if __name__ == "__main__":
    main()
