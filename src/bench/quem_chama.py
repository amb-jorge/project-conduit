r"""quem_chama.py <thread id> <seconds> [dll]: a thread caught inside a system DLL (memcpy, memcmp, ...): which of our lines called it. The return address is the first
value on the stack that points into our exe. Source lines need the same code built with PORT_LINES (QUENTES_PDB=build-ln)."""
import collections, json, os, re, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
H = ROOT + r"\src"; who = sys.argv[1]; T = float(sys.argv[2]); W_ = (sys.argv[3] if len(sys.argv) > 3 else "vcruntime").lower()
src = open(os.path.join(H, "stacks.py")).read().replace("__file__", repr(os.path.join(H, "stacks.py"))); sys.argv = ["x", "rf"]; exec(src[:src.index("for t, nm in eco.threads(")])
h = W.HANDLE(k.OpenThread(0x004A, False, int(who))); b = C.create_string_buffer(1264); a = (C.addressof(b) + 15) & ~15; c = collections.Counter(); n = 0; t0 = time.perf_counter()
mod = [m for m in M if m[2].lower().startswith("infamousrecomp")][0]; lo = mod[0]; hi = lo + mod[1]; ph = W.HANDLE(k.OpenProcess(0x0410, False, pid)); buf = (C.c_uint64 * 24)()
while time.perf_counter() - t0 < T:
    C.c_uint32.from_address(a + 0x30).value = 0x100001 | 0x100001; k.SuspendThread(h); k.GetThreadContext(h, C.c_void_p(a)); ip = C.c_uint64.from_address(a + 0xF8).value; sp = C.c_uint64.from_address(a + 0x98).value; r = None
    if not lo <= ip < hi: k.ReadProcessMemory(ph, C.c_void_p(sp), buf, 192, None); r = next((x for x in buf if lo + 0x1000 <= x < hi), None)
    k.ResumeThread(h); n += 1
    if r and W_ in (name(ip) or "").lower(): c[r - lo] += 1
    e = time.perf_counter() + 0.0004
    while time.perf_counter() < e: pass
S = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\x64\bin\llvm-symbolizer.exe"; E = ROOT + r"\reborn\infamous-recomp\%s\inFamousRecomp.exe" % os.environ.get("QUENTES_PDB", "build-ln")
print(n, "samples,", sum(c.values()), "in", W_)
for x, v in c.most_common(18):
    j = json.loads(subprocess.run([S, "-e", E, "--output-style=JSON", hex(x + 0x140000000 - 1)], capture_output=True, text=True).stdout.splitlines()[0]); j = (j[0] if isinstance(j, list) else j)["Symbol"]
    print("%5.2f %% %s" % (100 * v / n, " < ".join("%s:%s" % (q.get("FunctionName"), q.get("Line")) for q in j[:3])))
