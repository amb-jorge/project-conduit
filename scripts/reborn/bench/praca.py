r"""Bridge bench ("A Fuga", the crowd in front of the barricade): the worst CPU scene found so far.
ponte.py <name> [-b build-p2] [-s seconds measured] [-x "K=V;..."] [-shot]
Loads work/savedata_bridge (saved at the start of the mission), walks to the crowd, stands still and prints the frame
times of that part only, the task waits and the CPU per frame of the whole process."""
import argparse, ctypes, os, re, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
H = ROOT + r"\scripts\reborn"; R = os.path.abspath(os.path.join(H, "..", "..")); B = os.path.join(R, "build")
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
    r = subprocess.run([sys.executable, os.path.join(H, "route.py"), "@" + PATH, "200", os.environ.get("PRACA", "54")], capture_output=True, text=True).stdout
    def hop(p, tol, lim): return subprocess.run([sys.executable, os.path.join(H, "route.py"), p, tol, lim], capture_output=True, text=True).stdout
    if os.environ.get("PONTO"): hop(os.environ["PONTO"], "150", "8")
    subprocess.run([sys.executable, a.do, a.name])
finally:
    ps("stop"); g.wait(timeout=20)
