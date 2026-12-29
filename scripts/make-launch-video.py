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

BG = (6, 6, 7, 255)
INK = (10, 10, 11, 255)
RED = (247, 32, 58, 255)
WHITE = (245, 240, 232, 255)
GREY = (150, 145, 137, 255)
DIM = (82, 79, 74, 255)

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


def fit_size(text, path, max_w, max_h, start=420):
    size = start
    while size > 8:
        f = font(path, size)
        b = f.getbbox(text)
        if b[2] - b[0] <= max_w and b[3] - b[1] <= max_h:
            return size
        size -= 2
    return size


def fit_text(text, path, max_w, max_h, color, start=420, tracking=0.0):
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


def base_dynamic(t, tint=(247, 32, 58), glow=0.28, angle_speed=0.55):
    im = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(im)
    ox = int((t * 42) % 72)
    oy = int((t * 26) % 72)
    for xx in range(-72 + ox, W + 72, 72):
        d.line((xx, 0, xx, H), fill=(255, 255, 255, 8), width=1)
    for yy in range(-72 + oy, H + 72, 72):
        d.line((0, yy, W, yy), fill=(255, 255, 255, 8), width=1)
    # sweeping crimson light beams
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    bx = int((t * angle_speed * 520) % (W + 900)) - 450
    od.polygon([(bx, 0), (bx + 210, 0), (bx - 240, H), (bx - 450, H)], fill=(*tint[:3], 24))
    bx2 = int((W + 900 - (t * angle_speed * 340) % (W + 900))) - 450
    od.polygon([(bx2, 0), (bx2 + 120, 0), (bx2 - 330, H), (bx2 - 450, H)], fill=(*tint[:3], 15))
    im = Image.alpha_composite(im, ov)
    if glow > 0:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        cx = W / 2 + math.sin(t * 1.13) * 260
        cy = H / 2 + math.cos(t * 0.9) * 110
        for r, a in [(620, 9), (430, 14), (260, 20)]:
            gd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*tint[:3], a))
        g = g.filter(ImageFilter.GaussianBlur(100))
        im = Image.alpha_composite(im, g)
    return im


def label(im, text, x, y, color, size=26, tracking=1.2, alpha=1.0):
    blit(im, text_sprite(text, MONO, size, color, tracking), x, y, alpha)


def bar(im, x, y, w, h, color, p, alpha=255):
    if p <= 0:
        return
    ov = Image.new("RGBA", (max(1, int(w * p)), int(h)), color)
    if alpha < 255:
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * alpha / 255)))
    blit(im, ov, x, y)


@lru_cache(maxsize=64)
def screenshot(path, w, border=WHITE, bw=3):
    im = Image.open(path).convert("RGB")
    h = int(round(im.height * w / im.width))
    im = im.resize((w, h), Image.LANCZOS).convert("RGBA")
    ImageDraw.Draw(im).rectangle((1, 1, w - 2, h - 2), outline=border, width=bw)
    return im


def window_chrome(im, title="bloodtty", meta=""):
    barh = 38
    out = Image.new("RGBA", (im.width, im.height + barh), (12, 12, 15, 255))
    d = ImageDraw.Draw(out)
    d.rectangle((0, 0, im.width - 1, barh), fill=(18, 18, 23, 255))
    d.line((0, barh, im.width, barh), fill=(255, 255, 255, 34), width=1)
    for i in range(3):
        cx = 20 + i * 19
        d.ellipse((cx - 5, barh // 2 - 5, cx + 5, barh // 2 + 5), fill=RED if i == 0 else (72, 69, 64, 255))
    d.text((80, 10), title, font=font(MONO, 16), fill=(190, 184, 174, 255))
    if meta:
        d.text((im.width - 18 - font(MONO, 13).getlength(meta), 12), meta, font=font(MONO, 13), fill=(112, 107, 101, 255))
    out.alpha_composite(im, (0, barh))
    return out


def round_shot(shot, radius=12):
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shot.width - 1, shot.height - 1), radius=radius, fill=255)
    out = shot.copy()
    out.putalpha(mask)
    return out


# ------------------------------ scenes ------------------------------

LOCKUP = None
TRANSITION_MASKS = []
SHAKE_HITS = []


def init_textures():
    global LOCKUP, TRANSITION_MASKS
    icon = resized_sprite(str(MARK), 300)
    f_sz = 210
    blood = text_sprite("blood", MONO, f_sz, WHITE, index=1)
    tty = text_sprite("tty", MONO, f_sz, WHITE, index=1)
    cur = text_sprite("_", MONO, f_sz, RED, index=1)
    LOCKUP = (icon, blood, tty, cur)
    masks = []
    steps = 12
    for i in range(steps):
        p = i / (steps - 1)
        small = Image.new("L", (W // 4, H // 4), 0)
        dsm = ImageDraw.Draw(small)
        x_edge = -int(0.4 * W / 4) + int(p * 1.8 * W / 4)
        slant = int(0.42 * H / 4)
        dsm.polygon([(0, 0), (x_edge + slant, 0), (x_edge - slant, H // 4), (0, H // 4)], fill=255)
        mask = small.resize((W, H), Image.BILINEAR)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dov = ImageDraw.Draw(ov)
        xe = -int(0.4 * W) + int(p * 1.8 * W)
        sl = int(0.42 * H)
        fade = 1.0 - 0.55 * p
        dov.polygon([(xe + sl - 46, 0), (xe + sl + 10, 0), (xe - sl + 10, H), (xe - sl - 46, H)],
                    fill=(247, 32, 58, int(225 * fade)))
        masks.append((mask, ov))
    TRANSITION_MASKS = masks


def build_shake_hits():
    global SHAKE_HITS
    hits = [(0.50, 30.0), (1.60, 16.0), (5.0, 16.0), (8.4, 16.0), (11.8, 16.0), (15.2, 16.0),
            (18.6, 18.0), (22.4, 16.0), (24.6, 20.0)]
    for s in (1.6, 5.0, 8.4, 11.8, 15.2):
        hits.append((s + 0.95, 20.0))
    for i in range(4):
        hits.append((18.6 + i * 0.95, 12.0))
    SHAKE_HITS = hits


def shake_amp(t):
    amp = 0.0
    for ht, a in SHAKE_HITS:
        if t >= ht:
            amp += a * math.exp(-(t - ht) * 14.0)
    return min(26.0, amp)


def scene_ident(lt):
    im = base_dynamic(lt, glow=0.5)
    typed = "bloodtty"[: max(0, min(8, int(lt / 0.045)))]
    prompt = text_sprite("$ ", MONO, 58, RED)
    typed_sp = text_sprite(typed, MONO, 58, WHITE)
    px = (W - (prompt.width + typed_sp.width + 24)) // 2
    if lt < 0.52:
        blit(im, prompt, px, 510)
        blit(im, typed_sp, px + prompt.width, 510)
        if int(lt * 6) % 2 == 0:
            blit(im, Image.new("RGBA", (16, 54), RED), px + prompt.width + typed_sp.width + 6, 522)
    if lt >= 0.5:
        icon, blood, tty, cur = LOCKUP
        p = ease_out_back((lt - 0.5) / 0.26, 1.7)
        scale = 2.6 - 1.6 * p
        row_w = icon.width + 26 + blood.width + tty.width + cur.width - 16
        x0 = (W - row_w) // 2
        y0 = 300
        if lt < 0.78:
            ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            rd = ImageDraw.Draw(ring)
            rr = 160 + 520 * smooth((lt - 0.5) / 0.24)
            rd.ellipse((W / 2 - rr, 480 - rr * 0.55, W / 2 + rr, 480 + rr * 0.55),
                       outline=(247, 32, 58, int(170 * (1 - (lt - 0.5) / 0.28))), width=12)
            im = Image.alpha_composite(im, ring)
        blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=clamp01((lt - 0.5) / 0.06), scale=scale, angle=lerp(-8, 0, p))
        tp = ease_out((lt - 0.58) / 0.22)
        tx = x0 + icon.width + 8 + 220 * (1 - tp)
        blit(im, blood, tx, y0 + 66)
        blit(im, tty, tx + blood.width - 4, y0 + 66)
        blit(im, cur, tx + blood.width + tty.width - 8, y0 + 66, alpha=0.4 + 0.6 * (int(lt * 7) % 2))
        tagp = ease_out((lt - 0.8) / 0.25)
        if tagp > 0:
            tag = text_sprite("A NATIVE TERMINAL FOR MACOS", MONO, 27, (190, 184, 174, 240), 2.6)
            blit(im, tag, (W - tag.width) // 2 - 120 * (1 - tagp), 752)
    if 0.5 <= lt < 0.72:
        fl = Image.new("RGBA", (W, H), (255, 255, 255, int(120 * (1 - (lt - 0.5) / 0.22))))
        im = Image.alpha_composite(im, fl)
    return zoom_crop(im, 1.02 + 0.03 * smooth(lt / 1.6), W / 2, H / 2)


# metric data
METRICS = {
    "size": dict(
        title="APP SIZE", ghost="SIZE", method="on-disk app bundle · MB", unit="MB", decimals=1,
        rows=[("Bloodtty", 18.6, "18.6 MB"), ("Alacritty 0.17.0", 14.7, "14.7 MB"),
              ("Ghostty 1.4.0", 70.6, "70.6 MB"), ("kitty 0.51.1", 258.8, "258.8 MB")],
        max_val=258.8, callout="3.8× SMALLER THAN GHOSTTY", sub=["18.6 MB vs 70.6 MB", "one native app bundle"], layout="h"),
    "cli": dict(
        title="CLI STARTUP", ghost="CLI", method="warm --version p50 · n=30 · milliseconds", unit="ms", decimals=1,
        rows=[("Bloodtty", 1.994, "2.0 ms"), ("Alacritty 0.17.0", 3.608, "3.6 ms"),
              ("kitty 0.51.1", 4.03, "4.0 ms"), ("Ghostty 1.4.0", 8.402, "8.4 ms")],
        max_val=8.402, callout="4.2× FASTER THAN GHOSTTY", sub=["1.8× faster than Alacritty", "2.0× faster than kitty"], layout="h"),
    "launch": dict(
        title="APP LAUNCH", ghost="LAUNCH", method="launch to command marker p50 · n=5 · milliseconds", unit="ms", decimals=0,
        rows=[("Bloodtty", 200.084, "200 ms"), ("Ghostty 1.4.0", 306.572, "307 ms"),
              ("Alacritty 0.17.0", 367.543, "368 ms"), ("kitty 0.51.1", 616.655, "617 ms")],
        max_val=616.655, callout="1.5× FASTER THAN GHOSTTY", sub=["1.8× faster than Alacritty", "3.1× faster than kitty"], layout="v"),
    "tab": dict(
        title="LOADED NEW TAB", ghost="TAB", method="zsh + git status + ls · p50 · n=15 · milliseconds", unit="ms", decimals=0,
        rows=[("Bloodtty", 100.99, "101 ms"), ("Ghostty 1.4.0", 150.9, "151 ms"), ("Alacritty 0.17.0", 164.72, "165 ms")],
        max_val=164.72, callout="1.5× FASTER THAN GHOSTTY", sub=["101 ms to a running shell + real command", "Alacritty has no tabs: new window, same load"], layout="h"),
    "memory": dict(
        title="IDLE MEMORY", ghost="RAM", method="RSS after 1 s p50 · n=3 · MiB", unit="MiB", decimals=0,
        rows=[("Bloodtty", 73.36, "73 MiB"), ("Alacritty 0.17.0", 97.06, "97 MiB"),
              ("Ghostty 1.4.0", 116.12, "116 MiB"), ("kitty 0.51.1", 126.84, "127 MiB")],
        max_val=126.84, callout="1.6× LESS MEMORY THAN GHOSTTY", sub=["1.3× less than Alacritty", "1.7× less than kitty"], layout="h"),
}

FOOT = "same host · Apple M5 · macOS 27.2.1 · release builds · p50"


def draw_hbars(im, lt, cfg, start=0.14):
    area_x, area_w = 520, 1000
    rows = cfg["rows"]
    top = 336
    gap = 116 if len(rows) == 4 else 142
    max_val = cfg["max_val"]
    dec = cfg["decimals"]
    for i, (name, val, disp) in enumerate(rows):
        is_bt = name == "Bloodtty"
        p = ease_out((lt - start - i * 0.065) / 0.62)
        if p <= 0:
            continue
        y = top + i * gap
        la = clamp01((lt - 0.04 - i * 0.04) / 0.16)
        if is_bt:
            hl = Image.new("RGBA", (W - 150, 86), (247, 32, 58, 22))
            blit(im, hl, 74, y - 12, alpha=la)
            ImageDraw.Draw(im).rectangle((74, y - 12, 80, y + 74), fill=(247, 32, 58, int(255 * la)))
        blit(im, text_sprite(name.upper(), MONO, 32, RED if is_bt else (190, 184, 174, 255), 1.3), 100, y + 16, alpha=la)
        bw = area_w * (val / max_val)
        # shadow/ghost trail
        if cfg["layout"] == "h" and cfg["title"] == "CLI STARTUP":
            for k in range(3):
                bar(im, area_x - 24 * (k + 1), y + 4 + k * 16, max(1, bw * p), 6, (247, 32, 58, 50 - k * 12), 1.0)
        bar(im, area_x, y, bw, 64, (76, 73, 68, 230) if not is_bt else RED, p)
        if cfg["title"] == "IDLE MEMORY":
            # memory cell ticks
            d = ImageDraw.Draw(im)
            for sx in range(area_x, area_x + int(bw * p), 48):
                d.line((sx, y + 6, sx, y + 58), fill=(0, 0, 0, 32), width=2)
        if cfg["title"] == "APP SIZE":
            # top highlight
            bar(im, area_x, y + 4, max(1, bw * p), 5, (255, 255, 255, 60), 1.0)
        shown = f"{val * p:.{dec}f} {cfg['unit']}" if dec > 0 else f"{int(round(val * p))} {cfg['unit']}"
        vs = text_sprite(shown, MONO, 36, WHITE if is_bt else (166, 160, 151, 255))
        blit(im, vs, 1560, y + 12, alpha=la)
        if p > 0.94:
            # impact sparks at bar end
            sp_t = (lt - start - i * 0.065 - 0.62)
            if 0 <= sp_t < 0.25:
                rnd = random.Random(i * 31 + 7)
                d = ImageDraw.Draw(im)
                ex = area_x + bw * p
                for _ in range(10):
                    ang = rnd.uniform(-1.0, 1.0)
                    ln = rnd.uniform(10, 46) * (1 - sp_t / 0.25)
                    d.line((ex, y + 32, ex + math.cos(ang) * ln, y + 32 + math.sin(ang) * ln),
                           fill=(247, 32, 58, int(220 * (1 - sp_t / 0.25))), width=2)


def draw_vbars(im, lt, cfg, start=0.14):
    rows = cfg["rows"]
    max_val = cfg["max_val"]
    dec = cfg["decimals"]
    base_y = 760
    max_h = 430
    xs = [250, 650, 1050, 1450]
    bw = 210
    for i, (name, val, disp) in enumerate(rows):
        is_bt = name == "Bloodtty"
        p = ease_out((lt - start - i * 0.065) / 0.62)
        if p <= 0:
            continue
        x = xs[i]
        bh = max_h * (val / max_val) * p
        la = clamp01((lt - 0.04 - i * 0.04) / 0.16)
        # platform line
        bar(im, 130, base_y + 6, 1660, 3, (255, 255, 255, 40), la)
        bar(im, x, base_y - bh, bw, bh, RED if is_bt else (76, 73, 68, 235), 1.0)
        if is_bt:
            bar(im, x, base_y - bh, bw, 8, (255, 255, 255, 1), 1.0)
        val_s = text_sprite(f"{val * p:.0f} ms", MONO, 34, WHITE if is_bt else (170, 164, 155, 255))
        blit(im, val_s, x + (bw - val_s.width) / 2, base_y - bh - 58, alpha=la)
        nm_s = text_sprite(name.upper(), MONO, 24, RED if is_bt else (180, 174, 165, 255), 0.8)
        blit(im, nm_s, x + (bw - nm_s.width) / 2, base_y + 24, alpha=la)


def metric_scene(lt, cfg, start):
    im = base_dynamic(lt + start, glow=0.24)
    # giant moving ghost word behind
    ghost = text_sprite(cfg["ghost"], IMPACT, 560, (255, 255, 255, 12))
    gx = int(-220 + (lt * 140) % 500)
    blit(im, ghost, gx, 290, alpha=0.8)

    hp = ease_out_back((lt - 0.02) / 0.24, 1.4)
    head = fit_text(cfg["title"], IMPACT, 1460, 150, RED if cfg["title"] not in ("APP LAUNCH",) else WHITE, start=190)
    hx = 94 - 260 * (1 - clamp01((lt - 0.02) / 0.26))
    hy = 64 + 14 * math.sin(lt * 46) * max(0.0, 1 - lt / 0.35)
    blit(im, head, hx, hy, alpha=clamp01(lt / 0.1))
    label(im, cfg["method"].upper(), 102, 224, (120, 115, 107, 240), 20, 1.25, smooth((lt - 0.05) / 0.2))

    if cfg["layout"] == "v":
        draw_vbars(im, lt, cfg)
    else:
        draw_hbars(im, lt, cfg)

    cp = ease_out((lt - 0.94) / 0.3)
    ca = smooth((lt - 0.94) / 0.22)
    if ca > 0:
        # punch-in scale + red shimmer flash at callout hit
        scale = 1.28 - 0.28 * cp
        co = fit_text(cfg["callout"], IMPACT, 1640, 160, WHITE, start=180)
        cx = 88
        cy = 790
        # red underline block slam
        lw = int(760 * ease_out((lt - 1.02) / 0.35))
        bar(im, 94, cy + 146, lw, 10, RED, 1.0)
        blit_center(im, co, cx + co.width * scale / 2, cy + 74 * scale - (0 if scale == 1 else 0), alpha=ca, scale=scale)
        for j, line in enumerate(cfg["sub"]):
            if lt > 1.06 + j * 0.1:
                s = text_sprite(line, MONO, 25, (166, 160, 151, 235), 1.2)
                blit(im, s, 98, 968 + j * 31, alpha=smooth((lt - 1.06 - j * 0.1) / 0.2))
    label(im, FOOT.upper(), 98, 1036, (92, 89, 84, 235), 18, 1.2, smooth((lt - 0.4) / 0.3))
    # camera punch around callout hit
    hit = max(0.0, 1 - abs(lt - 0.98) / 0.35)
    z = 1.012 + 0.035 * smooth(lt / 3.4) + 0.035 * hit
    return zoom_crop(im, z, W / 2 + 18 * math.sin(lt * 0.8), H / 2 - 12 * smooth(lt / 3.4))


def scene_size(lt):
    return metric_scene(lt, METRICS["size"], 1.6)


def scene_cli(lt):
    return metric_scene(lt, METRICS["cli"], 5.0)


def scene_launch(lt):
    return metric_scene(lt, METRICS["launch"], 8.4)


def scene_tab(lt):
    return metric_scene(lt, METRICS["tab"], 11.8)


def scene_memory(lt):
    return metric_scene(lt, METRICS["memory"], 15.2)


FEATURE_CLIPS = [
    ("350", "THEMES", "live switch · light + dark", "settings.png", "⌘T · ⌘D · ⌘⇧P"),
    ("TABS. SPLITS.", "PALETTE.", "keyboard-first", "splits.png", "⌘⇧P palette"),
    ("191", "OPTIONS · 86 ACTIONS", "validated · live reload", "settings.png", "TOML · hot reload"),
    ("KITTY · OSC 8", "SYNC OUTPUT", "truecolor · ssh · shells", "demo.png", "zsh · fish · nu · elvish"),
]


def scene_features(lt):
    idx = min(3, int(lt / 0.95))
    sub = lt - idx * 0.95
    title_a, title_b, tag, shot_name, _ = FEATURE_CLIPS[idx]
    im = base_dynamic(lt + 18.6, tint=RED if idx % 2 == 0 else (255, 255, 255), glow=0.3)
    # big sliding text slabs
    if idx % 2 == 0:
        bgfill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(bgfill)
        d.polygon([(0, 0), (W, 0), (W, 180), (0, 250)], fill=(247, 32, 58, 225))
        im = Image.alpha_composite(im, bgfill)
    # screenshot kinetic plane
    shot = window_chrome(round_shot(screenshot(str(SCREENS / shot_name), 1080, border=WHITE if idx % 2 else RED, bw=2)), "bloodtty", tag)
    zoom = 1.0 + 0.32 * ease_out(sub / 0.95)
    px = W / 2 + (1 if idx % 2 == 0 else -1) * (220 - 120 * ease_out(sub / 0.95))
    py = 540 + (idx - 1.5) * 38
    ang = (-4.5 if idx % 2 == 0 else 4.5) * (1 - 0.5 * ease_out(sub / 0.95))
    blit_center(im, shot, px, py, alpha=clamp01(sub / 0.07), scale=0.92 * zoom, angle=ang)
    # giant kinetic titles slam
    tp = ease_out(sub / 0.16)
    a = fit_text(title_a, IMPACT, 1480, 170, WHITE if idx % 2 == 0 else RED, start=190)
    b = fit_text(title_b, IMPACT, 1480, 170, WHITE, start=190)
    offx = (-180 if idx % 2 == 0 else 180) * (1 - tp)
    yy = 78 if idx % 2 == 0 else 810
    blit(im, a, 88 + offx, yy, alpha=clamp01(sub / 0.08))
    blit(im, b, 92 - offx, yy + 152, alpha=clamp01(sub / 0.08))
    # small tag strip
    tag_sp = text_sprite(tag.upper(), MONO, 23, (12, 12, 15, 240), 1.4)
    if idx % 2 == 0:
        blit(im, tag_sp, 98, 870)
    else:
        blit(im, text_sprite(tag.upper(), MONO, 23, (190, 184, 174, 235), 1.4), 98, 700)
    # glitch at sub clip boundary
    if sub < 0.06:
        rnd = random.Random(idx * 13 + 4)
        out = im.copy()
        for _ in range(12):
            y0 = rnd.randrange(0, H - 80)
            h = rnd.randrange(14, 90)
            dx = rnd.randrange(-60, 61)
            out.paste(im.crop((0, y0, W, y0 + h)), (dx, y0))
        im = out
        fl = Image.new("RGBA", (W, H), (247, 32, 58, int(70 * (1 - sub / 0.06))))
        im = Image.alpha_composite(im, fl)
    return zoom_crop(im, 1.015 + 0.05 * ease_out(sub / 0.95), W / 2 + (1 if idx % 2 else -1) * 40, H / 2)


def scene_code(lt):
    im = base_dynamic(lt + 22.4, glow=0.2)
    # sliding code cards from opposite edges with overshoot
    cw, ch = 760, 600
    left = Image.new("RGBA", (cw, ch), (11, 11, 14, 248))
    right = Image.new("RGBA", (cw, ch), (11, 11, 14, 248))
    for c, title in ((left, "automation.applescript"), (right, "minimal.c")):
        d = ImageDraw.Draw(c)
        d.rectangle((0, 0, cw - 1, ch - 1), outline=(190, 184, 174, 255), width=2)
        d.rectangle((0, 0, cw - 1, 44), fill=RED)
        d.text((22, 11), title, font=font(MONO, 20), fill=INK)
        d.rectangle((1, 45, cw - 2, ch - 2), fill=(11, 11, 14, 248))
    dl, dr = ImageDraw.Draw(left), ImageDraw.Draw(right)
    f = font(MONO, 22)
    as_lines = ['tell application "Bloodtty"', '  activate', '  new window', '  new tab',
                '  send text "git status" & return', '  set title "dev"', 'end tell']
    c_lines = ['uint64_t t = bt_terminal_new(80, 25);', 'bt_terminal_feed(t, bytes, len);',
               'bt_terminal_snapshot_text(t, screen,', '    sizeof screen);',
               'bt_terminal_set_theme(t, 2);', 'bt_terminal_resize(t, 120, 40);',
               'bt_terminal_free(t);']
    for lines, d, delay, step in ((as_lines, dl, 0.08, 52), (c_lines, dr, 0.16, 56)):
        n = int(max(0, lt - delay) * 105)
        consumed = 0
        for i, line in enumerate(lines):
            vis = max(0, min(len(line), n - consumed))
            if vis > 0:
                col = (255, 92, 108, 255) if any(k in line for k in ('tell', 'send', 'set', 'activate', 'new', 'bt_terminal', 'uint64_t')) else WHITE
                d.text((26, 72 + i * step), line[:vis], font=f, fill=col)
            consumed += len(line) + 1
    lp = ease_out(lt / 0.36)
    blit(im, left, lerp(-840, 90, lp), 250 + math.sin(lt * 3) * 6, alpha=clamp01(lt / 0.12))
    blit(im, right, lerp(2000, 1070, lp), 220 - math.sin(lt * 3) * 6, alpha=clamp01(lt / 0.12))
    t1 = fit_text("SCRIPT IT.", IMPACT, 820, 145, RED, start=190)
    t2 = fit_text("EMBED IT.", IMPACT, 820, 145, WHITE, start=190)
    blit(im, t1, 88 - 130 * (1 - lp), 64)
    blit(im, t2, 1040 + 130 * (1 - lp), 884)
    label(im, "APPLESCRIPT · CLI · SHORTCUTS", 96, 1010, (160, 155, 146, 235), 22, 1.4, smooth((lt - 0.35) / 0.2))
    label(im, "C ABI · 1.1 MB DYLIB · C HEADER", 1104, 182, (160, 155, 146, 235), 22, 1.4, smooth((lt - 0.4) / 0.2))
    # quick zoom punch
    return zoom_crop(im, 1.02 + 0.04 * ease_out(lt / 2.2), W / 2 + 30 * math.sin(lt * 1.5), H / 2)


def scene_final(lt):
    im = base_dynamic(lt + 24.6, glow=0.48)
    rnd = random.Random(1337)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(140):
        x = (rnd.random() * W + lt * (30 + rnd.random() * 90)) % W
        y = (rnd.random() * H + math.sin(lt * 1.4 + rnd.random() * 6) * 28) % H
        r = rnd.choice([1, 1, 2, 2, 3])
        d.rectangle((x, y, x + r, y + r), fill=(247, 32, 58, rnd.randint(60, 170)))
    im = Image.alpha_composite(im, ov)
    icon, blood, tty, cur = LOCKUP
    p = ease_out_back(lt / 0.28, 1.4)
    breath = 1.0 + 0.008 * math.sin(lt * 2.2)
    row_w = icon.width + 26 + blood.width + tty.width + cur.width - 16
    x0 = (W - row_w) // 2
    y0 = 270
    scale = (0.88 + 0.12 * p) * breath
    blit_center(im, icon, x0 + icon.width / 2, y0 + icon.height / 2, alpha=clamp01(lt / 0.1), scale=scale)
    tx = x0 + icon.width + 12
    blit(im, blood, tx, y0 + 62)
    blit(im, tty, tx + blood.width - 4, y0 + 62)
    blit(im, cur, tx + blood.width + tty.width - 8, y0 + 62, alpha=0.35 + 0.65 * (int(lt * 4) % 2))
    if lt > 0.3:
        tag = text_sprite("A native terminal for macOS.", MONO, 36, (198, 192, 182, 245), 0.4)
        blit(im, tag, (W - tag.width) // 2, 670, alpha=smooth((lt - 0.3) / 0.22))
    # typed install command in terminal strip
    cmd = "brew install --cask zaghloulme/tap/bloodtty"
    typed = cmd[: max(0, min(len(cmd), int((lt - 0.55) / 0.032)))]
    if lt > 0.45:
        strip = Image.new("RGBA", (1080, 74), (11, 11, 14, 240))
        sd = ImageDraw.Draw(strip)
        sd.rectangle((0, 0, 1079, 73), outline=(180, 174, 164, 200), width=2)
        sd.text((24, 20), "$", font=font(MONO, 28), fill=RED)
        sd.text((54, 20), typed, font=font(MONO, 28), fill=WHITE)
        if int(lt * 6) % 2 == 0:
            cx = 54 + int(font(MONO, 28).getlength(typed)) + 4
            sd.rectangle((cx, 22, cx + 14, 56), fill=RED)
        blit_center(im, strip, W / 2, 790, alpha=smooth((lt - 0.45) / 0.18))
    if lt > 0.95:
        url = text_sprite("bloodtty.org  ·  github.com/zaghloulme/bloodtty", MONO, 28, RED, 0.8)
        blit(im, url, (W - url.width) // 2, 884, alpha=smooth((lt - 0.95) / 0.25))
    if lt > 1.25:
        foot = text_sprite("Benchmarks: same-host Apple M5 release builds · Ghostty 1.4.0 · Alacritty 0.17.0 · kitty 0.51.1 · p50; results vary by machine.", MONO, 17, (92, 89, 84, 225), 0.2)
        blit(im, foot, (W - foot.width) // 2, 1024, alpha=smooth((lt - 1.25) / 0.25))
    if lt < 0.3:
        fl = Image.new("RGBA", (W, H), (247, 32, 58, int(55 * (1 - lt / 0.3))))
        im = Image.alpha_composite(im, fl)
    return zoom_crop(im, 1.0 + 0.04 * smooth(lt / 3.4), W / 2, H / 2)


SEGMENTS = [
    (0.0, 1.6, "ident"),
    (1.6, 5.0, "size"),
    (5.0, 8.4, "cli"),
    (8.4, 11.8, "launch"),
    (11.8, 15.2, "tab"),
    (15.2, 18.6, "memory"),
    (18.6, 22.4, "features"),
    (22.4, 24.6, "code"),
    (24.6, 28.0, "final"),
]


def scene_for_time(t):
    for idx, (a, b, name) in enumerate(SEGMENTS):
        if a <= t < b:
            return name, t - a, (SEGMENTS[idx - 1] if idx > 0 else None)
    name, a, b = SEGMENTS[-1]
    return name, t - a, None


def render_scene(name, lt, t):
    return globals()["scene_" + name](lt)


def rgb_split(im, shift):
    r, g, b = im.convert("RGB").split()
    r = ImageChops.offset(r, shift, 0)
    b = ImageChops.offset(b, -shift, 0)
    return Image.merge("RGB", (r, g, b))


def render_frame(t, frame_idx=0):
    name, lt, prev = scene_for_time(t)
    im = render_scene(name, lt, t)
    if prev is not None and lt < 0.16 and TRANSITION_MASKS:
        pa, pb, pname = prev
        prev_im = render_scene(pname, pb - pa, t)
        idx = min(len(TRANSITION_MASKS) - 1, int((lt / 0.16) * (len(TRANSITION_MASKS) - 1)))
        mask, edge = TRANSITION_MASKS[idx]
        im = Image.composite(im, prev_im, mask)
        im = Image.alpha_composite(im, edge)
        im = zoom_crop(im, 1.075 - 0.075 * ease_out(lt / 0.16))
        if lt < 0.10:
            rnd = random.Random(frame_idx * 19 + 3)
            out = im.copy()
            for _ in range(11):
                y0 = rnd.randrange(0, H - 90)
                h = rnd.randrange(12, 86)
                dx = rnd.randrange(-56, 57)
                out.paste(im.crop((0, y0, W, y0 + h)), (dx, y0))
            im = out
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (247, 32, 58, 45 if lt < 0.05 else 18)))
    else:
        for a, b, sname in SEGMENTS:
            if sname == name and b < DUR:
                remain = b - t
                if 0 <= remain < 0.1:
                    z = 1.0 + 0.045 * (1 - remain / 0.1)
                    im = zoom_crop(im, z)
                    if remain < 0.05:
                        im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(50 * (1 - remain / 0.05)))))
                break
    # global shake + punch
    amp = shake_amp(t)
    if amp > 0.3:
        dx = math.sin(t * 187.0) * amp
        dy = math.cos(t * 143.0) * amp
        im = zoom_crop(im, 1.055, W / 2 + dx, H / 2 + dy)
    else:
        im = zoom_crop(im, 1.008, W / 2 + math.sin(t * 1.9) * 2.0, H / 2 + math.cos(t * 1.4) * 1.4)
    rgb = im.convert("RGB")
    # chromatic split on hard cuts / callout hits
    split = 0
    for ht, a in SHAKE_HITS:
        if 0 <= t - ht < 0.09:
            split = max(split, int(3 + a * 0.5))
    if split > 0:
        rgb = rgb_split(rgb, split)
    # subtle scanlines/grain
    sl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(sl)
    for yy in range(2, H, 4):
        d.line((0, yy, W, yy), fill=(0, 0, 0, 11))
    rgb = Image.alpha_composite(rgb.convert("RGBA"), sl).convert("RGB")
    if t > DUR - 0.45:
        k = clamp01((t - (DUR - 0.45)) / 0.45)
        ink = Image.new("RGB", (W, H), (6, 6, 7))
        rgb = Image.blend(rgb, ink, smooth(k))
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

    def pad(notes, length=3.4, amp=0.18):
        n = int(length * SR); out = [0.0] * n
        for i in range(n):
            t = i / SR; x = i / n; env = min(1.0, i / (0.25 * SR)) * (1.0 - smooth((x - 0.75) / 0.25))
            s = sum(math.sin(2 * math.pi * midi(note) * t) + 0.2 * math.sin(2 * math.pi * midi(note) * 2 * t) for note in notes)
            out[i] = s / max(1, len(notes)) * env * amp
        return out

    K, C, H, H2 = kick(), clap(), hat(), hat(0.045, 34.0)
    # intro riser + ident impact
    add(bass(38, 1.2, 3.0), 0.0, 0.4)
    add(whoosh(1.42, True), 0.02, 0.28)
    add(impact(1.8), 0.5, 0.55)
    # driving groove 1.6-24.6 (2s bars)
    roots = [38, 38, 34, 36]
    chords = [[62, 65, 69], [62, 65, 69], [58, 62, 65], [60, 64, 67]]
    b = 0
    bar_t = 1.6
    while bar_t < 24.4:
        deg = b % 4
        root = roots[deg]
        for k in range(4):
            add(K, bar_t + k * 0.5, 0.64 if k in (0, 2) else 0.52)
        add(C, bar_t + 0.5, 0.34); add(C, bar_t + 1.5, 0.36)
        for k in range(8):
            add(H if k % 2 == 1 else H2, bar_t + k * 0.25, 0.17 if k % 2 == 1 else 0.07)
        add(bass(root, 0.34, 6.0), bar_t, 0.44); add(bass(root, 0.24, 7.0), bar_t + 0.5, 0.34)
        add(bass(root + 12, 0.22, 8.0), bar_t + 0.75, 0.25); add(bass(root, 0.32, 6.0), bar_t + 1.0, 0.38)
        add(bass(root + 7, 0.24, 7.0), bar_t + 1.5, 0.32); add(bass(root, 0.24, 7.0), bar_t + 1.75, 0.24)
        if b >= 1:
            arp = chords[deg]
            for k, note in enumerate([arp[0], arp[1], arp[2], arp[1], arp[0], arp[2], arp[1], arp[2]]):
                if k in (0, 3, 6):
                    add(pluck(note + 12, 0.18, 11.0, 0.5), bar_t + k * 0.25, 0.12)
        bar_t += 2.0; b += 1
    # impact hits aligned with cuts and callouts
    for ts, amp in [(1.6, 0.46), (5.0, 0.35), (8.4, 0.35), (11.8, 0.35), (15.2, 0.35), (18.6, 0.42),
                    (22.4, 0.36), (24.6, 0.55)]:
        add(impact(1.7), ts, amp); add(whoosh(0.34, True), ts - 0.3, 0.14)
    for ts in [2.55, 5.95, 9.35, 12.75, 16.15]:
        add(impact(1.2), ts, 0.36); add(tick(1700, 0.035), ts, 0.2)
    for i in range(4):
        ts = 18.6 + i * 0.95
        add(whoosh(0.28, True), ts - 0.24, 0.18); add(tick(1500 + i * 120, 0.03), ts, 0.2)
    for i in range(8):
        add(tick(1950 + (i % 3) * 120, 0.02), 24.95 + i * 0.035, 0.05)
    add(pad([50, 57, 62, 65, 69], 3.4, 0.2), 24.6, 0.9)
    add(pad([38, 50, 57], 3.4, 0.2), 24.6, 0.7)
    add(whoosh(0.6, True), 24.0, 0.16)
    fade_start = int((DUR - 0.9) * SR)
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
    init_textures()
    build_shake_hits()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    if args.stills:
        sd = work / "stills"; sd.mkdir(exist_ok=True)
        times = [0.45, 0.9, 1.4, 2.2, 2.8, 3.8, 5.5, 6.3, 7.6, 8.9, 9.7, 10.9, 12.3, 13.1, 14.5, 15.7, 16.5, 17.8, 19.0, 19.9, 20.8, 21.8, 22.8, 23.6, 24.9, 26.2, 27.2]
        thumbs = []
        for i, t in enumerate(times):
            im = render_frame(t, int(t * FPS))
            im.save(sd / f"still-{i:02d}-{t:05.1f}.jpg", quality=92)
            th = im.resize((480, 270), Image.LANCZOS)
            canvas = Image.new("RGB", (480, 296), (20, 20, 20)); canvas.paste(th, (0, 0))
            ImageDraw.Draw(canvas).text((8, 273), f"{t:.1f}s", fill=(240, 240, 240)); thumbs.append(canvas)
        cols = 4; rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 480, rows * 296), (24, 24, 24))
        for i, th in enumerate(thumbs): sheet.paste(th, ((i % cols) * 480, (i // cols) * 296))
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
        render_frame(26.1, int(26.1 * FPS)).save(args.poster)
        print("poster", args.poster)


if __name__ == "__main__":
    main()
