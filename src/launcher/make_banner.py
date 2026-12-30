"""Draws the project's banner (docs/img/banner.png, 2560 x 800) and the link picture (docs/img/social.png, 1280 x 640) from the launcher's own
pictures (art\\, make_art.py) and two fonts of Windows. Nothing is read from the game.

usage: python make_banner.py <out folder>        needs numpy and Pillow
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, "art"); FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
RUST, INK, BLUE = np.array([176, 74, 16.0]), np.array([14, 14, 15.0]), np.array([70, 150, 255.0])


def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def gaussian_filter(m, r):
    """blur of a 0..1 plane (three boxes, close enough to a Gaussian)"""
    if r < 0.3: return m
    n = max(1, round((np.sqrt(4 * r * r + 1) - 1) / 2)); out = np.asarray(m, np.float32)
    for ax in (0, 1):
        for _ in range(3):
            q = np.pad(out, [(n + 1, n) if i == ax else (0, 0) for i in (0, 1)], mode="edge"); c = np.cumsum(q, axis=ax, dtype=np.float64); L = out.shape[ax]; w = 2 * n + 1
            out = ((c[w:w + L] - c[:L]) if ax == 0 else (c[:, w:w + L] - c[:, :L])).astype(np.float32) / w
    return out


def noise(h, w, cell, seed, octaves=4, gain=0.5, cy=None):
    """fractal noise, 0..1, about cell pixels across (cy down)"""
    g = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); a = 1.0; t = 0.0
    for o in range(octaves):
        cx_, cy_ = max(cell / 2 ** o, 1.0), max((cy or cell) / 2 ** o, 1.0); gw, gh = int(w / cx_) + 3, int(h / cy_) + 3
        i = Image.fromarray(g.random((gh, gw), np.float32)); i = i.transform((w, h), Image.AFFINE, (1 / cx_, 0, 1, 0, 1 / cy_, 1), Image.BICUBIC); out += np.asarray(i) * a; t += a; a *= gain
    return np.clip(out / t, 0, 1)


def bend(m, dx, dy):
    """m read at x + dx, y + dy"""
    h, w = m.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); x, y = np.clip(xx + dx, 0, w - 1.001), np.clip(yy + dy, 0, h - 1.001); xi, yi = x.astype(np.int32), y.astype(np.int32); fx, fy = x - xi, y - yi
    return (m[yi, xi] * (1 - fx) + m[yi, xi + 1] * fx) * (1 - fy) + (m[yi + 1, xi] * (1 - fx) + m[yi + 1, xi + 1] * fx) * fy


def art(name, size=None, mode="RGBA"):
    i = Image.open(os.path.join(ART, name + ".png")).convert(mode)
    return i.resize(size, Image.LANCZOS) if size else i


def over(k, pic, x, y, a=1.0):
    """pic (RGBA) on k (float RGB) at x, y; what falls outside is cut"""
    p = np.asarray(pic, np.float32); H, W = k.shape[:2]; h, w = p.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return
    p = p[y0 - y:y1 - y, x0 - x:x1 - x]; m = p[..., 3:] / 255 * a; k[y0:y1, x0:x1] = k[y0:y1, x0:x1] * (1 - m) + p[..., :3] * m


def light(k, pic, x, y, a=1.0):
    """the same, added: lightning"""
    p = np.asarray(pic, np.float32); H, W = k.shape[:2]; h, w = p.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return
    p = p[y0 - y:y1 - y, x0 - x:x1 - x]; m = p[..., 3:] / 255 * a; k[y0:y1, x0:x1] = 255 - (255 - k[y0:y1, x0:x1]) * (1 - p[..., :3] / 255 * m)


def word(shape, text, font, px, x, y, gap=0.0, bold=0.0):
    """coverage 0..1 of a line of letters, its left edge at x and its baseline at y; returns it and the right edge"""
    f = ImageFont.truetype(os.path.join(FONTS, font), px); m = Image.new("L", (shape[1], shape[0]), 0); d = ImageDraw.Draw(m)
    b = round(bold * px)
    for c in text: d.text((x + b, y), c, 255, font=f, anchor="ls", stroke_width=b, stroke_fill=255); x += f.getlength(c) + gap * px + 2 * b
    return np.asarray(m, np.float32) / 255, x - gap * px


def worn(m, seed, wear=0.5, wob=3.0):
    """letters as if printed with too little ink: a rough edge, scratches along the stroke, specks"""
    h, w = m.shape
    dx, dy = (noise(h, w, 16, seed, 3) - 0.5) * wob * 4, (noise(h, w, 16, seed + 1, 3) - 0.5) * wob * 4; m = bend(m, dx, dy)
    e = gaussian_filter(m, 2.2) + (noise(h, w, 9, seed + 2, 3) - 0.5) * 0.42; m = smooth(0.42, 0.58, e)
    # ink missing: strokes of a dry brush, a little slanted, only where the patch is thin; and pin holes
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); dry = bend(noise(h, w, 420, seed + 3, 5, 0.62, cy=11), np.zeros_like(xx), (xx - w / 2) * 0.05)
    big = noise(h, w, 260, seed + 5, 4); pin = noise(h, w, 7, seed + 4, 2)
    hole = np.maximum(smooth(0.60, 0.66, dry) * smooth(0.62 - 0.14 * wear, 0.74 - 0.14 * wear, big), smooth(0.86 - 0.05 * wear, 0.90 - 0.05 * wear, pin) * 0.9)
    return m * (1 - hole * 0.95)


def ink(k, m, col, a=1.0): k[:] = k * (1 - (m * a)[..., None]) + np.asarray(col, np.float32) * (m * a)[..., None]


def bands(k, top, bot, seed):
    """black above and below with a torn, inky edge"""
    H, W = k.shape[:2]; x = np.arange(W)[None]; y = np.arange(H, dtype=np.float32)[:, None]
    for edge, s, up in ((top, seed, 1), (bot, seed + 7, 0)):
        n = (noise(1, W, 60, s, 5) - 0.5) * 34 + (noise(1, W, 7, s + 1, 3) - 0.5) * 9
        d = (edge + n - y) if up else (y - edge - n); m = smooth(-1.5, 1.5, d); g = smooth(-46, 8, d + (noise(H, W, 26, s + 2, 4) - 0.5) * 60) * 0.55
        ink(k, np.maximum(m, g * smooth(0.44, 0.60, noise(H, W, 46, s + 3, 4))), INK * 0.5)


def bolt(h, turn=0.0, which=0, flip=False):
    b = art("bolt%d" % which); w = round(b.width * h / b.height); b = b.resize((w, h), Image.LANCZOS); b = b.transpose(Image.FLIP_LEFT_RIGHT) if flip else b
    return b.rotate(turn, Image.BICUBIC, expand=True) if turn else b


def draw(W, H, top, bot, left, size, hero_h, hero_x, out, wide):
    p = art("paper", None, "RGB"); p.paste((255, 255, 255), (900, 690, 1700, 1100)); s = max(W / p.width, H / p.height); p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
    y = (p.height - H) // 2; k = np.asarray(p.crop((0, y, W, y + H)), np.float32).copy()
    u = size / 330.0
    # the letters stand on ink that was thrown on the paper
    sp = art("splat"); q = sp.resize((round(sp.width * 1.25 * u), round(sp.height * 1.0 * u)), Image.LANCZOS)
    over(k, q.transpose(Image.FLIP_LEFT_RIGHT), left - round(300 * u), bot - round(520 * u), 0.55)
    # the figure and what comes out of its hand
    hp = art("hero"); hw = round(hp.width * hero_h / hp.height); hp = hp.resize((hw, hero_h), Image.LANCZOS); hy = bot - hero_h + round(18 * u)
    q = sp.resize((round(sp.width * hero_h / 600), round(sp.height * hero_h / 600)), Image.LANCZOS); over(k, q, hero_x + hw // 2 - q.width // 2 + round(40 * u), bot - q.height + round(110 * u), 0.95)
    base = (top + bot) // 2 + round(size * 0.47)
    big, x1 = word((H, W), "CONDUIT", "framd.ttf", size, left, base, 0.0, 0.016)
    small, _ = word((H, W), "PROJECT", "framd.ttf", round(size * 0.30), left + round(size * 0.02), base - round(size * 0.86), 0.36)
    halo = gaussian_filter(big, 26 * u); ink(k, halo, [255, 255, 255], 0.55)
    ink(k, worn(big, 41, 0.9, 2.0 * u), INK); ink(k, worn(small, 77, 0.0, 0.9 * u), RUST)
    line, _ = word((H, W), "An unofficial remaster of inFamous for PC", "framd.ttf", round(size * 0.158), left + round(size * 0.02), base + round(size * 0.30), 0.012); ink(k, line, [52, 52, 54])
    over(k, hp, hero_x, hy)
    # lightning: from the hand along the word, and what it lights
    glow = np.zeros((H, W), np.float32); hx, hyy = hero_x + round(hw * 0.36), hy + round(hero_h * 0.262)
    path = []; A_ = np.random.default_rng(12)
    def fork(ax, ay, bx, by, rough, width, depth=0):
        n = 9; pts = np.array([[ax, ay], [bx, by]], np.float64)
        for i in range(n):
            mid = (pts[1:] + pts[:-1]) / 2; d = pts[1:] - pts[:-1]; r = A_.normal(0, rough, len(mid))[:, None]; mid += np.stack([-d[:, 1], d[:, 0]], 1) * r; z = np.empty((len(pts) + len(mid), 2)); z[0::2] = pts; z[1::2] = mid; pts = z
        path.append((pts, width))
        if depth < 2:
            for t in A_.uniform(0.12, 0.85, 4 if depth == 0 else 2):
                q = pts[int(t * (len(pts) - 1))]; ln = np.hypot(bx - ax, by - ay) * A_.uniform(0.12, 0.30); an = np.arctan2(by - ay, bx - ax) + A_.choice([-1, 1]) * A_.uniform(0.35, 0.95)
                fork(q[0], q[1], q[0] + np.cos(an) * ln, q[1] + np.sin(an) * ln, rough, width * 0.5, depth + 1)
    fork(hx, hyy, left + size * 1.35, base - size * 0.80, 0.13, 7.0 * u); fork(hx, hyy, x1 - size * 0.55, base + size * 0.02, 0.15, 5.0 * u); fork(hx, hyy, hx - round(150 * u), top + 4, 0.16, 4.0 * u)
    core = Image.new("L", (W, H), 0); d = ImageDraw.Draw(core)
    for pts, w in path:
        for i in range(0, len(pts) - 4, 4): d.line([tuple(pts[i]), tuple(pts[i + 4])], fill=255, width=max(1, round(w * (1 - 0.55 * i / len(pts)))))
    c = np.asarray(core, np.float32) / 255; near = gaussian_filter(c, 5 * u); far = gaussian_filter(c, 26 * u)
    ink(k, np.clip(far * 3.2, 0, 1), BLUE, 0.62); ink(k, np.clip(near * 1.9, 0, 1), [92, 172, 255], 0.92); ink(k, gaussian_filter(c, 0.8), [246, 251, 255])
    bands(k, top, bot, 5)
    # fine grain, so that large flat parts do not show steps
    k += A_.normal(0, 1.6, k.shape[:2])[..., None]
    i = Image.fromarray(np.clip(k, 0, 255).astype(np.uint8))
    if wide: i = i.resize((wide, round(H * wide / W)), Image.LANCZOS)
    i.save(out, optimize=True); print(out, i.size)


if __name__ == "__main__":
    o = sys.argv[1]; os.makedirs(o, exist_ok=True)
    draw(2560, 800, 66, 734, 170, 385, 690, 1840, os.path.join(o, "banner.png"), 0)
    draw(2560, 1280, 120, 1160, 170, 420, 960, 1640, os.path.join(o, "social.png"), 1280)
