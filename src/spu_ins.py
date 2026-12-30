#!/usr/bin/env python3
"""spu_ins.py [--undo] -- "put this word into those 16 bytes" in the lifted SPU modules (Ronda 26).

An SPU stores a word by reading the 16 bytes around it, making a mask from the address (cwd, chd, cbd, cdd), mixing (shufb) and writing the 16 bytes back. On the PC a shufb with a mask that is not known beforehand
takes about ten instructions; with a mask of this kind it is one value spread out and one blend. So where the mask of a shufb comes from one of the four in the same straight piece of code, the shufb becomes
spu_insw / insh / insb / insd (runtime/spu/spu_vregs.h) on the position itself; the result is the same bit by bit (build/r26_ins_t.c). The mask is still made: if nobody else wants it the compiler drops it.
Works on spu_recomp_rc.c and spu_fused.inc, after spu_fuse.py and spu_lsk.py."""
import glob, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "reborn", "infamous-recomp", "spu")
MK = re.compile(r"^(\s*)(r\d+) = SPU_V\(spu_c([bhwd])([dx])\((SPU_SP0|SPU_U\(r\d+\)), (SPU_U\(r\d+\)|-?(?:0x[0-9A-Fa-f]+|\d+))\)\);(.*)$"); SH = re.compile(r"SPU_V\(spu_shufb\(SPU_U\((r\d+)\), SPU_U\((r\d+)\), SPU_U\((r\d+)\)\)\)")
SET = re.compile(r"\b(r\d+) = (?!=)"); MARK = "/* spu_ins.py */"; BACK = re.compile(r"SPU_V\(spu_ins[bhwd]\(SPU_U\((r\d+)\), SPU_U\((r\d+)\), _p\d+\)\)/\*(r\d+)\*/"); tot = 0
def w0(x): return "0u" if x == "SPU_SP0" else "SPU_VW0(%s)" % x[6:-1] if x.startswith("SPU_U(") else "(uint32_t)(%s)" % x
for f in sorted(glob.glob(os.path.join(R, "*", "spu_recomp_rc.c")) + glob.glob(os.path.join(R, "*", "spu_fused.inc"))):
    old = open(f, encoding="latin-1", newline="").read(); crlf = "\r\n" in old; s = old.replace("\r\n", "\n"); s = re.sub(r"[^\n]*" + re.escape(MARK) + r"\n", "", s); s = BACK.sub(r"SPU_V(spu_shufb(SPU_U(\1), SPU_U(\2), SPU_U(\3)))", s)
    if "--undo" not in sys.argv:
        out = []; M = {}; n = k = 0
        for l in s.split("\n"):
            if re.match(r"\s*(?:L\d+_[0-9A-F]+\w*:|loc_|case |default|\}|static|void)", l) or "goto " in l or "return" in l or "{" in l: M = {}
            m = MK.match(l)
            if m:
                k += 1; out.append("%sconst uint32_t _p%d = %s + %s;   %s" % (m[1], k, w0(m[5]), w0(m[6]), MARK)); out.append(l); M[m[2]] = (m[3], "_p%d" % k); continue
            def g(q):
                global tot
                if q[3] not in M: return q[0]
                tot += 1; t, p = M[q[3]]; return "SPU_V(spu_ins%s(SPU_U(%s), SPU_U(%s), %s))/*%s*/" % (t, q[1], q[2], p, q[3])
            l = SH.sub(g, l); out.append(l)
            for q in SET.finditer(l): M.pop(q[1], None)
        # positions nobody uses
        t = "\n".join(out); used = set(re.findall(r", (_p\d+)\)\)/\*", t)); t = re.sub(r"[^\n]*const uint32_t (_p\d+) = [^\n]*" + re.escape(MARK) + r"\n", lambda q: q[0] if q[1] in used else "", t); s = t
    if crlf: s = s.replace("\n", "\r\n")
    if s != old: open(f, "w", encoding="latin-1", newline="").write(s)
    print("%-52s %5d" % (os.path.relpath(f, R), len(re.findall(r"spu_ins[bhwd]\(", s))))
print("all:", tot)
