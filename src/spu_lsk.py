#!/usr/bin/env python3
"""spu_lsk.py [--undo | --stats] -- the constants of the SPU job modules in the code itself (Ronda 26).

A job module reads its shuffle masks and its numbers from its own image in the local store, at addresses the code spells out (lqa, lqr). The PC has no instruction for shufb in general: about ten are needed, but one
or two when the mask is known. So `spu_ls_read128(ctx, 0xADDR)` becomes SPU_LSK(ctx, 0xADDR, w0, w1, w2, w3) (runtime/spu/spu_vregs.h) when ADDR lies in the image (spu/jobmods/<name>.bin, loaded at the module's
base) and the module writes to that place nowhere by name. A place that is written through a pointer cannot be seen here: SPU_LSK_CHECK=1 (a build for testing) compares every value when it is used and names the
ones that differ; those go into spu_lsk_not.txt (one `<module> <address>` a line).
The other masks come from cwd / chd / cbd / cdd ("the word at this address"): on the stack pointer, which is a multiple of 16, they are known too: SPU_SP0 stands for it.
Works on spu_recomp_rc.c and spu_fused.inc, after spu_fuse.py; the marks make it safe to run again."""
import glob, json, os, re, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "reborn", "infamous-recomp", "spu")
M = {m["name"]: m for m in json.load(open(os.path.join(R, "jobmods_manifest.json")))}
NOT = set(); p = os.path.join(H, "spu_lsk_not.txt")
if os.path.exists(p): NOT = {(a, int(b, 16)) for a, b in (l.split()[:2] for l in open(p) if l.strip() and l[0] != "#")}
RD = re.compile(r"SPU_V\(spu_ls_read128\(ctx, (0x[0-9A-Fa-f]+)\)\)"); WR = re.compile(r"spu_ls_write128\(ctx, (0x[0-9A-Fa-f]+),")
KS = re.compile(r"SPU_LSK\(ctx, (0x[0-9A-Fa-f]+), 0x[0-9A-F]+u, 0x[0-9A-F]+u, 0x[0-9A-F]+u, 0x[0-9A-F]+u\)"); CW = re.compile(r"spu_(c[bhwd]d)\(SPU_U\(r1\), (-?(?:0x[0-9A-Fa-f]+|\d+))\)"); tot = [0, 0, 0]
for name, m in sorted(M.items()):
    b = open(os.path.join(R, "jobmods", name + ".bin"), "rb").read(); lo = m["base"]; fs = [f for f in (os.path.join(R, name, x) for x in ("spu_recomp_rc.c", "spu_fused.inc")) if os.path.exists(f)]; T = {}
    for f in fs: T[f] = open(f, encoding="latin-1", newline="").read()
    U = {f: KS.sub(r"SPU_V(spu_ls_read128(ctx, \1))", t).replace("(SPU_SP0, ", "(SPU_U(r1), ") for f, t in T.items()}
    w = {int(x, 16) & ~15 for t in U.values() for x in WR.findall(t)}; n = [0, 0, 0]
    def k(q):
        a = int(q[1], 16)
        if a & 15 or a < lo or a + 16 > lo + len(b): return q[0]
        if a in w or (name, a) in NOT: n[1] += 1; return q[0]
        n[0] += 1; return "SPU_LSK(ctx, 0x%X, %s)" % (a, ", ".join("0x%Xu" % x for x in struct.unpack_from(">4I", b, a - lo)))
    def c(q): n[2] += 1; return "spu_%s(SPU_SP0, %s)" % (q[1], q[2])
    for f, t in U.items():
        if "--undo" not in sys.argv: t = CW.sub(c, RD.sub(k, t))
        if t != T[f] and "--stats" not in sys.argv: open(f, "w", encoding="latin-1", newline="").write(t)
    print("%-32s %5d constants, %4d places left alone (written by name, or listed), %4d masks on the stack" % (name, *n)); tot = [x + y for x, y in zip(tot, n)]
print("all:", *tot)
