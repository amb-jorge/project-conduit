"""The SPU has no division: its compiler wrote one out, a bit per turn (shift, compare, subtract, select; up to 32 turns). The job that writes the draw commands does two for every draw.
spu_div.py [<spu folder>] [--undo] puts SPU_DIV_SKIP (spu_vregs.h) at the head of each such loop in spu_fused.inc: it does all turns but the last with one division of this processor; the last turn
runs as it stands, so quotient, remainder and everything else the loop leaves behind are what they were. Only the word that holds the number is worked on; the other three words of those
registers hold leavings of the compiler's 128-bit shifts, and nothing reads them. Run it last (after spu_ins.py)."""
import glob, os, re, sys
A = [a for a in sys.argv[1:] if not a.startswith("--")]
D = A[0] if A else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reborn", "infamous-recomp", "spu")
P = re.compile(
 r"(?P<head>^L\w+: ;\n)(?P<body>\s*r(?P<o>\d+) = SPU_V\(spu_or\(SPU_U\(r(?P<q>\d+)\), SPU_U\(r(?P<b>\d+)\)\)\);\n"
 r"\s*r(?P=b) = SPU_V\(spu_rotqmbii\(SPU_U\(r(?P=b)\), -1\)\);\n"
 r"\s*r(?P<g>\d+) = SPU_V\(spu_clgt\(SPU_U\(r(?P<d>\d+)\), SPU_U\(r(?P<n>\d+)\)\)\);\n"
 r"\s*r(?P<s>\d+) = SPU_V\(spu_sf\(SPU_U\(r(?P=d)\), SPU_U\(r(?P=n)\)\)\);\n"
 r"\s*r(?P=d) = SPU_V\(spu_rotqmbii\(SPU_U\(r(?P=d)\), -1\)\);\n"
 r"\s*r(?P=q) = SPU_V\(spu_selb\(SPU_U\(r(?P=o)\), SPU_U\(r(?P=q)\), SPU_U\(r(?P=g)\)\)\);\n"
 r"\s*r(?P=n) = SPU_V\(spu_selb\(SPU_U\(r(?P=s)\), SPU_U\(r(?P=n)\), SPU_U\(r(?P=g)\)\)\);\n"
 r"\s*if \(SPU_VW0\(r(?P=b)\) != 0\))", re.M)
tot = 0
for f in sorted(glob.glob(os.path.join(D, "*", "spu_fused.inc"))):
    s = open(f, encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in s[:4000] else "\n"; t = re.sub(r" *SPU_DIV_SKIP\([^\n]*\n", "", s.replace("\r\n", "\n")); n = 0
    if "--undo" not in sys.argv: t, n = P.subn(lambda m: "%s    SPU_DIV_SKIP(r%s, r%s, r%s, r%s);   /* spu_div.py */\n%s" % (m["head"], m["q"], m["b"], m["d"], m["n"], m["body"]), t)
    t = t.replace("\n", nl); tot += n
    if t != s: open(f, "w", encoding="utf-8", newline="").write(t); print(os.path.basename(os.path.dirname(f)), n)
print("divisions:", tot)
