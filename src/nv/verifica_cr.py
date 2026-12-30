# as verifica.py, for the eight fields of the condition register: L = the local holds the field, S = its place in ctx does
import json,re,sys,collections,os
import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","reborn","ps3recomp","tools")); import ppu_abi as A
j=json.load(open(sys.argv[1])); h=lambda v:tuple(int(x,16) for x in v); ABI={f:h(v) for f,v in j["f"].items()}; IND=h(j["indirect"]); RT=h(j["runtime"]); SITES={f:[int(x,16) for x in v.split()] for f,v in j["sites"].items()}
F=lambda m:m>>96&0xFF; NVF=0b00111000
CALL=re.compile(r"\b(func_[0-9A-Fa-f]{8}\w*|ps3_indirect_call|lv2_syscall|ps3_hle_call|ps3_taskwait_\w+|infamous_\w+|car_v233_\w+)\([^;()]*\);")
PART=re.compile(r"rc_cr = \(rc_cr & 0x([0-9A-F]+)u\) \| \(ctx->cr & 0x[0-9A-F]+u\);|rc_cr = ctx->cr;|ctx->cr = rc_cr(?: & 0x([0-9A-F]+)u)?;|"+CALL.pattern+r"|g_trampoline_fn = \(void\(\*\)\(void\*\)\)(func_\w+);|\breturn;|\bgoto (loc_\w+);")
COND=re.compile(r"^\s*(?:loc_\w+:)?\s*(?:ctx->lr = 0x[0-9A-F]+;\s*)?(?:if|switch|for|while)\b"); C=collections.Counter(); ex={}
def check(f,B,rl):
    P,U,O=ABI[f]; lab={}; prog=[]
    for i,l in enumerate(B):
        m=re.match(r"\s*(loc_\w+):",l)
        if m: lab[m[1]]=i
        s=re.sub(r"\bRC_RL\b",lambda m:rl,re.sub(r"/\*.*?\*/","",l)); ev=[]; p=0
        if re.match(r"    uint32_t rc_cr = 0;",s): prog.append(([],False,False)); continue
        for m in PART.finditer(s):
            pre=s[p:m.start()]; p=m.end()
            if "rc_cr" in pre: ev.append(("c",)+A.flags(pre.replace("rc_xer","0"),"rc_cr","ctx->xer"))
            t=m[0]
            if t.startswith("rc_cr = ("): q=int(m[1],16); ev.append(("mix",sum(1<<k for k in range(8) if q>>4*k&15)))
            elif t.startswith("rc_cr ="): ev.append(("ld",))
            elif t.startswith("ctx->cr"): q=int(m[2],16) if m[2] else 0xFFFFFFFF; ev.append(("st",sum(1<<k for k in range(8) if q>>4*k&15)))
            elif t.startswith("return"): ev.append(("ret",))
            elif t.startswith("goto"): ev.append(("goto",m[5]))
            elif t.startswith("g_tramp"): ev.append(("tail",m[4]))
            else: ev.append(("call",m[3]))
        if "rc_cr" in s[p:]: ev.append(("c",)+A.flags(s[p:].replace("rc_xer","0"),"rc_cr","ctx->xer"))
        prog.append((ev,bool(COND.match(s)),"switch" in s))
    n=len(B); w=F(U|O); st={0:(~w&255,255)}; W=[0]; V={}
    def meet(t,a,b):
        if t>=n: return
        if t in st:
            c,d=st[t]
            if (c&a,d&b)==(c,d): return
            st[t]=(c&a,d&b)
        else: st[t]=(a,b)
        W.append(t)
    def run(i,rep):
        a,b=st[i]; ev,cond,sw=prog[i]; a0,b0=a,b; tail=[]; done=False
        for x in ev:
            k=x[0]
            if k=="ld": a=b
            elif k=="mix": a=a&x[1]|b&~x[1]
            elif k=="st": b=x[1]&a      # what is left out is 0
            elif k=="c":
                rd,wr=F(x[1]),F(x[2])
                if rd&~a&NVF and rep: V[(i,"reads",rd&~a&NVF)]=1
                a|=wr; b&=~F(x[3])
            elif k=="call":
                m=x[1]
                if m.startswith("ps3_taskwait"): continue
                if m.startswith(("infamous","car_")): p,u=NVF,255
                elif m=="ps3_indirect_call": p,u=F(IND[0]),F(IND[1])
                else: p,u=F(ABI.get(m,RT)[0])|NVF,F(ABI.get(m,RT)[1])
                if u&NVF&~b and rep: V[(i,"calls "+m,u&NVF&~b)]=1
                q=F(ABI[m][2]) if m in ABI else 0      # what it was told its callers read there it leaves there
                a&=p; b=(~p|q)&255 if m.startswith(("func_","ps3_ind")) else b if m.startswith(("inf","car")) else b|~p&255
            elif k=="tail": tail.append(x[1])
            elif k=="goto":
                if not rep and x[1] in lab: meet(lab[x[1]],a,b)
                if not cond: done=True
            elif k=="ret":
                w=F(O)
                for t in tail: w|=F(ABI.get(t,RT)[1])
                if w&NVF&~b and rep: V[(i,"returns",w&NVF&~b)]=1
                if not cond: done=True
        if sw: done=True
        if rep or done: return
        if cond and any(x[0] in("goto","ret") for x in ev): meet(i+1,a0,b0)
        elif cond: meet(i+1,a&a0,b&b0)
        else: meet(i+1,a,b)
    while W: run(W.pop(),False)
    for i in sorted(st): run(i,True)
    return V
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
            if any(re.match(r"    uint32_t rc_cr",x) for x in B[:75]):
                nf+=1
                for (i,w,m),_ in check(name,B,rl).items(): k=re.sub(r"func_\w+","F",w); C[k]+=1; ex.setdefault(k,[]).append((name,"cr"+",".join(str(7-q) for q in range(8) if m>>q&1),B[i].strip()[:170]))
            name=None; rl=""; continue
        B.append(l.rstrip("\n"))
print(nf,"functions with a cached cr;",sum(C.values()),"complaints")
for k,n in C.most_common(12): print(n,k); [print("     ",*e) for e in ex[k][:int(os.environ.get("EX","8"))]]
