"""Xbox and Nintendo versions of the game's button prompts, for the port's prompt swap (KBM GLYPHS in rsx_d3d12_backend.c)
and for its own menus (rsx_ui_overlay.c).

The game draws PlayStation symbols from one icon font (font_icons_00.dds, the same bytes in every lang_*.xpp) and from
eleven small HUD textures in core.xpp.  This script reads those from your copy of the game and writes the same textures
with other buttons in the same places.  By position: the south button is cross = A on Xbox = B on Nintendo.
The buttons are drawn here from shapes, in the game's style (slate faces, dark outline, light on the upper rim); the
letters use the game's typeface (assets/ui_font.bin, tools/extract_ui_font.py) or, without it, a bold system font.
The logo, the '?' and the two tilted sticks have no maker's symbol: their blocks are copied as they are.

  assets/pad_prompts.bin   "IFPADIC1", u32 n, n x {u32 w, h, fmt 0x88, nb (level 0), csum, levels, chain (bytes of all levels);
                           original level 0; Xbox chain; Nintendo chain}            DXT5, stored bottom-up like the game's
  assets/pad_icons_ui.bin  "IFUIPAD2", u32 w, h, 7, one RGBA8 picture for each of MODELS      the icon font, upright, for the overlay
  assets/prompts_hd.bin    "IFPADHD2", u32 n, u32 7, n x {u32 w, h, fmt 0x88, nb, csum of the original; u32 w, h, levels, chain of the new one;
                           original level 0; a chain for each of MODELS}: all prompts drawn again at HUD_K / FONT_K times the size (the
                           game's are 32x16 and 32x32 texels: a blur at 1440p)
MODELS, in this order everywhere (g_pad_model, cellPad.c): DualShock 3, DualShock 4, DualSense, Xbox 360, Xbox One, Xbox Series, Switch Pro.
All hold game texture data: they stay in assets/ (git-ignored).

usage: python make_pad_prompts.py [--game <folder with PS3_GAME>] [--out <assets folder>] [--preview <folder>]     (about 20 s)
"""
import argparse, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = os.path.normpath(os.path.join(HERE, '..', '..', 'reborn', 'infamous-recomp'))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(PORT, 'tools'))
from psarc import Psarc                                                      # noqa: E402
from kbm_glyphs_dxt import dxt5_decode, dxt5_encode, tex_csum                # noqa: E402

S = 8                                                                        # supersampling
HUD_K, FONT_K = 8, 2                                                         # prompts_hd.bin: times the original size (the font has no smaller levels in the
                                                                             # game, so its sampler reads none: not more than what 1440p to 4K show)
F = np.float32
LINE = (5, 7, 11)                                                            # outline
FACE, RIM_HI, RIM_LO = (37, 48, 62), (128, 146, 170), (68, 80, 97)           # round buttons
PLATE, PLATE_HI, PLATE_LO = (59, 63, 73), (158, 163, 174), (92, 96, 104)     # shoulder plates
WHITE, YELLOW = (246, 247, 250), (222, 205, 84)
XBOX = {'A': (74, 200, 112), 'B': (232, 88, 96), 'X': (104, 150, 240), 'Y': (238, 198, 74)}
NINT = {k: (232, 234, 238) for k in 'ABXY'}                                  # the Pro Controller's letters have no colour


# ---------------------------------------------------------------- drawing: coverage masks on a supersampled cell
class Cell:
    def __init__(s, w, h):
        s.w, s.h = w, h; s.rgb = np.zeros((h * S, w * S, 3), F); s.a = np.zeros((h * S, w * S), F)
        s.x = ((np.arange(w * S, dtype=F) + 0.5) / S)[None, :]; s.y = ((np.arange(h * S, dtype=F) + 0.5) / S)[:, None]

    def put(s, mask, col):
        """col: one colour, or an (h, w, 3) field"""
        m = np.clip(mask, 0, 1).astype(F); c = np.asarray(col, F); c = c[None, None, :] if c.ndim == 1 else c
        s.rgb = s.rgb * (1 - m[..., None]) + c * m[..., None]; s.a = s.a + m * (1 - s.a)     # premultiplied

    def level(s, w, h):
        """the cell at w x h texels: straight alpha, the outline's colour under the transparent texels"""
        ky, kx = s.h * S // h, s.w * S // w
        a = s.a.reshape(h, ky, w, kx).mean((1, 3)); c = s.rgb.reshape(h, ky, w, kx, 3).mean((1, 3))
        out = np.where(a[..., None] > 1e-3, c / np.maximum(a[..., None], 1e-3), np.asarray(LINE, F))
        return np.concatenate([np.clip(out, 0, 255), np.clip(a[..., None] * 255, 0, 255)], -1).round().astype(np.uint8)


def edge(d): return np.clip(0.5 - d * S, 0, 1)                               # distance in texels (< 0 inside) -> coverage
def mix(a, b, t): return np.asarray(a, F) * (1 - t[..., None]) + np.asarray(b, F) * t[..., None]


def rbox(c, x0, y0, x1, y1, r):
    """rounded box; r = one radius or (top left, top right, bottom right, bottom left)"""
    r = (r,) * 4 if np.isscalar(r) else r
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; X, Y = np.broadcast_arrays(c.x - cx, c.y - cy)
    rr = np.where(Y < 0, np.where(X < 0, r[0], r[1]), np.where(X < 0, r[3], r[2]))
    qx, qy = np.abs(X) - (x1 - x0) / 2 + rr, np.abs(Y) - (y1 - y0) / 2 + rr
    return np.minimum(np.maximum(qx, qy), 0) + np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) - rr


def solid(c, d, y0, y1, face, hi, lo, line=1.6, rim=1.7):
    """a moulded piece: outline, face, light along its upper rim and a little along the lower one. d = its distance field"""
    t = np.broadcast_to(np.clip((c.y - y0) / (y1 - y0), 0, 1), d.shape)
    c.put(edge(d), LINE)
    c.put(edge(d + line), mix([v * 0.93 for v in face], [v * 1.10 for v in face], t))
    ring = edge(d + line) * np.clip(1 - np.abs(d + line + rim * 0.55) / rim, 0, 1)
    c.put(ring * np.clip(1 - t * 2.4, 0, 1) * 0.95, hi); c.put(ring * np.clip(t * 2.4 - 1.4, 0, 1) * 0.75, lo)


class Letters:
    def __init__(s, assets):
        s.g = None; p = os.path.join(assets, 'ui_font.bin')
        if os.path.isfile(p):
            d = open(p, 'rb').read(); W, H, nt, line, ni = struct.unpack('<5I', d[8:28])
            s.g = {}
            for i in range(nt):
                q = struct.unpack('<Ihhhhhhhh', d[40 + 20 * i:60 + 20 * i]); s.g[chr(q[0])] = q[1:8]
            at = np.frombuffer(d, np.uint8, W * H * 4, 40 + 20 * (nt + ni)).reshape(H, W, 4); s.at = at[..., 3]
        else:
            w = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts')
            s.f = next(q for q in (os.environ.get('KBM_FONT'), os.path.join(w, 'arialbd.ttf'), os.path.join(w, 'DejaVuSans-Bold.ttf')) if q and os.path.isfile(q))
        print('letters:', p if s.g else s.f)

    def mask(s, c, text, cx, cy, cap, bold=0.0, maxw=None, track=0.0):
        """text with capitals `cap` texels tall centred on (cx, cy); bold = extra weight in texels"""
        k = cap * S / 61.0
        if s.g:
            wd = sum(s.g[ch][6] for ch in text) + track * (len(text) - 1); im = Image.new('L', (int(wd) + 40, 120)); x = 20.0
            for ch in text:
                gx, gy, gw, gh, xo, yo, adv = s.g[ch]; im.paste(Image.fromarray(s.at[gy:gy + gh, gx:gx + gw].copy()), (int(round(x)) + xo, yo + 5)); x += adv + track
        else:
            f = ImageFont.truetype(s.f, 84); b = f.getbbox(text); im = Image.new('L', (b[2] + 40, 120)); ImageDraw.Draw(im).text((20, 26 - f.getbbox('H')[1]), text, font=f, fill=255)
        a = np.asarray(im); xs = np.nonzero(a.max(0) > 60)[0]; im = im.crop((int(xs[0]) - 6, 26 - 14, int(xs[-1]) + 7, 26 + 61 + 14))
        kx = min(k, (maxw * S) / (im.width - 12)) if maxw else k
        big = np.asarray(im.resize((max(1, int(im.width * kx)), max(1, int(im.height * k))), Image.BICUBIC), F) / 255
        r = max(1, int(round(0.42 * S)))                                      # soften, then cut again: smooth outlines at any size
        for ax in (0, 1):
            for _ in range(2):
                big = np.stack([np.roll(big, o, ax) for o in range(-r, r + 1)]).mean(0)
        cut = 0.5 - 0.42 * bold; big = np.clip((big - cut) * 5 + 0.5, 0, 1)
        out = np.zeros(c.a.shape, F); h, w = big.shape; x0, y0 = int(round(cx * S - w / 2)), int(round(cy * S - h / 2))
        ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(out.shape[1], x0 + w), min(out.shape[0], y0 + h)
        out[ay0:ay1, ax0:ax1] = big[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]
        return out


def shadow(m, dx, dy):
    return np.roll(np.roll(m, int(round(dy * S)), 0), int(round(dx * S)), 1)


def grown(m, r):
    """the mask fattened by r texels all round"""
    return np.maximum.reduce([m] + [shadow(m, r * k * np.cos(t), r * k * np.sin(t)) for k in (0.5, 1.0) for t in np.arange(16) * np.pi / 8])


# ---------------------------------------------------------------- the pieces
def round_button(c, cx, cy, r, line=1.6):
    solid(c, np.sqrt((c.x - cx) ** 2 + (c.y - cy) ** 2) - r, cy - r, cy + r, FACE, RIM_HI, RIM_LO, line, 1.9 * r / 21)


def face_button(L, w, h, cx, cy, r, letter, col, line=1.6):
    c = Cell(w, h); round_button(c, cx, cy, r, line)
    c.put(L.mask(c, letter, cx, cy, r * 1.22, 0.35 * r / 21), col); return c


def symbol(L, w, h, cx, cy, cap, letter, col, outline):
    """the HUD's bare symbol: only the letter; the colourless ones get a dark edge to stand out on a bright scene"""
    c = Cell(w, h)
    m = L.mask(c, letter, cx, cy, cap, 0.35)
    if outline: c.put(grown(m, 1.1) * 0.85, LINE)
    c.put(m, col); return c


def shoulder(L, w, h, box, text, k=1.0, cap=21.0, face=(PLATE, PLATE_HI, PLATE_LO)):
    """bumpers (LB, L) are low with a round outer corner, triggers (LT, ZL) taller with a round top"""
    c = Cell(w, h); x0, y0, x1, y1 = box; left = text[-1] == 'L' or text[0] == 'L'; trig = text[0] == 'Z' or text[-1] == 'T'
    big, small, low = (15 * k, 9 * k, 4 * k) if trig else (13 * k, 4 * k, 4 * k)
    if trig: y0 -= 3 * k
    d = rbox(c, x0, y0, x1, y1, (big, small, low, low) if left else (small, big, low, low))
    solid(c, d, y0, y1, *face, 1.5 * max(k, 0.6), 1.8 * max(k, 0.55))
    m = L.mask(c, text, (x0 + x1) / 2, (y0 + y1) / 2 + 0.6 * k, cap, 0.30 * k, maxw=(x1 - x0) * 0.78, track=3)
    c.put(shadow(m, 1.0 * k, 1.2 * k) * 0.75, LINE); c.put(m, WHITE); return c


def small_button(w, h, what):
    """Menu / View, + / -"""
    c = Cell(w, h); cx, cy = w / 2, h / 2; round_button(c, cx, cy, 19.5)
    bar = lambda x, y, hw, hh, r=1.0: edge(rbox(c, x - hw, y - hh, x + hw, y + hh, r))
    if what == 'menu':
        for dy in (-6.2, 0, 6.2): c.put(bar(cx, cy + dy, 9.4, 1.55), WHITE)
    elif what == 'view':
        for dx, dy in ((-3.4, -3.2), (3.4, 3.2)):                             # the back sheet, then the front one over it
            d = rbox(c, cx + dx - 7, cy + dy - 5.4, cx + dx + 7, cy + dy + 5.4, 1.4)
            c.put(edge(d - 1.0), FACE); c.put(edge(d), WHITE); c.put(edge(d + 2.3), FACE)
    else:
        c.put(bar(cx, cy, 10.2, 2.3), WHITE)
        if what == 'plus': c.put(bar(cx, cy, 2.3, 10.2), WHITE)
    return c


def stick_press(L, w, h, text, arrow):
    c = Cell(w, h); cx = 29.6
    solid(c, rbox(c, 13.5, 24, 45.7, 50.5, 9), 24, 50, (62, 60, 60), (92, 90, 90), (84, 82, 82), 2.0, 2.2)
    d = (np.sqrt(((c.x - cx) / 28.6) ** 2 + ((c.y - 18) / 16.8) ** 2) - 1) * 16.8
    solid(c, d, 1, 35, (20, 20, 23), (140, 136, 134), (52, 50, 50), 1.6, 2.4)
    m = L.mask(c, text, cx - (7.6 if arrow else 0), 18.2, 18.0, 0.30, maxw=36, track=3); c.put(m, WHITE)
    if arrow:                                                                 # pushed in: L and a small arrow down
        ax, ay = cx + 9.8, 18.9; X, Y = np.abs(c.x - ax), c.y - ay
        c.put(edge(np.maximum(-(Y + 4.6), X * 0.80 + Y * 0.60 - 3.6)), WHITE)
    return c


def dpad(w, h, hot):
    """one-piece cross, the pressed arm in the game's yellow"""
    c = Cell(w, h); cx = cy = 25.8; R, q = 19.4, 7.0
    d = np.minimum(rbox(c, cx - R, cy - q, cx + R, cy + q, 2.6), rbox(c, cx - q, cy - R, cx + q, cy + R, 2.6))
    solid(c, d, cy - R, cy + R, (80, 82, 88), (172, 174, 180), (116, 118, 124), 1.7, 1.7)
    for n, (dx, dy) in {'left': (-1, 0), 'right': (1, 0), 'up': (0, -1), 'down': (0, 1)}.items():
        u, v = (c.x - cx) * dx + (c.y - cy) * dy, (c.x - cx) * dy + (c.y - cy) * dx
        u, v = np.broadcast_arrays(u, v); on = n == hot
        if on: c.put(edge(np.maximum(d + 1.7, 6.6 - u)), mix(YELLOW, [k * 0.84 for k in YELLOW], np.clip((c.y - cy + R) / (2 * R), 0, 1) * np.ones_like(d)))
        c.put(edge(np.maximum(10.4 - u, np.abs(v) * 0.80 + u * 0.60 - 9.3)) * (0.85 if on else 0.55), LINE)      # the moulded arrow
    c.put(np.clip(1 - np.sqrt((c.x - cx) ** 2 + (c.y - cy) ** 2) / 4.6, 0, 1) * 0.45, LINE)
    return c


# ---------------------------------------------------------------- PlayStation: the game's own shapes, for prompts_hd.bin
PS_FONT = {'circle': (232, 86, 124), 'square': (214, 132, 212), 'triangle': (12, 190, 146), 'cross': (116, 152, 240)}
PS_BARE = {'circle': (208, 70, 62), 'square': (226, 140, 232), 'triangle': (56, 204, 88), 'cross': (142, 140, 222)}


def seg(c, x0, y0, x1, y1):
    """distance to a line"""
    dx, dy = x1 - x0, y1 - y0; t = np.clip(((c.x - x0) * dx + (c.y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.sqrt((c.x - x0 - t * dx) ** 2 + (c.y - y0 - t * dy) ** 2)


def ps_mark(c, what, cx, cy, r, t):
    """coverage of the symbol, r = its half size, t = half the line"""
    if what == 'circle': d = np.abs(np.sqrt((c.x - cx) ** 2 + (c.y - cy) ** 2) - r) - t
    elif what == 'square': d = np.abs(np.maximum(np.abs(c.x - cx), np.abs(c.y - cy)) - r * 0.90) - t
    elif what == 'cross': k = r * 0.94; d = np.minimum(seg(c, cx - k, cy - k, cx + k, cy + k), seg(c, cx - k, cy + k, cx + k, cy - k)) - t
    else:
        a, b, e = (cx, cy - r * 1.14), (cx - r * 1.12, cy + r * 0.76), (cx + r * 1.12, cy + r * 0.76)
        d = np.minimum(np.minimum(seg(c, *a, *b), seg(c, *b, *e)), seg(c, *e, *a)) - t
    return edge(d)


def ps_button(w, h, cx, cy, r, what, line=1.6):
    c = Cell(w, h); round_button(c, cx, cy, r, line); m = ps_mark(c, what, cx, cy, r * 0.60, 1.35 * r / 21)
    c.put(m, PS_FONT[what]); return c


def ps_shoulder(L, w, h, box, text, k=1.0, cap=21.0, face=(PLATE, PLATE_HI, PLATE_LO)):
    c = Cell(w, h); x0, y0, x1, y1 = box
    solid(c, rbox(c, x0, y0, x1, y1, 4.2 * k), y0, y1, *face, 1.5 * max(k, 0.6), 1.8 * max(k, 0.55))
    m = L.mask(c, text, (x0 + x1) / 2, (y0 + y1) / 2 + 0.6 * k, cap, 0.34 * k, maxw=(x1 - x0) * 0.76, track=5)
    c.put(shadow(m, 1.0 * k, 1.2 * k) * 0.75, LINE); c.put(m, WHITE); return c


def ps_small(L, w, h, what):
    """START over its arrow, SELECT over its bar"""
    c = Cell(w, h); cx = w / 2
    if what == 'START':
        a, b, e = np.array([12.8, 26.4]), np.array([54.0, 36.4]), np.array([12.8, 47.6]); ds = []
        for p, q in ((a, b), (b, e), (e, a)): n = np.array([(q - p)[1], -(q - p)[0]]); n = n / np.hypot(*n); ds.append((c.x - p[0]) * n[0] + (c.y - p[1]) * n[1])
        solid(c, np.maximum.reduce(np.broadcast_arrays(*ds)) - 1.6, 24, 50, FACE, RIM_HI, RIM_LO)
    else: solid(c, rbox(c, 10.4, 30.4, 49.6, 48.6, 2.4), 30.4, 48.6, PLATE, PLATE_HI, PLATE_LO)
    m = L.mask(c, what, cx, 11.0, 15.6, 0.10, maxw=57.0, track=2); c.put(shadow(m, 0.6, 0.8) * 0.45, LINE); c.put(m, WHITE); return c


def ps_dpad(w, h, hot):
    """four separate keys, the pressed one in the game's yellow"""
    c = Cell(w, h); cx = cy = 25.8
    for n, (dx, dy) in {'left': (-1, 0), 'right': (1, 0), 'up': (0, -1), 'down': (0, 1)}.items():
        u, v = np.broadcast_arrays((c.x - cx) * dx + (c.y - cy) * dy, (c.x - cx) * dy + (c.y - cy) * dx); v = np.abs(v)
        d = np.maximum.reduce([u - 18.6, v - 6.4, (v - u) * 0.7071 + 1.9]); on = n == hot      # outer edge, sides, the tip towards the middle
        d = np.minimum(np.maximum(d + 1.4, 0), 9) + np.minimum(d + 1.4, 0) - 1.4
        f = (YELLOW, (246, 236, 150), (150, 138, 40)) if on else ((72, 72, 74), (146, 146, 150), (92, 92, 96))
        solid(c, d, cy - 19, cy + 19, *f, 1.3, 1.5)
    return c


# ---------------------------------------------------------------- what the other models have of their own
PS5_MARK = (226, 230, 238)                                                   # the DualSense's symbols have no colour
X360 = {'A': (72, 168, 60), 'B': (204, 44, 44), 'X': (46, 96, 204), 'Y': (232, 172, 24)}


def gloss_button(L, w, h, cx, cy, r, letter, col, line=1.6):
    """Xbox 360: a coloured glass ball with the letter inside"""
    c = Cell(w, h); rr = np.sqrt((c.x - cx) ** 2 + (c.y - cy) ** 2); rr, yy = np.broadcast_arrays(rr, c.y); k = r / 21.0
    c.put(edge(rr - r), LINE); t = np.clip((yy - cy + r) / (2 * r), 0, 1)
    c.put(edge(rr - r + line), mix([v * 0.62 for v in col], [min(255, v * 1.18 + 14) for v in col], t))
    c.put(edge(rr - r + line) * np.clip((rr - r * 0.62) / (r * 0.38), 0, 1) * 0.45, [v * 0.34 for v in col])      # darker towards the rim
    m = L.mask(c, letter, cx, cy + 0.4 * k, r * 1.16, 0.42 * k); c.put(shadow(m, 0.7 * k, 0.9 * k) * 0.55, [v * 0.22 for v in col]); c.put(m, (250, 250, 250))
    hi = np.sqrt(((c.x - cx) / (r * 0.70)) ** 2 + ((c.y - cy + r * 0.46) / (r * 0.38)) ** 2) - 1
    c.put(np.clip(-hi * 2.2, 0, 1) * np.clip(1 - (yy - cy + r) / (r * 0.95), 0, 1) * 0.62, (255, 255, 255)); return c


def ps_plain(w, h, cx, cy, r, what, line=1.6):
    """DualSense: the symbol without colour"""
    c = Cell(w, h); round_button(c, cx, cy, r, line); c.put(ps_mark(c, what, cx, cy, r * 0.60, 1.30 * r / 21), PS5_MARK); return c


def word_button(L, w, h, what):
    """DualShock 4: OPTIONS / SHARE over a small upright key"""
    c = Cell(w, h); cx = w / 2; solid(c, rbox(c, cx - 6.6, 21.0, cx + 6.6, 49.4, 6.4), 21.0, 49.4, PLATE, PLATE_HI, PLATE_LO)
    m = L.mask(c, what, cx, 10.6, 14.2, 0.14, maxw=58.0, track=1); c.put(shadow(m, 0.6, 0.8) * 0.45, LINE); c.put(m, WHITE); return c


def mark_button(w, h, what):
    """DualSense: three lines (Options) or three rays (Create) over a small upright key"""
    c = Cell(w, h); cx = w / 2; solid(c, rbox(c, cx - 6.6, 23.0, cx + 6.6, 50.0, 6.4), 23.0, 50.0, PLATE, PLATE_HI, PLATE_LO)
    if what == 'options': d = np.minimum.reduce([np.broadcast_to(seg(c, cx - 8.6, y, cx + 8.6, y), c.a.shape) for y in (5.2, 10.6, 16.0)]) - 1.35
    else: d = np.minimum.reduce([np.broadcast_to(seg(c, *q), c.a.shape) for q in ((cx, 3.6, cx, 15.0), (cx - 9.4, 6.4, cx - 5.6, 15.6), (cx + 9.4, 6.4, cx + 5.6, 15.6))]) - 1.45
    m = edge(d); c.put(grown(m, 0.8) * 0.45, LINE); c.put(m, WHITE); return c


def arrow_button(w, h, left):
    """Xbox 360: BACK and START, a small round key with an arrow"""
    c = Cell(w, h); cx, cy = w / 2, h / 2; round_button(c, cx, cy, 19.5); u, v = np.broadcast_arrays((c.x - cx) * (-1 if left else 1), np.abs(c.y - cy))
    c.put(edge(np.maximum(-(u + 6.2), v * 0.80 + u * 0.60 - 5.6)), WHITE); return c


def dish_dpad(w, h, hot, silver):
    """Xbox 360 and Series: the cross stands in a round dish"""
    c = Cell(w, h); cx = cy = 25.8; rr = np.broadcast_to(np.sqrt((c.x - cx) ** 2 + (c.y - cy) ** 2), c.a.shape); t = np.broadcast_to(np.clip((c.y - cy + 24) / 48, 0, 1), c.a.shape)
    a, b = ((168, 172, 178), (104, 108, 114)) if silver else ((30, 32, 36), (62, 66, 72))
    c.put(edge(rr - 24.2), LINE); c.put(edge(rr - 22.8), mix(a, b, t)); c.put(edge(np.abs(rr - 22.0) - 0.7) * 0.5, (206, 210, 216) if silver else (128, 134, 142))
    k = dpad(w, h, hot); m = k.a; c.rgb = c.rgb * (1 - m[..., None]) + k.rgb; c.a = c.a + m * (1 - c.a); return c


# ---------------------------------------------------------------- the icon font: cell (x, y upright, w, h) of each code
CELLS = {0xF080: (61, 162, 52, 52), 0xF081: (114, 162, 52, 52), 0xF082: (167, 162, 52, 52), 0xF083: (220, 162, 52, 52), 0xF084: (408, 0, 60, 52),
         0xF085: (0, 109, 60, 52), 0xF086: (61, 109, 60, 52), 0xF087: (122, 109, 60, 52), 0xF088: (183, 109, 60, 52), 0xF089: (244, 109, 60, 52),
         0xF08B: (366, 109, 60, 52), 0xF08D: (0, 162, 60, 52), 0xF090: (273, 162, 52, 52), 0xF091: (326, 162, 52, 52), 0xF092: (379, 162, 52, 52),
         0xF093: (432, 106, 52, 52), 0xF094: (432, 159, 52, 52)}
FAMILIES = ({'name': 'xbox', 'col': XBOX, 'face': 'BXYA', 'sh': ('LB', 'LT', 'RB', 'RT'), 'st': 'menu', 'se': 'view', 'press': ('LS', 'RS', False)},
            {'name': 'nintendo', 'col': NINT, 'face': 'AYXB', 'sh': ('L', 'ZL', 'R', 'ZR'), 'st': 'plus', 'se': 'minus', 'press': ('L', 'R', True)})
                                                                             # 'face': circle, square, triangle, cross
PS = {'name': 'playstation', 'model': 'ds3', 'face': ('circle', 'square', 'triangle', 'cross'), 'sh': ('L1', 'L2', 'R1', 'R2'), 'press': ('L3', 'R3', False)}

MODELS = (PS, dict(PS, model='ds4'), dict(PS, model='ds5'), dict(FAMILIES[0], model='x360'), dict(FAMILIES[0], model='xone'), dict(FAMILIES[0], model='xseries'), dict(FAMILIES[1], model='switch'))


def own_piece(L, w, h, code, fam):
    """the cells in which a model differs from its family, else None"""
    m = fam.get('model')
    if m == 'ds4' and code in (0xF088, 0xF089): return word_button(L, w, h, 'OPTIONS' if code == 0xF088 else 'SHARE')
    if m == 'ds5' and code in (0xF088, 0xF089): return mark_button(w, h, 'options' if code == 0xF088 else 'create')
    if m == 'ds5' and code <= 0xF083: return ps_plain(w, h, 26, 26, 21.0, fam['face'][code - 0xF080])
    if m == 'x360' and code <= 0xF083: ch = fam['face'][code - 0xF080]; return gloss_button(L, w, h, 26, 26, 21.0, ch, X360[ch])
    if m == 'x360' and code in (0xF088, 0xF089): return arrow_button(w, h, code == 0xF089)
    if m in ('x360', 'xseries') and code >= 0xF090: return dish_dpad(w, h, {0xF090: '', 0xF091: 'right', 0xF092: 'up', 0xF093: 'left', 0xF094: 'down'}[code], m == 'x360')
    return None


def icon_font(L, orig, fam, k=1):
    """k > 1: at k times the size; what is not drawn here (logo, tilted sticks, '?') is the original, enlarged"""
    out = orig.copy() if k == 1 else enlarge(orig, k); plate = (3.4, 7.4, 56.6, 43.0); ps = fam['name'] == 'playstation'
    for code, (x, y, w, h) in CELLS.items():
        c = own_piece(L, w, h, code, fam)
        if c is not None: pass
        elif ps and code <= 0xF083: c = ps_button(w, h, 26, 26, 21.0, fam['face'][code - 0xF080])
        elif ps and code <= 0xF087: c = ps_shoulder(L, w, h, plate, fam['sh'][code - 0xF084])
        elif ps and code in (0xF088, 0xF089): c = ps_small(L, w, h, 'START' if code == 0xF088 else 'SELECT')
        elif ps and code >= 0xF090: c = ps_dpad(w, h, {0xF090: '', 0xF091: 'right', 0xF092: 'up', 0xF093: 'left', 0xF094: 'down'}[code])
        elif code <= 0xF083: ch = fam['face'][code - 0xF080]; c = face_button(L, w, h, 26, 26, 21.0, ch, fam['col'][ch])
        elif code <= 0xF087: c = shoulder(L, w, h, plate, fam['sh'][code - 0xF084])
        elif code == 0xF088: c = small_button(w, h, fam['st'])
        elif code == 0xF089: c = small_button(w, h, fam['se'])
        elif code in (0xF08B, 0xF08D): c = stick_press(L, w, h, fam['press'][code == 0xF08D], fam['press'][2])
        else: c = dpad(w, h, {0xF090: '', 0xF091: 'right', 0xF092: 'up', 0xF093: 'left', 0xF094: 'down'}[code])
        out[y * k:(y + h) * k, x * k:(x + w) * k] = c.level(w * k, h * k)
    return out


def enlarge(img, k):
    """Lanczos on premultiplied colours, so the transparent texels leave no seam"""
    a = img.astype(F); p = np.concatenate([a[..., :3] * a[..., 3:] / 255, a[..., 3:]], -1); h, w = img.shape[:2]
    p = np.stack([np.asarray(Image.fromarray(p[..., i]).resize((w * k, h * k), Image.LANCZOS)) for i in range(4)], -1); al = np.clip(p[..., 3:], 0, 255)
    return np.concatenate([np.clip(np.where(al > 1, p[..., :3] * 255 / np.maximum(al, 1), 0), 0, 255), al], -1).round().astype(np.uint8)


# (oid in core.xpp, kind, index): the HUD's round buttons, bare symbols and shoulder labels
HUD = [(104863, 'button', 0), (109235, 'button', 1), (112262, 'button', 2), (114719, 'button', 3),
       (105340, 'symbol', 0), (109491, 'symbol', 1), (112638, 'symbol', 2), (101272, 'symbol', 3),
       (105741, 'label', 0), (111504, 'label', 1), (109557, 'label', 2)]


def hud_cell(L, orig, kind, i, fam):
    h, w = orig.shape[:2]; ys, xs = np.nonzero(orig[..., 3] > 128); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    m = fam.get('model')
    if fam['name'] == 'playstation':
        dark = ((24, 34, 46), (92, 108, 124), (52, 64, 78)); what = fam['face'][i] if kind != 'label' else ''
        if kind == 'label': return ps_shoulder(L, w, h, (x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2), fam['sh'][i], 0.42, 6.6, dark)
        if kind == 'button': return (ps_plain if m == 'ds5' else ps_button)(w, h, cx, cy, min(x1 - x0, y1 - y0) / 2, what, 1.0)
        c = Cell(w, h); r = {'circle': 11.3, 'square': 12.2, 'triangle': 10.6, 'cross': 9.4}[what]; k = ps_mark(c, what, cx, cy + (1.4 if what == 'triangle' else 0), r, 0.98)
        c.put(grown(k, 0.5) * (0.6 if m == 'ds5' else 0.35), LINE); c.put(k, PS5_MARK if m == 'ds5' else PS_BARE[what]); return c
    if kind == 'label': return shoulder(L, w, h, (x0 - 0.2, y0 + (0.4 if fam['sh'][i][0] == 'Z' or fam['sh'][i][-1] == 'T' else 0), x1 + 0.2, y1 + 0.2), fam['sh'][i], 0.42, 7.6, ((24, 34, 46), (92, 108, 124), (52, 66, 80)))
    ch = fam['face'][i]
    if kind == 'button' and m == 'x360': return gloss_button(L, w, h, cx, cy, min(x1 - x0, y1 - y0) / 2, ch, X360[ch], 1.0)
    if kind == 'button': return face_button(L, w, h, cx, cy, min(x1 - x0, y1 - y0) / 2, ch, fam['col'][ch], 1.0)
    return symbol(L, w, h, 16, 16, 20.5, ch, fam['col'][ch], fam['name'] == 'nintendo')


# ---------------------------------------------------------------- textures
def find_tex(d, base, oid, sizes):
    k = 0
    while True:
        k = d.find(struct.pack('>I', oid), k + 1)
        if k < 0: raise SystemExit('texture %d not found in the game data' % oid)
        w, h = struct.unpack('>II', d[k + 4:k + 12])
        if (w, h) in sizes:
            off, fmt = struct.unpack('>II', d[k + 0x20:k + 0x28])
            if (fmt >> 8) & 0xFF == 0x88: return w, h, (fmt >> 16) & 0xFF, base + off


def encode(img, orig=None, raw=None):
    """upright RGBA -> DXT5 stored bottom-up; blocks equal to the decoded original keep the original's bytes"""
    h, w = img.shape[:2]; s = img[::-1]; H, W = (h + 3) & ~3, (w + 3) & ~3
    if (H, W) != (h, w): s = np.pad(s, ((0, H - h), (0, W - w), (0, 0)), mode='edge')
    o = orig[::-1] if orig is not None else None; out = bytearray()
    for by in range(0, H, 4):
        for bx in range(0, W, 4):
            b = s[by:by + 4, bx:bx + 4]
            if o is not None and np.array_equal(b, o[by:by + 4, bx:bx + 4]): i = (by // 4 * (W // 4) + bx // 4) * 16; out += raw[i:i + 16]
            else: out += dxt5_encode(np.ascontiguousarray(b))
    return bytes(out)


def bc3(img):
    """upright RGBA -> DXT5 stored bottom-up, all blocks at once: end points on the block's main colour axis"""
    h, w = img.shape[:2]; H, W = (h + 3) & ~3, (w + 3) & ~3; s = np.pad(img[::-1], ((0, H - h), (0, W - w), (0, 0)), mode='edge')
    b = s.reshape(H // 4, 4, W // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4).astype(F); n = len(b); out = np.zeros((n, 16), np.uint8)
    a = b[..., 3]; hi, lo = a.max(1), a.min(1); out[:, 0], out[:, 1] = hi, lo; q = np.where(hi > lo, hi - lo, 1)[:, None]
    i7 = np.where((hi > lo)[:, None], np.round((hi[:, None] - a) * 7 / q), 0).astype(np.int64); code = np.array([0, 2, 3, 4, 5, 6, 7, 1])[i7]   # 0 = hi, 1 = lo, between them 2..7
    bits = np.zeros(n, np.uint64)
    for k in range(16): bits |= code[:, k].astype(np.uint64) << np.uint64(3 * k)
    for k in range(6): out[:, 2 + k] = (bits >> np.uint64(8 * k)) & np.uint64(255)
    wt = np.maximum(a, 1e-3)[..., None]; c = b[..., :3]; mean = (c * wt).sum(1, keepdims=True) / wt.sum(1, keepdims=True); d = (c - mean) * np.sqrt(wt / 255)   # see-through texels weigh little
    cov = np.einsum('nki,nkj->nij', d, d); ax = np.ones((n, 3), F)
    for _ in range(8): ax = np.einsum('nij,nj->ni', cov, ax); ax /= np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-9)
    t = np.einsum('nki,ni->nk', c - mean, ax); t = np.where(a > 8, t, 0); e0, e1 = mean[:, 0] + ax * t.max(1)[:, None], mean[:, 0] + ax * t.min(1)[:, None]
    def pack(e): e = np.clip(e, 0, 255); return (np.round(e[:, 0] * 31 / 255).astype(np.uint32) << 11) | (np.round(e[:, 1] * 63 / 255).astype(np.uint32) << 5) | np.round(e[:, 2] * 31 / 255).astype(np.uint32)
    def unpack(v): return np.stack([((v >> 11) & 31) * 255 / 31, ((v >> 5) & 63) * 255 / 63, (v & 31) * 255 / 31], -1).astype(F)
    p0, p1 = pack(e0), pack(e1); sw = p0 < p1; p0, p1 = np.where(sw, p1, p0), np.where(sw, p0, p1); u0, u1 = unpack(p0), unpack(p1)
    pal = np.stack([u0, u1, (2 * u0 + u1) / 3, (u0 + 2 * u1) / 3], 1); ix = ((c[:, :, None] - pal[:, None]) ** 2).sum(-1).argmin(-1); bits = np.zeros(n, np.uint32)
    for k in range(16): bits |= ix[:, k].astype(np.uint32) << np.uint32(2 * k)
    for o, v in ((8, p0), (10, p1)): out[:, o], out[:, o + 1] = v & 255, v >> 8
    for k in range(4): out[:, 12 + k] = (bits >> np.uint32(8 * k)) & 255
    return out.tobytes()


def write_hd(L, a, font, hud):
    """font: (w, h, raw, orig); hud: list of (w, h, raw, orig, kind, index)"""
    global S
    S, old = 16, S; tex = []; view = []
    w, h, raw, orig = font; fams = MODELS
    imgs = [icon_font(L, orig, f, FONT_K) for f in fams]; view.append(imgs)
    tex.append((w, h, raw, w * FONT_K, h * FONT_K, 1, [bc3(i) for i in imgs]))
    for w, h, raw, orig, kind, i in hud:
        n = (w * HUD_K).bit_length(); chains = []; v = []
        for f in fams:
            c = hud_cell(L, orig, kind, i, f); b = b''; mw, mh = w * HUD_K, h * HUD_K
            for m in range(n):
                im = c.level(mw, mh) if mw * mh > 1 and h * S % mh == 0 else im[:1, :1]
                if m == 0: v.append(im)
                b += bc3(im); mw, mh = max(1, mw // 2), max(1, mh // 2)
            chains.append(b)
        tex.append((w, h, raw, w * HUD_K, h * HUD_K, n, chains)); view.append(v)
    S = old; blob = b'IFPADHD2' + struct.pack('<2I', len(tex), len(MODELS))
    for w, h, raw, hw, hh, n, ch in tex: blob += struct.pack('<9I', w, h, 0x88, len(raw), tex_csum(raw, len(raw)), hw, hh, n, len(ch[0])) + raw + b''.join(ch)
    with open(os.path.join(a.out, 'prompts_hd.bin'), 'wb') as f: f.write(blob)
    print('wrote prompts_hd.bin, %d bytes' % len(blob))
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        def on(img, bg): t = Image.fromarray(img); c = Image.new('RGB', t.size, bg); c.paste(t, (0, 0), t); return c
        for m, v in zip(MODELS, view[0]): on(v, (150, 150, 150)).save(os.path.join(a.preview, 'hd_font_%s.png' % m['model']))
        c = Image.new('RGB', (264 * len(view[1:]), 264 * (1 + len(MODELS))), (74, 92, 120))
        for x, (v, hd) in enumerate(zip(view[1:], hud)):
            c.paste(on(hd[3], (74, 92, 120)).resize((hd[0] * HUD_K, hd[1] * HUD_K), Image.BILINEAR), (x * 264, 0))
            for y, im in enumerate(v): c.paste(on(im, (74, 92, 120)), (x * 264, 264 * (y + 1)))
        c.save(os.path.join(a.preview, 'hd_hud.png'))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--game'); ap.add_argument('--out', default=os.path.join(PORT, 'assets')); ap.add_argument('--preview')
    a = ap.parse_args()
    root = a.game or next(os.path.join(PORT, '..', n) for n in sorted(os.listdir(os.path.join(PORT, '..'))) if os.path.isdir(os.path.join(PORT, '..', n, 'PS3_GAME')))
    arc = Psarc(os.path.join(root, 'PS3_GAME', 'USRDIR', 'cache', 'psarc', 'install1', 'infamous1.psarc_s'))
    L = Letters(a.out); tex = []; shots = []
    d = arc.read(arc.names.index('/lang_english.xpp'))
    w, h, mips, off = find_tex(d, struct.unpack('>I', d[0x28:0x2C])[0], 120625, ((512, 256),)); raw = d[off:off + w * h]; orig = dxt5_decode(raw, w, h)[::-1]
    orig0 = orig; fonts = [icon_font(L, orig, f) for f in FAMILIES]; hd_font = (w, h, raw, orig); hd_hud = []
    tex.append((w, h, raw, 1, [encode(i, orig, raw) for i in fonts])); shots.append((orig, None))
    d = arc.read(arc.names.index('/core.xpp')); base = struct.unpack('>I', d[0x28:0x2C])[0]
    for oid, kind, i in HUD:
        w, h, mips, off = find_tex(d, base, oid, ((32, 32), (32, 16))); raw = d[off:off + w * h]; orig = dxt5_decode(raw, w, h)[::-1]; chains = []
        for f in FAMILIES:
            c = hud_cell(L, orig, kind, i, f); b = b''; mw, mh = w, h
            for m in range(mips): b += encode(c.level(mw, mh)); mw, mh = max(1, mw // 2), max(1, mh // 2)
            chains.append(b)
        tex.append((w, h, raw, mips, chains)); shots.append((orig, kind)); hd_hud.append((w, h, raw, orig, kind, i))
    blob = b'IFPADIC1' + struct.pack('<I', len(tex))
    for w, h, raw, mips, ch in tex:
        blob += struct.pack('<7I', w, h, 0x88, len(raw), tex_csum(raw, len(raw)), mips, len(ch[0])) + raw + ch[0] + ch[1]
    os.makedirs(a.out, exist_ok=True)
    for n, b in (('pad_prompts.bin', blob), ('pad_icons_ui.bin', b'IFUIPAD2' + struct.pack('<3I', 512, 256, len(MODELS)) + b''.join(icon_font(L, orig0, m).tobytes() for m in MODELS))):
        with open(os.path.join(a.out, n), 'wb') as f: f.write(b)
        print('wrote %s, %d bytes' % (os.path.normpath(os.path.join(a.out, n)), len(b)))
    write_hd(L, a, hd_font, hd_hud)
    if a.preview: preview(a.preview, open(os.path.join(a.out, 'pad_prompts.bin'), 'rb').read())


def preview(folder, d):
    """decodes the written file (not the drawings) next to the originals"""
    os.makedirs(folder, exist_ok=True); n = struct.unpack('<I', d[8:12])[0]; o = 12; rows = []
    for t in range(n):
        w, h, fmt, nb, cs, mips, chain = struct.unpack('<7I', d[o:o + 28]); o += 28
        assert tex_csum(d[o:o + nb], nb) == cs
        im = [[dxt5_decode(d[o:o + nb], w, h)[::-1]]]; o += nb
        for f in range(2):
            lv = []; p = o; mw, mh = w, h
            for m in range(mips):
                W4, H4 = (mw + 3) & ~3, (mh + 3) & ~3; lv.append(dxt5_decode(d[p:p + W4 * H4], W4, H4)[:mh, :mw][::-1]); p += W4 * H4; mw, mh = max(1, mw // 2), max(1, mh // 2)
            assert p == o + chain; o = p; im.append(lv)
        rows.append(im)
    assert o == len(d)
    def show(a, z, bg): t = Image.fromarray(a); c = Image.new('RGB', t.size, bg); c.paste(t, (0, 0), t); return c.resize((t.width * z, t.height * z), Image.NEAREST if z > 3 else Image.LANCZOS)
    for k, nm in enumerate(('original', 'xbox', 'nintendo')): show(rows[0][k][0], 3, (150, 150, 150)).save(os.path.join(folder, 'prompts_font_%s.png' % nm))
    z = 6; c = Image.new('RGB', (len(rows[1:]) * 52 * z // 1, 3 * 34 * z), (74, 92, 120))
    for i, im in enumerate(rows[1:]):
        for k in range(3):
            x = i * 52 * z
            for lv in im[k]: c.paste(show(lv, z, (74, 92, 120)), (x, k * 34 * z)); x += (lv.shape[1] + 1) * z
    c.save(os.path.join(folder, 'prompts_hud.png'))


if __name__ == '__main__': main()
