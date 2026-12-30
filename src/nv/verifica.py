r"""verifica.py <abi json> <generated .cpp> ... : checks the register-cached text on its own terms. For every register two facts are followed along all paths: is the local the register's value now, is its place in ctx.
A read of the local needs the first; a call needs the second for what the callee reads; a return for what the callers read. After a call: what the callee keeps stays in the local, but the place in ctx may hold rubbish
(non-volatile registers with --nv-local); what it does not keep is new and only in ctx."""
import json,re,sys,collections
import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","reborn","ps3recomp","tools")); import ppu_abi as A
j=json.load(open(sys.argv[1])); NVR=int(j.get("nv","0"),16); h=lambda v:tuple(int(x,16) for x in v); ABI={f:h(v) for f,v in j["f"].items()}; IND=h(j["indirect"]); RT=h(j["runtime"]); ALL=A.ALL
def bid(k,n): return int(n)+{"gpr":0,"fpr":32,"vr":64,"g":0,"f":32,"v":64}[k]
CRB,XRB=96,97     # cr and xer as one register each here
def conv(m): return m&((1<<96)-1) | (1<<CRB if m>>96&0xFF else 0) | (1<<XRB if m>>104&3 else 0)
TOK=re.compile(r"ctx->(?P<sk>gpr|fpr)\[(?P<sn>\d+)\] = rc_[gf](?P=sn);|(?P<scr>ctx->(?:cr|xer) = rc_(?P<scn>cr|xer)[^;]*;)|_mm_store_si128\(\(__m128i\*\)&ctx->vr\[(?P<sv>\d+)\], rc_v(?P=sv)\);"
 r"|rc_(?P<lk>[gf])(?P<ln>\d+) = ctx->(?:gpr|fpr)\[(?P=ln)\];|rc_(?P<lcr>cr|xer) = ctx->(?P=lcr);|rc_v(?P<lv>\d+) = _mm_load_si128\(\(const __m128i\*\)&ctx->vr\[(?P=lv)\]\);"
 r"|(?P<call>\b(?:func_[0-9A-Fa-f]{8}\w*|ps3_indirect_call|lv2_syscall)\(ctx\);|\bps3_hle_call\([^;()]*\bctx\);|\bps3_taskwait_\w+\(\);|(?:\bhk_[id] = )?\b(?:infamous|car_v233)_\w+\(ctx\);)"
 r"|g_trampoline_fn = \(void\(\*\)\(void\*\)\)(?P<tail>func_\w+);|(?P<ret>\breturn;)|\bgoto (?P<go>loc_\w+);|(?P<rl>\bRC_RL\b)|\brc_(?P<rk>[gfv])(?P<rn>\d+)\b|\brc_(?P<rc>cr|xer)\b"
 r"|ctx->(?P<uk>gpr|fpr|vr)\[(?P<un>\d+)\]|ctx->(?P<uc>cr|xer)\b")
WA=re.compile(r"\s*=(?!=)"); WAC=re.compile(r"\s*(?:[-+*/%&|^]|<<|>>)=|\s*(?:\+\+|--)"); COND=re.compile(r"^\s*(?:loc_\w+:)?\s*(?:ctx->lr = 0x[0-9A-F]+;\s*)?(?:if|switch|for|while)\b")
bad=collections.Counter(); ex={}
def nm(b): return "cr" if b==CRB else "xer" if b==XRB else "gfv"[b//32]+str(b%32)
def check(f,body,rl,report=True):
    P,U,O=ABI[f]; L=body; lab={}
    for i,l in enumerate(L):
        m=re.match(r"\s*(loc_\w+):",l)
        if m: lab[m[1]]=i
    prog=[]
    for l in L:
        s=re.sub(r"/\*.*?\*/","",l); s=re.sub(r"\bRC_RL\b",lambda m:rl,s); e=[]
        # reads of a statement happen before its write: order by statements
        dm=re.match(r'    (?:uint64_t|uint32_t|double|__m128i) (rc_\w+) = (0|_mm_setzero_si128\(\));',s)
        if dm: prog.append(([],False,False)); continue
        for m in TOK.finditer(s):
            d=m.groupdict()
            if d["sn"]: e.append(("st",bid(d["sk"],d["sn"])))
            elif d["scr"]: e.append(("st",CRB if d["scn"]=="cr" else XRB))
            elif d["sv"]: e.append(("st",bid("vr",d["sv"])))
            elif d["ln"]: e.append(("ld",bid(d["lk"],d["ln"])))
            elif d["lcr"]: e.append(("ld",CRB if d["lcr"]=="cr" else XRB))
            elif d["lv"]: e.append(("ld",bid("vr",d["lv"])))
            elif d["call"]: e.append(("call",d["call"]))
            elif d["tail"]: e.append(("tail",d["tail"]))
            elif d["ret"]: e.append(("ret",))
            elif d["go"]: e.append(("goto",d["go"]))
            elif d["rn"] or d["rc"]:
                b=bid(d["rk"],d["rn"]) if d["rn"] else CRB if d["rc"]=="cr" else XRB; pre=s[max(0,m.start()-1):m.start()]
                if pre=="&": e.append(("amp",b,m.start()))
                elif WA.match(s,m.end()): e.append(("w",b,m.start()))
                else: e.append(("r",b,m.start()))
            elif d["un"]: e.append(("slot",bid(d["uk"],d["un"]),bool(WA.match(s,m.end()))))
        # a write takes effect behind the reads of its own statement
        o=[]; hold=[]
        for x in e:
            if x[0]=="w": hold.append(x); continue
            if x[0]=="r" or x[0]=="amp": o.append(x); continue
            o+=hold; hold=[]; o.append(x)
        o+=hold; prog.append((o,bool(COND.match(s)),"switch" in s))
    n=len(L); want=conv((U|O)); full=(1<<98)-1
    st={0:(~want&full,full)}; W=[0]; viol={}
    def meet(t,a,b):
        if t>=n: return
        if t in st:
            c,d=st[t]; x,y=c&a,d&b
            if (x,y)==(c,d): return
            st[t]=(x,y)
        else: st[t]=(a,b)
        W.append(t)
    def run(i,rep):
        a,b=st[i]; ev,cond,sw=prog[i]; a0,b0=a,b; tail=[]; done=False; nx=[]
        for x in ev:
            k=x[0]
            if k=="st":
                if a>>x[1]&1: b|=1<<x[1]
                else: b&=~(1<<x[1]); rep and viol.setdefault((i,x[1],"stores a stale local"),1)
            elif k=="ld":
                if b>>x[1]&1: a|=1<<x[1]
                else: a&=~(1<<x[1])
            elif k=="r":
                if not a>>x[1]&1: rep and viol.setdefault((i,x[1],"reads a stale local"),1)
            elif k in("w","amp"): a|=1<<x[1]; b&=~(1<<x[1])
            elif k=="slot":      # the register itself, not cached
                if x[2]: b|=1<<x[1]; a&=~(1<<x[1]) 
                elif not b>>x[1]&1 and NVR>>x[1]&1: rep and viol.setdefault((i,x[1],"reads a stale place"),1)
            elif k=="call":
                c=x[1]; m=re.search(r"(func_[0-9A-Fa-f]{8}\w*|ps3_\w+|lv2_syscall|infamous_\w+|car_v233_\w+)\(",c)[1]
                if m.startswith("ps3_taskwait"): p,u=ALL,1<<30 if "begin" in m else 0; cl=False
                elif m.startswith(("infamous","car_")): p,u=NVR,(1<<31 if m=="infamous_fov" else 1<<26|1<<27|1<<63 if m.startswith("car") else 0); cl=True
                elif m=="ps3_indirect_call": p,u=IND[:2]; cl=True
                else: p,u=ABI.get(m,RT)[:2]; p|=NVR; cl=m.startswith("func_")
                need=conv(u&NVR)&~b&~conv(0) & ((1<<96)-1)
                for r in range(96):
                    if need>>r&1 and rep: viol.setdefault((i,r,"calls %s, which reads it, with a stale place"%m),1)
                nk=conv(ALL&~p); nk&=~(1<<CRB) if not (NVR&~p)>>96&0xFF else ~0
                a&=~nk; b|=nk
                if cl: b&=~(conv(p&NVR)&((1<<97)-1))
            elif k=="tail": tail.append(x[1])
            elif k=="goto": 
                if x[1] in lab: meet(lab[x[1]],a,b) if not rep else None
                if not cond: done=True
            elif k=="ret":
                w=(O&NVR)
                for t in tail: w|=ABI.get(t,RT)[1]&NVR
                need=conv(w)&~b&((1<<96)-1)
                for r in range(96):
                    if need>>r&1 and rep: viol.setdefault((i,r,"returns%s with a stale place"%(" to "+tail[0] if tail else "")),1)
                if not cond: done=True
        if sw: done=True
        if rep: return
        if not done:
            has=any(x[0] in("goto","ret") for x in ev)
            if cond and has: meet(i+1,a0|0,b0|0)
            elif cond: meet(i+1,a&a0,b&b0)
            else: meet(i+1,a,b)
    while W: run(W.pop(),False)
    for i in sorted(st): run(i,True)
    return viol
if __name__=="__main__":
    nf=0
    for fn in sys.argv[2:]:
        rl=""; name=None
        for l in open(fn,encoding="latin-1"):
            if name is None:
                if l.startswith("#define RC_RL"): rl=l[len("#define RC_RL"):].strip(); continue
                m=A.FN.match(l)
                if m and m[1] in ABI: name=m[1]; B=[]
                continue
            if l.startswith("}"):
                if any("rc_" in x for x in B[:3]) or any(re.match(r"    \w+ rc_",x) for x in B[:8]):
                    # the declarations
                    V=check(name,B,rl); nf+=1
                    for (i,r,w),_ in V.items():
                        if r>=96 or not NVR>>r&1: continue
                        k=re.sub(r"func_\w+","F",w); bad[k]+=1; ex.setdefault(k,[]).append((name,nm(r),B[i].strip()[:140]))
                name=None; rl=""; continue
            B.append(l.rstrip("\n"))
    print(nf,"functions checked;",sum(bad.values()),"complaints")
    for k,n in bad.most_common(): print(n,k); [print("     ",*e) for e in ex[k][:int(__import__("os").environ.get("EX","8"))]]
