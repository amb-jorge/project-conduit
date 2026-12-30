import re,difflib,collections,sys
FN=re.compile(r"^void (func_[0-9A-Fa-z_]+)\(ppu_context\* ctx\) \{\n(.*?)^\}",re.M|re.S)
R1=re.compile(r"ctx->(gpr|fpr|cr|xer)(\[\d+\])? = rc_\w+( & 0x[0-9A-F]+u)?;"); R2=re.compile(r"rc_\w+ = ctx->(gpr|fpr|cr|xer)(\[\d+\])?;"); R3=re.compile(r"_mm_store_si128\(\(__m128i\*\)&ctx->vr\[\d+\], rc_v\d+\);"); R4=re.compile(r"rc_v\d+ = _mm_load_si128\(\(const __m128i\*\)&ctx->vr\[\d+\]\);"); R5=re.compile(r"[{}; ]+")
SK=re.compile(r"(uint64_t|uint32_t|double|__m128i) (rc_|_cs_)|RC_RL|rc_g\d+ = _cs_|ctx->gpr\[\d+\] = _cs_"); LOCS=re.compile(r"\brc_([gfv]\d+|cr|xer)\b")
def nl(m): x=m[1]; return "ctx->"+(x if x in("cr","xer") else {"g":"gpr","f":"fpr","v":"vr"}[x[0]]+"["+x[1:]+"]")
def norm(b):
    o=[]
    for l in b.split("\n"):
        l=re.sub(r"/\*.*?\*/","",l); l=R4.sub("",R3.sub("",R2.sub("",R1.sub("",l)))); l=R5.sub(" ",l).strip()
        if l and not SK.match(l): o.append(LOCS.sub(nl,l.replace("RC_RL","").strip()))
    return o
C=collections.Counter(); ex={}; nd=0
for i in range(5):
    a=dict(FN.findall(open("old/ppu_recomp_00%d.cpp"%i,encoding="latin-1").read())); b=dict(FN.findall(open("out2/ppu_recomp_00%d.cpp"%i,encoding="latin-1").read()))
    for f in a:
        if f not in b: print("missing",f); continue
        x,y=norm(a[f]),norm(b[f])
        if x==y: continue
        nd+=1; sm=difflib.SequenceMatcher(None,x,y,autojunk=False) if len(x)<3000 else None
        if sm: ops=[(t,x[i1:i2],y[j1:j2]) for t,i1,i2,j1,j2 in sm.get_opcodes() if t!="equal"]
        else:
            cx,cy=collections.Counter(x),collections.Counter(y); ops=[("delete",list((cx-cy).elements()),[]),("insert",[],list((cy-cx).elements()))]
        for t,p,q in ops:
            for s,ls in (("-",p),("+",q)):
                for l in ls:
                    k=s+re.sub(r"0x[0-9A-Fa-f]+","N",re.sub(r"\[(1[4-9]|2\d|3[01])\]","[NV]",l))[:130]; C[k]+=1; ex.setdefault(k,(f,l[:150]))
print(nd,"functions differ")
for k,n in C.most_common(70): print(n,k,"| e.g.",ex[k][0])
