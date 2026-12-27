"""Take every compressed 2D texture out of the player's own game (cache/psarc/install*/infamous*.psarc_s).
extrair.py <USRDIR> <out folder>  -> <out>/<sha1>.tex (whole mip chain) + lista.tsv (sha1 name w h fmt levels flags xpp)
The result is the game's art: never for git or the internet.
Record in an .xpp (big endian): u32 0x15B, 0, 0, name pointer, name id (line of cache/oid_manifest.txt), w, h, levels, kind,
0, 0, 0, u32 data offset (+ word 10 of the file header), then the CellGcmTexture words (levels, format, ..., remap 0xAAE4)."""
import collections, hashlib, json, os, re, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from psarc import Psarc
R = re.compile(rb"\x00\x00\x01\x5b\x00{8}", re.S)
def chain(w, h, n, bb):
    t = 0
    for _ in range(n): t += max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * bb; w = max(1, w >> 1); h = max(1, h >> 1)
    return t
def work(a):
    p, idx, out = a; ar = Psarc(p); rows = []; bad = collections.Counter()
    for i in idx:
        d = ar.read(i)
        if d[:4] != b"PACK": bad["not PACK"] += 1; continue
        base = struct.unpack_from(">I", d, 40)[0]
        for m in R.finditer(d):
            o = m.start()
            if o & 3 or o + 100 > len(d): continue
            _, _, _, _, nid, w, h, lv, kind, _, _, _, off, fw, dim, ctl, remap = struct.unpack_from(">17I", d, o); f = (fw >> 8) & 0xFF
            if (f & 0x9F) not in (0x86, 0x87, 0x88) or not (0 < w <= 4096 and 0 < h <= 4096 and 0 < lv < 14): bad["other format %02x" % f] += 1; continue
            if (fw & 0x07) != 1 & 7 and (fw & 4): bad["cube"] += 1; continue
            n = chain(w, h, lv, 8 if (f & 0x9F) == 0x86 else 16); q = off + base
            if q + n > len(d): bad["outside"] += 1; continue
            b = d[q:q + n]; s = hashlib.sha1(b).hexdigest()[:20]; t = os.path.join(out, s + ".tex")
            if not os.path.exists(t):
                with open(t + ".%d" % os.getpid(), "wb") as g: g.write(b)
                try: os.replace(t + ".%d" % os.getpid(), t)
                except OSError: pass
            rows.append((s, nid, w, h, "%02x" % f, lv, "%08x" % fw, "%08x" % remap, ar.names[i]))
    return rows, bad
if __name__ == "__main__":
    U, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); N = max(2, (os.cpu_count() or 4) * 3 // 4); J = []
    for k in (1, 2):
        p = os.path.join(U, "cache", "psarc", "install%d" % k, "infamous%d.psarc_s" % k); a = Psarc(p); ids = sorted(range(1, len(a.e)), key=lambda i: -a.e[i][2]); J += [(p, i) for i in ids]
    if len(sys.argv) > 3:   # worker j of N
        rows = []; bad = collections.Counter(); mine = J[int(sys.argv[3])::N]
        for p in sorted({x[0] for x in mine}): r, b = work((p, [i for q, i in mine if q == p], out)); rows += r; bad += b
        json.dump([rows, bad], sys.stdout); sys.exit()
    names = open(os.path.join(U, "cache", "oid_manifest.txt"), encoding="latin-1").read().split("\n"); rows = {}; bad = collections.Counter(); use = collections.Counter()
    for q in [subprocess.Popen([sys.executable, os.path.abspath(__file__), U, out, str(j)], stdout=open(os.path.join(out, "w%d.json" % j), "w")) for j in range(N)]:
        if q.wait(): sys.exit("a worker failed")
    for j in range(N):
        f = os.path.join(out, "w%d.json" % j); r, b = json.load(open(f)); os.remove(f); bad += collections.Counter(b)
        for x in r: rows.setdefault(x[0], x); use[x[0]] += 1
    with open(os.path.join(out, "lista.tsv"), "w", encoding="utf-8") as f:
        for s, x in sorted(rows.items()): f.write("\t".join(map(str, (s, names[x[1]].strip() if x[1] < len(names) else "?", *x[2:8], use[s], x[8]))) + "\n")
    tot = sum(os.path.getsize(os.path.join(out, s + ".tex")) for s in rows); print(len(rows), "different textures, %.0f MB" % (tot / 1e6), dict(bad.most_common(12)))
