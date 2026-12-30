r"""Where are the threads of the running bench game? stacks.py [group,...]  (groups of eco.py; default rf,fifo,main)  Return addresses found
on each thread's stack, innermost first (no unwinding: some are stale). For a game that hangs. Needs the .map (BUILD=build-vr)."""
import bisect, ctypes as C, os, re, sys
from ctypes import wintypes as W
want = (sys.argv[1:] or ["rf,fifo,main"])[0].split(","); sys.argv = ["x"]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import eco
k = eco.k; pid = eco.pid; ph = W.HANDLE(k.OpenProcess(0x0410, False, pid)); ps = C.WinDLL("psapi")
class MI(C.Structure): _fields_ = [("base", C.c_void_p), ("size", W.DWORD), ("ep", C.c_void_p)]
ps.EnumProcessModulesEx.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.c_void_p, W.DWORD]; mods = (C.c_void_p * 2048)(); n = W.DWORD(); ps.EnumProcessModulesEx(ph, mods, C.sizeof(mods), C.byref(n), 3); M = []
for m in mods[:n.value // 8]:
    i = MI(); ps.GetModuleInformation(ph, C.c_void_p(m), C.byref(i), C.sizeof(i)); nm = C.create_unicode_buffer(260); ps.GetModuleBaseNameW(ph, C.c_void_p(m), nm, 260); M.append((i.base, i.size, nm.value))
M.sort(); S = []
for l in open(os.path.join(eco.R, "reborn", "infamous-recomp", os.environ.get("BUILD", "build-vr"), "inFamousRecomp.map"), errors="replace"):
    f = l.split()
    if len(f) >= 3 and re.fullmatch(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{8}", f[0]) and len(f[2]) == 16: S.append((int(f[2], 16) - 0x140000000, f[1]))
S.sort(); A = [a for a, _ in S]
def name(a):
    i = bisect.bisect_right(M, (a, 1 << 60, "")) - 1
    if i < 0 or a >= M[i][0] + M[i][1]: return None
    return S[bisect.bisect_right(A, a - M[i][0]) - 1][1][:52] if M[i][2].lower().startswith("infamousrecomp") else "%s+%X" % (M[i][2], a - M[i][0])
rd = k.ReadProcessMemory; rd.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]; k.OpenThread.restype = W.HANDLE
for t, nm in eco.threads([{"main": "?v242b_entry@@YAXPEAX@Z"}.get(x, x) for x in want] + ["v242b_entry"]).items():
    h = W.HANDLE(k.OpenThread(0x004A, False, t)); b = C.create_string_buffer(1264); a = (C.addressof(b) + 15) & ~15; C.c_uint32.from_address(a + 0x30).value = 0x10001F
    k.SuspendThread(h); k.GetThreadContext(h, C.c_void_p(a)); rsp = C.c_uint64.from_address(a + 0x98).value; st = C.create_string_buffer(32768); g = C.c_size_t()
    rd(ph, C.c_void_p(rsp), st, 32768, C.byref(g)); k.ResumeThread(h); out = [name(C.c_uint64.from_address(a + 0xF8).value)]
    for o in range(0, g.value - 7, 8):
        x = name(int.from_bytes(st.raw[o:o + 8], "little"))
        if x and x != out[-1]: out.append(x)
    print(nm, t, "\n    " + "\n    ".join(out[:34]))
