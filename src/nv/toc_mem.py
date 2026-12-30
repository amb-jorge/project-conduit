r"""toc_mem.py <EBOOT.elf> : is the table of addresses (TOC and the small tables of the object files it points to) in the running game still what the file holds? Prints the words that differ."""
import ctypes as C, struct, sys, re
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from ctypes import wintypes as W
E=open(sys.argv[1],"rb").read(); ph=struct.unpack_from(">Q",E,32)[0]; n=struct.unpack_from(">H",E,56)[0]; seg=[]
for i in range(n):
    t,fl,off,va,pa,fs,ms,al=struct.unpack_from(">IIQQQQQQ",E,ph+56*i)
    if t==1: seg.append((va,off,fs,ms))
print("segments",[tuple(hex(x) for x in s) for s in seg])
def elf(a,k):
    for va,off,fs,ms in seg:
        if va<=a and a+k<=va+fs: return E[off+a-va:off+a-va+k]
k=C.WinDLL("kernel32"); k.OpenProcess.restype=W.HANDLE; k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p]
pid=int(open(ROOT + r"\build\drive.pid",encoding="utf-8-sig").read()); h=W.HANDLE(k.OpenProcess(0x0410,False,pid))
def mem(a,n): b=C.create_string_buffer(n); assert k.ReadProcessMemory(h,C.c_void_p(0x7FFF0000+a),b,n,None),hex(a); return b.raw
for lo,hi in ((0x783FC0,0x785EC4),(0x75FDF8,0x771B40),(0x720868,0x75FAF0),(0x771B40,0x783FC0)):
    a=elf(lo,hi-lo); 
    if a is None: hi=max(va+fs for va,off,fs,ms in seg if va<=lo<va+fs); a=elf(lo,hi-lo)
    m=mem(lo,hi-lo); d=[i for i in range(0,hi-lo,4) if a[i:i+4]!=m[i:i+4]]; print("%X-%X: %d words, %d differ"%(lo,hi,(hi-lo)//4,len(d)),[hex(lo+i) for i in d[:12]],hex(lo+d[-1]) if d else "")
