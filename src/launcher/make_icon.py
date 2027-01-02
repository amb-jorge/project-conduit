"""Draws the program's icon (art\\icon.ico): a rust-coloured disc brushed on paper, with a bolt of black ink, in the colours of the menu. Nothing is read
from the game. Small sizes have a drawing of their own: a bigger disc and no brush marks.

usage: python make_icon.py [preview.png]        needs numpy and Pillow
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); K = 4; N = 256 * K       # drawn at 1024, in units of 1/256
Y, X = np.mgrid[0:N, 0:N].astype(np.float32); X = (X + 0.5) / K; Y = (Y + 0.5) / K
BOLT = [(160, 26), (74, 142), (120, 142), (94, 232), (186, 108), (139, 108)]
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def blur(m, r):
    """blur of a plane (three boxes, close enough to a Gaussian)"""
    n = max(1, round((math.sqrt(4 * r * r + 1) - 1) / 2)); w = 2 * n + 1; out = np.asarray(m, np.float32)
    for ax in (0, 1):
        for _ in range(3):
            c = np.cumsum(np.pad(out, [(n + 1, n) if i == ax else (0, 0) for i in (0, 1)], mode="edge"), axis=ax, dtype=np.float64); size = out.shape[ax]
            out = ((c[w:w + size] - c[:size]) if ax == 0 else (c[:, w:w + size] - c[:, :size])).astype(np.float32) / w
    return out


def ramp(t, a, b): return np.asarray(a, np.float32) + (np.asarray(b, np.float32) - np.asarray(a, np.float32)) * np.clip(t, 0, 1)[..., None]
def over(b, c, a): return b * (1 - a[..., None]) + np.asarray(c, np.float32) * a[..., None]


def bolt(scale, r=0.8):
    p = [(((x - 128) * scale + 128) * K * 2, ((y - 128) * scale + 128) * K * 2) for x, y in BOLT]
    im = Image.new("L", (N * 2, N * 2)); ImageDraw.Draw(im).polygon(p, fill=255); m = np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255
    return np.clip((blur(m, r * K) - 0.5) * r * K * 2.2 + 0.5, 0, 1)      # the corners a little rounded


def draw(small):
    r, half, n = 54, 122, 2.6                                               # the tile: a square with soft corners
    qx, qy = np.abs(X - 128) - (half - r), np.abs(Y - 128) - (half - r)
    d = (np.maximum(qx, 0) ** n + np.maximum(qy, 0) ** n) ** (1 / n) + np.minimum(np.maximum(qx, qy), 0) - r
    im = ramp(Y / 256, (250, 246, 238), (232, 224, 210))
    th, R = np.arctan2(Y - 128, X - 128), np.hypot(X - 128, Y - 128)
    hair = np.interp(R * 2.2, np.arange(420), np.random.default_rng(8).standard_normal(420))      # the hairs of the brush
    ro = 110 if small else 100
    disc = np.clip((ro + 2.2 * np.sin(3 * th + 1) + 1.6 * np.sin(7 * th) + 1.1 * np.sin(13 * th + 2) + hair - R) * K * 0.6, 0, 1)
    dry = np.zeros_like(R) if small else smooth(0.5, 1.7, hair + 0.9 * np.sin(th - 2.2) - 0.2) * smooth(ro * 0.45, ro, R) * 0.55
    im = over(im, ramp((X + Y) / 512, (226, 104, 28), (150, 48, 10)), disc * (1 - dry))
    im = over(im, (18, 16, 16), bolt(1.06 if small else 0.98))
    im = over(im, (60, 40, 28), np.exp(-np.square((d + 1.4) / (2.2 if small else 1.3))) * (0.34 if small else 0.26))    # a thin edge, or the tile is lost on white
    a = np.clip(0.5 - d * K, 0, 1)
    return Image.fromarray((np.dstack([np.clip(im, 0, 255) / 255, a]) * 255 + 0.5).astype(np.uint8))


if __name__ == "__main__":
    big, small = draw(False), draw(True)
    pics = [(small if v <= 48 else big).resize((v, v), Image.LANCZOS) for v in SIZES]
    pics[-1].save(os.path.join(HERE, "art", "icon.ico"), sizes=[(v, v) for v in SIZES], append_images=pics[:-1]); print("icon.ico")
    if len(sys.argv) > 1:
        s = Image.new("RGB", (640, 560), (32, 32, 36)); s.paste((240, 240, 243), (0, 280, 640, 560))
        for y in (12, 292):
            x = 12
            for p in reversed(pics): s.paste(p, (x, y), p); x += p.width + 8
        s.save(sys.argv[1])
