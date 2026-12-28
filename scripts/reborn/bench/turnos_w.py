r"""turnos_w.py "<symbol> v v v" [rounds] [seconds a turn] [settle]: like build\turnos.py (a value per turn in one open bench game), with the walk of the
command list next to the frame time (needs RFBOUND=1). Differences are taken inside each round against the first value, so slow drifts drop out.
"sym=1,other=0" sets several symbols in one turn: turnos_w.py "@ g_walk_opt=499 g_walk_opt=8179,g_va_min=16" """
import os,re,sys,time,statistics as st
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
B=ROOT + r"\build"; f=sys.argv[1].split(); n=int(sys.argv[2]) if len(sys.argv)>2 else 6; T=float(sys.argv[3]) if len(sys.argv)>3 else 9; S=float(sys.argv[4]) if len(sys.argv)>4 else 2.5
vals=f[1:] if f[0]=="@" else ["%s=%s"%(f[0],v) for v in f[1:]]
def cmd(ls):
    a=open(B+r"\cmd.out").read().count("done"); open(B+r"\cmd.tmp","w").write("\n".join(ls)+"\n"); os.replace(B+r"\cmd.tmp",B+r"\cmd.txt")
    for _ in range(200):
        time.sleep(.05)
        if open(B+r"\cmd.out").read().count("done")>a: return
    print("no answer from the game")
E=B+r"\drive.err.txt"; R={v:[] for v in vals}; D={v:[] for v in vals}
for i in range(n):
    one={}
    for v in (vals if i%2==0 else vals[::-1]):
        cmd(["i %s %s"%tuple(x.split("=")) for x in v.split(",")]); time.sleep(S); a=os.path.getsize(E); time.sleep(T-S); h=open(E,"rb"); h.seek(a); t=h.read().decode("latin-1")
        fr=[tuple(map(float,x)) for x in re.findall(r"\[FRAMEPCT\] t=[\d.]+ 300 frames: avg [\d.]+ fps, p50 ([\d.]+) ms.*?1% low ([\d.]+)",t)]; w=[float(x) for x in re.findall(r"inside the FIFO walk ([\d.]+) ms",t)]
        mw=[float(a)-float(b)-float(c) for a,b,c in re.findall(r"RFBOUND\].*?means ms: frame ([\d.]+) fence ([\d.]+) .*?tw\(all\) ([\d.]+)",t)]   # the main thread's own work: the frame without its two waits
        if fr and w and mw: one[v]=(st.mean(x[0] for x in fr),st.mean(w),st.mean(x[1] for x in fr),st.mean(mw)); R[v].append(one[v])
    if vals[0] in one:
        for v in one: D[v].append((one[v][0]-one[vals[0]][0],one[v][1]-one[vals[0]][1],one[v][3]-one[vals[0]][3]))
for v in vals:
    if not R[v]: print(v,"nothing"); continue
    se=lambda k: (st.stdev(x[k] for x in D[v])/len(D[v])**.5) if len(D[v])>1 else 0
    print("%-34s %2d turns | frame %.2f ms (%.1f fps) %+.2f +-%.2f | walk %.2f ms %+.2f +-%.2f | main %.2f ms %+.2f +-%.2f | 1%% low %.0f"%(v[:34],len(R[v]),st.mean(x[0] for x in R[v]),1000/st.mean(x[0] for x in R[v]),
        st.mean(x[0] for x in D[v]) if D[v] else 0,se(0),st.mean(x[1] for x in R[v]),st.mean(x[1] for x in D[v]) if D[v] else 0,se(1),st.mean(x[3] for x in R[v]),st.mean(x[2] for x in D[v]) if D[v] else 0,se(2),st.mean(x[2] for x in R[v])))
