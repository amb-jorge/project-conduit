r"""Controllers from end to end on the running bench game (drive.ps1 start -SaveSrc work/savedata -Extra "PAD_FILE=-"): padtest.py [seconds to
wait for the world, default 36]. A DualShock 4 by USB: walk, jump, aim, shoot, pause, touchpad = map; then unplugged and plugged in again, then
an Xbox 360 one instead, all without a restart. Prints how far Cole moved and what came back (rumble, light); pictures in build\\pad_*.png."""
import ctypes, os, struct, subprocess, sys, time
from ctypes import wintypes as W
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from vpad import Pad
R = os.path.abspath(os.path.join(H, "..", "..")); tag = "pad"; wait = float(sys.argv[1]) if len(sys.argv) > 1 else 36
p = Pad("ds4"); time.sleep(wait)
u=ctypes.windll.user32; g=ctypes.windll.gdi32; u.SetProcessDPIAware()
pid=int(open(R+r'\build\drive.pid',encoding='utf-8-sig').read()); hw=[]
@ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
def cb(h,l):
    p=W.DWORD(); u.GetWindowThreadProcessId(h,ctypes.byref(p))
    if p.value==pid and u.IsWindowVisible(h): hw.append(h)
    return True
u.EnumWindows(cb,0)
def shot(n):
    r=W.RECT(); h=max(hw,key=lambda x:(u.GetClientRect(x,ctypes.byref(r)),r.right*r.bottom)[1]); u.GetWindowRect(h,ctypes.byref(r)); w,hh=r.right-r.left,r.bottom-r.top
    u.GetWindowDC.restype=ctypes.c_void_p; g.CreateCompatibleDC.restype=ctypes.c_void_p; g.CreateCompatibleBitmap.restype=ctypes.c_void_p
    dc=ctypes.c_void_p(u.GetWindowDC(h)); m=ctypes.c_void_p(g.CreateCompatibleDC(dc)); b=ctypes.c_void_p(g.CreateCompatibleBitmap(dc,w,hh)); g.SelectObject(m,b); u.PrintWindow(h,m,2)
    class BI(ctypes.Structure): _fields_=[('s',W.DWORD),('w',W.LONG),('h',W.LONG),('p',W.WORD),('bc',W.WORD),('c',W.DWORD),('si',W.DWORD),('x',W.LONG),('y',W.LONG),('u',W.DWORD),('i',W.DWORD)]
    bi=BI(40,w,-hh,1,32,0); buf=ctypes.create_string_buffer(w*hh*4); g.GetDIBits(m,b,0,hh,buf,ctypes.byref(bi),0)
    Image.frombuffer('RGB',(w,hh),buf,'raw','BGRX',0,1).save(R+rf'\build\{tag}_{n}.png'); print(n,w,hh,flush=True)

src = open(os.path.join(H, "gmem.py")).read().replace("__file__", repr(os.path.join(H, "gmem.py"))); sys.argv = ["x", "none"]; exec(src[:src.index('if sys.argv[1] == "read"')])
pos = lambda: struct.unpack(">3f", read(VM + 0x915430, 12)); side = [1]
def go(q, n):
    side[0] = -side[0]; a = pos(); q.put(ly=side[0]); time.sleep(1); q.put(); time.sleep(.3); b = pos(); print("%-32s moved %5.0f cm" % (n, ((a[0]-b[0])**2 + (a[1]-b[1])**2)**.5), flush=True)
go(p, "DualShock 4"); a = pos(); p.put(("x",)); time.sleep(.35); print("jump %+.0f cm" % (pos()[2] - a[2])); p.put(); time.sleep(1.2)
p.put(("l1",)); time.sleep(.8); p.put(("l1", "r1")); time.sleep(.2); shot("shoot"); p.put(); time.sleep(.8); p.tap("opt", after=1.6); shot("pause"); p.tap("o", after=1.2); p.tap(touch=1, after=2); shot("map"); p.tap("o", after=1.2)
print("came back:", sorted({(x[1], x[2], "%06X" % x[3]) for x in p.ev})[:12]); p.close(); time.sleep(3)
p = Pad("ds4"); time.sleep(3); go(p, "unplugged, plugged in again"); p.close(); time.sleep(2); p = Pad("x360"); time.sleep(3); go(p, "an Xbox 360 one instead"); p.tap("share", after=2); shot("map_xbox"); p.tap("o"); p.close()
