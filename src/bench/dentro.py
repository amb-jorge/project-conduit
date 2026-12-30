r"""dentro.py <raw.json of rawsamp.py> <part of a function's name> [lines] : the instructions of ONE function that hold the samples, with the code around the heaviest (BUILD=..., default build-p5).
A sample lies on the instruction that was waiting to finish: the cost is usually the load just before it."""
import json,re,subprocess,sys,os,collections,bisect
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
O=r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\x64\bin\llvm-objdump.exe"; B=ROOT + r"\reborn\infamous-recomp\%s\inFamousRecomp"%os.environ.get("BUILD","build-p5")
d=json.load(open(sys.argv[1])); n=d["n"]; m={}
for l in open(B+".map",errors="replace"):
    f=l.split()
    if len(f)>=3 and re.fullmatch(r"0001:[0-9a-f]{8}",f[0]) and re.fullmatch(r"[0-9a-f]{16}",f[2]): m.setdefault(int(f[2],16),f[1])
A=sorted(m); a=next(x for x in A if sys.argv[2] in m[x]); e=A[bisect.bisect_right(A,a)]
S={int(k,16)+0x140000000:v[0] for k,v in d["rva"].items()}; S={k:v for k,v in S.items() if a<=k<e}; t=sum(S.values())
print("%s: %d samples, %.2f %% of the thread, %d bytes"%(m[a],t,100*t/n,e-a)); L=[]
for l in subprocess.run([O,"-d","--no-show-raw-insn","--x86-asm-syntax=intel","--start-address=0x%x"%a,"--stop-address=0x%x"%e,B+".exe"],capture_output=True,text=True).stdout.split("\n"):
    q=re.match(r"\s*([0-9a-f]+):\s+(.*)",l)
    if q: L.append((int(q[1],16),q[2].replace("\t"," ")))
top=sorted(range(len(L)),key=lambda i:-S.get(L[i][0],0))[:int(sys.argv[3]) if len(sys.argv)>3 else 8]; show=set()
for i in top: show.update(range(max(0,i-5),min(len(L),i+2)))
last=None
for i in sorted(show):
    if last is not None and i!=last+1: print("   ...")
    last=i; v=S.get(L[i][0],0); print("%6s  %x  %s"%("%.1f%%"%(100*v/t) if v else "",L[i][0],L[i][1][:110]))
