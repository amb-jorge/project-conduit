r"""Name the [PROF-FN] rows of a run (PS3_PROF_MAIN=1) with the build's .map: profsym.py <name> [thread] [rows]
Averages the last WIN (default 4) windows, i.e. gameplay, and prints the share of its samples per function."""
import bisect, collections, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
name = sys.argv[1]; want = sys.argv[2] if len(sys.argv) > 2 else "main"; rows = int(sys.argv[3]) if len(sys.argv) > 3 else 40
mp = os.path.join(R, "reborn", "infamous-recomp", os.environ.get("BUILD", "build-pgo"), "inFamousRecomp.map")
syms, base = [], None
for l in open(mp, encoding="latin-1"):
    m = re.match(r"\s*[0-9a-fA-F]{4}:[0-9a-fA-F]{8}\s+(\S+)\s+([0-9a-fA-F]{16})", l)
    if m: syms.append((int(m.group(2), 16), m.group(1)))
    m = re.search(r"Preferred load address is ([0-9a-fA-F]+)", l)
    if m: base = int(m.group(1), 16)
syms.sort(); addrs = [a for a, _ in syms]
def sym(rva):
    i = bisect.bisect_right(addrs, base + rva) - 1
    return syms[i][1] if i >= 0 else hex(rva)
win = []   # one dict per window
cur = collections.Counter()
for l in open(os.path.join(R, "build", name + ".err.txt"), encoding="latin-1"):
    m = re.match(r"\[PROF-FN\] (\w+)\s+([\d.]+)% fn ([0-9A-F]+)( dll)?", l)
    if m and m.group(1) == want:
        cur[(sym(int(m.group(3), 16)), bool(m.group(4)))] += float(m.group(2)); continue
    if re.match(r"\[PROF-FN\] %s: top rows" % want, l):
        win.append(cur); cur = collections.Counter()
win = win[-int(os.environ.get("WIN", "4")):]   # last windows only: the opening movie is before them
tot = collections.Counter()
for w in win: tot.update(w)
print(f"{want}: {len(win)} windows")
for (s, dll), v in tot.most_common(rows): print(f"{v / max(1, len(win)):6.2f}%  {s}{'  (in a system DLL called from it)' if dll else ''}")
