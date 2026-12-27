# juntar.py <work folder> : the colour textures (not normals, not shine maps) for the diffusion upscaler: entrada.zip = <sha>.png + lista.tsv (sha, material class, name, w, h);
# the pictures that are left (normals, shine, alpha) are linked in p2\ for Real-ESRGAN
import os, re, shutil, sys, zipfile
B = os.path.abspath(sys.argv[1]); L = {}
for l in open(B + r"\raw\lista.tsv", encoding="utf-8"):
    x = l.rstrip("\n").split("\t"); L[x[0]] = x
def cls(n):
    l = re.sub(r"\.[a-z]+$", "", n.lower()); m = re.search(r"_([a-z]{1,2})$", l); t = m.group(1) if m else ""
    if t in ("n", "nm", "s", "sm"): return None
    for c, r in (("skin", "head|face|skin|hands|hair|eye"), ("sign", "sign|poster|graffiti|comic|store_ad|billboard|newspaper|sticker|label"), ("brick", "brick"), ("walk", "sidewalk|curb"), ("road", "asphalt|road|street_|tar|dirt|mud|ground"), ("plaster", "plaster|stucco|wall_interior"), ("concrete", "concrete|cement|composite"), ("stone", "stone|rock|statue|tile"), ("grass", "grass|foliage|leaf|weed|ivy|tree|bush|fern"), ("glass", "window|glass"), ("wood", "wood|plank|crate"), ("door", "door"),
                 ("cloth", "jacket|leather|boot|fabric|rug|pants|shirt|coat|cloak|hood|backpack|cloth|hero|zeke|reaper|packs"), ("decal", "decal|grime"), ("metal", "metal|vehicle|car_|sedan|pipe|trash|unit|grate|transformer|spout|mailbox|meters")):
        if re.search(r, l): return c
    return "misc"
out = []; z = zipfile.ZipFile(B + r"\entrada.zip", "w", zipfile.ZIP_STORED); miss = 0
for s in open(B + r"\todas.txt").read().split():
    x = L[s]; c = cls(x[1])
    if not c: continue
    f = next((B + "\\" + d + "\\" + s + ".png" for d in ("p1",) if os.path.exists(B + "\\" + d + "\\" + s + ".png")), None)
    if not f: miss += 1; continue
    z.write(f, s + ".png"); out.append("\t".join((s, c, x[1], x[2], x[3])))
z.writestr("lista.tsv", "\n".join(out) + "\n"); z.close(); import collections
print(len(out), "missing", miss, os.path.getsize(B + r"\entrada.zip") / 1e6, "MB", collections.Counter(o.split("\t")[1] for o in out).most_common())
S = {o.split("\t")[0] + ".png" for o in out}; shutil.rmtree(B + r"\p2", True); os.makedirs(B + r"\p2")
for f in os.listdir(B + r"\p1"):
    if f not in S: os.link(B + "\\p1\\" + f, B + "\\p2\\" + f)
