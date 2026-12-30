r"""What runs in a thread during its rare long stretches? burst.py [group] [seconds] [samples per window]   (groups of eco.py; default rf 40 10)
Samples the running bench game's thread about every 0.7 ms and prints the windows whose functions are the least like the rest of the
run, with their time: a job that comes once a second shows up as the same list, a second apart. Needs the .map (BUILD=build-vr)."""
import collections, math, sys, time
G = sys.argv[1] if len(sys.argv) > 1 else "rf"; T = float(sys.argv[2]) if len(sys.argv) > 2 else 40; N = int(sys.argv[3]) if len(sys.argv) > 3 else 10
import os; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stacks.py")).read().replace("__file__", repr(os.path.abspath(__file__)))
sys.argv = ["x", G]; exec(src[:src.index("for t, nm in eco.threads(")])
C.WinDLL("winmm").timeBeginPeriod(1); t = [x for x in eco.threads([G])][0]; h = W.HANDLE(k.OpenThread(0x004A, False, t))
b = C.create_string_buffer(1264); a = (C.addressof(b) + 15) & ~15; st = C.create_string_buffer(6144); g = C.c_size_t(); R = []; t0 = time.perf_counter()
while time.perf_counter() - t0 < T:
    C.c_uint32.from_address(a + 0x30).value = 0x100001; k.SuspendThread(h); k.GetThreadContext(h, C.c_void_p(a)); rsp = C.c_uint64.from_address(a + 0x98).value
    rd(ph, C.c_void_p(rsp), st, 6144, C.byref(g)); k.ResumeThread(h); R.append((time.perf_counter() - t0, C.c_uint64.from_address(a + 0xF8).value, st.raw[:g.value]))
    e = time.perf_counter() + 0.0007
    while time.perf_counter() < e: pass
cache = {}
def nm(x):
    if x not in cache: cache[x] = name(x)
    return cache[x]
def outer(s):   # the first few return addresses of ours and of system modules
    o = []
    for i in range(0, len(s) - 7, 8):
        x = nm(int.from_bytes(s[i:i + 8], "little"))
        if x and (not o or x != o[-1]): o.append(x)
        if len(o) >= 7: break
    return o
K = [nm(r[1]) or "?" for r in R]; tot = collections.Counter(K); n = len(K); print(n, "samples,", "most of the run:", ", ".join("%s %.0f%%" % (x, 100 * c / n) for x, c in tot.most_common(8)))
W_ = []
for i in range(0, n - N, N // 2):
    c = collections.Counter(K[i:i + N]); W_.append((sum(v * math.log(v / N / (tot[x] / n)) for x, v in c.items()), i))
W_.sort(reverse=True); seen = []
for s, i in W_:
    if any(abs(i - j) < 2 * N for j in seen): continue
    seen.append(i); c = collections.Counter(K[i:i + N]); print("%7.2f s  score %5.1f  %s" % (R[i][0], s, ", ".join("%s x%d" % q for q in c.most_common(4))))
    if len(seen) <= 6: print("            stack:", " < ".join(outer(R[i + N // 2][2])))
    if len(seen) >= 24: break
