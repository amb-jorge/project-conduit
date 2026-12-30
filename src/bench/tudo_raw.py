r"""tudo_raw.py [seconds] [rows] : where the whole bench game spends processor time, every thread that uses any. Processor time per thread (GetThreadTimes) shared out over samples of its
instruction pointer that are not inside a system wait. Prints ms per frame by function and by kind of thread. BUILD=build-p5"""
import collections, os, re, statistics as st, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
H = ROOT + r"\src"; T = float(sys.argv[1]) if len(sys.argv) > 1 else 12; ROWS = int(sys.argv[2]) if len(sys.argv) > 2 else 45
src = open(os.path.join(H, "stacks.py")).read().replace("__file__", repr(os.path.join(H, "stacks.py"))); sys.argv = ["x", "rf"]; exec(src[:src.index("for t, nm in eco.threads(")])
def tids():
    h = W.HANDLE(k.CreateToolhelp32Snapshot(0x4, 0)); t = eco.TE(size=C.sizeof(eco.TE)); r = k.Thread32First(h, C.byref(t)); o = []
    while r:
        if t.pid == pid: o.append(t.tid)
        r = k.Thread32Next(h, C.byref(t))
    k.CloseHandle(h); return o
k.CreateToolhelp32Snapshot.restype = W.HANDLE; HS = {t: W.HANDLE(k.OpenThread(0x085A, False, t)) for t in tids()}; b = C.create_string_buffer(1264); a = (C.addressof(b) + 15) & ~15
nt = C.WinDLL("ntdll"); nt.NtQueryInformationThread.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.ULONG, C.c_void_p]
def cyc():
    r = {}
    for t, h in HS.items():
        x = C.c_uint64(); r[t] = x.value if k.QueryThreadCycleTime(h, C.byref(x)) else 0; r[t] = x.value
    return r
def start(t): x = C.c_uint64(); nt.NtQueryInformationThread(HS[t], 9, C.byref(x), 8, None); return (name(x.value) or "?")[:34]
c0 = cyc(); time.sleep(1); c1 = cyc(); hot = [t for t in HS if c1[t] - c0[t] > 0.004 * max(c1[u] - c0[u] for u in HS)]
err = ROOT + r"\build\drive.err.txt"; p0 = os.path.getsize(err); R = {t: collections.Counter() for t in hot}; n = 0; c0 = cyc(); t0 = time.perf_counter()
while time.perf_counter() - t0 < T:
    for t in hot:
        C.c_uint32.from_address(a + 0x30).value = 0x100001; h = HS[t]
        if k.SuspendThread(h) == 0xFFFFFFFF: continue
        k.GetThreadContext(h, C.c_void_p(a)); k.ResumeThread(h); R[t][C.c_uint64.from_address(a + 0xF8).value] += 1
    n += 1; e = time.perf_counter() + 0.002
    while time.perf_counter() < e: pass
el = time.perf_counter() - t0; c1 = cyc(); f = open(err, "rb"); f.seek(p0); m = [float(x) for x in re.findall(rb"300 frames: avg ([\d.]+) fps", f.read())]; fps = st.mean(m) if m else 100.0
hz = 3.7e9; NT = [m for m in M if m[2].lower() in ("ntdll.dll", "win32u.dll")]
waits = collections.Counter(); [waits.update({x: v}) for r in R.values() for x, v in r.items() if any(b0 <= x < b0 + s for b0, s, _ in NT)]
stub = {x for x in waits if (nm := name(x)) and int(nm.split("+")[1], 16) % 0x10 in (0x2, 0x4)}   # syscall; ret : the address a waiting thread shows
F = collections.Counter(); G = collections.Counter(); GF = collections.defaultdict(collections.Counter)
for t in hot:
    ms = (c1[t] - c0[t]) / hz * 1000 / el / fps; own = {x: v for x, v in R[t].items() if x not in stub}; s = sum(own.values()); g = start(t); G[g] += ms
    for x, v in own.items(): q = name(x) or "?"; q = q.split("+")[0]; F[q] += ms * v / s; GF[g][q] += ms * v / s
    if not s: F["(kernel)"] += ms; GF[g]["(kernel)"] += ms
print("%.1f fps, %d threads, %.1f ms of processor a frame (%.2f cores at 3.7 GHz)" % (fps, len(hot), sum(G.values()), sum(G.values()) * fps / 1000))
for x, v in F.most_common(ROWS): print("%6.2f ms %5.1f%%  %s" % (v, 100 * v / sum(G.values()), x))
print()
for g, v in G.most_common(14): print("%6.2f ms  %-34s %s" % (v, g, ", ".join("%s %.2f" % (x[:30], y) for x, y in GF[g].most_common(6))))
