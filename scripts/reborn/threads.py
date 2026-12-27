r"""CPU time per thread of the running game over a few seconds: threads.py [seconds] [rows]   (name, start address, % of one core)"""
import ctypes, ctypes.wintypes as w, sys, time, subprocess, collections
k = ctypes.windll.kernel32; nt = ctypes.windll.ntdll
sec = float(sys.argv[1]) if len(sys.argv) > 1 else 8; rows = int(sys.argv[2]) if len(sys.argv) > 2 else 30
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process inFamousRecomp | Select -First 1).Id"], capture_output=True, text=True).stdout)
class TE(ctypes.Structure): _fields_ = [("s", w.DWORD), ("u", w.DWORD), ("tid", w.DWORD), ("pid", w.DWORD), ("bp", w.LONG), ("dp", w.LONG), ("f", w.DWORD)]
class ME(ctypes.Structure): _fields_ = [("s", w.DWORD), ("id", w.DWORD), ("pid", w.DWORD), ("g", w.DWORD), ("p", w.DWORD), ("base", ctypes.c_void_p), ("size", w.DWORD), ("h", ctypes.c_void_p), ("name", ctypes.c_wchar * 256), ("path", ctypes.c_wchar * 260)]
k.CreateToolhelp32Snapshot.restype = w.HANDLE; k.OpenThread.restype = w.HANDLE; k.GetThreadDescription.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
k.CloseHandle.argtypes = [w.HANDLE]; k.GetThreadTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(ctypes.c_ulonglong)] * 4; nt.NtQueryInformationThread.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.c_void_p]
for f in ("Thread32First", "Thread32Next"): getattr(k, f).argtypes = [w.HANDLE, ctypes.POINTER(TE)]
for f in ("Module32FirstW", "Module32NextW"): getattr(k, f).argtypes = [w.HANDLE, ctypes.POINTER(ME)]
mods = []; s = k.CreateToolhelp32Snapshot(0x18, pid); m = ME(); m.s = ctypes.sizeof(ME); ok = k.Module32FirstW(s, ctypes.byref(m))
while ok: mods.append((m.base, m.size, m.name)); ok = k.Module32NextW(s, ctypes.byref(m))
k.CloseHandle(s)
def snap():
    r = {}; s = k.CreateToolhelp32Snapshot(4, 0); t = TE(); t.s = ctypes.sizeof(TE); ok = k.Thread32First(s, ctypes.byref(t))
    while ok:
        if t.pid == pid:
            h = k.OpenThread(0x0040 | 0x0800, False, t.tid)
            if h:
                a = [ctypes.c_ulonglong() for _ in range(4)]; k.GetThreadTimes(h, *[ctypes.byref(x) for x in a]); d = ctypes.c_wchar_p(); k.GetThreadDescription(h, ctypes.byref(d)); st = ctypes.c_ulonglong()
                nt.NtQueryInformationThread(h, 9, ctypes.byref(st), 8, None); r[t.tid] = (a[2].value + a[3].value, d.value or "", st.value); k.CloseHandle(h)
        ok = k.Thread32Next(s, ctypes.byref(t))
    k.CloseHandle(s); return r
def where(a):
    for b, n, nm in mods:
        if b <= a < b + n: return "%s+%X" % (nm, a - b)
    return hex(a)
a = snap(); t0 = time.time(); time.sleep(sec); b = snap(); dt = time.time() - t0
l = sorted(((b[t][0] - a.get(t, (0,))[0]) / 1e5 / dt, t, b[t][1], where(b[t][2])) for t in b)[::-1]; g = collections.Counter()
for p, t, n, st in l: g[n or st] += p
print("total %.0f%% of a core" % sum(x[0] for x in l))
for n, p in g.most_common(rows): print("%7.1f%%  %3d x %s" % (p, sum(1 for x in l if (x[2] or x[3]) == n), n))
