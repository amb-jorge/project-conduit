r"""A made-up controller that Windows and the game take for a real one, through the ViGEmBus driver DS4Windows installs:
    p = Pad("ds4" | "x360"); p.put(("x",), lx=.5); p.tap("opt"); p.ev = rumble and light bar the game sent back; p.close()
Needs that driver and ViGEmClient.dll in build\\ (or VIGEM_DLL=<path>); DS4Windows carries it inside Nefarius.ViGEm.Client.dll as
the resource costura64.vigemclient.dll. The game has to read controllers: drive.ps1 start -Extra "PAD_FILE=-"."""
import ctypes as C,time,os
V=C.CDLL(os.environ.get('VIGEM_DLL') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','build','vigemclient.dll')); P=C.c_void_p
for n in ('vigem_alloc','vigem_target_ds4_alloc','vigem_target_x360_alloc'): getattr(V,n).restype=P
class R(C.Structure): _fields_=[('lx',C.c_ubyte),('ly',C.c_ubyte),('rx',C.c_ubyte),('ry',C.c_ubyte),('b',C.c_ushort),('s',C.c_ubyte),('l2',C.c_ubyte),('r2',C.c_ubyte)]
class X(C.Structure): _fields_=[('b',C.c_ushort),('l2',C.c_ubyte),('r2',C.c_ubyte),('lx',C.c_short),('ly',C.c_short),('rx',C.c_short),('ry',C.c_short)]
CB4=C.CFUNCTYPE(None,P,P,C.c_ubyte,C.c_ubyte,C.POINTER(C.c_ubyte*3),P); CB3=C.CFUNCTYPE(None,P,P,C.c_ubyte,C.c_ubyte,C.c_ubyte,P)
D={'sq':16,'x':32,'o':64,'tri':128,'l1':256,'r1':512,'l2':1024,'r2':2048,'share':4096,'opt':8192,'l3':16384,'r3':32768}
XB={'x':0x1000,'o':0x2000,'sq':0x4000,'tri':0x8000,'l1':0x100,'r1':0x200,'share':0x20,'opt':0x10,'l3':0x40,'r3':0x80}
class Pad:
    def __init__(s,kind):
        s.k=kind; s.ev=[]; s.c=P(V.vigem_alloc()); e=V.vigem_connect(s.c)&0xffffffff; assert e==0x20000000,hex(e)
        s.t=P(V.vigem_target_ds4_alloc() if kind=='ds4' else V.vigem_target_x360_alloc()); e=V.vigem_target_add(s.c,s.t)&0xffffffff; assert e==0x20000000,hex(e)
        if kind=='ds4': s.cb=CB4(lambda c,t,a,b,col,u: s.ev.append((time.time(),a,b,int.from_bytes(bytes(col.contents),'big')))); V.vigem_target_ds4_register_notification(s.c,s.t,s.cb,None)
        else: s.cb=CB3(lambda c,t,a,b,led,u: s.ev.append((time.time(),a,b,led))); V.vigem_target_x360_register_notification(s.c,s.t,s.cb,None)
        time.sleep(.5); s.put()
    def put(s,b=(),lx=0,ly=0,rx=0,ry=0,l2=0,r2=0,dp=8,touch=0):   # sticks -1..1, y up
        if s.k=='ds4':
            f=lambda v:max(0,min(255,int(128+127*v))); w=dp
            for q in b: w|=D[q]
            if l2: w|=1024
            if r2: w|=2048
            V.vigem_target_ds4_update(s.c,s.t,R(f(lx),f(-ly),f(rx),f(-ry),w,2 if touch else 0,int(255*l2),int(255*r2)))
        else:
            f=lambda v:max(-32768,min(32767,int(32767*v))); w=0
            for q in b: w|=XB[q]
            w|={0:1,2:8,4:2,6:4}.get(dp,0)
            V.vigem_target_x360_update(s.c,s.t,X(w,int(255*l2),int(255*r2),f(lx),f(ly),f(rx),f(ry)))
    def tap(s,*b,t=.12,after=.4,**k): s.put(b,**k); time.sleep(t); s.put(); time.sleep(after)
    def close(s): V.vigem_target_remove(s.c,s.t); V.vigem_disconnect(s.c)
