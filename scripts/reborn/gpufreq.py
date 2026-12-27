r"""Intel GPU clock while a run is going, through the driver's own control library (ControlLib.dll, Intel IGCL):
gpufreq.py [seconds] [interval]  -> mean / min / max MHz per clock domain and why it was held back"""
import ctypes as C, sys, time
lib = C.CDLL(r"C:\Windows\System32\ControlLib.dll")
class INIT(C.Structure): _fields_ = [("Size", C.c_uint32), ("Version", C.c_uint8), ("App", C.c_uint32), ("flags", C.c_uint32), ("Sup", C.c_uint32), ("uid", C.c_uint8 * 16)]
class FREQ(C.Structure): _fields_ = [("Size", C.c_uint32), ("Version", C.c_uint8), ("volt", C.c_double), ("request", C.c_double), ("tdp", C.c_double),
                                     ("efficient", C.c_double), ("actual", C.c_double), ("why", C.c_uint32)]
WHY = {1: "average power", 2: "burst power", 4: "current", 8: "thermal", 16: "power supply", 32: "software range", 64: "hardware range"}
def ck(r, w):
    if r: sys.exit(f"{w}: 0x{r & 0xffffffff:08X}")
for flags in (1, 0):
    a = INIT(Size=C.sizeof(INIT), Version=0, App=(1 << 16) | 1, flags=flags); h = C.c_void_p(); r = lib.ctlInit(C.byref(a), C.byref(h))
    if r == 0: break
ck(r, "ctlInit")
n = C.c_uint32(0); ck(lib.ctlEnumerateDevices(h, C.byref(n), None), "devices"); d = (C.c_void_p * n.value)(); ck(lib.ctlEnumerateDevices(h, C.byref(n), d), "devices")
dom = []
for x in d:
    m = C.c_uint32(0)
    if lib.ctlEnumFrequencyDomains(C.c_void_p(x), C.byref(m), None) or not m.value: continue
    f = (C.c_void_p * m.value)(); lib.ctlEnumFrequencyDomains(C.c_void_p(x), C.byref(m), f); dom += list(f)
T = float(sys.argv[1]) if len(sys.argv) > 1 else 5; I = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
s = [[] for _ in dom]; t0 = time.time()
while time.time() - t0 < T:
    for i, f in enumerate(dom):
        st = FREQ(Size=C.sizeof(FREQ), Version=0); r = lib.ctlFrequencyGetState(C.c_void_p(f), C.byref(st))
        if r == 0: s[i].append((st.actual, st.request, st.why))
    time.sleep(I)
for i, v in enumerate(s):
    if not v: print(f"domain {i}: no answer 0x{r & 0xffffffff:08X}"); continue
    act = [x[0] for x in v]; why = {}
    for x in v:
        for b, name in WHY.items():
            if x[2] & b: why[name] = why.get(name, 0) + 1
    print(f"domain {i}: mean {sum(act)/len(act):.0f} MHz  min {min(act):.0f}  max {max(act):.0f}  asked {sum(x[1] for x in v)/len(v):.0f}  held back by: " + (", ".join(f"{k} {100*c//len(v)}%" for k, c in why.items()) or "nothing"))
if not dom: print("no clock domains")
