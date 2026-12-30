r"""Reads the TIMELINE=1 ring of the running bench game (ponte.py -do linha.py) and says, frame by frame, what the next put waited for.
Writes build\<tag>.linha.txt. ev: see frame_overlap.cpp (1 put, 2/3 walk begins/done, 4/5 mesh list done/has work, 6/7 heap wait, 8/9 frame closed, 16 main step)."""
import ctypes as C, os, re, struct, subprocess, sys, time, statistics as st
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ctypes import wintypes as W
B = ROOT + r"\build"; tag = sys.argv[1]; build = os.environ.get("PROF_BUILD", "build-norm")
k = C.WinDLL("kernel32", use_last_error=True); k.OpenProcess.restype = W.HANDLE
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process inFamousRecomp | Sort-Object WorkingSet64 -Descending | Select-Object -First 1).Id"], capture_output=True, text=True).stdout.split()[0])
h = W.HANDLE(k.OpenProcess(0x0410, False, pid)); ps = C.WinDLL("psapi"); ps.EnumProcessModulesEx.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.c_void_p, W.DWORD]
mods = (C.c_void_p * 4)(); nb = W.DWORD(); ps.EnumProcessModulesEx(h, mods, C.sizeof(mods), C.byref(nb), 3); base = mods[0]; S = {}
for l in open(ROOT + r"\reborn\infamous-recomp\%s\inFamousRecomp.map" % build, errors="replace"):
    f = l.split()
    if len(f) >= 3 and re.fullmatch(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{8}", f[0]) and len(f[2]) == 16: S.setdefault(f[1], int(f[2], 16) - 0x140000000)
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
def rdb(a, n): b = (C.c_char * n)(); assert k.ReadProcessMemory(h, a, b, n, None); return b.raw
Q = C.c_longlong(); k.QueryPerformanceFrequency(C.byref(Q)); qf = Q.value / 1000.0
N = 1 << 16; F = []; steps = {}; out = open(os.path.join(B, tag + ".linha.txt"), "w", encoding="utf-8")
def say(m): print(m, flush=True); out.write(m + "\n"); out.flush()
for snap in range(int(os.environ.get("LINHA_N", "4"))):
    time.sleep(8)
    raw = rdb(base + S["g_tl"], N * 16); n = struct.unpack("<i", rdb(base + S["g_tl_n"], 4))[0]
    ev = [struct.unpack_from("<qII", raw, ((n + i) % N) * 16) for i in range(200, N - 200)]; ev = sorted(e for e in ev if e[0])
    cur = None
    for t, e, v in ev:
        if e == 1:
            if cur and 3 in cur and t - cur[1] > 4 * qf: cur["next"] = t; F.append(cur); cur = {1: t, "s": [], "m4": []}
            elif cur is None: cur = {1: t, "s": [], "m4": []}
        elif cur is None: continue
        elif e == 16: cur["s"].append((v, t))
        elif e == 4: cur["m4"].append(t)
        elif e in (2, 6, 8): cur.setdefault(e, t)
        elif e in (3, 5, 7, 9): cur[e] = t if e in (3, 7, 9) else cur.get(e, t)
F = [f for f in F if (f["next"] - f[1]) / qf < 40]; ms = lambda x: x / qf
def line(nm, xs):
    xs = sorted(xs)
    if xs: say("  %-46s n %5d  p10 %6.2f  p50 %6.2f  p90 %6.2f  mean %6.2f" % (nm, len(xs), xs[len(xs) // 10], xs[len(xs) // 2], xs[len(xs) * 9 // 10], st.mean(xs)))
say("== %s: %d frames, times in ms after the put" % (tag, len(F)))
line("frame (put to put)", [ms(f["next"] - f[1]) for f in F])
for e, nm in ((2, "walk begins"), (3, "walk done"), (5, "mesh list of the next frame has work"), (6, "heap step: begins waiting for the RSX"), (7, "heap step: wait over"), (8, "frame closed: begins"), (9, "frame closed: ends")): line(nm, [ms(f[e] - f[1]) for f in F if e in f])
line("mesh list done (last time)", [ms(f["m4"][-1] - f[1]) for f in F if f["m4"]])
line("next put after the walk is done", [ms(f["next"] - f[3]) for f in F]); line("next put after the mesh list is done", [ms(f["next"] - f["m4"][-1]) for f in F if f["m4"]])
last = {}
for f in F:
    g = {"walk": f[3]}
    if f["m4"]: g["meshes"] = f["m4"][-1]
    w = max(g, key=g.get); gap = ms(f["next"] - g[w]); last.setdefault(w, []).append((gap, ms(f["next"] - f[1]), ms(g[w] - min(g.values()))))
for w, x in last.items(): say("  last thing ready before the next put: %-7s %5.1f %% of frames; put %.2f ms later; frame %.2f ms; it came %.2f ms after the other" % (w, 100.0 * len(x) / len(F), st.mean(a[0] for a in x), st.mean(a[1] for a in x), st.mean(a[2] for a in x)))
say("  main thread steps (time of return, ms after the put; order of the loop):"); P = {}; D = {}
for f in F:
    p = None
    for v, t in f["s"]:
        P.setdefault(v, []).append(ms(t - f[1]))
        if p is not None: D.setdefault(v, []).append(ms(t - p))
        p = t
for v in sorted(P, key=lambda v: st.median(P[v])):
    if len(P[v]) > len(F) // 4 and v in D and st.mean(D[v]) > 0.05: say("    until %08X  at p50 %6.2f  p90 %6.2f   lasts %5.2f" % (v, st.median(P[v]), sorted(P[v])[len(P[v]) * 9 // 10], st.mean(D[v])))
