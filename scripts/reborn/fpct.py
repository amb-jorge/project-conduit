r"""Frame times of reborn runs from their [FRAMEPCT] windows: fpct.py <name> [<name> ...] [-n last_windows]"""
import os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build")
a = sys.argv[1:]; n = 8
if "-n" in a: i = a.index("-n"); n = int(a[i + 1]); del a[i:i + 2]
for name in a:
    w = re.findall(r"\[FRAMEPCT\] t=([\d.]+) 300 frames: avg ([\d.]+) fps, p50 ([\d.]+) ms, p99 ([\d.]+) ms, 1% low ([\d.]+) fps.*?>20ms (\d+).*?worst ([\d.]+) ms.*?gpu ([\d.]+) rcpu ([\d.]+) \(pso [\d.]+ tex ([\d.]+)\).*?tw\(all\) ([\d.]+)",
                   open(os.path.join(R, name + ".err.txt"), encoding="latin-1").read())[-n:]
    if not w: print(name, "no windows"); continue
    v = [[float(x) for x in r] for r in w]; m = lambda k: sum(r[k] for r in v) / len(v)
    dur = sum(300 / r[1] for r in v)
    print(f"{name:10s} fps {300 * len(v) / dur:6.1f}  p50 {m(2):5.2f}  p99 {m(3):5.2f} ms  1%low {m(4):5.1f}  >20ms {sum(r[5] for r in v):3.0f}/{300 * len(v)}  worst {max(r[6] for r in v):5.1f}"
          f" | render cpu {m(8):5.2f} (tex {m(9):4.2f}) taskwait {m(10):5.2f}  t={v[0][0]:.0f}..{v[-1][0]:.0f}s")
