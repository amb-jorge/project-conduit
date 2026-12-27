r"""Functions of one thread of the running bench game, by sampling: proft.py <thread id | text in its log line> [seconds] [rows]
The text is looked for in build\<BENCH>.err.txt next to "hosttid <n>" (BENCH=th). Needs the .map (BUILD=build-vr)."""
import collections, os, re, sys, time
H = os.path.dirname(os.path.abspath(__file__)); who = sys.argv[1]; T = float(sys.argv[2]) if len(sys.argv) > 2 else 12; ROWS = int(sys.argv[3]) if len(sys.argv) > 3 else 25
if not who.isdigit(): who = [m for l in open(os.path.join(H, "..", "..", "build", os.environ.get("BENCH", "th") + ".err.txt"), encoding="latin-1") if who in l for m in re.findall(r"hosttid (\d+)", l)][-1]
src = open(os.path.join(H, "stacks.py")).read().replace("__file__", repr(os.path.join(H, "stacks.py"))); sys.argv = ["x", "rf"]; exec(src[:src.index("for t, nm in eco.threads(")])
h = W.HANDLE(k.OpenThread(0x004A, False, int(who))); b = C.create_string_buffer(1264); a = (C.addressof(b) + 15) & ~15; c = collections.Counter(); n = 0; t0 = time.perf_counter()
while time.perf_counter() - t0 < T:
    C.c_uint32.from_address(a + 0x30).value = 0x100001; k.SuspendThread(h); k.GetThreadContext(h, C.c_void_p(a)); k.ResumeThread(h); c[C.c_uint64.from_address(a + 0xF8).value] += 1; n += 1
    e = time.perf_counter() + 0.0008
    while time.perf_counter() < e: pass
f = collections.Counter()
for x, v in c.items(): f[name(x) or "?"] += v
print("thread", who, n, "samples"); [print("%5.1f %%  %s" % (100 * v / n, x)) for x, v in f.most_common(ROWS)]
