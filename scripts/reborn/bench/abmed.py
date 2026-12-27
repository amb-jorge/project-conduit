# like abmem but short windows and medians, and it says whether the game window is in front: abmed.py <cycles> <secs> "<vars A>" "<vars B>" ...
import os, sys, time, statistics as st, ctypes as C
sys.argv.insert(1, "abmed"); exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "abmem.py")).read().split("out = open(")[0])
cyc, sec, V = int(sys.argv[2]), float(sys.argv[3]), sys.argv[4:]; R = [[] for _ in V]; F = []
def front(): p = C.c_ulong(); C.windll.user32.GetWindowThreadProcessId(C.windll.user32.GetForegroundWindow(), C.byref(p)); return p.value == pid
for c in range(cyc):
    for i in (range(len(V)) if c % 2 == 0 else reversed(range(len(V)))):
        for x in V[i].split(","): q, v = x.split("="); wr(addr(q), int(v))
        R[i].append(1000 / window(sec)[0]); F.append(front())
for i, v in enumerate(V): r = R[i]; print("%-60s median %5.1f fps  best %5.1f  | %s" % (v, st.median(r), max(r), " ".join("%.0f" % x for x in r)))
print("game window in front: %d of %d" % (sum(F), len(F)))
