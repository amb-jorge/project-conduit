r"""Hottest addresses inside one function: profrip.py <name> <symbol> [thread table] [rows]   (PS3_PROF_MAIN=1 run; env BUILD)
Sums the [PROF] rip rows (16-byte steps) of every window; look at them with llvm-objdump --start-address."""
import bisect, collections, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); name, want = sys.argv[1:3]; tab = sys.argv[3] if len(sys.argv) > 3 else "spu"; rows = int(sys.argv[4]) if len(sys.argv) > 4 else 30
syms = []; base = 0
for l in open(os.path.join(R, "reborn", "infamous-recomp", os.environ.get("BUILD", "build-vr"), "inFamousRecomp.map"), encoding="latin-1"):
    m = re.match(r"\s*[0-9a-fA-F]{4}:[0-9a-fA-F]{8}\s+(\S+)\s+([0-9a-fA-F]{16})", l)
    if m: syms.append((int(m[2], 16), m[1]))
    m = re.search(r"Preferred load address is ([0-9a-fA-F]+)", l)
    if m: base = int(m[1], 16)
syms.sort(); i = next(k for k, s in enumerate(syms) if s[1] == want); lo = syms[i][0] - base; hi = next(a for a, _ in syms[i + 1:] if a - base > lo) - base
c = collections.Counter(); f = collections.Counter(); at = [a for a, _ in syms]
for l in open(os.path.join(R, "build", name + ".err.txt"), encoding="latin-1"):
    m = re.match(r"\[PROF\] %s\s+([\d.]+)%% rip ([0-9A-F]+) ret ([0-9A-F]+)" % tab, l)
    if m and lo - 16 < int(m[2], 16) < hi: c[int(m[2], 16)] += float(m[1]); f[syms[bisect.bisect_right(at, base + int(m[3], 16)) - 1][1]] += float(m[1])
t = sum(c.values()) or 1; print(f"{want} {lo:08X}..{hi:08X}, image base {base:X}")
for a, v in c.most_common(rows): print(f"{v / t * 100:6.1f}%  {a:08X}  (+{a - lo:X})")
print("callers:", ", ".join(f"{n} {v / t * 100:.0f}%" for n, v in f.most_common(8)))
