r"""fio_raw.py <start function of the thread> [seconds] [rows] [function] : hottest addresses of the threads that began at a function (exe rva, share, name+offset); with a function name only the addresses inside it. BUILD=build-p5"""
import collections, os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
H = ROOT + r"\src"; WHO = sys.argv[1]; T = float(sys.argv[2]) if len(sys.argv) > 2 else 6; ROWS = int(sys.argv[3]) if len(sys.argv) > 3 else 30; IN = sys.argv[4] if len(sys.argv) > 4 else ""
src = open(os.path.join(H, "bench", "tudo_raw.py")).read().split("def cyc()")[0]; sys.argv = ["x"]; exec(src[src.index("src = open"):]); OFF = {n: a for a, n in S}
def start(t): x = C.c_uint64(); nt.NtQueryInformationThread(HS[t], 9, C.byref(x), 8, None); return name(x.value) or "?"
hot = [t for t in HS if WHO in start(t)]; c = collections.Counter(); n = 0; t0 = time.perf_counter(); base = [m for m in M if m[2].lower().startswith("infamousrecomp")][0][0]
while time.perf_counter() - t0 < T:
    for t in hot:
        C.c_uint32.from_address(a + 0x30).value = 0x100001; h = HS[t]
        if k.SuspendThread(h) == 0xFFFFFFFF: continue
        k.GetThreadContext(h, C.c_void_p(a)); k.ResumeThread(h); c[C.c_uint64.from_address(a + 0xF8).value] += 1
    n += 1; e = time.perf_counter() + 0.001
    while time.perf_counter() < e: pass
s = sum(c.values()); print("%d threads, %d samples; in the system: %.0f %%" % (len(hot), s, 100 * sum(v for x, v in c.items() if "+" in (name(x) or "?+")) / s))
for x, v in [q for q in c.most_common() if IN in (name(q[0]) or "?")][:ROWS]:
    m = name(x) or "?"; r = x - base; print("%5.1f %%  %s  %s" % (100 * v / s, hex(r + 0x140000000) if "+" not in m else "-", m if "+" in m else "%s+0x%X" % (m, r - OFF.get(m, r))))
