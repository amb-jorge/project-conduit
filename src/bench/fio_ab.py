r"""fio_ab.py <start function> "<symbol> v v" [rounds] [seconds] [rows] : functions of a thread (ms a frame) with one value of a switch against another, by turns. BUILD=build-p5"""
import collections, os, re, statistics as st, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
H = ROOT + r"\src"; WHO, SY = sys.argv[1], sys.argv[2].split(); N = int(sys.argv[3]) if len(sys.argv) > 3 else 3; T = float(sys.argv[4]) if len(sys.argv) > 4 else 4; ROWS = int(sys.argv[5]) if len(sys.argv) > 5 else 30
src = open(os.path.join(H, "bench", "tudo_raw.py")).read().split("def cyc()")[0]; sys.argv = ["x"]; exec(src[src.index("src = open"):]); B = ROOT + r"\build"
def start(t): x = C.c_uint64(); nt.NtQueryInformationThread(HS[t], 9, C.byref(x), 8, None); return name(x.value) or "?"
def cmd(l):
    c0 = open(B + r"\cmd.out").read().count("done"); open(B + r"\cmd.tmp", "w").write(l + "\n"); os.replace(B + r"\cmd.tmp", B + r"\cmd.txt")
    while open(B + r"\cmd.out").read().count("done") <= c0: time.sleep(.05)
hot = [t for t in HS if WHO in start(t)]; R = {v: collections.Counter() for v in SY[1:]}; FT = {v: [] for v in SY[1:]}; NS = collections.Counter()
for i in range(N):
    for v in (SY[1:] if i % 2 == 0 else SY[:0:-1]):
        cmd("i %s %s" % (SY[0], v)); time.sleep(.8); p0 = os.path.getsize(B + r"\drive.err.txt"); t0 = time.perf_counter()
        while time.perf_counter() - t0 < T:
            for t in hot:
                C.c_uint32.from_address(a + 0x30).value = 0x100001; h = HS[t]
                if k.SuspendThread(h) == 0xFFFFFFFF: continue
                k.GetThreadContext(h, C.c_void_p(a)); k.ResumeThread(h); q = name(C.c_uint64.from_address(a + 0xF8).value) or "?"; R[v][q if q.startswith("ntdll") else q.split("+")[0]] += 1; NS[v] += 1
            e = time.perf_counter() + 0.0007
            while time.perf_counter() < e: pass
        f = open(B + r"\drive.err.txt", "rb"); f.seek(p0); FT[v] += [1000 / float(x) for x in re.findall(rb"300 frames: avg ([\d.]+) fps", f.read())]
A, Z = SY[1], SY[-1]; ms = lambda v, q: R[v][q] / NS[v] * st.mean(FT[v]) * len(hot); print("%s: frame %.2f ms; %s: frame %.2f ms; %d threads" % (A, st.mean(FT[A]), Z, st.mean(FT[Z]), len(hot)))
K = set(R[A]) | set(R[Z])
for q in sorted(K, key=lambda q: -max(ms(A, q), ms(Z, q)))[:ROWS]: print("%6.3f -> %6.3f  %+.3f  %s" % (ms(A, q), ms(Z, q), ms(Z, q) - ms(A, q), q))
