"""Draws the pictures of the launcher (art\\*.png, art\\icon.ico); the controllers are make_pads.py's. Nothing is read from the game: ink, paper, figure
and lightning are all computed here from noise and distance fields.

usage: python make_art.py [name ...]      names: paper frame splat hero bolts stroke icon   (default: all)
Needs numpy, scipy and Pillow. Layout units are the game's 1280 x 720; S pixels per unit.
"""
import math
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "art")
S = 2                       # pixels per layout unit (2 = 2560 x 1440)
W, H = 1280 * S, 720 * S
TOP, BOT = 74.0, 611.0      # the paper between the black bands, in units


# ---------------------------------------------------------------- helpers
def rng(seed):
    return np.random.default_rng(seed)


def noise(h, w, cell, seed, octaves=4, gain=0.5, cy=None):
    """Fractal value noise in about -1..1. cell = size in px of the largest feature (cy: a different one along y)."""
    r = rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    cy = cy or cell
    for _ in range(octaves):
        gw, gh = max(2, int(math.ceil(w / cell)) + 3), max(2, int(math.ceil(h / cy)) + 3)
        g = Image.fromarray(r.standard_normal((gh, gw)).astype(np.float32))
        sx, sy = (gw - 3) * 1.0, (gh - 3) * 1.0
        ox, oy = r.random() * 1.0, r.random() * 1.0
        box = (1 + ox * 0.5, 1 + oy * 0.5, 1 + ox * 0.5 + max(sx * w / (max(cell, 1e-3) * max(sx, 1)), 1e-3),
               1 + oy * 0.5 + max(sy * h / (max(cy, 1e-3) * max(sy, 1)), 1e-3))
        box = (box[0], box[1], min(box[2], gw), min(box[3], gh))
        out += amp * np.asarray(g.resize((w, h), Image.BICUBIC, box=box))
        tot += amp * amp
        amp *= gain
        cell = max(cell / 2.03, 1.0)
        cy = max(cy / 2.03, 1.0)
    return out / math.sqrt(tot)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Ink:
    """A picture of ink on something: premultiplied-free colour + alpha, layers put 'over' each other."""

    def __init__(self, w, h, paper=None):
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3), np.float32)
        self.a = np.zeros((h, w), np.float32)
        if paper is not None:
            self.rgb[:] = np.array(paper, np.float32) / 255
            self.a[:] = 1

    def win(self, x0, y0, x1, y1):
        x0, y0 = int(max(0, math.floor(x0))), int(max(0, math.floor(y0)))
        x1, y1 = int(min(self.w, math.ceil(x1))), int(min(self.h, math.ceil(y1)))
        return x0, y0, x1, y1

    def over(self, x0, y0, col, alpha):
        """col: (3,) or (h,w,3) in 0..255, alpha (h,w) 0..1"""
        h, w = alpha.shape
        sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        a = np.clip(alpha, 0, 1)
        c = np.asarray(col, np.float32) / 255
        ab = self.a[sl]
        ao = a + ab * (1 - a)
        rgb = self.rgb[sl]
        k = np.where(ao > 1e-6, a / np.maximum(ao, 1e-6), 0)[..., None]
        self.rgb[sl] = c * k + rgb * (1 - k)
        self.a[sl] = ao

    def save(self, name, rgb=False, crop=None, grey=False):
        a = np.dstack([self.rgb, self.a])
        if crop:
            x0, y0, x1, y1 = crop
            a = a[y0:y1, x0:x1]
        a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
        im = Image.fromarray(a)
        if rgb:
            im = im.convert("RGB")
        elif grey:
            im = im.convert("LA")
        im.save(os.path.join(OUT, name), optimize=True)
        print(f"{name:14s} {im.size[0]}x{im.size[1]} {im.mode} {os.path.getsize(os.path.join(OUT, name)) // 1024} KB")


def grid(x0, y0, x1, y1):
    return np.meshgrid(np.arange(x0, x1, dtype=np.float32) + 0.5, np.arange(y0, y1, dtype=np.float32) + 0.5)


def ring1(theta, seed, freq, octaves=3):
    """Periodic 1-D noise over an angle."""
    r = rng(seed)
    out = np.zeros_like(theta)
    amp, tot = 1.0, 0.0
    for _ in range(octaves):
        n = max(3, int(freq))
        tab = r.standard_normal(n).astype(np.float32)
        t = (theta / (2 * math.pi)) % 1.0 * n
        i = np.floor(t).astype(int)
        f = t - i
        f = f * f * (3 - 2 * f)
        out += amp * (tab[i % n] * (1 - f) + tab[(i + 1) % n] * f)
        tot += amp * amp
        amp *= 0.6
        freq *= 2.3
    return out / math.sqrt(tot)


def blot(k, cx, cy, r, seed, dark=0.78, ring=1.38, cores=3, squash=1.0, col=(22, 22, 22), ring_col=(80, 80, 80), ring_a=0.17):
    """One drop of ink that bled into wet paper: a grainy dark heart, a pale halo with a torn, darker rim."""
    cx, cy, r = cx * S, cy * S, r * S
    R = r * ring
    m = R * 1.45 + 6
    x0, y0, x1, y1 = k.win(cx - m, cy - m, cx + m, cy + m)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    X, Y = grid(x0, y0, x1, y1)
    dx, dy = X - cx, (Y - cy) / squash
    d = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    h, w = d.shape
    n = noise(h, w, max(r * 0.8, 6), seed, 3)
    fine = noise(h, w, 5.5, seed + 1, 3, 0.7)
    out = R * (1 + 0.075 * ring1(th, seed + 2, 7) + 0.055 * ring1(th, seed + 3, 26, 3)) + n * r * 0.07 + fine * 0.9
    e = out - d
    halo = smooth(-1.0, 1.2, e) * (ring_a * (0.8 + 0.25 * n) + 0.36 * np.exp(-np.square(np.maximum(e, 0) / (1.6 + r * 0.012))))
    k.over(x0, y0, ring_col, halo)
    inn = r * (1 + 0.035 * ring1(th, seed + 4, 9) + 0.02 * ring1(th, seed + 5, 30)) + n * r * 0.035
    e = inn - d
    grain = noise(h, w, 4.2 * max(1, S / 2), seed + 6, 2, 0.8)
    body = smooth(-1.2, 1.5, e) * np.clip(dark + 0.13 * grain + 0.10 * n + 0.18 * np.exp(-np.square(np.maximum(e, 0) / (2.2 + r * 0.02))), 0.25, 0.985)
    k.over(x0, y0, col, body)
    rr = rng(seed + 7)
    for i in range(cores):
        t, q = rr.random() * 6.283, rr.random() * r * 0.55
        ccx, ccy, cr = cx + math.cos(t) * q, cy + math.sin(t) * q * squash, r * (0.16 + 0.22 * rr.random())
        dd = np.hypot(X - ccx, Y - ccy) + fine * 1.3
        k.over(x0, y0, (6, 6, 6), smooth(cr * 1.25, cr * 0.7, dd) * 0.8 * smooth(-1, 2, e))


def drops(k, pts, seed, col=(30, 30, 30), a=0.8):
    r = rng(seed)
    for (x, y, rad) in pts:
        x, y, rad = x * S, y * S, rad * S
        m = rad * 1.8 + 4
        x0, y0, x1, y1 = k.win(x - m, y - m, x + m, y + m)
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        X, Y = grid(x0, y0, x1, y1)
        th = np.arctan2(Y - y, X - x)
        st = 1 + 0.25 * r.random()
        d = np.hypot((X - x) * st, Y - y) - rad * (1 + 0.07 * ring1(th, int(r.integers(1 << 30)), 6))
        k.over(x0, y0, col, smooth(0.9, -0.9, d) * (a * (0.82 + 0.18 * np.exp(-np.square(d / 2.0)))))


def wash(k, field, col, a, seed, warp=26, edge=0.30, tex=0.35, soft=1.4, cell=90, box=None):
    """Watercolour: field(X, Y) in units, > 0 inside. The edge is warped by noise and carries a darker rim."""
    if box is None:
        cx, cy, r, sq = field.shape
        m = r + warp * 1.7
        box = (cx - m, cy - m * max(sq, 1), cx + m, cy + m * max(sq, 1))
    x0, y0, x1, y1 = k.win(*[v * S for v in box])
    X, Y = grid(x0, y0, x1, y1)
    h, w = X.shape
    n1 = noise(h, w, cell * S, seed, 5, 0.55)
    n2 = noise(h, w, 9 * S, seed + 1, 4, 0.62)
    f = (field(X / S, Y / S) + warp * 0.55 * n1 + warp * 0.16 * n2) * S
    t = noise(h, w, 46 * S, seed + 2, 6, 0.66)
    body = smooth(-soft, soft, f) * np.clip(a * (1 - tex * 0.5 + tex * 0.35 * t), 0, 1)
    # pigment gathers along the edge while the pool dries, and in the grain of the paper
    c = np.asarray(col, np.float32)[None, None, :] * (1 + tex * 0.26 * t - 0.10 * tex * np.exp(-np.maximum(f, 0) / (9 * S)))[..., None]
    k.over(x0, y0, np.clip(c, 0, 255), body)
    rim = np.exp(-np.square(np.maximum(f, 0) / (1.1 * S))) * smooth(-soft, soft, f) * (0.75 + 0.35 * t)
    k.over(x0, y0, np.asarray(col, np.float32) * 0.45, np.clip(rim * edge * a, 0, 1))


def brush(k, x0u, y0u, x1u, y1u, width, seed, col, a, taper=(0.02, 0.6), dry=0.8, blur=0.0):
    """A dry brush stroke from one point to another: bristle streaks along its length that thin out at the end."""
    ang = math.atan2(y1u - y0u, x1u - x0u)
    L = math.hypot(x1u - x0u, y1u - y0u) * S
    wd = width * S
    m = wd * 1.4 + 8
    xs = sorted([x0u * S, x1u * S])
    ys = sorted([y0u * S, y1u * S])
    bx = k.win(xs[0] - m, ys[0] - m, xs[1] + m, ys[1] + m)
    X, Y = grid(*bx)
    dx, dy = X - x0u * S, Y - y0u * S
    u = (dx * math.cos(ang) + dy * math.sin(ang)) / L
    u0 = u
    v = (-dx * math.sin(ang) + dy * math.cos(ang)) / wd
    # bristles: noise stretched along u
    bh, bw = max(64, int(wd * 2)), max(256, int(L / 2))
    br = noise(bh, bw, 0.42 * bw, seed, 5, 0.72, cy=max(3.0, bh / 26))
    u = u + 0.05 * (map_coordinates(br, [np.clip((v * 0.5 + 0.5) * (bh - 1), 0, bh - 1), np.full_like(u, bw * 0.5)], order=1) - 0.5) * (u < 0.5)
    v2 = v + 0.05 * np.sin(u * 5 + seed)
    b = map_coordinates(br, [np.clip((v2 * 0.5 + 0.5) * (bh - 1), 0, bh - 1), np.clip(u * (bw - 1), 0, bw - 1)], order=1, mode="nearest")
    env = smooth(0, taper[0], u) * (1 - smooth(taper[1], 1.0, u) * 0.9)
    prof = 1 - np.square(np.clip(np.abs(v2) * (1.0 + 0.5 * u + 1.6 * np.square(np.maximum(0.12 - u, 0) / 0.12)), 0, 1.4))
    f = prof + dry * (b - 0.35 + 0.9 * (env - 1)) * 0.55 - 0.18
    al = smooth(-0.04, 0.22, f) * smooth(0.0, 0.03, u0) * smooth(1.0, 0.96, u0) * smooth(1.12, 0.95, np.abs(v2)) * np.clip(env * 1.4, 0, 1)
    if blur:
        al = gaussian_filter(al, blur * S)
    k.over(bx[0], bx[1], col, al * a)


# ---------------------------------------------------------------- paper
def circ(cx, cy, r, sq=1.0):
    f = lambda X, Y: r - np.hypot(X - cx, (Y - cy) / sq)
    f.shape = (cx, cy, r, sq)
    return f


def draw_paper():
    """White paper with grey watercolour at the sides and an out-of-focus roofline at the bottom."""
    k = Ink(W, H, (255, 255, 255))
    B = (0, TOP - 6, 1280, BOT + 6)

    # roofline seen through fog: our own blocks, a tank and masts, pushed around by noise and blurred
    x0, y0, x1, y1 = k.win(400 * S, 380 * S, 1280 * S, 620 * S)
    X, Y = grid(x0, y0, x1, y1)
    X, Y = X / S, Y / S
    hh, ww = X.shape
    Xw = X + 5.0 * noise(hh, ww, 70 * S, 401, 3) + 1.2 * noise(hh, ww, 14 * S, 402, 2)
    Yw = Y + 5.5 * noise(hh, ww, 80 * S, 403, 3) + 1.2 * noise(hh, ww, 16 * S, 404, 2) + (X - 900) * 0.012
    m = np.zeros((hh, ww), np.float32)
    for a, b, c, v in ((520, 584, 640, 0.34), (566, 566, 632, 0.42), (600, 556, 626, 0.55), (626, 566, 690, 0.45), (690, 552, 726, 0.52), (712, 536, 764, 0.50),
                       (752, 545, 838, 0.44), (776, 524, 832, 0.46), (800, 494, 804, 0.45), (838, 552, 900, 0.40), (886, 514, 958, 0.42), (906, 505, 926, 0.42),
                       (950, 536, 1060, 0.38), (1020, 508, 1100, 0.40), (1090, 524, 1290, 0.38)):
        m = np.maximum(m, v * ((Xw > a) & (Xw < c) & (Yw > b)))
    m = np.maximum(m, 0.78 * ((Yw > 492) & (Yw < 504) & (np.abs(Xw - 658) < (Yw - 490) * 2.1)))      # tank roof
    m = np.maximum(m, 0.80 * ((Yw > 503) & (Yw < 532) & (np.abs(Xw - 658) < 25)))
    m = np.maximum(m, 0.70 * ((Yw > 462) & (Yw < 492) & (np.abs(Xw - 658) < 1.6)))
    for a in (636, 651, 665, 680):
        m = np.maximum(m, 0.85 * ((np.abs(Xw - a) < 2.2) & (Yw > 530) & (Yw < 600)))
    m = np.maximum(m, 0.6 * ((np.abs(Xw - 658) < 25) & (np.abs(Yw - 552) < 1.6)))
    wob = noise(hh, ww, 90 * S, 77, 5)
    fog = gaussian_filter(m, 7.0 * S) * 0.5 + gaussian_filter(m, 2.3 * S) * 0.5
    fade = smooth(480, 660, X) * (0.70 + 0.30 * smooth(1240, 960, X))
    lift = 0.55 + 0.45 * smooth(470, 600, Y)
    k.over(x0, y0, (66, 66, 66), np.clip(fog * fade * lift * (0.9 + 0.22 * wob) + 0.12 * smooth(566, 612, Y) * fade, 0, 1) * 0.86)

    # right side: a heavy warm-grey wash, paler pools in front of it, dry brush between them
    WG = (112, 108, 105)
    edge = lambda X, Y: X - 1196 + 40 * np.exp(-np.square((Y - 232) / 52)) - 34 * np.exp(-np.square((Y - 470) / 90)) + 20 * np.exp(-np.square((Y - 90) / 50))
    wash(k, edge, WG, 0.93, 11, warp=34, tex=0.16, edge=0.12, cell=150, box=(1000, 60, 1280, 625))
    wash(k, circ(1176, 160, 52, 1.35), (182, 180, 178), 0.86, 21, warp=26, cell=50, edge=0.5)
    wash(k, circ(1226, 126, 40, 0.9), (146, 144, 142), 0.66, 22, warp=24, cell=44, edge=0.4)
    wash(k, circ(1168, 296, 50, 0.80), (184, 183, 182), 0.90, 23, warp=24, cell=46, edge=0.55)
    wash(k, circ(1214, 330, 40, 0.9), (150, 148, 147), 0.55, 27, warp=28, cell=40, edge=0.4)
    wash(k, circ(1146, 372, 44, 0.95), (200, 199, 198), 0.88, 24, warp=22, cell=36, edge=0.5)
    wash(k, circ(1190, 412, 34, 1.1), (168, 167, 166), 0.60, 29, warp=24, cell=36, edge=0.4)
    wash(k, circ(1246, 482, 68, 1.05), (186, 186, 186), 0.94, 25, warp=30, cell=60, edge=0.6)
    wash(k, circ(1206, 576, 66, 0.72), (204, 204, 204), 0.86, 26, warp=28, cell=54, edge=0.5)
    wash(k, circ(1168, 470, 26, 1.2), (214, 214, 214), 0.80, 28, warp=20, cell=30, edge=0.5)
    brush(k, 1300, 222, 1092, 236, 27, 31, (72, 67, 63), 0.93, taper=(0.02, 0.35), dry=0.9, blur=0.8)
    brush(k, 1300, 238, 1120, 256, 13, 32, (96, 92, 89), 0.7, taper=(0.02, 0.3), dry=1.2)
    for i, (a, b, c, d, wd, al) in enumerate(((1240, 270, 1130, 150, 15, 0.60), (1262, 250, 1166, 142, 10, 0.45), (1214, 240, 1108, 172, 9, 0.45), (1290, 350, 1206, 262, 16, 0.45))):
        brush(k, a, b, c, d, wd, 40 + i, (112, 109, 106), al, taper=(0.10, 0.25), dry=1.5)
    for i, (a, b, c, d, wd) in enumerate(((1196, 208, 1140, 170, 6), (1222, 200, 1168, 158, 4), (1258, 176, 1236, 118, 5), (1252, 300, 1218, 268, 3))):
        brush(k, a, b, c, d, wd, 60 + i, (255, 255, 255), 0.85, taper=(0.14, 0.3), dry=1.6)

    # left side
    wash(k, circ(8, 412, 48, 1.25), (172, 171, 170), 0.76, 71, warp=28, cell=50)
    wash(k, circ(-10, 340, 34, 1.0), (206, 206, 206), 0.6, 72, warp=26, cell=40)
    wash(k, circ(72, 572, 72, 0.70), (190, 189, 188), 0.78, 73, warp=32, cell=60)
    wash(k, circ(-6, 556, 58, 1.1), (122, 118, 115), 0.82, 74, warp=26, cell=50, tex=0.2)
    wash(k, circ(188, 618, 38, 0.75), (200, 200, 200), 0.7, 75, warp=22, cell=34)
    for i, (a, b, c, d, wd, al) in enumerate(((-20, 474, 76, 566, 13, 0.7), (-14, 524, 98, 546, 9, 0.6), (-20, 254, 142, 232, 18, 0.15), (-20, 288, 120, 292, 11, 0.12))):
        brush(k, a, b, c, d, wd, 80 + i, (110, 107, 104), al, taper=(0.03, 0.2), dry=1.7)

    # a few faint marks on the white
    drops(k, ((262, 539, 1.2), (276, 541, 4.2), (274, 562, 3.9), (274, 574, 2.6), (273, 585, 2.4), (276, 597, 3.8)), 91, (150, 84, 74), 0.55)
    drops(k, ((318, 568, 1.0), (232, 566, 2.2), (92, 437, 3.0), (1101, 222, 4.4), (1146, 157, 2.2)), 92, (120, 120, 120), 0.5)
    k.save("paper.png", rgb=True, crop=(0, int(TOP - 6) * S, W, int(BOT + 7) * S))


# ---------------------------------------------------------------- frame
def dry_line(k, y, seed, thick, a, col=(0, 0, 0), gap=0.1, wob=1.0):
    """A long horizontal line drawn with an almost dry pen."""
    hh = int((thick + 6) * S)
    y0 = int(y * S) - hh // 2
    X, Y = grid(0, y0, W, y0 + hh)
    n = noise(1, W, 70 * S, seed, 4)[0]
    fine = noise(hh, W, 7 * S, seed + 1, 4, 0.7, cy=1.2 * S)
    c = y * S + n * wob * S
    d = np.abs(Y - c[None, :]) / (thick * S * 0.5)
    ink = smooth(1.25, 0.35, d + 0.40 * fine + gap)
    k.over(0, y0, col, ink * a)


def draw_frame():
    """Black bands with a dry torn edge, the double line along it and the ink blots of the corners."""
    k = Ink(W, H)
    # blots along the top edge and in the corners (cut by the band, like in the game's menus)
    for i, (x, y, r, sq, kw) in enumerate((
            (52, 92, 25, 1.12, {}), (88, 74, 12, 1, {}), (124, 76, 10, 1, {"dark": 0.6}), (100, 78, 7, 1, {}),
            (232, 73, 13, 0.9, {"dark": 0.55}), (282, 80, 19, 0.95, {}), (300, 72, 13, 0.8, {}),
            (878, 76, 15, 0.9, {"dark": 0.62}), (921, 79, 6.5, 1, {}), (1040, 80, 8.5, 1, {}), (1062, 78, 7, 1, {}), (1080, 78, 8, 1, {"dark": 0.6}),
            (1128, 84, 27, 1.0, {}), (1150, 92, 22, 1.05, {}), (1172, 82, 15, 1, {"dark": 0.62}), (1212, 76, 22, 0.8, {"dark": 0.66}),
            (1164, 108, 9.5, 1, {}), (1167, 124, 7.2, 1.1, {}),
            # bottom
            (54, 602, 27, 1.1, {}), (24, 592, 20, 1.2, {}), (92, 610, 24, 0.85, {}), (54, 566, 7, 1.15, {}), (70, 588, 13, 1, {}), (34, 572, 8, 1, {"dark": 0.62}),
            (204, 612, 11, 0.9, {"dark": 0.6}), (298, 594, 8, 1, {}), (762, 611, 19, 0.8, {"dark": 0.62}), (806, 606, 6, 1, {}),
            (882, 612, 11, 0.8, {"dark": 0.6}), (972, 606, 19, 1, {}), (1012, 604, 24, 1.05, {"dark": 0.72}), (990, 612, 13, 1, {}), (1236, 604, 16, 0.95, {}))):
        blot(k, x, y, r, 1000 + 20 * i, squash=sq, cores=2 if r > 12 else 1, **kw)
    drops(k, ((1033, 100, 2.6), (1186, 131, 2.4), (943, 79, 2.3), (76, 553, 1.8), (322, 600, 2.4), (212, 597, 2.0), (1106, 114, 1.4), (1231, 591, 1.6), (1176, 146, 1.1)), 5)

    # the bands
    for top in (True, False):
        yb = TOP if top else BOT
        y0, y1 = (0, int((yb + 8) * S)) if top else (int((yb - 8) * S), H)
        X, Y = grid(0, y0, W, y1)
        n = noise(1, W, 60 * S, 200 + top, 5, 0.6)[0]
        fine = noise(y1 - y0, W, 10 * S, 210 + top, 4, 0.75, cy=1.3 * S)
        e = ((yb * S - Y) if top else (Y - yb * S)) + n[None, :] * 0.8 * S
        k.over(0, y0, (0, 0, 0), smooth(-0.8 * S, 1.2 * S, e + fine * 1.0 * S))
    dry_line(k, TOP + 3.6, 301, 2.0, 0.95, gap=0.25, wob=1.1)
    dry_line(k, BOT - 3.8, 302, 2.0, 0.95, gap=0.22, wob=1.1)
    dry_line(k, BOT - 6.2, 303, 1.2, 0.55, gap=0.35, wob=0.6)
    for y, a in ((TOP + 8, 0.55), (BOT - 8.7, 0.55)):
        yy = int(y * S)
        k.over(0, yy, (40, 40, 40), np.full((1, W), a, np.float32))
    # plain black outside, so the seams with the solid bands never show
    k.rgb[:int((TOP - 5) * S)] = 0
    k.a[:int((TOP - 5) * S)] = 1
    k.rgb[int((BOT + 5) * S):] = 0
    k.a[int((BOT + 5) * S):] = 1
    k.save("frame.png", grey=True)


# ---------------------------------------------------------------- selection stroke
def draw_stroke():
    """The selected row: a pale band between two inked edges, blots above and below, fading to the right."""
    sw, sh = 300, 90            # units; the band is y 34..75 of it, drawn S*2 px per unit
    q = 2
    global S
    old = S
    S = S * q
    k = Ink(sw * S, sh * S)
    y0b, y1b = 34.0, 75.0
    X, Y = grid(0, 0, sw * S, sh * S)
    X, Y = X / S, Y / S
    # ink above / below, clipped to outside of the band
    t = Ink(sw * S, sh * S)
    for i, (x, y, r, d, sq) in enumerate(((35, 32, 13, 0.70, 1.0), (45, 31, 11.5, 0.88, 1.1), (27, 35, 8, 0.45, 1.0), (68, 36, 12, 0.82, 0.8), (76, 33, 8, 0.90, 0.9), (98, 36, 14, 0.80, 0.85), (92, 33, 8, 0.92, 0.8),
                                          (112, 36, 12, 0.78, 0.9), (120, 38, 9, 0.84, 0.8), (150, 38, 15, 0.88, 0.75), (158, 39, 9, 0.8, 0.8), (177, 38, 11, 0.64, 0.75), (196, 38, 12, 0.55, 0.7), (214, 38, 10, 0.55, 0.8), (232, 40, 9, 0.35, 0.7))):
        blot(t, x, y, r, 3000 + 10 * i, dark=d, cores=2, ring=1.18, ring_a=0.10, squash=sq)
    for i, (x, y, r, d, sq) in enumerate(((24, 74, 11, 0.80, 0.8), (31, 79, 5.5, 0.92, 1.0), (48, 72, 14, 0.82, 0.8), (63, 76, 12, 0.94, 0.9), (67, 85, 4.5, 0.95, 1.1), (73, 81, 6, 0.88, 0.8), (84, 72, 15, 0.86, 0.75), (104, 73, 12, 0.80, 0.7),
                                          (122, 76, 9, 0.84, 0.9), (136, 73, 14, 0.76, 0.8), (150, 78, 8, 0.62, 0.9), (166, 73, 14, 0.52, 0.65), (184, 72, 13, 0.38, 0.75), (204, 72, 14, 0.24, 0.6), (222, 73, 12, 0.14, 0.6))):
        blot(t, x, y, r, 4000 + 10 * i, dark=d, cores=2, ring=1.18, ring_a=0.10, squash=sq)
    drops(t, ((41, 12, 2.7), (33, 9.5, 1.1), (50, 8, 1.0), (123, 21, 2.2), (207, 22, 0.9), (69, 90, 0.9), (53, 82, 1.2), (160, 80, 1.1), (118, 83, 0.9)), 9, a=0.85)
    drops(t, ((120, 14, 3.0), (232, 26, 2.4), (171, 82, 2.0), (133, 86, 1.6)), 10, a=0.13)
    # a little out of focus, like ink that sank into the paper
    pm = t.rgb * t.a[..., None]
    t.a = gaussian_filter(t.a, 0.34 * S)
    t.rgb = np.dstack([gaussian_filter(pm[..., i], 0.34 * S) for i in range(3)]) / np.maximum(t.a, 1e-4)[..., None]
    out = ~((Y > y0b) & (Y < y1b))
    fade = smooth(14, 34, X) * (1 - 0.75 * smooth(150, 240, X)) * smooth(262, 225, X)
    k.over(0, 0, t.rgb * 255, t.a * out * fade)
    # band
    n = noise(sh * S, sw * S, 26 * S, 55, 3, cy=200 * S)
    ba = smooth(2, 26, X) * smooth(296, 200, X)
    inside = smooth(y0b - 0.4, y0b + 0.4, Y) * smooth(y1b + 0.4, y1b - 0.4, Y)
    k.over(0, 0, (228, 228, 228), inside * ba * (0.66 + 0.05 * n))
    # inked edges: solid line outside, soft shadow inside
    ed = smooth(8, 32, X) * smooth(264, 160, X)
    for yb, sgn in ((y0b, 1), (y1b, -1)):
        d = (Y - yb) * sgn
        line = np.where(d < 0, np.exp(-np.square(d / 1.3)), np.exp(-np.square(d / 2.5))) * 0.97
        soft = np.where(d < 0, 0, np.exp(-d / 3.4)) * 0.42
        k.over(0, 0, (0, 0, 0), np.maximum(line, soft) * ed)
    S = old
    k.save("stroke.png", grey=True)


# ---------------------------------------------------------------- colour splat of the option pages
def splat_layers(k, dark=True):
    if dark:
        wash(k, circ(1066, 452, 46, 1.3), (74, 64, 64), 0.80, 501, warp=34, tex=0.25, cell=44, edge=0.3)
        wash(k, circ(1118, 418, 44, 0.8), (96, 88, 87), 0.62, 502, warp=36, tex=0.25, cell=44, edge=0.3)
        wash(k, circ(1024, 566, 46, 0.9), (70, 66, 66), 0.72, 503, warp=26, tex=0.25, cell=40, edge=0.3)
    wash(k, circ(1066, 540, 58, 1.25), (156, 78, 66), 0.82, 504, warp=30, tex=0.35, cell=44, edge=0.35)
    wash(k, circ(1092, 566, 38, 1.1), (204, 152, 56), 0.78, 505, warp=26, tex=0.35, cell=34, edge=0.25)
    wash(k, circ(1036, 580, 26, 0.9), (206, 142, 50), 0.55, 506, warp=20, tex=0.35, cell=30, edge=0.25)
    r = rng(507)
    drops(k, [(1000 + 90 * r.random(), 500 + 60 * r.random(), 1.2 + 4.6 * r.random() ** 2) for _ in range(26)], 508, (216, 160, 44), 0.8)
    drops(k, [(980 + 70 * r.random(), 400 + 90 * r.random(), 1.0 + 4.0 * r.random() ** 2.4) for _ in range(20)], 509, (160, 80, 70), 0.55)
    drops(k, ((980, 309, 3.8), (989, 330, 3.4), (992, 340, 2.6), (997, 347, 2.2), (990, 366, 3.4), (998, 361, 3.0), (1021, 372, 8.0), (1026, 384, 6.0), (1022, 410, 9.0), (1035, 414, 7.5), (943, 556, 11)), 510, (160, 82, 72), 0.55)
    wash(k, circ(962, 482, 11, 0.55), (110, 106, 104), 0.55, 511, warp=8, cell=16)
    wash(k, circ(944, 494, 9, 0.5), (110, 106, 104), 0.45, 512, warp=8, cell=16)


def draw_splat():
    k = Ink(W, H)
    splat_layers(k)
    k.save("splat.png", crop=(900 * S, 280 * S, 1280 * S, 620 * S))


# ---------------------------------------------------------------- figure of the main menu
def cone(X, Y, ax, ay, ar, bx, by, br):
    """Round cone: signed distance (inside < 0) and height of the rounded body above the page."""
    vx, vy = bx - ax, by - ay
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / max(vx * vx + vy * vy, 1e-6), 0, 1)
    r = ar + (br - ar) * t
    d = np.hypot(X - ax - t * vx, Y - ay - t * vy)
    return d - r, np.sqrt(np.maximum(r * r - d * d, 0))


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def draw_hero():
    """A man seen from behind on a ledge, one fist up: limbs as rounded cones, lit in hard comic-book steps."""
    k = Ink(W, H)
    splat_layers(k, dark=False)
    x0, y0, x1, y1 = 930 * S, 230 * S, 1240 * S, 620 * S
    X, Y = grid(x0, y0, x1, y1)
    X, Y = X / S, Y / S
    h, w = X.shape
    n1, n2 = noise(h, w, 16 * S, 601, 4, 0.6), noise(h, w, 4 * S, 602, 3, 0.6)
    Xw, Yw = X + 0.9 * n1, Y + 0.9 * noise(h, w, 18 * S, 603, 4, 0.6)
    # name: (cones, blend, z offset, colour)
    SKIN, COAT, TROU, BOOT, BAG = (150, 96, 58), (92, 62, 34), (48, 50, 66), (40, 36, 34), (84, 58, 30)
    parts = [
        (((1138, 446, 17, 1150, 516, 13), (1150, 516, 13.5, 1160, 584, 9.5)), 4, 0, TROU),
        (((1108, 446, 18, 1092, 514, 14.5), (1092, 514, 14.5, 1074, 584, 10)), 4, 6, TROU),
        (((1160, 582, 9.5, 1163, 600, 10), (1163, 602, 8, 1178, 606, 5.5)), 4, 1, BOOT),
        (((1074, 582, 10.5, 1071, 600, 10.5), (1070, 602, 8.5, 1054, 606, 6)), 4, 7, BOOT),
        (((1090, 352, 16, 1066, 394, 11.5), (1066, 394, 11.5, 1043, 360, 8.6)), 3, 2, COAT),       # raised arm
        (((1044, 362, 7.4, 1038, 348, 6.6), (1036, 340, 8.8, 1038, 331, 8.4), (1029, 341, 3.6, 1030, 329, 3.4), (1045, 336, 3.6, 1043, 328, 3.4)), 1.6, 4, SKIN),
        (((1112, 356, 25, 1136, 354, 25), (1106, 350, 17, 1146, 350, 18), (1118, 380, 28, 1122, 420, 24), (1108, 428, 19, 1138, 432, 20)), 9, 4, COAT),
        (((1154, 352, 16.5, 1172, 406, 12.5), (1172, 406, 12.5, 1166, 452, 9.5)), 3, 7, COAT),      # hanging arm
        (((1166, 454, 8.0, 1163, 468, 7.6), (1160, 466, 4.4, 1156, 476, 3.4)), 2, 8, SKIN),
        (((1121, 318, 10.5, 1123, 338, 13),), 2, 3, SKIN),                                            # neck
        (((1121, 291, 16.5, 1121, 301, 14.0), (1120, 284, 15.5, 1121, 290, 16.0), (1106, 300, 3.2, 1106, 305, 2.4), (1136, 300, 3.2, 1136, 305, 2.4), (1117, 308, 8.5, 1119, 312, 8.0)), 3, 5, SKIN),
    ]
    body = np.full((h, w), 1e3, np.float32)
    zz = np.full((h, w), -1e3, np.float32)
    col = np.zeros((h, w, 3), np.float32)

    def put(d, z, off, c):
        nonlocal body, zz, col
        z = np.where(d < 0, z + off, -1e3)
        m = z > zz
        zz = np.where(m, z, zz)
        col[m] = c
        body = np.minimum(body, d)

    for cones, kk, off, c in parts:
        d = z = None
        for q in cones:
            di, zi = cone(Xw, Yw, *q)
            d = di if d is None else smin(d, di, kk)
            z = zi if z is None else np.maximum(z, zi)
        put(d, np.maximum(z, np.sqrt(np.maximum(-d, 0) * 8)), off, c)
    # coat hem: a flared skirt below the waist
    t = np.clip((Yw - 418) / 34, 0, 1)
    dh = np.maximum(np.abs(Xw - 1123 - 2 * t) - (25 + 11 * t), np.maximum(418 - Yw, Yw - 452 - 3.0 * np.sin(Xw * 0.22)))
    put(dh, np.sqrt(np.maximum(26 ** 2 - np.square((Xw - 1123) * 0.8), 0)), 6, COAT)
    # collar
    dc, zc = cone(Xw, Yw, 1110, 334, 6.0, 1136, 335, 6.0)
    put(dc, zc, 12, COAT)
    # bag on the back, with its strap over the shoulder
    ca, sa = math.cos(0.20), math.sin(0.20)
    bx, by = (Xw - 1137) * ca + (Yw - 420) * sa, -(Xw - 1137) * sa + (Yw - 420) * ca
    db = np.hypot(np.maximum(np.abs(bx) - 20, 0), np.maximum(np.abs(by) - 17, 0)) - 6
    put(db, 12 + 6 * np.sqrt(np.maximum(1 - np.square(bx / 26), 0)), 22, BAG)
    put(np.abs(by + 1 + 0.02 * bx * bx - 6) + np.maximum(np.abs(bx) - 25, 0) * 3 - 0.9, np.full_like(X, 24.0), 26, (14, 10, 8))
    put(np.maximum(np.abs((Xw - 1096) * 0.86 - (Yw - 340) * 0.51) - 3.2, np.maximum(338 - Yw, Yw - 404)), np.full_like(X, 27.0), 14, (34, 26, 20))
    d = body + 0.55 * n2 + 0.25 * n1
    zz = np.where(zz < -500, 0, zz)

    # light: electric blue from the fist, sodium yellow from below right, in steps
    folds = noise(h, w, 7 * S, 612, 3, 0.55, cy=26 * S)      # cloth hangs: long vertical creases
    zf = gaussian_filter(zz, 1.5 * S) + 1.5 * folds + 0.5 * n1
    gy, gx = np.gradient(zf, 1.0 / S)
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1.6)
    nx, ny = -gx * nz, -gy * nz
    lx, ly = 1034 - X, 332 - Y
    ld = np.hypot(lx, ly) + 1
    blue = np.clip((nx * lx + ny * ly) / ld * 0.85 + nz * 0.12, 0, 1) * np.clip(1.25 - ld / 260, 0.12, 1)
    warm = np.clip(nx * 0.78 + ny * 0.42 + nz * 0.10, 0, 1) * (0.55 + 0.45 * smooth(300, 600, Y))
    fill = np.clip(nz * 0.55 - ny * 0.30 - 0.12, 0, 1)
    br = 0.07 * noise(h, w, 5 * S, 611, 4, 0.7, cy=11 * S) + 0.03 * n2

    def step(v, a, b=0.05):
        return smooth(a - b, a + b, v + br)

    out = np.full((h, w, 3), 9, np.float32)
    out += col * (0.24 * step(fill, 0.22) + 0.36 * step(fill, 0.40))[..., None]
    out += np.array([236, 176, 44], np.float32) * (0.36 * step(warm, 0.46) + 0.60 * step(warm, 0.66, 0.03))[..., None]
    out += np.array([70, 150, 235], np.float32) * (0.40 * step(blue, 0.42) + 0.62 * step(blue, 0.60, 0.03))[..., None]
    # contour lines where one form passes over another
    dz = np.hypot(*np.gradient(gaussian_filter(zz, 0.5 * S), 1.0 / S))
    out *= (1 - 0.9 * smooth(3.2, 5.5, dz))[..., None]
    out *= (1 - 0.9 * smooth(-2.0, -0.6, d + 0.6 * n1))[..., None]
    k.over(x0, y0, np.clip(out, 0, 255), smooth(0.45, -0.45, d))
    # ink that flew off
    r = rng(620)
    pts = []
    for _ in range(90):
        t = r.random()
        y = 330 + 240 * t
        pts.append((1178 + 14 * math.sin(t * 9) + 46 * r.random() ** 2.6, y + 26 * r.random(), 0.4 + 2.6 * r.random() ** 4))
    for _ in range(34):
        pts.append((1140 + 28 * r.random(), 268 + 70 * r.random(), 0.5 + 1.5 * r.random() ** 3))
    for _ in range(40):
        pts.append((1050 + 130 * r.random(), 560 + 46 * r.random(), 0.5 + 2.4 * r.random() ** 3))
    drops(k, pts, 621, (8, 8, 8), 0.95)
    k.save("hero.png", crop=(900 * S, 230 * S, 1280 * S, 620 * S))


# ---------------------------------------------------------------- lightning
def bolt_path(r, a, b, rough, out, width, depth=0):
    pts = [a, b]
    amp = math.hypot(b[0] - a[0], b[1] - a[1]) * rough
    while amp > 0.9:
        q = [pts[0]]
        for p0, p1 in zip(pts, pts[1:]):
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy) or 1
            o = r.normal() * amp
            q += [(mx - dy / L * o, my + dx / L * o), p1]
        pts = q
        amp *= 0.5
    out.append((pts, width))
    if depth < 2:
        for i in range(2, len(pts) - 2):
            if r.random() < (0.045 if depth == 0 else 0.03):
                ang = math.atan2(pts[i + 1][1] - pts[i - 1][1], pts[i + 1][0] - pts[i - 1][0]) + r.choice([-1, 1]) * (0.5 + 0.6 * r.random())
                L = (16 + 34 * r.random()) / (depth + 1)
                bolt_path(r, pts[i], (pts[i][0] + math.cos(ang) * L, pts[i][1] + math.sin(ang) * L), rough, out, width * 0.6, depth + 1)


def draw_bolts():
    from PIL import ImageDraw
    x0u, y0u, x1u, y1u = 930, 180, 1130, 560
    fist = (1040, 336)
    for i, (seed, ends) in enumerate(((7, ((1060, 236), (980, 470), (1086, 392), (1002, 284))), (21, ((1036, 214), (972, 420), (1096, 420), (984, 330))), (35, ((1078, 262), (990, 508), (1070, 398), (996, 250))))):
        r = rng(700 + seed)
        paths = []
        for j, e in enumerate(ends):
            bolt_path(r, fist, e, 0.16, paths, 1.0 if j < 2 else 0.7)
        # a knot of small arcs around the fist
        for _ in range(9):
            t = r.random() * 6.283
            q = (fist[0] + math.cos(t) * 13, fist[1] + math.sin(t) * 14)
            t += 1.2 + r.random()
            bolt_path(r, q, (fist[0] + math.cos(t) * 15, fist[1] + math.sin(t) * 15), 0.22, paths, 0.55, 2)
        w, h = (x1u - x0u) * S, (y1u - y0u) * S
        ss = 2
        im = Image.new("L", (w * ss, h * ss))
        dr = ImageDraw.Draw(im)
        for pts, wd in paths:
            dr.line([((x - x0u) * S * ss, (y - y0u) * S * ss) for x, y in pts], fill=255, width=max(1, int(round(1.5 * S * ss * wd))), joint="curve")
        line = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
        X, Y = grid(0, 0, w, h)
        near = np.exp(-np.square(np.hypot(X / S + x0u - fist[0], Y / S + y0u - fist[1]) / 24))
        g1 = gaussian_filter(line, 1.6 * S)
        g2 = gaussian_filter(line, 5 * S)
        g3 = gaussian_filter(line, 13 * S)
        k = Ink(w, h)
        halo = 1 - np.exp(-(g3 * 7.5 + g2 * 2.4 + near * 0.55))
        k.over(0, 0, (72, 122, 240), halo * 0.80)
        k.over(0, 0, (96, 176, 250), np.clip(g1 * 1.5, 0, 1) * 0.75)
        k.over(0, 0, (178, 242, 250), np.clip(line * 1.25, 0, 1))
        # leave no box edge
        fx = smooth(0, 14 * S, X) * smooth(w, w - 14 * S, X) * smooth(0, 14 * S, Y) * smooth(h, h - 14 * S, Y)
        k.a *= fx
        k.save(f"bolt{i}.png")


# ---------------------------------------------------------------- icon
def draw_icon():
    global S
    old, S = S, 4
    n = 256 * S
    k = Ink(n, n)
    blot(k, 128, 128, 88, 9100, dark=0.93, ring=1.22, cores=5, ring_a=0.9, ring_col=(236, 236, 236))
    drops(k, ((36, 40, 7), (222, 52, 5), (228, 210, 8), (30, 205, 5), (52, 226, 3.5), (205, 30, 3)), 9101, (14, 14, 14), 1.0)
    from PIL import ImageDraw
    pts = [(150, 34), (82, 138), (122, 138), (98, 224), (178, 110), (134, 110), (168, 34)]
    m = Image.new("L", (n, n))
    ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in pts], fill=255)
    m = np.asarray(m, np.float32) / 255
    X, Y = grid(0, 0, n, n)
    g = gaussian_filter(m, 14 * S)
    k.over(0, 0, (52, 110, 240), np.clip(g * 1.7, 0, 1) * 0.95)
    e = smooth(0.40, 0.60, gaussian_filter(m, 1.6 * S) + 0.05 * noise(n, n, 12 * S, 9102, 3))
    k.over(0, 0, np.dstack([170 + 70 * smooth(224, 34, Y / S), 226 + 24 * smooth(224, 34, Y / S), np.full_like(X, 255)]), e)
    a = (np.clip(np.dstack([k.rgb, k.a]), 0, 1) * 255 + 0.5).astype(np.uint8)
    im = Image.fromarray(a).resize((256, 256), Image.LANCZOS)
    S = old
    im.save(os.path.join(OUT, "icon.ico"), sizes=[(v, v) for v in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
    print("icon.ico")


ALL = {"paper": draw_paper, "frame": draw_frame, "stroke": draw_stroke, "splat": draw_splat, "hero": draw_hero, "bolts": draw_bolts, "icon": draw_icon}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or ALL:
        ALL[n]()
