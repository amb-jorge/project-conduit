r"""Put groups of threads of the running bench game into Windows' efficiency mode (EcoQoS), from outside, to see what it does to the
power: eco.py <group,...> [on|off]   groups: lanes (SPURS lane workers), kern (SPURS kernels), va (vertex workers), all (the process),
or a symbol name of the .map. Needs the .map of the build (BUILD=build-vr)."""
import ctypes as C, os, re, subprocess, sys
from ctypes import wintypes as W
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); k = C.WinDLL("kernel32", use_last_error=True); nt = C.WinDLL("ntdll")
ALIAS = {"lanes": "spurs_lane_worker", "kern": "spurs_kernel_thread", "va": "va_thread", "fifo": "?frame_clock@@YAKPEAX@Z", "rf": "rf_thread_main"}
main = __name__ == "__main__"; groups = sys.argv[1].split(",") if main else []; on = main and (sys.argv[2:] or ["on"])[0] == "on"
class TE(C.Structure): _fields_ = [("size", W.DWORD), ("u", W.DWORD), ("tid", W.DWORD), ("pid", W.DWORD), ("a", W.LONG), ("b", W.LONG), ("f", W.DWORD)]
class ME(C.Structure): _fields_ = [("size", W.DWORD), ("m", W.DWORD), ("pid", W.DWORD), ("g", W.DWORD), ("p", W.DWORD), ("base", C.c_void_p), ("n", W.DWORD), ("h", W.HMODULE), ("name", C.c_char * 256), ("path", C.c_char * 260)]
class PT(C.Structure): _fields_ = [("Version", W.ULONG), ("ControlMask", W.ULONG), ("StateMask", W.ULONG)]
k.CreateToolhelp32Snapshot.restype = W.HANDLE; k.OpenThread.restype = W.HANDLE; k.OpenProcess.restype = W.HANDLE
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process inFamousRecomp | Sort-Object WorkingSet64 -Descending | Select-Object -First 1).Id"], capture_output=True, text=True).stdout.split()[0])
st = PT(1, 1, 1 if on else 0)
if "all" in groups:
    h = W.HANDLE(k.OpenProcess(0x0200, False, pid)); print("process eco:", bool(k.SetProcessInformation(h, 4, C.byref(st), C.sizeof(st))), "" if k.GetLastError() == 0 else C.get_last_error()); groups.remove("all")
def threads(groups):
    """{thread id: symbol} of the game's threads that started in one of the groups"""
    h = W.HANDLE(k.CreateToolhelp32Snapshot(0x8 | 0x10, pid)); m = ME(size=C.sizeof(ME)); assert k.Module32First(h, C.byref(m)); base = m.base; sym = {}; out = {}
    for l in open(os.path.join(R, "reborn", "infamous-recomp", os.environ.get("BUILD", "build-vr"), "inFamousRecomp.map"), errors="replace"):
        f = l.split()
        if len(f) >= 3 and f[1] in [ALIAS.get(g, g) for g in groups] and len(f[2]) == 16: sym[int(f[2], 16) - 0x140000000] = f[1]
    h = W.HANDLE(k.CreateToolhelp32Snapshot(0x4, 0)); t = TE(size=C.sizeof(TE)); r = k.Thread32First(h, C.byref(t))
    while r:
        if t.pid == pid:
            q = W.HANDLE(k.OpenThread(0x0040, False, t.tid)); a = C.c_void_p()
            if nt.NtQueryInformationThread(q, 9, C.byref(a), 8, None) == 0 and a.value and a.value - base in sym: out[t.tid] = sym[a.value - base]
            k.CloseHandle(q)
        r = k.Thread32Next(h, C.byref(t))
    return out
def vars(names):
    """{symbol: function that writes an int into that variable of the running game}"""
    h = W.HANDLE(k.CreateToolhelp32Snapshot(0x8 | 0x10, pid)); m = ME(size=C.sizeof(ME)); assert k.Module32First(h, C.byref(m)); base = m.base; out = {}
    ph = W.HANDLE(k.OpenProcess(0x0438, False, pid)); k.WriteProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
    for l in open(os.path.join(R, "reborn", "infamous-recomp", os.environ.get("BUILD", "build-vr"), "inFamousRecomp.map"), errors="replace"):
        f = l.split()
        if len(f) >= 3 and f[1] in names and len(f[2]) == 16:
            def wr(v, a=int(f[2], 16) - 0x140000000 + base): x = C.c_int(v); assert k.WriteProcessMemory(ph, a, C.byref(x), 4, None)
            out[f[1]] = wr
    return out
if groups and __name__ == "__main__":
    n = {}
    for tid, name in threads(groups).items():
        h = W.HANDLE(k.OpenThread(0x0020, False, tid))
        if k.SetThreadInformation(h, 3, C.byref(st), C.sizeof(st)): n[name] = n.get(name, 0) + 1
        k.CloseHandle(h)
    print("threads", "eco:" if on else "normal:", n)
