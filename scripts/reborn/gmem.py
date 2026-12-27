r"""Search the guest memory of a running bench game from outside: gmem.py find <x> <y> [<z>] | gmem.py read <hexaddr> [words]
find lists big-endian float pairs (x, y) next to each other (stride 4) or one matrix row apart (stride 16)."""
import ctypes as C, os, re, sys
import numpy as np
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build")
k = C.WinDLL("kernel32", use_last_error=True); k.OpenProcess.restype = C.c_void_p
pid = int(open(os.path.join(B, "drive.pid"), encoding="utf-8-sig").read()); h = C.c_void_p(k.OpenProcess(0x438, False, pid))
class MBI(C.Structure): _fields_ = [("base", C.c_uint64), ("ab", C.c_uint64), ("ap", C.c_uint32), ("part", C.c_uint32), ("size", C.c_uint64), ("state", C.c_uint32), ("prot", C.c_uint32), ("type", C.c_uint32), ("pad", C.c_uint32)]
k.VirtualQueryEx.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t]
k.ReadProcessMemory.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
def read(a, n):
    b = (C.c_char * n)(); g = C.c_size_t(); return bytes(b[:g.value]) if k.ReadProcessMemory(h, C.c_void_p(a), b, n, C.byref(g)) or g.value else b""
def base():   # the allocation that holds the EBOOT: guest 0x00010000 starts with its ELF header
    a, seen = 0, set()
    while a < 1 << 47:
        m = MBI()
        if not k.VirtualQueryEx(h, C.c_void_p(a), C.byref(m), C.sizeof(m)): break
        for b in (m.ab, m.base):
            if m.state and b and b not in seen:
                seen.add(b)
                if read(b + 0x10000, 4) == b"\x7fELF": return b
        a = m.base + m.size
    sys.exit("guest memory not found")
VM = base()
def regions():
    a = VM
    while a < VM + 0xF0000000:
        m = MBI()
        if not k.VirtualQueryEx(h, C.c_void_p(a), C.byref(m), C.sizeof(m)): break
        e = min(m.base + m.size, VM + 0xF0000000)
        if m.state == 0x1000 and m.prot & 0x66 and not m.prot & 0x100: yield a - VM, e - a
        a = e
if sys.argv[1] == "read":
    a = int(sys.argv[2], 16); n = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    w = np.frombuffer(read(VM + a, 4 * n), ">u4"); f = w.astype(">u4").view(">f4")
    for i in range(0, len(w), 4): print(f"{a + 4*i:08X}: " + " ".join(f"{x:08X}" for x in w[i:i+4]) + "   " + " ".join(f"{x:.6g}" for x in f[i:i+4]))
elif sys.argv[1] == "tp":   # tp <x> <y> <z> [seconds]: every copy of Cole's position moved by the same amount, held for a moment
    import struct, time
    k.WriteProcessMemory.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
    x0, y0, z0 = struct.unpack(">3f", read(VM + 0x915430, 12)); t = [float(v) for v in sys.argv[2:5]]; T = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
    L = []
    for a, n in regions():
        if a >= 0xC0000000: continue
        for off in range(0, n, 1 << 26):
            d = read(VM + a + off, min(n - off, 1 << 26)); f = np.frombuffer(d[:len(d) // 4 * 4], ">f4").astype("f4")
            if len(f) < 4: continue
            for i in np.nonzero((np.abs(f[:-2] - x0) < 5) & (np.abs(f[1:-1] - y0) < 5) & (np.abs(f[2:] - z0) < 250))[0]:
                L.append((a + off + 4 * int(i), float(f[i]) - x0, float(f[i+1]) - y0, float(f[i+2]) - z0))
    print(f"Cole at {x0:.0f} {y0:.0f} {z0:.0f}: {len(L)} copies " + " ".join(f"{a:X}({dz:.0f})" for a, _, _, dz in L))
    te = time.time() + T; L.append((0x915430, 0, 0, 0))
    while time.time() < te:
        for a, dx, dy, dz in L: b = struct.pack(">3f", t[0] + dx, t[1] + dy, t[2] + dz); k.WriteProcessMemory(h, C.c_void_p(VM + a), b, 12, None)
    time.sleep(0.5); print("now", *(f"{v:.0f}" for v in struct.unpack(">3f", read(VM + 0x915430, 12))))
else:
    x, y = float(sys.argv[2]), float(sys.argv[3]); eps = 3.0
    for scale in (1.0, 0.01, 0.1):
        for a, n in regions():
            off = 0
            while off < n:
                c = min(n - off, 1 << 26); d = read(VM + a + off, c); c4 = len(d) // 4 * 4
                if c4:
                    f = np.frombuffer(d[:c4], ">f4").astype("f4"); ex = np.abs(f - x * scale) <= eps * scale; ey = np.abs(f - y * scale) <= eps * scale
                    for st in (1, 4):
                        for i in np.nonzero(ex[:-st] & ey[st:])[0] if len(f) > st else []:
                            z = f[i + 2 * st] if i + 2 * st < len(f) else float("nan"); print(f"scale {scale} stride {4*st:2d} {a + off + 4*int(i):08X}  z {z:.3f}")
                off += c
