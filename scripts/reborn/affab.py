r"""Same-run A/B of thread placement, from outside: affab.py <run name> <audio|lanes|kern|va|rf|fifo, comma separated> [phases 12] [seconds 12]
or "mem:<symbol>=<a>/<b>": writes an int variable of the exe (a in the even phases, b in the odd ones). Combine them with commas.
Odd phases confine the group to the efficiency cores (CPUs 2-9 on the 185H: ECORES), even ones put its old mask back. Prints fps, power
and GPU clock per phase: both sides see the same heat."""
import ctypes as C, os, re, subprocess, sys, time
from ctypes import wintypes as W
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, "..", "..", "build"); err = os.path.join(B, sys.argv[1] + ".err.txt")
what = sys.argv[2].split(","); N = int(sys.argv[3]) if len(sys.argv) > 3 else 12; S = float(sys.argv[4]) if len(sys.argv) > 4 else 12
EC = int(os.environ.get("ECORES", "0x3FC"), 16); k = C.WinDLL("kernel32", use_last_error=True)
k.OpenThread.restype = W.HANDLE; k.SetThreadAffinityMask.restype = C.c_size_t; k.SetThreadAffinityMask.argtypes = [W.HANDLE, C.c_size_t]
t = open(err, "rb").read().decode("latin-1"); ids = set()
if "audio" in what: ids |= {int(x) for x in re.findall(r"SPURS inst1 kernel, w3\) thread (\d+)", t)}
sys.path.insert(0, H); mem = [re.fullmatch(r"mem:(\w+)=(-?\d+)/(-?\d+)", x).groups() for x in what if x.startswith("mem:")]; g = [x for x in what if x != "audio" and not x.startswith("mem:")]
if g:
    import eco; au = {int(x) for x in re.findall(r"inst1 kernel \(w3 \w+\) thread \(hosttid (\d+)\)", t)}; ids |= set(eco.threads(g)) - au
if mem:
    import eco; w = eco.vars([m[0] for m in mem]); mem = [(w[n], int(a), int(b)) for n, a, b in mem]
hs = [W.HANDLE(k.OpenThread(0x0060, False, i)) for i in ids]; old = {}
print(len(hs), "threads", sorted(ids)[:6])
ps = "Get-CimInstance Win32_PerfRawData_PowerMeterCounter_EnergyMeter | % { $_.Name + ' ' + $_.Energy }"
def energy():
    o = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout; t = time.time()
    return t, {l.split()[0].split("_")[-1]: float(l.split()[1]) for l in o.splitlines() if l.startswith("RAPL")}
res = {0: [], 1: []}
import eco as _eco; _ph = W.HANDLE(k.OpenProcess(0x1000, False, _eco.pid))
def cpu():   # seconds of CPU of the whole game so far
    t = [C.c_uint64() for _ in range(4)]; k.GetProcessTimes(_ph, *[C.byref(x) for x in t]); return (t[2].value + t[3].value) / 1e7
for p in range(N):
    on = p & 1; n0 = None; t0 = time.time(); e0 = None
    for wr, a, b in mem: wr(b if on else a)
    while time.time() - t0 < S:
        for i, h in enumerate(hs):
            if on: m = k.SetThreadAffinityMask(h, EC); old.setdefault(i, m) if m and m != EC else None
            elif i in old: k.SetThreadAffinityMask(h, old[i])
        if n0 is None and time.time() - t0 > 3: n0 = os.path.getsize(err); e0 = energy(); c0 = cpu(); tc = time.time()
        time.sleep(0.5)
    co = (cpu() - c0) / (time.time() - tc); e1 = energy(); d = e1[0] - e0[0]; w = {n: (e1[1][n] - e0[1][n]) * 3.6e-9 / d for n in ("PKG", "PP0", "PP1")}
    s = open(err, "rb").read()[n0:].decode("latin-1"); f = [float(x) for x in re.findall(r"FRAMEPCT\] t=[\d.]+ 300 frames: avg ([\d.]+)", s)]; holes = sum(int(x) for x in re.findall(r"late holes played (\d+)", s))
    fps = len(f) / sum(1 / x for x in f) if f else 0; res[on].append((fps, w["PP0"], w["PP1"], co, co * 1000 / fps if fps else 0))
    print(f"{'E-cores' if on else 'as is  '}  fps {fps:5.1f}  PKG {w['PKG']:4.1f}  cores {w['PP0']:4.1f}  gpu {w['PP1']:4.1f} W  holes {holes}  cpu {co:4.2f} cores = {co * 1000 / fps if fps else 0:5.1f} ms/frame", flush=True)
for on in (0, 1):
    v = res[on][1 if not on else 0:]; print("E-cores" if on else "as is  ", "mean fps %.1f  cores %.1f W  gpu %.1f W  cpu %.2f cores, %.1f ms/frame" % tuple(sum(x[i] for x in v) / len(v) for i in range(5)))
