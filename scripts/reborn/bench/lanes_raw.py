r"""lanes_raw.py <out.json> <seconds> [function that marks the lanes, default ice_skin_run] : raw samples of all the lanes that run a kind of work, together, in the format of rawsamp.py (for quentes.py). BUILD=build-p5"""
import collections, json, os, re, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
H = ROOT + r"\scripts\reborn"; OUT = sys.argv[1]; T = float(sys.argv[2]); MARK = sys.argv[3] if len(sys.argv) > 3 else "ice_skin_run"
src = open(os.path.join(H, "stacks.py")).read().replace("__file__", repr(os.path.join(H, "stacks.py"))); sys.argv = ["x", "rf"]; exec(src[:src.index("for t, nm in eco.threads(")])
def tids():
    h = W.HANDLE(k.CreateToolhelp32Snapshot(0x4, 0)); t = eco.TE(size=C.sizeof(eco.TE)); r = k.Thread32First(h, C.byref(t)); o = []
    while r:
        if t.pid == pid: o.append(t.tid)
        r = k.Thread32Next(h, C.byref(t))
    k.CloseHandle(h); return o
k.CreateToolhelp32Snapshot.restype = W.HANDLE; HS = {t: W.HANDLE(k.OpenThread(0x004A, False, t)) for t in tids()}; b = C.create_string_buffer(1264); a = (C.addressof(b) + 15) & ~15
def turn(hs, secs):
    R = {t: collections.Counter() for t in hs}; n = 0; t0 = time.perf_counter()
    while time.perf_counter() - t0 < secs:
        for t, h in hs.items():
            C.c_uint32.from_address(a + 0x30).value = 0x100001
            if k.SuspendThread(h) == 0xFFFFFFFF: continue
            k.GetThreadContext(h, C.c_void_p(a)); k.ResumeThread(h); R[t][C.c_uint64.from_address(a + 0xF8).value] += 1
        n += 1; e = time.perf_counter() + 0.0008
        while time.perf_counter() < e: pass
    return R, n
R, n = turn(HS, 4); L = {t: HS[t] for t, c in R.items() if sum(v for x, v in c.items() if (name(x) or "") == MARK) > 3}; print(len(L), "lanes with", MARK)
R, n = turn(L, T); c = collections.Counter(); [c.update(x) for x in R.values()]; base = [m for m in M if m[2].lower().startswith("infamousrecomp")][0][0]
own = {x: v for x, v in c.items() if "+" not in (name(x) or "?+")}; json.dump({"n": sum(own.values()), "rva": {hex(x - base): [v, name(x)] for x, v in own.items()}}, open(OUT, "w")); print("%.2f lanes at work" % (sum(own.values()) / n))
