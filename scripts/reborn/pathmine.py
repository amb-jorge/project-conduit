r"""Shortest walkable path out of the positions logged by route.py runs: pathmine.py <x,y from> <x,y to> <out.txt logs...>
Nodes = places Cole has been; edges = consecutive samples, and samples close to each other at the same height."""
import heapq, math, re, sys
a = tuple(float(v) for v in sys.argv[1].split(",")); b = tuple(float(v) for v in sys.argv[2].split(","))
P, E = [], {}
for fn in sys.argv[3:]:
    s = open(fn, encoding="latin-1").read(); prev = None
    for m in re.finditer(r"0x00915430 \+000 (-?[\d.]+).*?\n.*?0x00915434 \+004 (-?[\d.]+).*?\n.*?0x00915438 \+008 (-?[\d.]+)", s):
        p = tuple(float(m.group(k)) for k in (1, 2, 3))
        if prev is not None and p == P[prev]: continue
        P.append(p); i = len(P) - 1; E[i] = []
        if prev is not None and math.dist(P[prev], p) < 1500: E[prev].append(i)   # as walked: one way (drops)
        prev = i
C = 200.0; G = {}
for i, p in enumerate(P): G.setdefault((int(p[0] // C), int(p[1] // C)), []).append(i)
for i, p in enumerate(P):
    cx, cy = int(p[0] // C), int(p[1] // C)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in G.get((cx + dx, cy + dy), []):
                if j != i and abs(P[j][2] - p[2]) < 60 and math.dist(P[j][:2], p[:2]) < C: E[i].append(j)
near = lambda q: min(range(len(P)), key=lambda i: math.dist(P[i][:2], q))
s, t = near(a), near(b); D = {s: 0.0}; F = {}; h = [(0.0, s)]
while h:
    d, i = heapq.heappop(h)
    if i == t: break
    if d > D[i]: continue
    for j in E[i]:
        n = d + math.dist(P[i], P[j]) + 30 + 12 * max(0.0, P[j][2] - P[i][2]) + (3000 if P[j][2] > 1100 and P[j][2] > P[i][2] + 20 else 0)   # climbing is slow and fails often
        if n < D.get(j, 1e18): D[j] = n; F[j] = i; heapq.heappush(h, (n, j))
if t not in D: sys.exit(f"no path: from {P[s]} to {P[t]}")
r = [t]
while r[-1] != s: r.append(F[r[-1]])
r = [P[i] for i in reversed(r)]; o = [r[0]]
for p in r[1:]:
    if math.dist(p[:2], o[-1][:2]) >= 450: o.append(p)
o.append(r[-1])
sys.stderr.write(f"{len(P)} samples, path {D[t]/100:.0f} m, {len(o)} points\n")
sys.stderr.write("z: " + " ".join(f"{p[2]:.0f}" for p in o) + "\n")
print(" ".join(f"{p[0]:.0f},{p[1]:.0f},{p[2]:.0f}" for p in o))
