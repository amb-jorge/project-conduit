r"""Where the SPU threads really work: profmod.py <name> [thread table, default spu]  (PS3_PROF_MAIN=1 run; env BUILD, WIN as profsym.py)
Leaves the sleeping threads out and groups the rest by job module, then lists the functions by share of that work."""
import collections, os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); t = sys.argv[2] if len(sys.argv) > 2 else "spu"
o = subprocess.run([sys.executable, os.path.join(H, "profsym.py"), sys.argv[1], t, "2000"], capture_output=True, text=True).stdout
rows = [(float(m[1]), m[2], bool(m[3])) for m in re.finditer(r"^\s*([\d.]+)%  (\S+)(  \(in a system DLL)?", o, re.M)]
idle = lambda n, d: (d and n.startswith(("spurs_lane", "spurs_kernel"))) or n in ("ps3_tpause_for", "spurs_kernel_thread", "spurs_lane_worker")
w = [r for r in rows if not idle(r[1], r[2])]; tot = sum(r[0] for r in w); g = collections.Counter()
for p, n, d in w:
    m = re.match(r"(jobmod_\w{12}|pm_wwsjob|wwsplug\d*|spu_\d{4}_at_\w{8})", n); g[m[1] if m else "runtime: " + n.split("(")[0] if not m and n.startswith("spu_") else m[1] if m else "other"] += p
print(f"working samples: {tot:.2f}% of all; tpause / idle left out")
for n, p in g.most_common(24): print(f"{p / tot * 100:6.1f}%  {n}")
print()
for p, n, d in sorted(w)[::-1][:44]: print(f"{p / tot * 100:6.1f}%  {n}{'  (DLL)' if d else ''}")
