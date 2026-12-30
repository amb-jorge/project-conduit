r"""entradas.py <raw.json of rawsamp.py> : how much of a thread's time goes into entering and leaving functions: the registers Windows' calling convention makes every function keep (push/pop, xmm6-15), and
the rest of the instructions by kind. Disassembles the functions that were hit (BUILD=build-p5)."""
import bisect, collections, json, os, re, struct, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = os.environ.get("BUILD", "build-p5"); X = ROOT + r"\reborn\infamous-recomp\%s\inFamousRecomp.exe" % B; O = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\x64\bin\llvm-objdump.exe"
d = json.load(open(sys.argv[1])); S = [(int(k, 16), v[0], v[1] or "?") for k, v in d["rva"].items()]; n = d["n"]; own = [s for s in S if "+" not in s[2]]
E = open(X, "rb").read(); pe = struct.unpack_from("<I", E, 60)[0]; ns = struct.unpack_from("<H", E, pe + 6)[0]; oh = struct.unpack_from("<H", E, pe + 20)[0]; IB = struct.unpack_from("<Q", E, pe + 24 + 24)[0]
sec = [struct.unpack_from("<IIII", E, pe + 24 + oh + 40 * i + 8) for i in range(ns)]
def off(r):
    for vs, va, rs, raw in sec:
        if va <= r < va + max(vs, rs): return raw + r - va
pr, pn = struct.unpack_from("<II", E, pe + 24 + 112 + 24); o = off(pr); PD = [struct.unpack_from("<III", E, o + 12 * i) for i in range(pn // 12)]; PS = [p[0] for p in PD]
F = collections.defaultdict(collections.Counter)
for a, v, nm in own:
    i = bisect.bisect_right(PS, a) - 1
    if i >= 0 and a < PD[i][1]: F[i][a] += v
top = sorted(F, key=lambda i: -sum(F[i].values())); K = collections.Counter(); tot = 0; done = 0; allv = sum(sum(c.values()) for c in F.values())
for i in top[:int(sys.argv[2]) if len(sys.argv) > 2 else 700]:
    st, en, ui = PD[i]; pro = E[off(ui) + 1]; t = subprocess.run([O, "-d", "--no-show-raw-insn", "--start-address=0x%x" % (IB + st), "--stop-address=0x%x" % (IB + en), X], capture_output=True, text=True).stdout
    I = [(int(m[1], 16) - IB, m[2], m[3]) for m in re.finditer(r"^\s*([0-9a-f]+):\s+(\S+)[ \t]*(.*)$", t, re.M)]; A = [x[0] for x in I]
    # leaving: walk back from every ret over restores
    leave = set()
    for k, (a, op, ar) in enumerate(I):
        if op.startswith("ret"):
            j = k - 1
            while j >= 0 and (I[j][1].startswith("pop") or I[j][1] == "vzeroupper" or (I[j][1].startswith("add") and "%rsp" in I[j][2]) or (I[j][1].startswith("vmovap") and re.search(r"\(%rsp\), %xmm([6-9]|1[0-5])\b", I[j][2]))): leave.add(I[j][0]); j -= 1
            leave.add(a)
    for a, v in F[i].items():
        k = bisect.bisect_right(A, a) - 1; a0, op, ar = I[k]; done += v
        # a sample shows the instruction that waits to retire: usually the one after the expensive one; good enough for kinds
        if a0 < st + pro: K["entering: " + ("xmm" if op.startswith("vmov") else "push")] += v
        elif a0 in leave: K["leaving: " + ("xmm" if op.startswith("vmov") else "pop, ret")] += v
        elif re.match(r"0x[0-9a-f]+\(%r(si|cx|di|bx|1[0-5]|bp)\)|.*, 0x[0-9a-f]+\(%r(si|di|bx|bp|1[0-5])\)$", ar) and op.startswith(("mov", "vmov")) and "7fff0000" not in ar: K["registers of the game to / from ctx"] += v
        elif "(%rsp" in ar: K["own stack"] += v
        elif op.startswith("movbe") or "7fff0000" in ar or op.startswith("bswap"): K["memory of the game"] += v
        elif op.startswith(("j", "cmp", "test")): K["compare, jump"] += v
        elif op.startswith("call"): K["call"] += v
        elif op.startswith("v"): K["floats, vectors"] += v
        else: K["the rest"] += v
print("%d samples in our code (%.0f %% of the thread), %d functions, %.0f %% looked at" % (allv, 100 * allv / n, len(F), 100 * done / allv))
for k, v in K.most_common(): print("%5.1f %%  %s" % (100 * v / done, k))
