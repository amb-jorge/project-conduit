"""Contact sheet of build\<name>_NNN.png -> build\sheet.png: sheet.py <name> [columns] [width]"""
from PIL import Image
import glob, os, sys
b = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build")
fs = sorted(glob.glob(os.path.join(b, sys.argv[1] + "_[0-9][0-9][0-9].png")))
W = int(sys.argv[2]) if len(sys.argv) > 2 else 4
tw = int(sys.argv[3]) if len(sys.argv) > 3 else 480
ims = [Image.open(f).convert("RGB") for f in fs]
w, h = ims[0].size
th = tw * h // w
o = Image.new("RGB", (tw * W, th * ((len(ims) + W - 1) // W)))
for i, im in enumerate(ims):
    o.paste(im.resize((tw, th)), ((i % W) * tw, (i // W) * th))
o.save(os.path.join(b, "sheet.png"))
