"""The symbols of the map and the mission markers, drawn again at eight times the size (MAP_ICONS in rsx_d3d12_backend.c).

The game's are white or coloured shapes of 16x16, 32x32 and 64x64 texels in core.xpp, which it tints and puts on the radar, the big map, its legend and out in the world: at 1440p they
are a blur. Here every one is drawn from shapes (circles, polygons, lines), in the same place and the same proportions, with all its smaller levels.

  assets/map_icons.bin   "IFMAPIC1", u32 n, n x {u32 w, h, fmt 0x88, nb, csum of the original; u32 w, h, levels, chain of the new one; original level 0; the chain}   DXT5, bottom-up

The original is in the file only so that the port knows which texture is meant (every byte is compared): it stays in assets/ (git-ignored).

usage: python make_map_icons.py [--game <folder with PS3_GAME>] [--out <assets folder>] [--preview <png>]
"""
import argparse, os, struct, sys
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_pad_prompts as P                                                                                       # noqa: E402
from make_pad_prompts import PORT, Cell, Psarc, bc3, dxt5_decode, edge, find_tex, seg, tex_csum                     # noqa: E402

F = np.float32; P.S = 16
WHITE, YELLOW, BLUE, RED = (255, 255, 255), (255, 235, 0), (0, 112, 194), (178, 0, 0)


def disc(c, x, y, r): return np.sqrt((c.x - x) ** 2 + (c.y - y) ** 2) - r
def ring(c, x, y, outer, inner): return np.maximum(disc(c, x, y, outer), -disc(c, x, y, inner))
def box(c, x0, y0, x1, y1): return np.maximum(np.maximum(x0 - c.x, c.x - x1), np.maximum(y0 - c.y, c.y - y1))


def poly(c, pts):
    """signed distance to a polygon"""
    d = None; X, Y = np.broadcast_arrays(c.x, c.y); inside = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        e = seg(c, x0, y0, x1, y1); d = e if d is None else np.minimum(d, e)
        if y0 != y1: inside ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    return np.where(inside, -d, d)


def chevron(c, cx, tip, end, spread, half, up):
    """two straight strokes that meet in a point; tip, end: the y of the point of the inner line and of the two ends"""
    dx, dy = spread, end - tip; n = np.hypot(dx, dy); px, py = half * abs(dy) / n, half * dx / n; s = -1 if up else 1; m = half * n / dx
    return poly(c, [(cx - dx - px, end + s * py), (cx, tip + s * m), (cx + dx + px, end + s * py), (cx + dx - px, end - s * py), (cx, tip - s * m), (cx - dx + px, end - s * py)])


def mark(c, cx, y0, y1, top, bottom, d0, d1, half):
    """an exclamation mark: a bar that gets narrower, over a square dot"""
    return np.minimum(poly(c, [(cx - top, y0), (cx + top, y0), (cx + bottom, y1), (cx - bottom, y1)]), box(c, cx - half, d0, cx + half, d1))


def bolt(c): c.put(edge(poly(c, [(13.4, 0.9), (27.1, 0.9), (19.0, 12.6), (27.2, 12.6), (8.2, 31.8), (12.9, 20.7), (5.8, 20.7)])), WHITE); return WHITE
def round_arrow(up, col, inner, half):
    def f(c):
        c.put(edge(ring(c, 16, 16, 15.8, inner)), col); tip, end = (9.3, 21.1) if up else (22.7, 10.9); c.put(edge(chevron(c, 16, tip, end, 6.5, half, up)), col); return col
    return f
def warning(line, inner, fill):
    def f(c):
        if fill: c.put(edge(disc(c, 16, 16, 14.5)), fill)
        c.put(edge(ring(c, 16, 16, 15.8, inner)), line); c.put(edge(mark(c, 16, 7.0, 18.6, 3.9, 2.9, 20.8, 24.8, 2.9)), line); return line
    return f
def big_warning(c):
    c.put(edge(ring(c, 32, 32, 31.7, 23.8)), WHITE); c.put(edge(poly(c, [(22.8, 14), (41.2, 14), (38.2, 38), (25.8, 38)])), WHITE); c.put(edge(disc(c, 32, 46, 6.8)), WHITE); return WHITE
def bare_mark(c): c.put(edge(mark(c, 16.4, 1.0, 19.6, 6.6, 5.2, 23.8, 31.2, 5.2)), WHITE); return WHITE
def framed(col):
    def f(c): c.put(edge(box(c, 10, 10, 22, 22)), (51, 138, 255)); c.put(edge(box(c, 12, 12, 20, 20)), col); return (51, 138, 255)
    return f
def enemy(c): c.put(edge(box(c, 0.25, 0.25, 15.75, 15.75)), (96, 96, 96)); c.put(edge(box(c, 1.5, 1.5, 14.5, 14.5)), WHITE); return (96, 96, 96)
def clinic(c): c.put(edge(disc(c, 8, 8, 7.9)), (246, 242, 246)); c.put(edge(disc(c, 8, 8, 6.0)), (153, 0, 0)); return (246, 242, 246)
def dot(n, r):
    def f(c): c.put(edge(disc(c, n / 2, n / 2, r)), WHITE); return WHITE
    return f
def circle(n, outer, inner, col):
    def f(c): c.put(edge(ring(c, n / 2, n / 2, outer, inner)), col); return col
    return f
def area(c):
    c.put(edge(ring(c, 16, 16, 15.8, 14.1)), WHITE); c.put(edge(disc(c, 16, 16, 11.3)) * 0.553, (187, 188, 187)); return WHITE
def cursor(c):
    bar = lambda x0, y0, x1, y1, a: c.put(edge(box(c, x0, y0, x1, y1)) * a, (172, 241, 255))
    for a, b in ((0.9, 5.2), (10.8, 15.1)): bar(a, 7.2, b, 8.8, 1.0); bar(7.2, a, 8.8, b, 1.0)
    bar(5.2, 7.2, 10.8, 8.8, 0.5); bar(7.2, 5.2, 8.8, 7.2, 0.5); bar(7.2, 8.8, 8.8, 10.8, 0.5); return (172, 241, 255)
def letter(c):
    gap = np.minimum(seg(c, -2, 9.0, 16, 18.6), seg(c, 34, 9.0, 16, 18.6)) - 0.85
    c.put(edge(np.maximum(P.rbox(c, 0.6, 7.0, 31.4, 27.4, 0.8), -gap)), WHITE); return WHITE
def forbidden(c):
    c.put(edge(np.minimum(ring(c, 15.5, 15.6, 13.4, 10.9), np.maximum(seg(c, 6.8, 6.9, 24.2, 24.3) - 1.2, disc(c, 15.5, 15.6, 12)))) * 0.74, (232, 18, 22)); return (232, 18, 22)


ICONS = [(105495, 32, bolt), (105784, 32, round_arrow(False, WHITE, 12.9, 1.6)), (108370, 32, round_arrow(True, WHITE, 12.9, 1.6)), (108367, 32, round_arrow(True, YELLOW, 12.2, 1.8)),
         (104892, 32, round_arrow(False, YELLOW, 12.2, 1.8)), (108372, 32, warning(WHITE, 13.0, None)), (48061, 64, big_warning), (101913, 32, warning(YELLOW, 12.5, BLUE)),
         (108374, 32, warning(YELLOW, 12.9, RED)), (108366, 32, bare_mark), (113663, 32, framed((220, 0, 0))), (110920, 32, framed(WHITE)), (108371, 16, enemy), (108373, 16, clinic),
         (101630, 16, dot(16, 7.1)), (106916, 32, dot(32, 15.9)), (104653, 32, dot(32, 14.9)), (108369, 32, circle(32, 14.9, 9.6, WHITE)), (108365, 32, area), (114615, 16, cursor),
         (108368, 32, letter), (105340, 32, circle(32, 12.1, 10.1, (197, 68, 65))), (52518, 32, forbidden), (106920, 64, circle(64, 16.3, 14.3, (0, 0, 0)))]


def level(c, w, h, under):
    """the cell at w x h texels, straight alpha; what can be seen through has the colour of the edge, so that none of another colour comes in when it is made smaller"""
    S = P.S; ky, kx = c.h * S // h, c.w * S // w; a = c.a.reshape(h, ky, w, kx).mean((1, 3)); rgb = c.rgb.reshape(h, ky, w, kx, 3).mean((1, 3))
    o = np.where(a[..., None] > 1e-3, rgb / np.maximum(a[..., None], 1e-3), np.asarray(under, F))
    return np.concatenate([np.clip(o, 0, 255), np.clip(a[..., None] * 255, 0, 255)], -1).round().astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--game'); ap.add_argument('--out', default=os.path.join(PORT, 'assets')); ap.add_argument('--preview'); a = ap.parse_args()
    up = os.path.dirname(PORT); root = a.game or next(os.path.join(up, n) for n in sorted(os.listdir(up)) if os.path.isdir(os.path.join(up, n, 'PS3_GAME')))
    arc = Psarc(os.path.join(root, 'PS3_GAME', 'USRDIR', 'cache', 'psarc', 'install1', 'infamous1.psarc_s')); d = arc.read(arc.names.index('/core.xpp')); base = struct.unpack('>I', d[0x28:0x2C])[0]
    blob = b'IFMAPIC1' + struct.pack('<I', len(ICONS)); view = []
    for oid, n, draw in ICONS:
        w, h, mips, off = find_tex(d, base, oid, ((n, n),)); raw = d[off:off + w * h]; c = Cell(n, n); under = draw(c); big = 256 if n > 16 else 128; chain = b''; m = big; lv = 0
        while True:
            im = level(c, m, m, under); chain += bc3(im); lv += 1
            if m == big: view.append((dxt5_decode(raw, w, h)[::-1], im))
            if m == 1: break
            m //= 2
        blob += struct.pack('<9I', w, h, 0x88, len(raw), tex_csum(raw, len(raw)), big, big, lv, len(chain)) + raw + chain
    os.makedirs(a.out, exist_ok=True); p = os.path.join(a.out, 'map_icons.bin')
    with open(p, 'wb') as f: f.write(blob)
    print('wrote %s, %d symbols, %d bytes' % (os.path.normpath(p), len(ICONS), len(blob)))
    if a.preview:
        z = 128; cols = 12; s = Image.new('RGB', (cols * (z + 4), ((len(view) + cols - 1) // cols) * 2 * (z + 4)), (58, 70, 84))
        for k, (o, im) in enumerate(view):
            for j, q in enumerate((o, im)): t = Image.fromarray(np.ascontiguousarray(q)).resize((z, z), Image.BILINEAR if j == 0 else Image.LANCZOS); s.paste(t, (k % cols * (z + 4), (k // cols * 2 + j) * (z + 4)), t)
        s.save(a.preview)


if __name__ == '__main__': main()
