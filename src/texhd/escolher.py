"""Which textures go into the pack: escolher.py <raw folder> <out list> [dump folder]   (dump folder: textures seen in a test run go first)
Left out here: far-away pictures of whole blocks (imposters: fazer.ps1 enlarges them apart), masks, ramps, noise and other data, and anything tiny."""
import collections, hashlib, os, re, sys
R, out = sys.argv[1:3]; L = [l.rstrip("\n").split("\t") for l in open(os.path.join(R, "lista.tsv"), encoding="utf-8")]
NO = re.compile(r"^imposter|^x_|noise|gradient|ramp|falloff|lookup|(^|_)lut|dither|caustic|font|glyph|cloud|(^|[_ ])sky|smoke_|flame_|explos|(^|_)glow|flare|shockwave|offset_map|_mask\.|mask_\d|gleam|vignette|(^|_)ao[_.]|_exp\.|blur", re.I)
UI = re.compile(r"^(ui|map|pause|power|control|karma|radar|button|menu|icon|hud|weapon|prompt|loading|credits|legal|title|comic)[_ ]", re.I)
def l0(x): w, h = int(x[2]), int(x[3]); return max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * (8 if int(x[4], 16) & 0x9F == 0x86 else 16)
seen = set()
if len(sys.argv) > 3:
    for f in os.listdir(sys.argv[3]):
        k, wh, fm, lv = f[:-4].split("_"); w, h = wh.split("x"); seen.add((w, h, hashlib.sha1(open(os.path.join(sys.argv[3], f), "rb").read(l0((0, 0, w, h, fm)))).digest()))
ok = []; why = collections.Counter(); px = collections.Counter(); ex = collections.defaultdict(list)
for x in L:
    w, h = int(x[2]), int(x[3]); r = "tiny" if min(w, h) < 32 or w * h < 64 * 64 else "ui" if UI.search(x[1]) or x[5] == "1" else "data/fx" if NO.search(x[1]) and not x[1].startswith("imposter") else "imposter" if x[1].startswith("imposter") else "huge" if max(w, h) > 1024 else "ok"
    why[r] += 1; px[r] += w * h; ex[r].append(x[1])
    if r == "ok": s = (x[2], x[3], hashlib.sha1(open(os.path.join(R, x[0] + ".tex"), "rb").read(l0(x))).digest()) in seen if seen else False; ok.append((not s, -w * h, x[0], x[1]))
ok.sort(); open(out, "w").write("\n".join(o[2] for o in ok) + "\n"); print({k: (n, "%.0f Mpx" % (px[k] / 1e6)) for k, n in why.items()}, "seen first:", sum(not o[0] for o in ok), "%.0f Mpx" % (-sum(o[1] for o in ok if not o[0]) / 1e6))
if os.environ.get("VER"):
    import random; random.seed(3)
    for k in ex: print("\n" + k, random.sample(ex[k], min(len(ex[k]), 45)))
