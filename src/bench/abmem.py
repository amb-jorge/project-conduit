r"""Toggle variables of the running bench game from outside and compare inside one run (ponte.py -do abmem.py).
ABSPEC="name|var=A:B,var=A:B;name2|..."  var+0x10=.. adds an offset; ^mask toggles bits (B = A xor mask); ABSECS (4), ABCYC (12).
Needs RFBOUND=1. Per side: ms per frame, ms of the FIFO walk, ms the main thread waits for tasks."""
import ctypes as C, os, re, subprocess, sys, time, statistics as st
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from ctypes import wintypes as W
B = ROOT + r"\build"; tag = sys.argv[1]; build = os.environ.get("PROF_BUILD", "build-vr"); SEC = float(os.environ.get("ABSECS", "4")); CYC = int(os.environ.get("ABCYC", "12"))
k = C.WinDLL("kernel32", use_last_error=True); k.OpenProcess.restype = W.HANDLE
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process inFamousRecomp | Sort-Object WorkingSet64 -Descending | Select-Object -First 1).Id"], capture_output=True, text=True).stdout.split()[0])
h = W.HANDLE(k.OpenProcess(0x0438 | 0x0400, False, pid)); ps = C.WinDLL("psapi"); ps.EnumProcessModulesEx.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.c_void_p, W.DWORD]
mods = (C.c_void_p * 4)(); nb = W.DWORD(); ps.EnumProcessModulesEx(h, mods, C.sizeof(mods), C.byref(nb), 3); base = mods[0]; S = {}
for l in open(ROOT + r"\reborn\infamous-recomp\%s\inFamousRecomp.map" % build, errors="replace"):
    f = l.split()
    if len(f) >= 3 and re.fullmatch(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{8}", f[0]) and len(f[2]) == 16: S.setdefault(f[1], int(f[2], 16) - 0x140000000)
for f in (k.ReadProcessMemory, k.WriteProcessMemory): f.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
def addr(v): n, _, o = v.partition("+"); return base + S[n] + (int(o, 0) if o else 0)
def rd(a, t=C.c_int): x = t(); assert k.ReadProcessMemory(h, a, C.byref(x), C.sizeof(x), None); return x.value
def wr(a, v): x = C.c_int(v); assert k.WriteProcessMemory(h, a, C.byref(x), 4, None)
Q = C.c_longlong(); k.QueryPerformanceFrequency(C.byref(Q)); qf = Q.value; ST = addr("g_v243c_st"); TW = addr("g_taskwait_us_total")
def snap(): k.QueryPerformanceCounter(C.byref(Q)); return Q.value, rd(ST + 80, C.c_longlong), rd(ST + 72, C.c_longlong), rd(TW, C.c_longlong)
def window(sec):
    time.sleep(float(os.environ.get("ABSETTLE", "0.35"))); a = snap(); time.sleep(sec); b = snap(); n = max(1, b[1] - a[1]); return ((b[0] - a[0]) * 1000 / qf / n, (b[2] - a[2]) * 1000 / qf / n, (b[3] - a[3]) / 1000 / n)
out = open(os.path.join(B, tag + ".ab.txt"), "a", encoding="utf-8")
def say(m): print(m, flush=True); out.write(m + "\n"); out.flush()
say("== %s %s %s" % (time.strftime("%H:%M:%S"), tag, build))
for spec in [x for x in os.environ["ABSPEC"].split(";") if x]:
    nm, _, vs = spec.partition("|"); T = []
    for v in vs.split(","):
        n, _, ab = v.partition("="); a = addr(n); cur = rd(a)
        if ab.startswith("^"): T.append((a, cur, cur ^ int(ab[1:], 0), cur))
        else: x, y = ab.split(":"); T.append((a, int(x, 0), int(y, 0), cur))
    say("%s  was %s" % (nm, ", ".join(str(t[3]) for t in T))); R = ([], [])
    for c in range(CYC):
        for s in ((0, 1) if c % 2 == 0 else (1, 0)):
            for t in T: wr(t[0], t[1 + s])
            R[s].append(window(SEC))
    for t in T: wr(t[0], t[3])
    for j, lab in enumerate(("frame ms", "walk ms ", "tasks ms")):
        a = [x[j] for x in R[0]]; b = [x[j] for x in R[1]]; d = [y - x for x, y in zip(a, b)]
        say("   %s A %6.2f  B %6.2f  B-A %+5.2f +- %.2f" % (lab, st.mean(a), st.mean(b), st.mean(d), st.stdev(d) / len(d) ** 0.5))
    say("   fps      A %6.1f  B %6.1f" % (1000 / st.mean(x[0] for x in R[0]), 1000 / st.mean(x[0] for x in R[1])))
