r"""Linker order file from orderprof.py samples: order_file.py <out file> <a.order.json> [<b.order.json> ...]
The functions of the main guest thread come first, the busiest at the front, then those of the other threads. The code of the lifted game
is 14 MB of "hot" functions; the main thread of a crowd touched ~1900 pages of 4 KB of it, and a Zen 3 core keeps 512 (iTLB)."""
import collections, json, os, re, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); full = {}; size = {}; S = []
for l in open(os.path.join(R, "reborn", "infamous-recomp", os.environ.get("BUILD", "build-vr"), "inFamousRecomp.map"), errors="replace"):
    f = l.split()
    if len(f) >= 3 and re.fullmatch(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{8}", f[0]) and len(f[2]) == 16: full.setdefault(f[1][:52], f[1]); S.append((int(f[2], 16), f[1]))
S.sort()
for (a, n), (b, _) in zip(S, S[1:]):
    if b > a: size[n] = b - a
tot = {}
for p in sys.argv[2:]:
    for grp, c in json.load(open(p)).items():
        s = sum(c.values()); t = tot.setdefault(grp, collections.Counter())
        for f, v in c.items(): t[full.get(f, f)] += v / s
out = []; seen = set()
for grp in ("v242b_entry", "lanes", "fifo", "rf", "kern", "va"):
    c = tot.get(grp, {}); l = [f for f, _ in sorted(c.items(), key=lambda x: -x[1]) if f not in seen and f in size]; cum = 0.0; b = 0; marks = {}
    for f, v in sorted(c.items(), key=lambda x: -x[1]):
        cum += v; b += size.get(f, 0)
        for q in (0.5, 0.8, 0.9, 0.99):
            if cum >= q and q not in marks: marks[q] = b
    print(grp, len(l), "functions; bytes that hold the share of the samples:", {q: "%d KB" % (x // 1024) for q, x in marks.items()}, "all: %d KB" % (sum(size[f] for f in l) // 1024))
    out += l; seen.update(l)
open(sys.argv[1], "w", newline="\n").write("\n".join(out) + "\n"); print(len(out), "functions ->", sys.argv[1])
