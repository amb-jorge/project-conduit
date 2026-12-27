"""Checks a texture pack without the game: verificar.py <pack> [other pack]   Table sorted and inside the file, each entry as many bytes as its sizes say,
no large stretch of zeros (a write that was cut off). With two packs: the same textures in both."""
import collections, os, struct, sys
R = struct.Struct("<QQIHHHHBBHI")
def ver(p):
    n = os.path.getsize(p); f = open(p, "rb"); assert f.read(8) == b"IFTEXHD1", "not a pack"; c, z = struct.unpack("<II", f.read(8)); E = [R.unpack(f.read(R.size)) for _ in range(c)]; end = 16 + c * R.size; mal = []; k0 = -1
    for e in E:
        key, off, by, w, h, gw, gh, fm, lv, _, _ = e; b = 8 if fm == 0x86 else 16; t = sum(max(1, ((w >> l) + 3) // 4) * max(1, ((h >> l) + 3) // 4) * b for l in range(lv))
        if key <= k0: mal.append(("order", hex(key)))
        if off < 16 + c * R.size or off + by > n: mal.append(("outside", hex(key)))
        if t != by: mal.append(("size", hex(key), w, h, lv, hex(fm), by, t))
        k0 = key; end = max(end, off + by)
    f.seek(0); zeros = at = 0; Z = bytes(65536)
    while True:
        d = f.read(1 << 24)
        if not d: break
        zeros += sum(d[i:i + 65536] == Z for i in range(0, len(d) - 65535, 65536)); at += len(d)
    print("%s: %d textures, %.0f MB, file ends %s, x%s, %d wrong %s, %d empty 64 KB blocks" % (os.path.basename(p), c, n / 1e6, "right" if end == n else "WRONG", dict(collections.Counter(e[3] // e[5] for e in E)), len(mal), mal[:4], zeros))
    return {e[0] for e in E}, not mal and end == n
S = [ver(p) for p in sys.argv[1:3]]
if len(S) == 2: print("same textures:", S[0][0] == S[1][0])
sys.exit(not all(s[1] for s in S))
