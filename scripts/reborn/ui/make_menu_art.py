"""Paints assets/menu_art.bin: the paper-and-ink art of the port's own Settings page (rsx_ui_overlay.c).

Everything here is drawn from noise and a few shapes: nothing is read from the game (no textures, no captures), so the
script may be shared.  The page is laid out in the overlay's units (1280 x 720 virtual pixels) at 3 texels per unit,
which is 1:1 on a 4K output; mips cover 1440p, 1080p and 720p.

File (little-endian): "IFUIART1", u32 W, H, mips (BC4 ink atlas), u32 CW, CH, cmips (BC5 colour of the page),
u32 n sprites, n x {f32 x, y, w, h in texels, f32 units per texel, 0, 0, 0}, then the BC4 mips and the BC5 mips, tightly
packed.  Sprites: 0 page (luma), 1 selected-row smear, 2 arrow right, 3 arrow up, 4 brush stroke, 5 paper strip, 6 black
torn strip (1.. are coverage masks).  Page colour: r = Y + Co - Cg/2, g = Y + Cg/2, b = Y - Co - Cg/2 with
Co, Cg = texel * 0.8 - 0.4 (+-0.4 range).

usage: python make_menu_art.py [out.bin] [--preview dir]      (single-threaded, about a minute)
"""
import os, struct, sys, time
import numpy as np
from PIL import Image

U = 3                                     # texels per layout unit
X1, Y0, Y1 = 1280, 66, 618                # the page covers layout x 0..1280, y 66..618
W, H = X1 * U, (Y1 - Y0) * U              # 3840 x 1656
TOP, BOT = 73.0, 611.0                    # torn edges of the paper (layout y)
AW, AH, MIPS = 4096, 2048, 4
CW, CH = 1024, 512

F = np.float32
rng = np.random.default_rng(20090526)


# ---------------------------------------------------------------- noise
def value_noise(h, w, cell, seed, cell_y=None):
    """smooth noise, about -1..1, feature size `cell` texels"""
    r = np.random.default_rng(seed)
    cy = cell_y or cell
    gh, gw = int(np.ceil(h / cy)) + 3, int(np.ceil(w / cell)) + 3
    g = Image.fromarray(r.uniform(-1, 1, (gh, gw)).astype(F))
    big = g.resize((int(gw * cell), int(gh * cy)), Image.BICUBIC)
    oy, ox = int(cy), int(cell)
    return np.asarray(big, F)[oy:oy + h, ox:ox + w] * 1.25


def fbm(h, w, cell, octaves, seed, gain=0.5, cell_y=None):
    out = np.zeros((h, w), F); a, tot = 1.0, 0.0
    for o in range(octaves):
        c = cell / 2 ** o
        if c < 1.5: break
        out += a * value_noise(h, w, c, seed * 101 + o, cell_y / 2 ** o if cell_y else None); tot += a * a; a *= gain
    return out / np.sqrt(tot)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def blur(a, sig):
    """gaussian blur by three box passes (cumulative sums)"""
    if sig < 0.5: return a
    r = max(1, int(round(sig * 0.95)))
    for ax in (0, 1):
        for _ in range(3):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode='edge').astype(np.float64).cumsum(ax)
            n = a.shape[ax]
            hi = np.take(p, np.arange(2 * r + 1, 2 * r + 1 + n), ax); lo = np.take(p, np.arange(0, n), ax)
            a = ((hi - lo) / (2 * r + 1)).astype(F)
    return a


# shared fields (texel grid of the page); every shape reads them at its own offset
t0 = time.time()
P = 256
NH, NW = H + 2 * P, W + 2 * P
N_big = fbm(NH, NW, 300, 5, 1)
N_mid = fbm(NH, NW, 70, 5, 2)
N_scal = fbm(NH, NW, 34, 3, 3, 0.42)
N_scal2 = fbm(NH, NW, 21, 3, 4, 0.45)
N_fine = fbm(NH, NW, 9, 3, 5, 0.7)
_g = np.random.default_rng(6).normal(0, 1, (NH, NW)).astype(F)
N_grain = blur(_g, 0.9); N_grain /= N_grain.std()
N_gran = blur(_g, 2.2); N_gran /= N_gran.std()
N_streak = fbm(NH, NW, 260, 5, 8, 0.75, cell_y=7)


def field(f, x0, y0, x1, y1, seed):
    """window [y0:y1, x0:x1] of a shared field, displaced by the seed so no two shapes repeat"""
    h, w = y1 - y0, x1 - x0
    oy, ox = (seed * 397) % max(1, NH - h), (seed * 911) % max(1, NW - w)
    return f[oy:oy + h, ox:ox + w]


# ---------------------------------------------------------------- canvas: rgb multiplied by ink
page = np.ones((H, W, 3), F)


def window(cx, cy, rx, ry, pad):
    x0 = max(0, int((cx - rx - pad) * U)); x1 = min(W, int((cx + rx + pad) * U))
    y0 = max(0, int((cy - Y0 - ry - pad) * U)); y1 = min(H, int((cy - Y0 + ry + pad) * U))
    return x0, y0, x1, y1


def shape(cx, cy, rx, ry, seed, warp=0.25, scallop=2.2, rot=0.0, small=False):
    """distance (units, < 0 inside) to a lobed blob with a scalloped watercolour edge, and its window"""
    m = max(rx, ry)
    x0, y0, x1, y1 = window(cx, cy, m, m, 10 + m * warp * 1.5 + scallop * 2)
    if x1 <= x0 or y1 <= y0: return None
    xs = (np.arange(x0, x1, dtype=F) + 0.5) / U - cx; ys = (np.arange(y0, y1, dtype=F) + 0.5) / U + Y0 - cy
    c, s = np.cos(rot), np.sin(rot)
    X = xs[None, :] * c + ys[:, None] * s; Y = -xs[None, :] * s + ys[:, None] * c
    r = np.sqrt((X / rx) ** 2 + (Y / ry) ** 2); mn = min(rx, ry)
    d = (r - 1) * mn
    d = d + field(N_mid if m < 60 else N_big, x0, y0, x1, y1, seed) * mn * warp
    if m >= 60: d = d + field(N_mid, x0, y0, x1, y1, seed + 5) * mn * warp * 0.22
    sc = np.abs(field(N_scal2 if small else N_scal, x0, y0, x1, y1, seed + 3))
    d = d - scallop * (np.minimum(sc * 1.6, 1.2) - 0.45)
    return d, (x0, y0, x1, y1)


def cover(d, soft=0.35):
    return smooth(soft, -soft, d)


def wash(cx, cy, rx, ry, seed, dark, tint=(1, 1, 1), warp=0.28, scallop=2.2, rot=0.0, rim=0.45, mottle=0.35, alpha=1.0,
         into=None, fade=None):
    """a dried watercolour stain: flat pale tone, mottled, darker line where the puddle ended"""
    r = shape(cx, cy, rx, ry, seed, warp, scallop, rot)
    if r is None: return
    d, (x0, y0, x1, y1) = r
    a = cover(d)
    tone = dark * (1 + mottle * 0.62 * field(N_mid, x0, y0, x1, y1, seed + 11) + mottle * 0.8 * field(N_big, x0, y0, x1, y1, seed + 13)
                   + 0.035 * field(N_gran, x0, y0, x1, y1, seed + 17) + 0.035 * field(N_grain, x0, y0, x1, y1, seed + 18))
    tone = tone + rim * (0.75 * np.exp(-(np.minimum(d, 0) / 0.55) ** 2) + 0.16 * np.exp(np.minimum(d, 0) / 5.0)) \
        * (0.55 + 0.6 * np.clip(field(N_mid, x0, y0, x1, y1, seed + 19) + 0.4, 0, 1))
    k = np.clip(tone, 0, 1) * a * alpha
    if fade is not None: k = k * fade((np.arange(x0, x1) + 0.5) / U, (np.arange(y0, y1) + 0.5) / U + Y0)
    if into is not None:
        into[y0:y1, x0:x1] = np.maximum(into[y0:y1, x0:x1], k); return
    page[y0:y1, x0:x1] *= 1 - k[..., None] * np.array(tint, F)


def blot(cx, cy, r, seed, halo=1.36, dark=0.80, heart=True, squash=1.0):
    """an ink drop: grainy black core, pale scalloped ring around it"""
    if halo > 1:
        g = shape(cx + r * 0.05, cy + r * 0.05, r * halo, r * halo * squash, seed + 40, 0.12, min(3.0, 0.9 + r * 0.07), small=True)
        if g:
            d, (x0, y0, x1, y1) = g
            k = cover(d) * (0.12 + 0.05 * field(N_mid, x0, y0, x1, y1, seed + 2) + 0.012 * field(N_gran, x0, y0, x1, y1, seed + 1)
                            + 0.30 * np.exp(-(np.minimum(d, 0) / 0.55) ** 2))
            page[y0:y1, x0:x1] *= 1 - np.clip(k, 0, 1)[..., None]
    g = shape(cx, cy, r, r * squash, seed, 0.09, min(0.9, 0.25 + r * 0.02), small=True)
    if not g: return
    d, (x0, y0, x1, y1) = g
    gr = field(N_grain, x0, y0, x1, y1, seed + 7); go = field(N_gran, x0, y0, x1, y1, seed + 8)
    k = dark + 0.105 * gr + 0.05 * go + 0.13 * field(N_mid, x0, y0, x1, y1, seed + 9)
    k = k + 0.20 * np.exp(-(np.minimum(d, 0) / 1.2) ** 2)
    if heart:
        a = seed * 2.4; hx, hy = cx + 0.30 * r * np.cos(a), cy + 0.30 * r * np.sin(a)
        xs = (np.arange(x0, x1) + 0.5) / U - hx; ys = (np.arange(y0, y1) + 0.5) / U + Y0 - hy
        dh = np.sqrt(xs[None, :] ** 2 + ys[:, None] ** 2) - r * 0.36 + field(N_mid, x0, y0, x1, y1, seed + 21) * r * 0.12
        k = k + 0.24 * smooth(2.2, -2.2, dh)
    page[y0:y1, x0:x1] *= 1 - (np.clip(k, 0, 0.985) * cover(d, 0.45))[..., None]


def paint(cx, cy, rx, ry, seed, rgb, op=0.85, warp=0.3, scallop=1.6, rot=0.0, rim=0.10, streak=0.0, fade=None):
    """opaque paint (rust, ochre) laid over the ink"""
    g = shape(cx, cy, rx, ry, seed, warp, scallop, rot)
    if not g: return
    d, (x0, y0, x1, y1) = g
    a = cover(d, 0.5) * op
    if streak: a = a * np.clip(1 - streak * smooth(0.0, 0.9, field(N_streak, x0, y0, x1, y1, seed + 2)), 0, 1)
    a = a * np.clip(0.94 + 0.20 * field(N_mid, x0, y0, x1, y1, seed + 4) + 0.12 * field(N_big, x0, y0, x1, y1, seed + 3), 0, 1.15)
    if fade is not None: a = a * fade((np.arange(x0, x1) + 0.5) / U, (np.arange(y0, y1) + 0.5) / U + Y0)
    a = np.clip(a, 0, 1)
    c = np.array(rgb, F)[None, None, :] * (1 + 0.10 * field(N_mid, x0, y0, x1, y1, seed + 6)[..., None]
                                           + 0.022 * field(N_gran, x0, y0, x1, y1, seed + 5)[..., None])
    c = c * (1 - rim * np.exp(-(np.minimum(d, 0) / 0.8) ** 2))[..., None]
    w = page[y0:y1, x0:x1]
    w[...] = w * (1 - a[..., None]) + c * np.sqrt(np.clip(w.mean(-1, keepdims=True), 0.15, 1)) ** 0.5 * a[..., None]


def drybrush(x0u, y0u, length, width, angle, seed, dark, tint=(1, 1, 1), bend=0.0, dry=0.35, taper=0.75):
    """one stroke of an almost dry brush: bristle streaks along the stroke, broken up towards its end"""
    c, s = np.cos(angle), np.sin(angle)
    xe, ye = x0u + length * c, y0u + length * s; pad = width + abs(bend) + 6
    x0 = max(0, int((min(x0u, xe) - pad) * U)); x1 = min(W, int((max(x0u, xe) + pad) * U))
    y0 = max(0, int((min(y0u, ye) - pad - Y0) * U)); y1 = min(H, int((max(y0u, ye) + pad - Y0) * U))
    if x1 <= x0 or y1 <= y0: return
    X = (np.arange(x0, x1, dtype=F) + 0.5) / U - x0u; Yv = (np.arange(y0, y1, dtype=F) + 0.5) / U + Y0 - y0u
    t = (X[None, :] * c + Yv[:, None] * s) / length; v = -X[None, :] * s + Yv[:, None] * c - bend * (4 * t * (1 - t))
    hw = width * (1 - taper * np.clip(t, 0, 1) ** 1.6) * 0.5
    n = Image.fromarray(np.random.default_rng(seed).uniform(0, 1, (int(width * 3.2) + 8, 9)).astype(F)).resize((512, 1024), Image.BICUBIC)
    n = np.asarray(n, F)
    br = n[np.clip(((v / (width * 1.5) + 0.5) * 1023), 0, 1023).astype(np.int32), np.clip(t * 511, 0, 511).astype(np.int32)]
    edge = smooth(0.0, 2.2, hw - np.abs(v) + 2.0 * (br - 0.5))
    a = edge * smooth(-0.01, 0.04, t) * smooth(1.0, 0.55, t + 0.35 * (br - 0.5))
    a = a * np.clip(1.15 - smooth(dry, dry + 0.55, t) * (1.5 * (1 - br) + 0.25) - 0.25 * (1 - br), 0, 1)
    page[y0:y1, x0:x1] *= 1 - (np.clip(a, 0, 1) * dark)[..., None] * np.array(tint, F)


# ---------------------------------------------------------------- the page
WARM = (0.96, 1.0, 1.04)                  # ink greys lean a little to brown
def fx(a, b): return lambda x, y: np.broadcast_to(smooth(a, b, x)[None, :], (len(y), len(x))).astype(F)
def fy(a, b): return lambda x, y: np.broadcast_to(smooth(a, b, y)[:, None], (len(y), len(x))).astype(F)


def skyline():
    """an out-of-focus row of rooftops along the bottom, right of the list"""
    xs = (np.arange(W) + 0.5) / U; ys = (np.arange(H) + 0.5) / U + Y0
    m = np.zeros((H, W), F)
    def box(ax, ay, bx, by):
        m[int((ay - Y0) * U):int((by - Y0) * U), int(ax * U):int(bx * U)] = 1
    for ax, top, bx in ((548, 588, 580), (578, 556, 664), (660, 578, 700), (698, 562, 742), (740, 552, 786), (784, 574, 818), (816, 545, 858), (856, 562, 902),
                        (900, 520, 940), (938, 538, 990), (988, 556, 1040), (1038, 530, 1090), (1088, 548, 1140), (1138, 540, 1180), (1178, 572, 1290)):
        box(ax, top, bx, 640)
    # a rooftop water tank, chimneys, an aerial
    for i in range(16): box(600 + i * 1.25, 503 - i, 640 - i * 1.25, 505 - i)
    box(600, 503, 640, 538); box(603, 536, 610, 560); box(616, 536, 624, 560); box(630, 536, 637, 560)
    box(646, 540, 654, 560); box(716, 545, 728, 566); box(832, 528, 842, 548)
    box(918, 452, 923, 524); box(906, 478, 935, 482); box(911, 496, 930, 499)
    soft = blur(m, 4.6 * U); vague = blur(m, 13 * U)
    k = 0.23 * soft + 0.12 * vague
    k *= 0.80 + 0.22 * N_big[P:P + H, P:P + W]
    k += (0.17 * smooth(556, 612, ys) ** 1.5)[:, None] * smooth(500, 700, xs)[None, :]
    k *= smooth(535, 600, xs)[None, :]
    page[:] *= 1 - np.clip(k, 0, 0.8)[..., None]


def build_page():
    skyline()
    # ---- right side: pale puddles first, then the heavy grey pool that runs off the page
    wash(1188, 150, 62, 74, 11, 0.22, WARM, rim=0.42)
    wash(1236, 132, 74, 66, 12, 0.24, WARM)
    wash(1166, 300, 58, 46, 13, 0.20, WARM, rot=-0.3)
    wash(1148, 392, 50, 62, 14, 0.20, WARM, rot=0.25)
    wash(1092, 408, 46, 48, 15, 0.19, WARM)
    wash(1218, 512, 92, 78, 16, 0.22, WARM, rim=0.5)
    wash(1120, 516, 34, 30, 17, 0.15, WARM)
    pool = np.zeros((H, W), F)
    wash(1300, 190, 104, 128, 18, 0.50, warp=0.26, scallop=1.0, rim=0.06, mottle=0.12, into=pool, fade=fx(1172, 1262))
    wash(1312, 330, 108, 118, 19, 0.56, warp=0.24, scallop=0.9, rim=0.08, mottle=0.12, into=pool)
    wash(1212, 392, 104, 36, 20, 0.61, warp=0.38, scallop=1.0, rot=-0.62, rim=0.08, mottle=0.12, into=pool)
    wash(1126, 452, 78, 30, 21, 0.63, warp=0.40, scallop=1.1, rot=-0.52, rim=0.08, mottle=0.12, into=pool)
    wash(1040, 520, 52, 62, 22, 0.65, warp=0.40, scallop=1.4, rot=0.5, rim=0.08, mottle=0.14, into=pool)
    wash(1000, 572, 34, 50, 23, 0.67, warp=0.42, scallop=1.6, rot=0.3, rim=0.08, mottle=0.14, into=pool)
    wash(1262, 424, 26, 20, 24, 0.56, warp=0.35, scallop=1.0, rim=0.10, mottle=0.16, into=pool)
    page[:] *= 1 - pool[..., None] * np.array((0.965, 1.0, 1.03), F)
    # strokes thrown out of the pool
    for i, (x, y, l, w, a, k) in enumerate(((1292, 232, 156, 46, 3.04, 0.50), (1262, 214, 92, 17, 3.76, 0.36), (1246, 206, 84, 9, 3.90, 0.32), (1100, 466, 92, 20, 2.70, 0.34),
                                            (1070, 492, 96, 10, 2.56, 0.30), (1226, 246, 96, 13, 3.22, 0.30))):
        drybrush(x, y, l, w, a, 300 + i, k, WARM, bend=(-1) ** i * 5, dry=0.30)
    # ---- rust and ochre paint
    RUST, RUST2, OCHRE = (0.63, 0.37, 0.33), (0.70, 0.46, 0.41), (0.74, 0.58, 0.30)
    paint(1056, 542, 50, 76, 31, RUST, 0.78, 0.38, 1.6, 0.18, streak=0.16)
    paint(1092, 520, 34, 60, 32, RUST2, 0.80, 0.30, 1.4, -0.12)
    paint(1074, 578, 46, 40, 33, OCHRE, 0.66, 0.42, 1.5, 0.3)
    paint(1062, 588, 26, 24, 38, (0.80, 0.62, 0.26), 0.55, 0.40, 1.0)
    paint(1040, 566, 18, 14, 34, OCHRE, 0.70, 0.40, 1.0)
    paint(1026, 396, 11, 18, 35, RUST2, 0.70, 0.22, 0.8, 0.12)
    paint(1022, 446, 22, 14, 36, RUST2, 0.60, 0.32, 1.0, -0.3)
    paint(944, 590, 15, 15, 37, (0.80, 0.68, 0.58), 0.60, 0.15, 0.7)
    r = np.random.default_rng(9)
    for i in range(34):                                      # ochre and rust spray over the splash
        a = r.uniform(2.3, 4.6); q = 52 + abs(r.normal(0, 30)); s = r.uniform(0.8, 4.6) * (1 if i % 5 else 1.8)
        x, y = 1064 + q * np.cos(a), 548 + q * np.sin(a) * 1.05
        if y < 604: paint(x, y, s, s * r.uniform(0.9, 1.35), 400 + i, OCHRE if i % 3 else RUST2, 0.82, 0.14, 0.25, rim=0.2)
    for i, (x, y, s) in enumerate(((984, 322, 4.1), (992, 343, 4.0), (995, 353, 1.9), (1000, 362, 2.5), (1006, 376, 3.2), (994, 382, 3.8), (1003, 331, 1.2),
                                   (424, 541, 3.8), (421, 563, 4.0), (425, 573, 1.7), (420, 583, 2.3), (426, 598, 3.2), (411, 553, 1.2), (402, 603, 8.0))):
        paint(x, y, s, s * 1.08, 450 + i, RUST2, 0.74, 0.10, 0.3, rim=0.28)
    # ---- left side
    wash(20, 392, 44, 56, 51, 0.20, WARM, rim=0.42)
    wash(38, 436, 36, 36, 52, 0.17, WARM)
    wash(94, 540, 52, 34, 53, 0.17, WARM, rot=0.2, rim=0.45)
    wash(110, 580, 46, 40, 54, 0.18, WARM, rim=0.5)
    wash(182, 606, 34, 22, 55, 0.13, WARM, rim=0.5)
    wash(-16, 552, 74, 80, 56, 0.52, (0.965, 1, 1.03), warp=0.34, scallop=0.8, rim=0.06, mottle=0.12)
    wash(-8, 306, 14, 34, 57, 0.26, WARM, warp=0.4)
    for i, (x, y, l, w, a, k) in enumerate(((6, 520, 112, 26, -0.42, 0.42), (2, 508, 88, 20, -0.95, 0.40), (8, 552, 134, 18, -0.16, 0.34),
                                            (-30, 286, 190, 40, -0.20, 0.055), (-20, 312, 150, 30, -0.05, 0.05))):
        drybrush(x, y, l, w, a, 330 + i, k, WARM, bend=(-1) ** i * 4, dry=0.22 if i < 3 else -0.25)
    # ---- ink drops along both edges
    for i, (x, y, s, h) in enumerate((
            (46, 84, 23, 1.42), (92, 74, 7, 1.7), (128, 72, 9, 1.0), (482, 72, 12, 1.5), (534, 72, 20, 1.40), (568, 71, 8, 1.6),
            (836, 70, 13, 0), (872, 72, 17, 1.5), (922, 76, 7, 0), (944, 78, 2.6, 0),
            (1042, 74, 10, 1.5), (1064, 73, 8, 0), (1084, 75, 9, 1.6), (1124, 84, 21, 1.38), (1148, 78, 24, 1.30), (1166, 100, 12, 1.5),
            (1140, 104, 9, 0), (1168, 118, 7, 0), (1190, 78, 13, 1.4), (1232, 70, 22, 1.45),
            (24, 596, 26, 1.34), (52, 604, 17, 1.4), (56, 578, 10, 0), (50, 562, 6.5, 0), (72, 588, 8, 1.3), (96, 610, 22, 1.36), (70, 551, 2.6, 0),
            (208, 612, 9, 0), (446, 596, 8.0, 1.5), (471, 602, 2.8, 0), (372, 613, 14, 0),
            (770, 613, 18, 1.35), (806, 611, 6, 1.6), (904, 610, 11, 1.5), (964, 606, 15, 1.35), (1008, 604, 24, 1.38), (988, 612, 14, 0),
            (1230, 608, 18, 1.42), (1231, 582, 2.4, 0), (1262, 613, 9, 1.4))):
        blot(x, y, s, 600 + i * 7, h if h else 0, dark=0.60 if s > 6 else 0.68, heart=s > 6)
    for i, (x, y, s) in enumerate(((1034, 101, 2.4), (1184, 132, 2.5), (232, 583, 2.0), (1150, 158, 3.4))):
        blot(x, y, s, 900 + i, 0, dark=0.55, heart=False)
    # ---- a fine spray here and there
    r = np.random.default_rng(41)
    for cx, cy, sx, sy, n, k in ((1000, 420, 34, 60, 70, 0.45), (960, 520, 26, 36, 40, 0.5), (118, 470, 30, 40, 40, 0.28), (440, 578, 34, 22, 26, 0.35),
                                 (1130, 180, 24, 26, 34, 0.35), (150, 300, 60, 40, 40, 0.10)):
        for i in range(n):
            x, y = r.normal(cx, sx), r.normal(cy, sy); s = 0.35 + abs(r.normal(0, 0.55)); q = 1 + abs(r.normal(0, 0.7)); a = r.uniform(0, 3.14)
            x0, y0, x1, y1 = window(x, y, s * q, s * q, 2)
            if x1 <= x0 or y1 <= y0: continue
            xs = (np.arange(x0, x1) + 0.5) / U - x; ys = (np.arange(y0, y1) + 0.5) / U + Y0 - y
            X = xs[None, :] * np.cos(a) + ys[:, None] * np.sin(a); Y = -xs[None, :] * np.sin(a) + ys[:, None] * np.cos(a)
            page[y0:y1, x0:x1] *= 1 - (k * r.uniform(0.5, 1) * smooth(1.3, 0.6, np.sqrt((X / (s * q)) ** 2 + (Y / s) ** 2)))[..., None]
    for x, y, rx, ry, a, k in ((938, 500, 13, 6.5, -0.45, 0.34), (957, 493, 4.4, 1.6, -0.5, 0.45), (953, 512, 6, 3, -0.8, 0.25), (1147, 158, 2.6, 4.4, 0.3, 0.2)):
        d, (x0, y0, x1, y1) = shape(x, y, rx, ry, int(x), 0.12, 0.5, a, small=True)
        page[y0:y1, x0:x1] *= 1 - (cover(d) * (k + 0.05 * field(N_gran, x0, y0, x1, y1, 5) + 0.2 * np.exp(-(np.minimum(d, 0) / 0.6) ** 2)))[..., None]


def edge_noise(seed, n=W):
    """1D roughness of a torn edge, units"""
    a = fbm(1, n, 330, 3, seed)[0] * 0.9 + fbm(1, n, 60, 3, seed + 1)[0] * 0.55 + fbm(1, n, 9, 3, seed + 2, 0.8)[0] * 0.55
    spikes = np.clip(fbm(1, n, 26, 3, seed + 3, 0.8)[0] - 0.9, 0, 1) * 2.6
    return a + spikes


def torn_edges():
    ys = ((np.arange(H, dtype=F) + 0.5) / U + Y0)[:, None]; xs = np.arange(W)
    for base, sg, seed in ((TOP, 1, 70), (BOT, -1, 80)):
        q = (ys - base) * sg                                   # units into the paper
        e = edge_noise(seed)[None, :]
        rough = fbm(H, W, 8, 2, seed + 9) * 0.7
        black = smooth(0.8, -0.9, q - e + rough)
        # the rough second line about 5 units in: it breaks up like a worn print
        l = 5.3 + fbm(1, W, 420, 3, seed + 4)[0][None, :] * 0.9 + fbm(1, W, 30, 3, seed + 5)[0][None, :] * 0.35
        gaps = np.clip(0.62 + 0.9 * fbm(1, W, 120, 5, seed + 6, 0.85)[0], 0, 1)[None, :]
        line = smooth(0.95, 0.15, np.abs(q - l + rough * 0.6)) * gaps * 0.92
        dirt = smooth(6.4, 0, q) * np.clip(fbm(H, W, 26, 4, seed + 7, 0.7, cell_y=5) - 0.35, 0, 1) * 0.55 * (q > 0)
        thin = smooth(0.42, 0.12, np.abs(q - 8.8)) * 0.42      # and a hairline under it
        page[:] *= ((1 - black) * (1 - line) * (1 - dirt) * (1 - thin))[..., None]


# ---------------------------------------------------------------- sprites (coverage masks)
def smear():
    """selected-row highlight, 304 x 84 units: ink blobs sitting on two lines, a grey glaze between them, fading right"""
    w, h = 304 * U, 84 * U
    x = ((np.arange(w, dtype=F) + 0.5) / U)[None, :]; y = ((np.arange(h, dtype=F) + 0.5) / U)[:, None]
    n1, n2 = field(N_mid, 0, 0, w, h, 71), field(N_scal2, 0, 0, w, h, 72); gr, go = field(N_grain, 0, 0, w, h, 73), field(N_gran, 0, 0, w, h, 74)
    A, B = 26.0, 58.0                                          # inner lines
    out = np.zeros((h, w), F)
    r = np.random.default_rng(5)
    for base, sg, blobs in ((A, -1, ((27, 9.5), (38, 11), (33, 8.5), (58, 6), (69, 7.5), (79, 5), (96, 7), (108, 8), (119, 7.5), (127, 4.5), (152, 6), (162, 7.5), (172, 5),
                                     (194, 3.6), (207, 4.6), (219, 4.2), (236, 3.4), (251, 2.2))),
                            (B, 1, ((25, 5), (37, 7.5), (47, 4), (66, 5), (77, 9.5), (85, 7), (100, 4), (114, 6), (124, 7), (133, 4), (150, 4.5), (160, 7), (171, 6), (188, 3.6), (201, 5),
                                    (216, 3.4), (231, 3.4), (248, 2.2)))):
        q = (y - base) * sg                                    # units away from the row
        d = np.full((h, w), 1e3, F)
        for bx, br in blobs:
            bx = bx + r.uniform(-1.5, 1.5); cy = br * r.uniform(0.05, 0.30)
            d = np.minimum(d, np.sqrt((x - bx) ** 2 * r.uniform(0.75, 1.0) + (q - cy) ** 2) - br)
        flat = q - 1.1 - 0.9 * n1                              # a thin continuous stroke along the line
        d = np.minimum(d, flat) + 0.8 * n1 - 1.1 * (np.abs(n2) * 1.4 - 0.4)
        ink = cover(d, 0.95) * np.clip(0.83 + 0.035 * gr + 0.03 * go + 0.24 * n1 + 0.2 * np.exp(-(np.minimum(d, 0) / 1.3) ** 2), 0, 1)
        ring = 0.055 * smooth(2.9, 2.0, d) + 0.27 * np.exp(-((d - 2.0) / 0.42) ** 2) * np.clip(0.75 + 0.8 * n1, 0.15, 1)
        k = np.maximum(ink, ring * (d > 0)) * (q > 0)
        k = np.maximum(k, smooth(0.9, 0.2, np.abs(q - 0.1)) * 0.94)      # the line itself
        k = np.maximum(k, np.clip(0.62 * np.exp(q / 1.9), 0, 0.62) * (q <= 0))   # and its shadow on the glaze
        out = np.maximum(out, k)
    for bx, by, br in ((35, 9.2, 1.7), (27, 9.8, 0.8), (43.5, 9.0, 0.7), (134, 17.5, 1.7), (141, 19.5, 1.0), (206, 16.5, 0.9), (107, 65, 1.1), (180, 65.5, 0.9)):
        d = np.sqrt((x - bx) ** 2 + (y - by) ** 2) - br + 0.25 * n2
        out = np.maximum(out, cover(d, 0.45) * 0.78)
    d = np.sqrt((x - 136) ** 2 + (y - 10) ** 2) + 0.7 * n2; out = np.maximum(out, 0.12 * np.exp(-((d - 2.6) / 0.9) ** 2))
    glaze = 0.125 * smooth(7, 26, x) * (1 - np.clip((x - 26) / 262, 0, 1) ** 1.1) * smooth(A - 0.5, A + 0.5, y) * smooth(B + 0.5, B - 0.5, y)
    ends = smooth(6, 38, x + 3 * n1) * (1 - smooth(140, 268, x + 10 * n1))
    out = np.maximum(out * ends, glaze)
    return np.clip(out, 0, 1)


def arrow():
    """a small brushed triangle, 32 x 32 units, pointing right"""
    n = 32 * U; x = ((np.arange(n, dtype=F) + 0.5) / U)[None, :]; y = ((np.arange(n, dtype=F) + 0.5) / U)[:, None]
    n1, n2 = field(N_scal2, 0, 0, n, n, 81), field(N_fine, 0, 0, n, n, 82)
    d = np.maximum(6.5 - x, (x - 26.5) * 0.52 + np.abs(y - 16) * 0.855)       # base at 6.5, tip at 26.5
    d = d - 0.9 + 0.55 * n1 + 0.25 * n2
    k = cover(d, 0.5) * np.clip(0.95 + 0.06 * field(N_gran, 0, 0, n, n, 83), 0, 1)
    return k


def stroke():
    """one dry-brush stroke, 240 x 24 units, under the chosen answer of a dialog"""
    w, h = 240 * U, 24 * U
    x = ((np.arange(w, dtype=F) + 0.5) / U)[None, :]; y = ((np.arange(h, dtype=F) + 0.5) / U)[:, None]; t = x / 240
    c = 12 + 1.6 * np.sin(t * 3.0 + 0.4); hw = (6.4 - 2.4 * t) * smooth(-0.012, 0.03, t)
    br = np.asarray(Image.fromarray(np.random.default_rng(12).uniform(0, 1, (34, 7)).astype(F)).resize((w, h), Image.BICUBIC), F)
    a = smooth(-0.6, 1.4, hw - np.abs(y - c) + 1.8 * (br - 0.5) + 0.4 * field(N_fine, 0, 0, w, h, 91))
    a = a * np.clip(1.25 - smooth(0.30, 0.95, t) * (1.9 * (1 - br)) - 0.25 * (1 - br), 0, 1) * smooth(1.0, 0.90, t + 0.12 * (br - 0.5))
    return np.clip(a, 0, 1)


def strips():
    """torn strips for the dialog band, 1280 x 16 units, outside at the top: 5 = paper sliver (minus its broken line), 6 = the black behind it"""
    h = 16 * U; q = ((np.arange(h, dtype=F) + 0.5) / U)[:, None]
    rough = fbm(h, W, 8, 2, 191) * 0.7
    paper = smooth(-0.8, 0.8, q - 3.2 - edge_noise(170)[None, :] + rough)
    l = 6.4 + fbm(1, W, 420, 3, 174)[0][None, :] * 0.8 + fbm(1, W, 30, 3, 175)[0][None, :] * 0.3
    gaps = np.clip(0.55 + 0.9 * fbm(1, W, 120, 5, 176, 0.85)[0], 0, 1)[None, :]
    paper = paper * (1 - 0.9 * gaps * smooth(0.9, 0.15, np.abs(q - l + rough * 0.6)))
    black = smooth(-0.8, 0.8, q - 10.2 - edge_noise(180)[None, :] + rough)
    return paper, black


# ---------------------------------------------------------------- BC4 / BC5
def bc4(a):
    """0..1 image (sides multiple of 4) -> BC4_UNORM blocks, 8 levels between the block's min and max"""
    a = np.where((a > 0) & (a < 1), a * 255 + np.random.default_rng(1).uniform(-0.45, 0.45, a.shape).astype(F), a * 255)
    v = np.clip(np.rint(a), 0, 255).astype(np.int32); h, w = v.shape
    b = v.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    lo, hi = b.min(1), b.max(1); rg = np.maximum(hi - lo, 1)
    q = np.clip(((hi[:, None] - b) * 7 + rg[:, None] // 2) // rg[:, None], 0, 7)      # 0 = hi .. 7 = lo
    idx = np.where(q == 0, 0, np.where(q == 7, 1, q + 1)).astype(np.uint64)
    flat = hi == lo; idx[flat] = 0
    bits = np.zeros(len(b), np.uint64)
    for i in range(16): bits |= idx[:, i] << np.uint64(3 * i)
    out = np.zeros((len(b), 8), np.uint8); out[:, 0] = hi; out[:, 1] = lo
    for i in range(6): out[:, 2 + i] = (bits >> np.uint64(8 * i)).astype(np.uint8)
    return out


def half(a): return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) * 0.25


def main():
    args = [a for a in sys.argv[1:]]; prev = None
    if '--preview' in args: i = args.index('--preview'); prev = args[i + 1]; del args[i:i + 2]
    here = os.path.dirname(os.path.abspath(__file__))
    out = args[0] if args else os.path.join(here, '..', '..', '..', 'reborn', 'infamous-recomp', 'assets', 'menu_art.bin')
    build_page(); print('page %.0f s' % (time.time() - t0))
    torn_edges()
    rgb = np.clip(page, 0, 1)
    Y = (rgb[..., 0] + 2 * rgb[..., 1] + rgb[..., 2]) * 0.25
    Co = (rgb[..., 0] - rgb[..., 2]) * 0.5; Cg = rgb[..., 1] - (rgb[..., 0] + rgb[..., 2]) * 0.5
    ink = np.zeros((AH, AW), F)
    ink[:H, :W] = Y; ink[:H, W:] = Y[:, -1:]; ink[H:H + 4] = ink[H - 1:H]          # gutters repeat the border
    spr = [(0, 0, W, H, 1 / U)]
    def put(a, x, y):
        ink[y:y + a.shape[0], x:x + a.shape[1]] = a; spr.append((x, y, a.shape[1], a.shape[0], 1 / U))
    ar = arrow(); pa, bl = strips()
    put(smear(), 16, 1672); put(ar, 960, 1672); put(ar[::1].T[::-1], 1088, 1672); put(stroke(), 1216, 1672)
    y = 1944; put(pa, 0, y); ink[y - 8:y] = 0; ink[y + pa.shape[0]:y + pa.shape[0] + 8, :W] = pa[-1:]
    y = 2000 - 0; put(bl, 0, y); ink[y - 4:y] = 0
    ink[y - 8:y - 4, :W] = pa[-1:]; ink[1944:2048, W:] = ink[1944:2048, W - 1:W]
    # colour, quarter size
    def quarter(a): return np.asarray(Image.fromarray(a.astype(F)).resize((W // 4, H // 4), Image.BOX), F)
    chroma = np.full((2, CH, CW), 0.5, F)
    for c, a in enumerate((Co, Cg)):
        q = np.clip((quarter(a) + 0.4) / 0.8, 0, 1); chroma[c, :H // 4, :W // 4] = q
        chroma[c, :H // 4, W // 4:] = q[:, -1:]; chroma[c, H // 4:H // 4 + 2] = chroma[c, H // 4 - 1]
    blob = bytearray(b'IFUIART1' + struct.pack('<7I', AW, AH, MIPS, CW, CH, MIPS, len(spr)))
    for s in spr: blob += struct.pack('<8f', *s, 0, 0, 0)
    a = ink
    for m in range(MIPS): blob += bc4(a).tobytes(); a = half(a)
    c = chroma
    for m in range(MIPS):
        r, g = bc4(c[0]), bc4(c[1]); blob += np.concatenate([r, g], 1).tobytes(); c = np.stack([half(c[0]), half(c[1])])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'wb') as f: f.write(blob)
    print('wrote %s, %.1f MB, %.0f s' % (os.path.normpath(out), len(blob) / 1e6, time.time() - t0))
    if prev:
        os.makedirs(prev, exist_ok=True)
        Image.fromarray((rgb * 255 + 0.5).astype(np.uint8)).save(os.path.join(prev, 'art_page.png'))
        Image.fromarray((255 - ink[1664:] * 255 + 0.5).astype(np.uint8)).save(os.path.join(prev, 'art_sprites.png'))


if __name__ == '__main__': main()
