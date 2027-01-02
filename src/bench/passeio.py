r"""passeio.py <tag> [views] ["K=V;..."] : walks from the roof of the save to the bridge and stops on the way; at every stop two views: the picture as it is (look\<tag>_NN.bmp), a sample for look_lab
(look_NN.lkd in build\lab\<tag>), and, with views >= 2, the game's own picture (look\<tag>_NN_ps3.bmp). BUILD=build-p5"""
import ctypes as C, math, os, re, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
H = os.path.dirname(os.path.abspath(__file__)); RR = os.path.dirname(H); R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); B = os.path.join(R, "build"); tag = sys.argv[1]; V = int(sys.argv[2]) if len(sys.argv) > 2 else 2; X = sys.argv[3] if len(sys.argv) > 3 else ""
if "sim" in subprocess.run(["powershell","-NoProfile","-File",ROOT + r"\build\ferramentas\a_jogar.ps1"],capture_output=True,text=True).stdout: sys.exit("o dono esta a jogar")
os.environ.setdefault("PROF_BUILD", os.environ.get("BUILD", "build-p5")); lab = os.path.join(B, "lab", tag); os.makedirs(lab, exist_ok=True); os.makedirs(os.path.join(B, "look"), exist_ok=True)
E = r"RES_SCALE=2;VBLANK_HZ=1000;UI_FPS_CAP=0;UPSCALER=off;TEX_ANISO=16;PS3_LANG=portuguese;LOOK=6;LIGHTS=2;MODERN=3;MATERIALS=2;SHADOW_HD=2;PS3_SOFT=2;TEX_HD=2;TEX_HD_PACK=texturas-hd\remaster.pak;TRAINER_SET=god,energy;LOOK_HLSL=%s;LOOK_DUMP_DIR=%s;BENCH_SHOT=%s" % (os.path.join(H, "look.hlsl"), lab, os.path.join(B, "foto_req"))
PS = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(RR, "drive.ps1")]
g = subprocess.Popen(PS + ["start", "-Name", "drive", "-Build", os.environ["PROF_BUILD"], "-SaveSrc", ROOT + r"\work\savedata_bridge", "-Extra", E + (";" + X if X else "")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
pts = open(os.path.join(R, "work", "ponte_path.txt")).read().split(); stops = [int(q) for q in os.environ.get("PARAGENS", "0,7,13,20,28,36,44,60,72,85").split(",")]
try:
    time.sleep(26); sys.argv = ["x", tag]; exec(open(os.path.join(H, "abmem.py")).read().split("def snap()")[0].replace("ABSPEC", "PATH"))
    names = ["g_look", "g_lights", "g_modern", "g_mat", "g_bloom", "g_haze", "g_far_blur", "g_shadow_hd", "g_texhd"]; now = {n: rd(addr(n)) for n in names}; req = os.path.join(B, "foto_req"); n = 0
    def shot(f):
        open(req, "w").close()
        for _ in range(120):
            time.sleep(0.05)
            if not os.path.exists(req): break
        time.sleep(0.35); os.replace(req + ".bmp", os.path.join(B, "look", f + ".bmp"))
    def pad(t): open(os.path.join(B, "drive.pad.txt"), "w").write(t)
    def view():
        global n
        time.sleep(1.2); wr(addr("g_look_dump"), 1); time.sleep(0.5); shot("%s_%02d" % (tag, n))
        if V >= 2:
            for q in names: wr(addr(q), 0)
            time.sleep(2.2); shot("%s_%02d_ps3" % (tag, n))
            for q in names: wr(addr(q), now[q])
            time.sleep(2.0)
        print("view", n, flush=True); n += 1
    view()
    for i, st in enumerate(stops):
        f = os.path.join(B, "passeio.path"); open(f, "w").write(" ".join(pts[max(0, stops[i - 1] - 1 if i else 0):st + 1]))
        print(st, subprocess.run([sys.executable, os.path.join(RR, "route.py"), "@" + f, "260", "70"], capture_output=True, text=True).stdout.strip()[-110:], flush=True)
        time.sleep(1.0); view(); pad("0 0 128 128 215 128"); time.sleep(0.75); pad("0 0 128 128 128 128"); time.sleep(0.6); view()
finally:
    subprocess.run(PS + ["stop"], stdout=subprocess.DEVNULL); g.wait(timeout=20)
