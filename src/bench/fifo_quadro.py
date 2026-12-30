r"""fifo_quadro.py [frames]: reads the command list of the running bench game from outside and says which packets a frame is made of (PROF_BUILD=build-p5). Reads only."""
import os,sys,struct,collections,time
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"abmem.py")).read().split("def snap()")[0].split("\n"); FR=int(sys.argv[1]) if len(sys.argv)>1 else 3; sys.argv=["x","x"]
exec("\n".join(src)); INJ=0x03000000
for q in (0x03000000,): pass
def rdb(a,n): b=(C.c_char*n)(); return b.raw if k.ReadProcessMemory(h,a,b,n,None) else None
vm=rd(addr("vm_base"),C.c_ulonglong); tab=struct.unpack("<65536H",rdb(addr("s_ea_address_table"),131072))
g=lambda ea: struct.unpack(">I",rdb(vm+ea,4))[0]
pass
hd=""
INJ=rd(addr("ppu_hle_inject_base"),C.c_uint32)
put=lambda: g(INJ+0x2000)
P=[put()]; t0=time.time()
while len(P)<FR+1 and time.time()-t0<3:
    p=put()
    if p!=P[-1]: P.append(p)
print("puts",[hex(x) for x in P]); pages={}
def w(io):
    pg=io>>20
    if pg not in pages:
        e=tab[pg]; pages[pg]=rdb(vm+(e<<20),1<<20) if e!=0xFFFF else None
    return struct.unpack_from(">I",pages[pg],io&0xFFFFF)[0] if pages[pg] else None
H=collections.Counter(); N=collections.Counter(); J=0
for a,b in zip(P,P[1:]):
    o=a; ret=0
    for _ in range(600000):
        if o==b: break
        x=w(o)
        if x is None: print("no page",hex(o)); break
        if x>>29==1: o=x&0x1FFFFFFC; J+=1; continue
        if x&3==2: ret=o+4; o=x&0x1FFFFFFC; J+=1; continue
        if x==0x20000: o=ret; J+=1; continue
        t=x>>29
        if t in(0,2): c=(x>>18)&0x7FF; key=(t,(x>>13)&7,x&0x1FFC,c); H[key]+=1; N[key]+=c; o+=4+4*c
        else: H[("?",x>>16,0,0)]+=1; o+=4
F=len(P)-1; tot=sum(H.values()); print("per frame: %d packets, %d words, %d jumps"%(tot/F,sum(N.values())/F,J/F))
for kk,v in H.most_common(60): print("%6.0f x %s sub %s method %04X count %d  (%.1f %%)"%(v/F,kk[0],kk[1],kk[2],kk[3],100*v/tot))
