r"""Which functions each thread of the running bench game spends its time in, for the linker's order file (order_file.py):
orderprof.py <out name> [seconds for the main thread]   -> build\<out name>.order.json {group: {symbol: samples}} (needs the .map, BUILD=build-vr)"""
import collections, json, os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; T = float(sys.argv[2]) if len(sys.argv) > 2 else 60
src = open(os.path.join(H, "stacks.py")).read().replace("__file__", repr(os.path.join(H, "stacks.py"))); sys.argv = ["x", "rf"]; exec(src[:src.index("for t, nm in eco.threads(")])
C.WinDLL("winmm").timeBeginPeriod(1); b = C.create_string_buffer(1264); a = (C.addressof(b) + 15) & ~15; st = C.create_string_buffer(2048); g = C.c_size_t(); cache = {}; res = {}; pages = {}
def nm(x):
    if x not in cache: cache[x] = name(x)
    return cache[x]
def sample(tid, secs, c, pg):
    h = W.HANDLE(k.OpenThread(0x004A, False, tid)); t0 = time.perf_counter(); n = 0
    while time.perf_counter() - t0 < secs:
        C.c_uint32.from_address(a + 0x30).value = 0x100001; k.SuspendThread(h); k.GetThreadContext(h, C.c_void_p(a)); rsp = C.c_uint64.from_address(a + 0x98).value
        rd(ph, C.c_void_p(rsp), st, 2048, C.byref(g)); k.ResumeThread(h); rip = C.c_uint64.from_address(a + 0xF8).value; n += 1
        f = nm(rip)
        if f: c[f] += 1; pg[rip >> 12] += 1
        seen = {f}   # the callers too: they are fetched again on the way back
        for i in range(0, g.value - 7, 8):
            x = nm(int.from_bytes(st.raw[i:i + 8], "little"))
            if x and x not in seen:
                seen.add(x); c[x] += 0.05
                if len(seen) > 8: break
        e = time.perf_counter() + 0.0007
        while time.perf_counter() < e: pass
    k.CloseHandle(h); return n
def cpu(tid):
    h = W.HANDLE(k.OpenThread(0x0040, False, tid)); t = [C.c_uint64() for _ in range(4)]; k.GetThreadTimes(h, *[C.byref(x) for x in t]); k.CloseHandle(h); return t[2].value + t[3].value
for grp, secs in (("v242b_entry", T), ("fifo", T / 4), ("rf", T / 4), ("lanes", T / 4), ("kern", T / 6), ("va", T / 8)):
    th = list(eco.threads([grp]))
    if not th: print(grp, "no threads"); continue
    c0 = {t: cpu(t) for t in th}; time.sleep(1.5); th.sort(key=lambda t: c0[t] - cpu(t)); c = collections.Counter(); pg = collections.Counter(); n = sample(th[0], secs, c, pg); res[grp] = dict(c)
    print(f"{grp}: {len(th)} threads, busiest {th[0]}: {n} samples, {len(c)} functions, {len(pg)} code pages of 4 KB seen", flush=True)
json.dump(res, open(os.path.join(H, "..", "..", "build", out + ".order.json"), "w"))
