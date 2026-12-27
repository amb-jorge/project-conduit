# run by ponte.py -do: keeps the game open and obeys build\cmd.txt: "i sym+off int", "f sym+off float", "shot name", "wait s", "quit"; answers in build\cmd.out
import ctypes as C, os, re, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "abmem.py")).read().split("def snap()")[0].replace("ABSPEC", "PATH"))
B = ROOT + r"\build"; req = B + r"\foto_req"; cmd = B + r"\cmd.txt"; o = open(B + r"\cmd.out", "w", buffering=1); os.path.exists(cmd) and os.remove(cmd); print("ready", file=o); end = time.time() + float(os.environ.get("AV_MAX", "2400"))
def wf(a, v): x = C.c_float(v); assert k.WriteProcessMemory(h, a, C.byref(x), 4, None)
while time.time() < end:
    if not os.path.exists(cmd): time.sleep(0.1); continue
    time.sleep(0.05); L = open(cmd).read().split("\n"); os.remove(cmd)
    for l in L:
        f = l.split()
        if not f: continue
        try:
            if f[0] == "quit": end = 0
            elif f[0] == "i": wr(addr(f[1]), int(f[2], 0))
            elif f[0] == "f":
                for j, v in enumerate(f[2:]): wf(addr(f[1]) + 4 * j, float(v))
            elif f[0] == "wait": time.sleep(float(f[1]))
            elif f[0] == "shot":
                open(req, "w").close()
                for _ in range(80):
                    time.sleep(0.05)
                    if not os.path.exists(req): break
                time.sleep(0.3); os.replace(req + ".bmp", B + "\\look\\%s.bmp" % f[1])
        except Exception as e: print("ERR", l, repr(e), file=o)
    print("done", file=o)
