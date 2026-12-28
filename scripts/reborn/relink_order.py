r"""Link build-vr's objects again with another function order, into a folder of its own: relink_order.py <folder> <order file> [more lld-link flags]
   python scripts\reborn\relink_order.py build-or build\order1.txt      (the order file: orderprof.py, then order_file.py). Nothing is compiled."""
import glob, os, re, subprocess, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); B = os.path.join(R, "reborn", "infamous-recomp"); V = os.path.join(B, os.environ.get("BUILD", "build-vr")); o = sys.argv[1]
os.makedirs(os.path.join(B, o), exist_ok=True); VS = next(d for d in glob.glob(r"C:\Program Files*\Microsoft Visual Studio\2022\*") if os.path.exists(d + r"\VC\Auxiliary\Build\vcvars64.bat"))
c = subprocess.run([VS + r"\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe", "-t", "commands", "inFamousRecomp.exe"], cwd=V, capture_output=True, text=True).stdout.strip().splitlines()[-1]
c = c.replace(" /nologo ", " /nologo /call-graph-profile-sort:no \"/order:@%s\" %s " % (os.path.abspath(sys.argv[2]), " ".join(sys.argv[3:])), 1)
for k, e in (("out", "exe"), ("implib", "lib"), ("pdb", "pdb")): c = c.replace("/%s:inFamousRecomp.%s" % (k, e), "/%s:..\\%s\\inFamousRecomp.%s" % (k, o, e))
c = re.sub(r'/map(:\S+)?(?= |")', lambda m: "/map:..\\" + o + "\\inFamousRecomp.map", c, flags=re.I); m = re.match(r'^\S*cmd\.exe /C "(.*)"$', c); c = (m.group(1) if m else c).replace("cd . && ", "")
f = os.path.join(V, "relink.cmd"); open(f, "w").write('@echo off\ncall "%s\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul\ncd /d "%s"\n%s\nexit /b %%errorlevel%%\n' % (VS, V, c))
r = subprocess.run(["cmd", "/c", f], capture_output=True, text=True, errors="replace"); os.remove(f); print("exit", r.returncode); print("\n".join((r.stdout + r.stderr).splitlines()[:12])[:1500]); sys.exit(r.returncode)
