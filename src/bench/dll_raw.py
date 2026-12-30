r"""dll_raw.py [seconds] [rows] [dll] : like tudo_raw.py, but the time inside one DLL of Windows (default ntdll.dll) by its nearest exported name and by kind of thread; waits (syscall stubs) are shown apart, as shares of the samples"""
import collections, os, re, statistics as st, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
H = ROOT + r"\src"; T = float(sys.argv[1]) if len(sys.argv) > 1 else 12; ROWS = int(sys.argv[2]) if len(sys.argv) > 2 else 45; DLL = sys.argv[3].lower() if len(sys.argv) > 3 else 'ntdll.dll'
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

import struct, bisect
B0, SZ, _ = [m for m in M if m[2].lower() == DLL][0]; rb = lambda x, n: (lambda q: (k.ReadProcessMemory(W.HANDLE(PH), C.c_void_p(x), q, C.c_size_t(n), None), bytes(q))[1])((C.c_char * n)())
PH = k.OpenProcess(0x410, False, pid); u32 = lambda x: struct.unpack("<I", rb(x, 4))[0]; pe = B0 + u32(B0 + 0x3C); ex = B0 + u32(pe + 24 + 112); nn, fa, na, oa = u32(ex + 24), u32(ex + 28), u32(ex + 32), u32(ex + 36)
nf = u32(ex + 20); FA = struct.unpack("<%dI" % nf, rb(B0 + fa, 4 * nf)); NA = struct.unpack("<%dI" % nn, rb(B0 + na, 4 * nn)); OA = struct.unpack("<%dH" % nn, rb(B0 + oa, 2 * nn))
E = sorted((FA[OA[i]], rb(B0 + NA[i], 64).split(b"\0")[0].decode("latin-1")) for i in range(nn)); EA = [e[0] for e in E]
near = lambda x: (lambda i: E[i][1] + "+%X" % (x - B0 - E[i][0]) if i >= 0 else "?")(bisect.bisect_right(EA, x - B0) - 1)
T1 = collections.defaultdict(collections.Counter); TT = collections.Counter()
for t in hot:
    ms = (c1[t] - c0[t]) / hz * 1000 / el / fps; own = {x: v for x, v in R[t].items() if x not in stub}; s = sum(own.values()); g = start(t)
    for x, v in own.items():
        if B0 <= x < B0 + SZ: T1[g][near(x).split("+")[0]] += ms * v / s; TT[near(x).split("+")[0]] += ms * v / s
print("%.1f fps; %s: %.2f ms a frame" % (fps, DLL, sum(TT.values())))
for x, v in TT.most_common(ROWS): print("%6.3f ms  %-44s %s" % (v, x, ", ".join("%s %.3f" % (g[:22], c[x]) for g, c in sorted(T1.items(), key=lambda q: -q[1][x])[:4] if c[x] > 0.002)))
print("waiting calls, per kind of thread (% of its samples):")
for g in sorted({start(t) for t in hot}):
    c = collections.Counter(); n_ = 0
    for t in hot:
        if start(t) != g: continue
        n_ += sum(R[t].values())
        for x, v in R[t].items():
            if x in stub: c[near(x).split("+")[0] if B0 <= x < B0 + SZ else name(x)] += v
    print("  %-34s %s" % (g, ", ".join("%s %.0f" % (x, 100 * v / n_) for x, v in c.most_common(5))))
