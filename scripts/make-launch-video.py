#!/usr/bin/env python3
"""Render the Bloodtty launch film (30s, 1920x1080, 30fps)."""
import argparse
import json
import math
import random
import struct
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
DUR = 30.0
VERSION = "1.0.4"

BG = (6, 6, 7, 255)
INK = (10, 10, 11, 255)
RED = (247, 32, 58, 255)
WHITE = (245, 240, 232, 255)
GREY = (126, 122, 116, 255)
DIM = (82, 79, 74, 255)
GREEN = (150, 220, 140, 255)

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


def ease_in(x):
    x = clamp01(x)
    return x ** 3


def ease_out_back(x, s=1.5):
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
        if bbox[2] - bbox[0] <= max_w and bbox[3] - bbox[1] <= max_h:
            return size
        size -= 2
    return size


def fit_text(text, path, max_w, max_h, color, start=420, tracking=0.0):
    return text_sprite(text, path, fit_size(text, path, max_w, max_h, start), color, tracking)


@lru_cache(maxsize=128)
def resized_sprite(img_path, w, h=None):
    im = Image.open(img_path).convert("RGBA")
    if h is None:
        h = int(round(im.height * w / im.width))
    return im.resize((w, h), Image.LANCZOS)


def blit(base, sprite, x, y, alpha=1.0):
    if sprite is None or alpha <= 0.001:
        return
    x, y = int(round(x)), int(round(y))
    if alpha < 0.999:
        out = sprite.copy()
        a = out.getchannel("A").point(lambda v, f=alpha: int(v * f))
        out.putalpha(a)
        sprite = out
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(base.width, x + sprite.width), min(base.height, y + sprite.height)
    if x1 <= x0 or y1 <= y0:
        return
    base.alpha_composite(sprite.crop((x0 - x, y0 - y, x1 - x, y1 - y)), dest=(x0, y0))


def blit_center(base, sprite, cx, cy, alpha=1.0, scale=1.0, angle=0.0):
    if sprite is None or alpha <= 0.001:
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


def base_black(t=0.0, accent_glow=0.25):
    im = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(im)
    off_x = int((t * 26) % 64)
    off_y = int((t * 18) % 64)
    for xx in range(-64 + off_x, W + 64, 64):
        d.line((xx, 0, xx, H), fill=(255, 255, 255, 7), width=1)
    for yy in range(-64 + off_y, H + 64, 64):
        d.line((0, yy, W, yy), fill=(255, 255, 255, 7), width=1)
    if accent_glow > 0:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        cx = 960 + math.sin(t * 0.7) * 160
        cy = 540 + math.cos(t * 0.5) * 70
        for r, a in [(520, 10), (360, 16), (220, 22)]:
            gd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(247, 32, 58, a))
        glow = glow.filter(ImageFilter.GaussianBlur(90))
        im = Image.alpha_composite(im, glow)
    return im


def base_red(t=0.0):
    im = Image.new("RGBA", (W, H), RED)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    off = int((t * 40) % 8)
    for yy in range(-8 + off, H + 8, 8):
        for xx in range(0, W, 8):
            if ((xx // 8) + (yy // 8)) % 5 == 0:
                d.rectangle((xx, yy, xx + 3, yy + 3), fill=(100, 0, 16, 24))
    return Image.alpha_composite(im, ov)


def label(im, text, x, y, color, size=26, tracking=1.2, alpha=1.0):
    blit(im, text_sprite(text, MONO, size, color, tracking), x, y, alpha)


def bar(im, x, y, w, h, color, p, alpha=255):
    if p <= 0:
        return
    ov = Image.new("RGBA", (max(1, int(w * p)), int(h)), color)
    if alpha < 255:
        a = ov.getchannel("A").point(lambda v: int(v * alpha / 255))
        ov.putalpha(a)
    blit(im, ov, x, y)


@lru_cache(maxsize=64)
def screenshot(path, w, border=WHITE, bw=3):
    im = Image.open(path).convert("RGB")
    h = int(round(im.height * w / im.width))
    im = im.resize((w, h), Image.LANCZOS).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, w - 2, h - 2), outline=border, width=bw)
    return im


def window_chrome(im, title="bloodtty", meta="", accent=RED):
    """Draw a minimal terminal window title bar above screenshot content (returns new image)."""
    barh = 40
    out = Image.new("RGBA", (im.width, im.height + barh), (12, 12, 15, 255))
    d = ImageDraw.Draw(out)
    d.rectangle((0, 0, im.width - 1, barh), fill=(19, 19, 24, 255))
    d.line((0, barh, im.width, barh), fill=(255, 255, 255, 34), width=1)
    for i in range(3):
        cx = 22 + i * 20
        d.ellipse((cx - 5, barh // 2 - 5, cx + 5, barh // 2 + 5), fill=accent if i == 0 else (76, 73, 68, 255))
    d.text((84, 11), title, font=font(MONO, 16), fill=(190, 184, 174, 255))
    if meta:
        d.text((im.width - 20 - font(MONO, 14).getlength(meta), 13), meta, font=font(MONO, 14), fill=(115, 110, 104, 255))
    out.alpha_composite(im, (0, barh))
    return out


def round_shot(shot, radius=12):
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shot.width - 1, shot.height - 1), radius=radius, fill=255)
    out = shot.copy()
    out.putalpha(mask)
    return out


# ------------------------------ scenes ------------------------------

def lockup_sprites():
    """Return icon + text sprites for the simple lowercase wordmark."""
    icon = resized_sprite(str(MARK), 300)
    f_sz = 210
    f = font(MONO, f_sz, index=1)
    blood = text_sprite("blood", MONO, f_sz, RED, index=1)
    tty = text_sprite("tty", MONO, f_sz, WHITE, index=1)
    cur = text_sprite("_", MONO, f_sz, RED, index=1)
    return icon, blood, tty, cur


LOCKUP = None


def init_textures():
    global LOCKUP, TRANSITION_MASKS
    LOCKUP = lockup_sprites()
    masks = []
    steps = 12
    for i in range(steps):
        p = i / (steps - 1)
        small = Image.new("L", (W // 4, H // 4), 0)
        dsm = ImageDraw.Draw(small)
        x_edge = -int(0.38 * W / 4) + int(p * 1.78 * W / 4)
        slant = int(0.34 * H / 4)
        dsm.polygon([(0, 0), (x_edge + slant, 0), (x_edge - slant, H // 4), (0, H // 4)], fill=255)
        mask = small.resize((W, H), Image.BILINEAR)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dov = ImageDraw.Draw(ov)
        xe = -int(0.38 * W) + int(p * 1.78 * W)
        sl = int(0.34 * H)
        fade = 1.0 - 0.55 * p
        dov.polygon([(xe + sl - 34, 0), (xe + sl + 8, 0), (xe - sl + 8, H), (xe - sl - 34, H)],
                    fill=(247, 32, 58, int(210 * fade)))
        masks.append((mask, ov))
    TRANSITION_MASKS = masks


TRANSITION_MASKS = []


def scene_intro(lt):
    im = base_black(lt, accent_glow=0.55)
    # terminal prompt typing before the mark lands
    typed = "bloodtty"[: max(0, min(8, int((lt - 0.2) / 0.075)))]
    cursor_on = int(lt * 4) % 2 == 0
    prompt = text_sprite("$ ", MONO, 62, RED)
    typed_sp = text_sprite(typed, MONO, 62, WHITE)
    total_w = prompt.width + typed_sp.width + (24 if cursor_on else 0)
    px = (W - total_w) // 2
    if lt < 1.18:
        blit(im, prompt, px, 500)
        blit(im, typed_sp, px + prompt.width, 500)
        if cursor_on:
            blit(im, Image.new("RGBA", (18, 58), RED), px + prompt.width + typed_sp.width + 6, 514)
    if lt >= 1.05:
        icon, blood, tty, cur = LOCKUP
        p = ease_out_back((lt - 1.05) / 0.32, 1.3)
        scale = 2.2 - 1.2 * p
        alpha = clamp01((lt - 1.05) / 0.12)
        row_w = icon.width + 28 + blood.width + tty.width + cur.width - 16
        x0 = (W - row_w) // 2
        y0 = 310
        blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=alpha, scale=scale)
        # text lands after icon
        tp = ease_out((lt - 1.2) / 0.3)
        tx = x0 + icon.width + 10 + 120 * (1 - tp)
        blit(im, blood, tx, y0 + 66, alpha=tp)
        blit(im, tty, tx + blood.width - 4, y0 + 66, alpha=tp)
        blit(im, cur, tx + blood.width + tty.width - 8, y0 + 66, alpha=tp * (0.55 + 0.45 * (int(lt * 4) % 2)))
        tp2 = smooth((lt - 1.55) / 0.35)
        if tp2 > 0:
            tag = text_sprite("A NATIVE TERMINAL FOR MACOS", MONO, 27, (184, 178, 168, 235), 2.4)
            blit(im, tag, (W - tag.width) // 2, 690, alpha=tp2)
            line_p = ease_out((lt - 1.7) / 0.45)
            bar(im, (W - 460) // 2, 744, 460, 2, (246, 36, 60, 230), line_p)
            sub = text_sprite(f"v{VERSION}  ·  APPKIT + METAL  ·  MACOS 15+", MONO, 19, (105, 101, 94, 230), 1.6)
            blit(im, sub, (W - sub.width) // 2, 770, alpha=smooth((lt - 1.95) / 0.3))
    # impact flash
    if 1.05 <= lt < 1.32:
        fl = Image.new("RGBA", (W, H), (255, 255, 255, int(120 * (1 - (lt - 1.05) / 0.27))))
        im = Image.alpha_composite(im, fl)
    # subtle push-in
    return zoom_crop(im, 1.0 + 0.035 * smooth(lt / 3.4), W / 2, H / 2 - 20 * smooth(lt / 3.4))


def scene_montage(lt):
    im = base_black(lt + 3.4, accent_glow=0.32)
    # moving red dither field
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    off = int((lt * 90) % 64)
    for y in range(0, H, 16):
        for x in range(-64 + off, W, 64):
            if ((x // 16) + (y // 16)) % 7 < 2:
                d.rectangle((x, y, x + 4, y + 4), fill=(247, 32, 58, 26))
    im = Image.alpha_composite(im, ov)

    # rotating screenshot stack
    main = window_chrome(round_shot(screenshot(str(SCREENS / "splits.png"), 1090, border=(230, 224, 214, 255), bw=2)), "bloodtty — tabs & splits", "⌘T / ⌘D")
    demo = window_chrome(round_shot(screenshot(str(SCREENS / "demo.png"), 700, border=RED, bw=2)), "bloodtty — demo", "")
    pal = window_chrome(round_shot(screenshot(str(SCREENS / "palette.png"), 660, border=(230, 224, 214, 255), bw=2)), "command palette", "⌘⇧P")
    sett = window_chrome(round_shot(screenshot(str(SCREENS / "settings.png"), 640, border=RED, bw=2)), "settings", "")

    p_in = ease_out(lt / 0.7)
    # main panel drifts and rotates across the whole segment
    mx = lerp(1120, 720, p_in) - lt * 12
    my = 390 + math.sin(lt * 1.3) * 10
    scale = lerp(0.88, 1.03, smooth(lt / 4.8))
    blit_center(im, main, mx + main.width * scale / 2, my, alpha=clamp01(lt / 0.35), scale=scale, angle=lerp(-4.5, 0.8, smooth(lt / 4.8)))

    # secondary panels slide in from edges
    dp = ease_out((lt - 0.35) / 0.7)
    blit_center(im, demo, lerp(-220, 300, dp) + lt * 14, 300 + math.sin(lt * 1.8 + 1) * 12, alpha=clamp01((lt - 0.35) / 0.4), scale=0.92, angle=-6.0)
    pp = ease_out((lt - 0.9) / 0.7)
    blit_center(im, pal, lerp(2150, 1570, pp) - lt * 10, 720 + math.cos(lt * 1.6) * 10, alpha=clamp01((lt - 0.9) / 0.4), scale=0.9, angle=4.0)
    sp = ease_out((lt - 1.5) / 0.7)
    blit_center(im, sett, lerp(2100, 1640, sp), 290, alpha=0.85 * clamp01((lt - 1.5) / 0.5), scale=0.78, angle=-3.0)

    # kinetic text phases (overlapping, never a static card)
    def phase_text(t0, t1, parts_lines, x, y, size, fill_red=True):
        if not (t0 <= lt < t1 + 0.25):
            return
        p = clamp01((lt - t0) / 0.22)
        fade = 1.0 - clamp01((lt - t1) / 0.25)
        dy = 90 * (1 - ease_out(p)) + 40 * clamp01((lt - t1) / 0.25)
        for i, (txt, col) in enumerate(parts_lines):
            sp_t = fit_text(txt, IMPACT, 1450, size, col)
            blit(im, sp_t, x - 220 * (1 - ease_out(clamp01((lt - t0 - i * 0.04) / 0.24))), y + i * (size + 12) + dy, alpha=fade)

    phase_text(0.0, 1.15, [("NOT ELECTRON.", WHITE), ("NOT A WEB VIEW.", RED)], 86, 90, 150)
    phase_text(1.15, 2.35, [("TABS. SPLITS.", RED), ("PALETTE.", WHITE)], 86, 96, 138)
    phase_text(2.35, 3.55, [("350 THEMES.", WHITE), ("LIVE SWITCH.", RED)], 86, 96, 150)
    phase_text(3.55, 4.9, [("191 OPTIONS.", RED), ("86 ACTIONS.", WHITE)], 86, 96, 150)

    # small factual corner tags
    tags = [("18 MB APP BUNDLE", 0.1, 1.4), ("UNIVERSAL · SIGNED · NOTARIZED", 1.5, 2.7), ("TRUECOLOR · LIGATURES · UNICODE", 2.7, 3.9), ("SCRIPTABLE · EMBEDDABLE", 3.9, 5.0)]
    for txt, a, b in tags:
        if a <= lt < b:
            al = min(smooth((lt - a) / 0.2), 1 - smooth((lt - (b - 0.18)) / 0.18))
            sp = text_sprite(txt, MONO, 21, (156, 150, 141, 230), 1.6)
            blit(im, sp, 96, 1010, alpha=al)

    # camera drift + zoom
    return zoom_crop(im, 1.02 + 0.02 * math.sin(lt * 0.6), W / 2 + 30 * math.sin(lt * 0.7), H / 2)


def bench_scene(lt, title, rows, callout, others, unit, max_val, decimals=1, dur=3.2, accent=RED):
    im = base_black(lt + 12.0, accent_glow=0.2)
    # moving diagonal light band
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bx = int((lt / dur) * 2400) - 300
    bd.polygon([(bx, 0), (bx + 220, 0), (bx - 260, H), (bx - 480, H)], fill=(247, 32, 58, 16))
    im = Image.alpha_composite(im, band)

    hp = ease_out((lt - 0.0) / 0.25)
    head = fit_text(title, IMPACT, 1550, 122, accent, start=160)
    blit(im, head, 92 - 120 * (1 - hp), 72)
    label(im, "APPLE M5 · MACOS 27.2.1 · SAME HOST · RELEASE BUILDS · P50", 96, 208, (110, 105, 98, 235), 20, 1.4)
    if unit == 'CLI':
        label(im, "WARM --version · N=30", 1420, 208, (110, 105, 98, 235), 20, 1.4)
    elif unit == 'LAUNCH':
        label(im, "LAUNCH TO COMMAND MARKER · N=5", 1330, 208, (110, 105, 98, 235), 20, 1.4)
    else:
        label(im, "RSS AFTER 1 SECOND · N=3", 1410, 208, (110, 105, 98, 235), 20, 1.4)

    area_x = 480
    area_w = 1320
    y = 330
    row_h = 118
    for i, (name, val, disp) in enumerate(rows):
        is_bt = name.lower() == "bloodtty"
        p_start = 0.12 + i * 0.08
        p = ease_out((lt - p_start) / 0.75)
        # row label slides in
        la = clamp01((lt - 0.05 - i * 0.04) / 0.2)
        col = RED if is_bt else (176, 170, 161, 255)
        if is_bt:
            hl = Image.new("RGBA", (W, row_h), (247, 32, 58, 18))
            blit(im, hl, 74, y - 18, alpha=la)
        blit(im, text_sprite(name.upper(), MONO, 34, col, 1.2), 96, y + 14, alpha=la)
        # value counts up
        value_now = val * p
        if decimals >= 0:
            shown = f"{value_now:.{decimals}f}" if decimals > 0 else f"{int(round(value_now))}"
        else:
            shown = str(int(round(value_now)))
        vs = text_sprite(f"{shown} {unit}", MONO, 34, WHITE if is_bt else GREY)
        # bar
        bw = area_w * (val / max_val)
        bar(im, area_x, y, bw, 62, RED if is_bt else (76, 73, 68, 255), p)
        vsx = min(1745 - vs.width, area_x + int(bw * p) + 22)
        blit(im, vs, vsx, y + 12, alpha=la * clamp01(p * 2))
        y += row_h

    # callout big
    cp = ease_out((lt - 0.9) / 0.36)
    ca = smooth((lt - 0.9) / 0.28)
    if ca > 0:
        co = fit_text(callout, IMPACT, 1650, 150, WHITE, start=170)
        blit(im, co, 92 - 140 * (1 - cp), 795)
        for j, line in enumerate(others):
            if lt > 1.2 + j * 0.12:
                s = text_sprite(line, MONO, 25, (160, 154, 145, 235), 1.3)
                blit(im, s, 98, 952 + j * 32, alpha=smooth((lt - 1.2 - j * 0.12) / 0.2))
    return zoom_crop(im, 1.01 + 0.018 * smooth(lt / dur), W / 2 + 24 * math.sin(lt * 0.8), H / 2)


def scene_cli(lt):
    return bench_scene(
        lt,
        "CLI STARTUP",
        [("Bloodtty", 1.994, "2.0 ms"), ("Alacritty 0.17.0", 3.608, "3.6 ms"),
         ("kitty 0.51.1", 4.03, "4.0 ms"), ("Ghostty 1.4.0", 8.402, "8.4 ms")],
        "4.2× FASTER THAN GHOSTTY",
        ["1.8× faster than Alacritty 0.17.0  ·  2.0× faster than kitty 0.51.1"],
        "ms", 8.402, decimals=1, dur=3.2)


def scene_launch(lt):
    return bench_scene(
        lt,
        "APP LAUNCH",
        [("Bloodtty", 200.084, "200 ms"), ("Ghostty 1.4.0", 306.572, "307 ms"),
         ("Alacritty 0.17.0", 367.543, "368 ms"), ("kitty 0.51.1", 616.655, "617 ms")],
        "1.5× FASTER LAUNCH THAN GHOSTTY",
        ["1.8× faster than Alacritty 0.17.0  ·  3.1× faster than kitty 0.51.1"],
        "ms", 616.655, decimals=0, dur=3.0)


def scene_memory(lt):
    # values MiB rounded from bytes: 73.36, 97.06, 116.12, 126.84
    return bench_scene(
        lt,
        "IDLE MEMORY",
        [("Bloodtty", 73.4, "73 MiB"), ("Alacritty 0.17.0", 97.1, "97 MiB"),
         ("Ghostty 1.4.0", 116.1, "116 MiB"), ("kitty 0.51.1", 126.8, "127 MiB")],
        "1.6× LESS MEMORY THAN GHOSTTY",
        ["1.3× less than Alacritty 0.17.0  ·  1.7× less than kitty 0.51.1"],
        "MiB", 126.8, decimals=0, dur=3.0)


def scene_capabilities(lt):
    im = base_black(lt + 17.4, accent_glow=0.35)
    # scrolling capability ticker across top
    ticker_text = "TRUECOLOR  ·  KITTY GRAPHICS  ·  KITTY KEYBOARD  ·  OSC 8 LINKS  ·  OSC 52 CLIPBOARD  ·  SYNC OUTPUT  ·  SHELL INTEGRATION  ·  SSH  ·  QUICK TERMINAL  ·  SEARCHABLE SCROLLBACK  ·  "
    tick = text_sprite(ticker_text, MONO, 28, (180, 174, 165, 235), 1.6)
    tx = -int((lt * 170) % tick.width)
    while tx < W:
        blit(im, tick, tx, 58)
        tx += tick.width

    # background color theme strips sweeping
    d = ImageDraw.Draw(im)
    colors = [(247, 32, 58, 42), (86, 182, 194, 36), (190, 150, 250, 34), (240, 190, 110, 32), (130, 200, 130, 32)]
    for i, c in enumerate(colors):
        yy = 150 + i * 28 + int(math.sin(lt * 2 + i) * 12)
        w = int(360 * ease_out((lt - 0.05 * i) / 0.5))
        d.rectangle((0, yy, w, yy + 14), fill=c)

    # giant theme count
    p = ease_out((lt - 0.08) / 0.35)
    num = fit_text("350", IMPACT, 620, 310, RED, start=380)
    blit(im, num, 88 - 140 * (1 - p), 190)
    th = fit_text("THEMES", IMPACT, 700, 170, WHITE, start=240)
    blit(im, th, 86 - 180 * (1 - p), 490)
    label(im, "LIVE SWITCH · LIGHT + DARK PAIRS", 96, 672, (160, 155, 146, 230), 24, 1.4, smooth((lt - 0.3) / 0.25))

    # screenshots moving across the screen continuously
    main = window_chrome(round_shot(screenshot(str(SCREENS / "demo.png"), 960, border=(230, 224, 214, 255), bw=2)), "bloodtty", "unicode · truecolor")
    pal = window_chrome(round_shot(screenshot(str(SCREENS / "palette.png"), 740, border=RED, bw=2)), "palette", "⌘⇧P")
    sx = lerp(1980, 880, ease_out(lt / 0.9)) - lt * 58
    blit_center(im, main, sx + 500, 300 + math.sin(lt * 1.4) * 14, alpha=clamp01(lt / 0.3), scale=0.88 + 0.04 * smooth(lt / 3.8), angle=lerp(4.0, 0.8, smooth(lt / 3.8)))
    p2 = ease_out((lt - 0.7) / 0.65)
    blit_center(im, pal, lerp(2080, 1460, p2), 760 + math.cos(lt * 1.5) * 12, alpha=clamp01((lt - 0.7) / 0.35), scale=0.88, angle=-4.0)

    # second text phase
    if lt > 1.9:
        p3 = ease_out((lt - 1.9) / 0.3)
        al = smooth((lt - 1.9) / 0.25)
        a1 = fit_text("191 OPTIONS", IMPACT, 880, 140, WHITE, start=180)
        a2 = fit_text("86 ACTIONS", IMPACT, 800, 140, RED, start=180)
        blit(im, a1, 88 - 100 * (1 - p3), 760, alpha=al)
        blit(im, a2, 92 - 120 * (1 - p3), 900, alpha=al)

    return zoom_crop(im, 1.015 + 0.02 * smooth(lt / 3.8), W / 2 - 30 * math.sin(lt * 0.7), H / 2)


def scene_automation(lt):
    im = base_black(lt + 21.2, accent_glow=0.22)
    # two code windows converge then drift
    card_w, card_h = 760, 620
    left = Image.new("RGBA", (card_w, card_h), (12, 12, 15, 245))
    right = Image.new("RGBA", (card_w, card_h), (12, 12, 15, 245))
    for c, title in ((left, "automation.applescript"), (right, "minimal.c")):
        d = ImageDraw.Draw(c)
        d.rectangle((0, 0, card_w - 1, card_h - 1), outline=(190, 184, 174, 255), width=2)
        d.rectangle((0, 0, card_w - 1, 46), fill=RED)
        d.text((22, 12), title, font=font(MONO, 20), fill=INK)
        d.rectangle((1, 47, card_w - 2, card_h - 2), fill=(12, 12, 15, 245))
    dl, dr = ImageDraw.Draw(left), ImageDraw.Draw(right)
    f = font(MONO, 23)
    as_lines = [
        'tell application "Bloodtty"', '  activate', '  new window', '  delay 0.5',
        '  send text "echo hi" & return', '  set title "Automation"', '  return get title', 'end tell']
    c_lines = [
        'uint64_t term = bt_terminal_new(80, 25);', 'bt_terminal_feed(term, bytes, len);',
        'int64_t n = bt_terminal_snapshot_text(', '    term, screen, sizeof screen);',
        'bt_terminal_set_theme(term, 2);', 'bt_terminal_resize(term, 120, 40);',
        'bt_terminal_take_window_op(term, op, 4);', 'bt_terminal_free(term);']
    # typed line reveal
    chars_shown = int(max(0, lt - 0.12) * 95)
    consumed = 0
    for i, line in enumerate(as_lines):
        vis = max(0, min(len(line), chars_shown - consumed))
        if i == 0 or vis > 0:
            col = (247, 32, 58, 255) if line.strip().startswith(('tell', 'send', 'set', 'return', 'activate', 'new', 'end')) or '"' in line else WHITE
            if line.strip().startswith(('tell', 'send', 'set', 'return', 'activate', 'new', 'end')) or '"' in line:
                col = (255, 92, 108, 255)
            dl.text((28, 76 + i * 52), line[:vis], font=f, fill=col)
        consumed += len(line) + 1
    chars2 = int(max(0, lt - 0.3) * 88)
    consumed = 0
    for i, line in enumerate(c_lines):
        vis = max(0, min(len(line), chars2 - consumed))
        if i == 0 or vis > 0:
            col = (247, 62, 78, 255) if any(k in line for k in ('bt_terminal', 'uint64_t', 'int64_t')) else WHITE
            dr.text((28, 76 + i * 58), line[:vis], font=f, fill=col)
        consumed += len(line) + 1
    # cursor
    if int(lt * 3) % 2 == 0:
        for c, d, delay, lines, step in ((left, dl, 0.12, as_lines, 52), (right, dr, 0.3, c_lines, 58)):
            n = int(max(0, lt - delay) * (95 if c is left else 88))
            idx = 0
            for li, line in enumerate(lines):
                if n <= idx + len(line):
                    break
                idx += len(line) + 1
            else:
                li = len(lines) - 1
            d.rectangle((28, 80 + li * step + 30, 42, 80 + li * step + 52), fill=RED)

    lp = ease_out(lt / 0.65)
    lx = lerp(-820, 92, lp) + math.sin(lt * 1.2) * 8
    rx = lerp(1980, 1060, lp) - math.sin(lt * 1.2) * 8
    ly = 250 + math.cos(lt * 1.4) * 8
    ry = 210 - math.cos(lt * 1.4) * 8
    blit(im, left, lx, ly, alpha=clamp01(lt / 0.3))
    blit(im, right, rx, ry, alpha=clamp01(lt / 0.3))

    # headline overlays integrated
    h1 = fit_text("SCRIPT IT.", IMPACT, 820, 150, RED, start=190)
    h2 = fit_text("EMBED IT.", IMPACT, 820, 150, WHITE, start=190)
    blit(im, h1, 88 - 100 * (1 - lp), 48)
    blit(im, h2, lerp(2060, 1080, lp) + 40 * (1 - lp), 900)
    label(im, "APPLESCRIPT · CLI · SHORTCUTS", 96, 1000, (162, 156, 147, 235), 23, 1.4, smooth((lt - 0.45) / 0.25))
    label(im, "C ABI · 1.1 MB DYLIB · MIT HEADER", 1108, 162, (162, 156, 147, 235), 23, 1.4, smooth((lt - 0.55) / 0.25))

    # arrow pulse between
    ap = clamp01((lt - 0.8) / 0.3)
    if ap > 0:
        line = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(line)
        ld.line((900, 540, 1000, 540), fill=(247, 32, 58, int(220 * ap)), width=4)
        ld.polygon([(1000, 526), (1026, 540), (1000, 554)], fill=(247, 32, 58, int(220 * ap)))
        im = Image.alpha_composite(im, line)

    return zoom_crop(im, 1.02 + 0.02 * smooth(lt / 3.2), W / 2 + 40 * math.sin(lt * 0.8), H / 2)


def scene_install(lt):
    im = base_black(lt + 24.4, accent_glow=0.32)
    # big background heading
    head = fit_text("ONE COMMAND.", IMPACT, 1560, 196, WHITE, start=220)
    hp = ease_out((lt - 0.02) / 0.3)
    blit(im, head, 86 - 160 * (1 - hp), 70, alpha=clamp01((lt - 0.02) / 0.15))
    # terminal card
    cw, ch = 1560, 400
    c = Image.new("RGBA", (cw, ch), (12, 12, 15, 248))
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, cw - 1, ch - 1), outline=(206, 200, 190, 255), width=2)
    d.rectangle((0, 0, cw - 1, 44), fill=(20, 20, 24, 255))
    for i in range(3):
        d.ellipse((22 + i * 22, 17, 34 + i * 22, 29), fill=RED if i == 0 else (70, 67, 62, 255))
    d.text((104, 13), "zsh — bloodtty", font=font(MONO, 18), fill=(160, 154, 145, 255))
    fnt = font(MONO, 34)
    cmd1 = "brew trust zaghloulme/tap"
    cmd2 = "brew install --cask zaghloulme/tap/bloodtty"
    n1 = int(max(0, min(len(cmd1), (lt - 0.2) / 0.38 * len(cmd1))))
    n2 = int(max(0, min(len(cmd2), (lt - 0.7) / 0.9 * len(cmd2))))
    y1, y2 = 94, 184
    d.text((42, y1), "$", font=fnt, fill=RED)
    d.text((86, y1), cmd1[:n1], font=fnt, fill=WHITE)
    d.text((42, y2), "$", font=fnt, fill=RED)
    d.text((86, y2), cmd2[:n2], font=fnt, fill=WHITE)
    if n2 >= len(cmd2) and int(lt * 3) % 2 == 0:
        cx = 86 + int(fnt.getlength(cmd2)) + 6
        d.rectangle((cx, y2 + 2, cx + 18, y2 + 40), fill=RED)
    if lt > 1.68:
        al = smooth((lt - 1.68) / 0.22)
        d.text((42, 300), "$", font=fnt, fill=RED)
        d.text((86, 300), "installed  ·  signed  ·  notarized  ·  universal", font=font(MONO, 30), fill=GREEN if False else (188, 182, 172, 255))
        if lt > 1.86:
            d.text((86, 344), "bloodtty.org/download  ·  github.com/zaghloulme/bloodtty", font=font(MONO, 22), fill=(126, 121, 114, 255))
    cp = ease_out((lt - 0.05) / 0.35)
    blit(im, c, 180, 350 + 80 * (1 - cp), alpha=clamp01((lt - 0.05) / 0.2))
    # icon drop bounce on right
    icon = resized_sprite(str(MARK), 220)
    ip = ease_out_back((lt - 0.45) / 0.45, 2.0)
    if lt > 0.3:
        blit_center(im, icon, 1640, 790 - 250 * (1 - ip), alpha=clamp01((lt - 0.3) / 0.1), scale=0.8 + 0.2 * ip)
    label(im, "MACOS 15+  ·  APPLE SILICON + INTEL  ·  MIT", 90, 1005, (150, 145, 137, 230), 23, 1.5)
    return zoom_crop(im, 1.0 + 0.035 * smooth(lt / 2.6), W / 2, H / 2 - 10)


def scene_final(lt):
    im = base_black(lt + 27.0, accent_glow=0.45)
    # moving particle field
    rnd = random.Random(1337)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(110):
        x = (rnd.random() * W + lt * (20 + rnd.random() * 55)) % W
        y = (rnd.random() * H + math.sin(lt * 1.2 + rnd.random() * 6) * 20) % H
        r = rnd.choice([1, 1, 2, 2, 3])
        d.rectangle((x, y, x + r, y + r), fill=(247, 32, 58, rnd.randint(60, 170)))
    im = Image.alpha_composite(im, ov)

    icon, blood, tty, cur = LOCKUP
    p = ease_out((lt - 0.0) / 0.32)
    breath = 1.0 + 0.008 * math.sin(lt * 2.0)
    row_w = icon.width + 26 + blood.width + tty.width + cur.width - 16
    x0 = (W - row_w) // 2
    y0 = 290
    scale = (0.86 + 0.14 * p) * breath
    blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=clamp01(lt / 0.15), scale=scale)
    tx = x0 + icon.width + 12
    blit(im, blood, tx, y0 + 62, alpha=clamp01((lt - 0.05) / 0.2))
    blit(im, tty, tx + blood.width - 4, y0 + 62, alpha=clamp01((lt - 0.05) / 0.2))
    blit(im, cur, tx + blood.width + tty.width - 8, y0 + 62, alpha=0.35 + 0.65 * (int(lt * 3) % 2))
    if lt > 0.45:
        al = smooth((lt - 0.45) / 0.3)
        tag = text_sprite("A native terminal for macOS.", MONO, 36, (198, 192, 182, 245), 0.4)
        blit(im, tag, (W - tag.width) // 2, 690, alpha=al)
    if lt > 0.75:
        al = smooth((lt - 0.75) / 0.3)
        url = text_sprite("bloodtty.org  ·  github.com/zaghloulme/bloodtty", MONO, 29, RED, 0.8)
        blit(im, url, (W - url.width) // 2, 772, alpha=al)
        bar(im, (W - 470) // 2, 838, 470, 2, (247, 32, 58, 180), ease_out((lt - 0.75) / 0.45))
    if lt > 1.1:
        al = smooth((lt - 1.1) / 0.3)
        foot = text_sprite("Benchmarks: same-host Apple M5 release builds vs Ghostty 1.4.0, Alacritty 0.17.0, kitty 0.51.1. P50; results vary by machine.", MONO, 18, (92, 89, 84, 225), 0.3)
        blit(im, foot, (W - foot.width) // 2, 1016, alpha=al)
    return zoom_crop(im, 1.0 + 0.03 * smooth(lt / 3.0), W / 2, H / 2)


SEGMENTS = [
    (0.0, 3.4, "intro"),
    (3.4, 8.2, "montage"),
    (8.2, 11.4, "cli"),
    (11.4, 14.4, "launch"),
    (14.4, 17.4, "memory"),
    (17.4, 21.2, "capabilities"),
    (21.2, 24.4, "automation"),
    (24.4, 27.0, "install"),
    (27.0, 30.0, "final"),
]


def scene_for_time(t):
    for idx, (a, b, name) in enumerate(SEGMENTS):
        if a <= t < b:
            return name, t - a, (SEGMENTS[idx - 1] if idx > 0 else None)
    name, a, b = SEGMENTS[-1]
    return name, t - a, None


def render_scene(name, lt, t):
    return globals()["scene_" + name](lt)


def render_frame(t, frame_idx=0):
    name, lt, prev = scene_for_time(t)
    im = render_scene(name, lt, t)
    # transitions: diagonal wipe with red streak + glitch slices
    if prev is not None and lt < 0.16 and TRANSITION_MASKS:
        pa, pb, pname = prev
        prev_im = render_scene(pname, pb - pa, t)
        idx = min(len(TRANSITION_MASKS) - 1, int((lt / 0.16) * (len(TRANSITION_MASKS) - 1)))
        mask, edge = TRANSITION_MASKS[idx]
        im = Image.composite(im, prev_im, mask)
        im = Image.alpha_composite(im, edge)
        im = zoom_crop(im, 1.055 - 0.055 * ease_out(lt / 0.16))
        # horizontal slice glitch for first 3 frames
        if lt < 0.10:
            rnd = random.Random(frame_idx * 17 + 5)
            out = im.copy()
            for _ in range(8):
                y0 = rnd.randrange(0, H - 80)
                h = rnd.randrange(12, 70)
                dx = rnd.randrange(-34, 35)
                strip = im.crop((0, y0, W, y0 + h))
                out.paste(strip, (dx, y0))
            im = out
    elif prev is None or lt > 0.14:
        # pre-cut push-in and red flash at end of segment
        for a, b, sname in SEGMENTS:
            if sname == name and b < DUR:
                remain = b - t
                if 0 <= remain < 0.09:
                    z = 1.0 + 0.035 * (1 - remain / 0.09)
                    im = zoom_crop(im, z)
                    if remain < 0.045:
                        fl = Image.new("RGBA", (W, H), (247, 32, 58, int(36 * (1 - remain / 0.045))))
                        im = Image.alpha_composite(im, fl)
                break
    # global scanline / grain finish
    if t > DUR - 0.5:
        k = clamp01((t - (DUR - 0.5)) / 0.5)
        ink = Image.new("RGBA", (W, H), (6, 6, 7, 255))
        im = Image.blend(im, ink, smooth(k))
        return im.convert("RGB")
    rgb = im.convert("RGB")
    # subtle vignette + grain
    if frame_idx % 2 == 0:
        sl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(sl)
        for yy in range(2, H, 4):
            d.line((0, yy, W, yy), fill=(0, 0, 0, 14))
        rgb = Image.alpha_composite(rgb.convert("RGBA"), sl).convert("RGB")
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

    def kick(length=0.34, f0=150.0, f1=48.0):
        n = int(length * SR)
        out = [0.0] * n
        phase = 0.0
        for i in range(n):
            x = i / n
            f = f1 + (f0 - f1) * math.exp(-18.0 * x)
            phase += 2 * math.pi * f / SR
            env = math.exp(-9.0 * x) * min(1.0, i / (0.002 * SR))
            out[i] = math.sin(phase) * env + 0.3 * math.sin(phase * 2.0) * env * math.exp(-14 * x)
        return out

    def clap(length=0.22):
        n = int(length * SR)
        out = [0.0] * n
        lp = hp = 0.0
        for i in range(n):
            x = i / n
            noise = rnd.uniform(-1, 1)
            lp += 0.16 * (noise - lp)
            hp += 0.05 * (lp - hp)
            out[i] = (lp - hp) * math.exp(-12 * x) * (0.6 if 0.04 < x < 0.12 else 1.0) * 1.8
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
            s = math.sin(2 * math.pi * f * t) + bright * math.sin(2 * math.pi * f * 2 * t) * 0.5 + bright * 0.25 * math.sin(2 * math.pi * f * 3 * t)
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

    def pad(notes, length=4.0, amp=0.17):
        n = int(length * SR)
        out = [0.0] * n
        for i in range(n):
            t = i / SR
            x = i / n
            env = min(1.0, i / (0.25 * SR)) * (1.0 - smooth((x - 0.78) / 0.22))
            s = 0.0
            for note in notes:
                f = midi(note)
                s += math.sin(2 * math.pi * f * t) + 0.2 * math.sin(2 * math.pi * f * 2 * t)
            out[i] = s / max(1, len(notes)) * env * amp
        return out

    K, C, H, H2 = kick(), clap(), hat(), hat(0.045, 34.0)
    # intro riser
    add(bass(38, 1.7, 3.0), 0.0, 0.38)
    add(whoosh(1.8, True), 0.05, 0.26)
    add(impact(1.9), 1.05, 0.5)
    # main groove 3.4-27.0 at 120 BPM, 2s bars
    roots = [38, 38, 34, 36]
    chords = [[62, 65, 69], [62, 65, 69], [58, 62, 65], [60, 64, 67]]
    start_main = 3.4
    num_bars = 12
    for b in range(num_bars):
        bar_t = start_main + b * 2.0
        if bar_t >= 26.6:
            break
        deg = b % 4
        root = roots[deg]
        for k in range(4):
            add(K, bar_t + k * 0.5, 0.62 if k in (0, 2) else 0.5)
        add(C, bar_t + 0.5, 0.34)
        add(C, bar_t + 1.5, 0.36)
        for k in range(8):
            add(H if k % 2 == 1 else H2, bar_t + k * 0.25, 0.17 if k % 2 == 1 else 0.07)
        add(bass(root, 0.34, 6.0), bar_t, 0.42)
        add(bass(root, 0.24, 7.0), bar_t + 0.5, 0.34)
        add(bass(root + 12, 0.22, 8.0), bar_t + 0.75, 0.25)
        add(bass(root, 0.32, 6.0), bar_t + 1.0, 0.38)
        add(bass(root + 7, 0.24, 7.0), bar_t + 1.5, 0.32)
        add(bass(root, 0.24, 7.0), bar_t + 1.75, 0.24)
        if b >= 1:
            arp = chords[deg]
            seq = [arp[0], arp[1], arp[2], arp[1], arp[0], arp[2], arp[1], arp[2]]
            for k, note in enumerate(seq):
                if k in (0, 3, 6):
                    add(pluck(note + 12, 0.18, 11.0, 0.5), bar_t + k * 0.25, 0.12)
        add(tick(1450, 0.04), bar_t, 0.14)
    for ts, amp in [(3.4, 0.42), (8.2, 0.38), (11.4, 0.32), (14.4, 0.32), (17.4, 0.38),
                   (21.2, 0.34), (24.4, 0.36), (27.0, 0.55)]:
        add(impact(1.8), ts, amp)
        add(whoosh(0.35, True), ts - 0.32, 0.12)
    # typing clicks
    for i in range(12):
        add(tick(1900 + (i % 3) * 130, 0.022), 0.22 + i * 0.075, 0.05)
        add(tick(1900 + (i % 3) * 130, 0.022), 24.55 + i * 0.085, 0.05)
    # final pad 27-30
    add(pad([50, 57, 62, 65, 69], 3.0, 0.2), 27.0, 0.9)
    add(pad([38, 50, 57], 3.0, 0.2), 27.0, 0.7)
    add(whoosh(0.55, True), 26.45, 0.15)

    fade_start = int((DUR - 1.0) * SR)
    for i in range(N):
        x = math.tanh(buf[i] * 1.8)
        if i > fade_start:
            f = 1.0 - (i - fade_start) / (N - fade_start)
            x *= f * f
        buf[i] = x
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
let vDur = CMTime(seconds: 30.0, preferredTimescale: 600)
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
    ap.add_argument("--master-out", default="")
    ap.add_argument("--poster", default=str(REPO / "assets/video/bloodtty-launch-poster.png"))
    ap.add_argument("--work", default=str(REPO / "target/launch-video"))
    args = ap.parse_args()
    init_textures()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    if args.stills:
        sd = work / "stills"
        sd.mkdir(exist_ok=True)
        times = [0.8, 1.6, 2.8, 4.0, 5.2, 6.5, 7.8, 9.2, 10.8, 12.4, 13.8, 15.2, 16.8, 18.5, 19.8, 20.9, 22.0, 23.4, 25.2, 26.4, 28.0, 29.2]
        thumbs = []
        for i, t in enumerate(times):
            im = render_frame(t, int(t * FPS))
            p = sd / f"still-{i:02d}-{t:05.1f}.jpg"
            im.save(p, quality=92)
            th = im.resize((480, 270), Image.LANCZOS)
            canvas = Image.new("RGB", (480, 298), (20, 20, 20))
            canvas.paste(th, (0, 0))
            ImageDraw.Draw(canvas).text((8, 274), f"{t:.1f}s", fill=(240, 240, 240))
            thumbs.append(canvas)
        cols = 4
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 480, rows * 298), (24, 24, 24))
        for i, th in enumerate(thumbs):
            sheet.paste(th, ((i % cols) * 480, (i // cols) * 298))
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
        encode_video(work / "frames", out, wav, work, count, bitrate=4_600_000, audio_bitrate=128000, tag="launch")
        if out.stat().st_size > 25 * 1024 * 1024:
            raise SystemExit(f"launch video too large for web hosting: {out} ({out.stat().st_size} bytes)")
        if args.master_out:
            encode_video(work / "frames", Path(args.master_out), wav, work, count, bitrate=11_500_000, audio_bitrate=192000, tag="master")
        init_textures()
        im = render_frame(28.4, int(28.4 * FPS))
        im.save(args.poster)
        print("poster", args.poster)


if __name__ == "__main__":
    main()
