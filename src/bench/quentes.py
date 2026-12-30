r"""quentes.py <raw.json of rawsamp.py> [lines] [functions] : samples of one thread by SOURCE LINE of our code (inlined code counted where it was written).
Needs a build made with -DPORT_LINES=ON whose code is the same as the measured one (QUENTES_PDB, default build-ln: build\ferramentas\ln.ps1 makes it)."""
import json,re,subprocess,sys,os,collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
T=r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\x64\bin\llvm-symbolizer.exe"; E=ROOT + r"\reborn\infamous-recomp\%s\inFamousRecomp.exe"%os.environ.get("QUENTES_PDB","build-ln")
d=json.load(open(sys.argv[1])); n=d["n"]; S=[(int(k,16),v[0],v[1]) for k,v in d["rva"].items()]; own=[s for s in S if "+" not in s[2]]; dll=collections.Counter()
for a,v,nm in S:
    if "+" in nm: dll[nm.split("+")[0]]+=v
# the two exes may differ in where functions lie: an address is carried over as function + offset
def smap(b):
    r={}
    for l in open(ROOT + r"\reborn\infamous-recomp\%s\inFamousRecomp.map"%b,errors="replace"):
        f=l.split()
        if len(f)>=3 and re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{8}",f[0]) and re.fullmatch(r"[0-9a-f]{16}",f[2]) and f[0][:4]=="0001": r.setdefault(int(f[2],16)-0x140000000,f[1])
    return r
import bisect
m1=smap(os.environ.get("BUILD","build-p5")); m2={v:k for k,v in smap(os.environ.get("QUENTES_PDB","build-ln")).items()}; A1=sorted(m1)
def carry(a): b=A1[bisect.bisect_right(A1,a)-1]; return m2.get(m1[b],b)+a-b
own=[(carry(a),v,nm) for a,v,nm in own]
p=subprocess.run([T,"-e",E,"--output-style=JSON","--functions=linkage"],input="\n".join(hex(a+0x140000000) for a,_,_ in own),capture_output=True,text=True).stdout
L=collections.Counter(); F=collections.Counter(); C=collections.defaultdict(collections.Counter)
for (a,v,nm),l in zip(own,p.splitlines()):
    s=json.loads(l).get("Symbol") or [{}]; q=s[0]; f=os.path.basename((q.get("FileName") or "?").replace("\\","/")); ln=(q.get("FunctionName") or nm,f,q.get("Line",0)); L[ln]+=v; F[ln[0]]+=v
    # the first caller line in the big back-end file, for lines of headers
    C[ln][" < ".join("%s:%s"%(x.get("FunctionName"),x.get("Line")) for x in s[1:3])]+=v
print(n,"samples; DLLs:","  ".join("%s %.1f %%"%(k,100*v/n) for k,v in dll.most_common(5)))
print("functions as written (inlined ones apart):"); print("  ".join("%s %.1f"%(k,100*v/n) for k,v in F.most_common(int(sys.argv[3]) if len(sys.argv)>3 else 45)))
src={}
def text(f,l):
    if f not in src:
        g=None
        for r,_,fs in os.walk(ROOT + r"\reborn\ps3recomp"):
            if f in fs: g=os.path.join(r,f); break
        rc=os.path.join(os.path.dirname(E),"recompiled_rc",f); g=g or (rc if os.path.exists(rc) else os.path.join(ROOT + r"\reborn\infamous-recomp",f)); src[f]=open(g,encoding="utf-8",errors="replace").read().split("\n") if os.path.exists(g) else []
    return src[f][l-1].strip() if 0<l<=len(src[f]) else ""
for (fn,f,l),v in L.most_common(int(sys.argv[2]) if len(sys.argv)>2 else 60):
    print("%5.2f %% %s:%d %s | %s | %s"%(100*v/n,f[:22],l,fn[:24],text(f,l)[:150],C[(fn,f,l)].most_common(1)[0][0][:70]))
