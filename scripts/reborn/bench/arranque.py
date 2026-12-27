# arranque.py <build> <n> "K=V;..." : opens the bridge save n times, up to 30 s each, and says whether the graphics card hung
import os, re, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
H=ROOT + r"\scripts\reborn"; B=ROOT + r"\build"; PS=["powershell","-NoProfile","-File",H+r"\drive.ps1"]
b,n,x=sys.argv[1],int(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else ""; save=sys.argv[4] if len(sys.argv)>4 else ROOT + r"\work\savedata_bridge"; T=float(os.environ.get("SEGS","27"))
if re.search("infamous|clang",subprocess.run(["tasklist"],capture_output=True,text=True,errors="replace").stdout,re.I): sys.exit("ocupado")
bad=0
for i in range(n):
    err=os.path.join(B,"drive.err.txt")
    if os.path.exists(err): os.remove(err)
    g=subprocess.Popen(PS+["start","-Name","drive","-Build",b,"-SaveSrc",save,"-Extra","TRAINER_SET=god,energy;RES_SCALE=2;VBLANK_HZ=1000;UI_FPS_CAP=0;RFBOUND=1;"+x],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    t0=time.time(); s=""; h=None
    while time.time()-t0<T:
        time.sleep(1)
        try: s=open(err,"rb").read().decode("latin-1")
        except OSError: continue
        if "device removed reason" in s: h=time.time()-t0; time.sleep(2); s=open(err,"rb").read().decode("latin-1"); break
    subprocess.run(PS+["stop"],capture_output=True); g.wait(timeout=30); time.sleep(1.5)
    ov=len(re.findall(r"RF_OVERLAP\] auto.*on",s)); fr=re.findall(r"last frame (\d+) draws",s)
    if h: bad+=1; open(os.path.join(B,"hang_%s_%d.txt"%(b,int(time.time()))),"w",encoding="latin-1").write(s)
    print("%s #%d %s | overlap on %dx, draws %s"%(x or "default",i+1,"HUNG at %.0f s"%h if h else "ok",ov,fr[-1:]),flush=True)
print("hung %d of %d"%(bad,n))
