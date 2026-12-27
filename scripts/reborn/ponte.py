r"""Bridge bench ("A Fuga", the crowd in front of the barricade): the worst CPU scene found so far.
ponte.py <name> [-b build-p2] [-s seconds measured] [-x "K=V;..."] [-shot]
Loads work/savedata_bridge (saved at the start of the mission), walks to the crowd, stands still and prints the frame
times of that part only, the task waits and the CPU per frame of the whole process."""
import argparse, ctypes, os, re, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(H, "..", "..")); B = os.path.join(R, "build")
a = argparse.ArgumentParser(); a.add_argument("name"); a.add_argument("-b", default="build-p2"); a.add_argument("-s", type=float, default=30)
a.add_argument("-x", default=""); a.add_argument("-shot", action="store_true"); a.add_argument("-threads", type=int, default=0); a.add_argument("-do", default=""); a.add_argument("-save", default="work/savedata_bridge"); a = a.parse_args()
PATH = os.path.join(H, "bridge_path.txt")   # spawn -> the mission marker (pathmine.py), then the marker itself and the crowd
PS = ["powershell", "-NoProfile", "-File", os.path.join(H, "drive.ps1")]
def ps(*c): return subprocess.run(PS + list(c), capture_output=True, text=True, errors="replace").stdout.strip()
extra = "TRAINER_SET=god,energy" + (";" + a.x if a.x else "")
g = subprocess.Popen(PS + ["start", "-Name", "drive", "-Build", a.b, "-SaveSrc", os.path.join(R, a.save), "-Extra", extra], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
err = os.path.join(B, "drive.err.txt")
def cpu():
    pid = int(open(os.path.join(B, "drive.pid"), encoding="utf-8-sig").read()); k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p; h = k.OpenProcess(0x1000, False, pid); t = [ctypes.c_uint64() for _ in range(4)]
    k.GetProcessTimes(ctypes.c_void_p(h), *[ctypes.byref(x) for x in t]); k.CloseHandle(ctypes.c_void_p(h)); return (t[2].value + t[3].value) / 1e7
try:
    time.sleep(26)
    r = subprocess.run([sys.executable, os.path.join(H, "route.py"), "@" + PATH, "200", "260"], capture_output=True, text=True).stdout
    def hop(p, tol, lim): return subprocess.run([sys.executable, os.path.join(H, "route.py"), p, tol, lim], capture_output=True, text=True).stdout
    print(r, end="", flush=True)
    r = hop("-21980,-47870 -21979,-47868", "60", "5")   # through the marker: the mission starts
    time.sleep(17)   # its opening scene
    r = hop("-22000,-52000 -21900,-56500", "500", "35")
    last = r.strip().splitlines()[-1] if r.strip() else "?"
    time.sleep(4); n0 = os.path.getsize(err); c0 = cpu(); t0 = time.time()
    if a.threads: print(subprocess.run([sys.executable, os.path.join(H, "threads.py"), str(a.s), str(a.threads)], capture_output=True, text=True).stdout, flush=True)   # CPU time per thread meanwhile
    else: time.sleep(a.s)
    c1 = cpu(); dt = time.time() - t0
    with open(err, "rb") as f: f.seek(n0); s = f.read().decode("latin-1")
    if a.shot: ps("shot", a.name)
    if a.do: subprocess.run([sys.executable, a.do, a.name])   # something else to do at the crowd, before the game is stopped
finally:
    ps("stop"); g.wait(timeout=20)
w = re.findall(r"\[FRAMEPCT\] t=([\d.]+) 300 frames: avg ([\d.]+) fps, p50 ([\d.]+) ms, p99 ([\d.]+) ms, 1% low ([\d.]+) fps.*?rcpu ([\d.]+).*?tw\(all\) ([\d.]+)", s)
if not w: print(a.name, "no windows;", last); sys.exit(1)
v = [[float(x) for x in q] for q in w]; m = lambda k: sum(x[k] for x in v) / len(v); fps = len(v) / sum(1 / x[1] for x in v)
far = re.search(r"(\d+) cm away", last); bad = "NOT AT THE CROWD, does not count: " if not far or int(far.group(1)) > 900 else ""
print(f"{bad}{a.name:12s} fps {fps:5.1f}  p50 {m(2):5.2f}  p99 {m(3):5.2f}  1%low {m(4):4.1f} | taskwait {m(6):5.2f} ms  render cpu {m(5):4.2f} ms | cpu/frame {(c1-c0)/dt/fps*1000:5.1f} ms ({(c1-c0)/dt:.1f} cores) | {last}")
for k in ("out", "err"):
    d = os.path.join(B, f"{a.name}.{k}.txt")
    if os.path.exists(d): os.remove(d)
    os.replace(os.path.join(B, f"drive.{k}.txt"), d)
