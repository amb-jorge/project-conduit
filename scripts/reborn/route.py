r"""Walk Cole along world points in a game started by drive.ps1: route.py "x,y x,y ..." [tol] [seconds per point]
Uses the MEMCMD goto autopilot in short hops; without progress it sidesteps (alternating sides, growing) and tries again."""
import math, os, re, sys, time
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build"); M = os.path.join(B, "drive.mem.txt")
FOLLOW = sys.argv[1].startswith("@")   # @file: a dense path from pathmine.py, followed point by point
pts = [tuple(float(v) for v in p.split(",")) for p in (open(sys.argv[1][1:]).read() if FOLLOW else sys.argv[1]).split()]
tol = float(sys.argv[2]) if len(sys.argv) > 2 else 600; lim = float(sys.argv[3]) if len(sys.argv) > 3 else 60
def cmd(c, w=0.25):
    n = os.path.getsize(M + ".out") if os.path.exists(M + ".out") else 0
    with open(M, "w") as f: f.write(c + "\n")
    time.sleep(w)
    with open(M + ".out", "rb") as f: f.seek(n); return f.read().decode("latin-1")
def pos():
    for _ in range(20):
        v = re.findall(r"\+00[048] (-?[\d.]+) ", cmd("nbr 0x00915430 3"))
        if len(v) >= 3: return tuple(float(x) for x in v[:3])
    return None
def hop(x, y, s, t):
    cmd(f"goto {x:.0f} {y:.0f} {t:.0f} {s + 1:.0f}", 0.15); t0 = time.time(); p = pos()
    while time.time() - t0 < s:
        time.sleep(0.25); p = pos() or p
        if p and math.hypot(p[0] - x, p[1] - y) < t: break
    return p
if FOLLOW:
    t0 = tb = time.time(); i = 0; best = 1e9; back = 0; sent = -1; ts = 0
    pad = lambda t: open(os.path.join(B, "drive.pad.txt"), "w").write(t)
    p = pos()
    if p and p[2] > 1500: hop(-15000, -12000, 14.0, 900); p = pos()   # off the roof he starts on
    if p: i = min(range(len(pts)), key=lambda j: math.dist(p, pts[j]))
    while i < len(pts) and time.time() - t0 < lim:
        p = pos()
        if not p: print("no answer (menu / cutscene?)"); sys.exit(1)
        # the furthest of the next points he is already at
        for j in range(min(len(pts), i + 4) - 1, i - 1, -1):
            if math.hypot(p[0] - pts[j][0], p[1] - pts[j][1]) < (260 if j < len(pts) - 1 else tol): i = j + 1; best = 1e9; tb = time.time(); back = 0; break
        if i >= len(pts): break
        d = math.hypot(p[0] - pts[i][0], p[1] - pts[i][1])
        if d < best - 80: best = d; tb = time.time()
        if time.time() - tb > 3.0:   # stuck: step back a little, then another way round
            back += 1
            if p[2] > pts[i][2] + 120: cmd("stop", 0.12); pad("0x2000 12"); time.sleep(1.3)   # hanging on a wall or a pipe: let go
            a = math.atan2(p[1] - pts[i][1], p[0] - pts[i][0]) + math.radians(50) * (1 if back % 2 else -1)
            hop(p[0] + (250 + 150 * back) * math.cos(a), p[1] + (250 + 150 * back) * math.sin(a), 1.2, 100); best = 1e9; tb = time.time(); sent = -1
            if back >= 5: q = pos() or p; i = min(range(len(pts)), key=lambda j: math.dist(q, pts[j]) - 150 * (j > i)); back = 0
            continue
        if sent != i or time.time() - ts > 6: cmd(f"goto {pts[i][0]:.0f} {pts[i][1]:.0f} 60 9", 0.12); sent = i; ts = time.time()   # a new goto restarts the camera estimate
    cmd("stop", 0.15); p = pos()
    print(f"path: point {i}/{len(pts)}, at {p[0]:.0f} {p[1]:.0f} {p[2]:.0f} after {time.time()-t0:.0f} s"); sys.exit(0)
for x, y in pts:
    t0 = time.time(); p = pos(); k = 0
    if not p: print("no answer (menu / cutscene?)"); break
    while time.time() - t0 < lim:
        d0 = math.hypot(p[0] - x, p[1] - y)
        if d0 < tol: break
        p = hop(x, y, 3.0, tol) or p; d1 = math.hypot(p[0] - x, p[1] - y)
        if d0 - d1 > 500: k = max(0, k - 1); continue
        k += 1; a = math.atan2(y - p[1], x - p[0]) + math.radians(80 + 20 * (k % 3)) * (1 if (k // 2) % 2 else -1); r = 900 + 500 * k
        p = hop(p[0] + r * math.cos(a), p[1] + r * math.sin(a), min(1.5 + 0.5 * k, 5), 300) or p
    print(f"-> {x:.0f},{y:.0f}: at {p[0]:.0f} {p[1]:.0f} {p[2]:.0f}, {math.hypot(p[0]-x, p[1]-y):.0f} cm away, {time.time()-t0:.0f} s", flush=True)
