r"""folha.py <out.jpg> <columns> <width of one> <image>... : contact sheet; a name after = is written on the picture (file.bmp=text)"""
import sys
from PIL import Image, ImageDraw
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = []
for a in sys.argv[4:]:
    f, _, t = a.partition("="); im = Image.open(f).convert("RGB"); im = im.resize((w, round(w * im.size[1] / im.size[0])), Image.LANCZOS)
    if t: d = ImageDraw.Draw(im); d.rectangle((0, 0, 9 + 7 * len(t), 15), fill=(0, 0, 0)); d.text((4, 2), t, fill=(255, 255, 255))
    I.append(im)
h = max(i.size[1] for i in I); r = (len(I) + c - 1) // c; S = Image.new("RGB", (c * w + 4 * (c - 1), r * h + 4 * (r - 1)))
for k, i in enumerate(I): S.paste(i, ((k % c) * (w + 4), (k // c) * (h + 4)))
S.save(o, quality=90); print(o, S.size)
