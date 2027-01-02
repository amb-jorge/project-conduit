r"""Hooks for spu_cap.c (real calls of SPU routines written down, to write host versions from): patch_cap.py <module>:<where> ... | --undo
where: f5DE8 = the lifted function at LS 0x5DE8 (head of its wrapper in spu_recomp_rc.c); l69F0 = the first label ..._69F0 in spu_fused.inc, with every register the function holds put into ctx first."""
import glob, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reborn", "infamous-recomp", "spu"); T = " /* spu_cap.c */"
for p in glob.glob(os.path.join(R, "jobmod_*", "spu_recomp_rc.c")) + glob.glob(os.path.join(R, "jobmod_*", "spu_fused.inc")):
    s = open(p, encoding="latin-1", newline="").read()
    if T in s: open(p, "w", encoding="latin-1", newline="").write(re.sub(r"[^\n]*/\* spu_cap\.c \*/\r?\n", "", s)); print("out of", p[len(R) + 1:])
if "--undo" in sys.argv: sys.exit()
for k, a in enumerate(sys.argv[1:]):
    m, w = a.split(":"); d = glob.glob(os.path.join(R, "jobmod_" + m + "*"))[0]; x = int(w[1:], 16); nm = f"{m[:4]}_{x:05X}"
    p = os.path.join(d, "spu_recomp_rc.c" if w[0] == "f" else "spu_fused.inc"); s = open(p, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; decl = "void spu_cap(spu_context* ctx, const char* name, int id);" + T + nl
    if w[0] == "f":
        h = re.search(r"void \w+_rc_spu_func_%08X\(spu_context\* ctx\) \{\r?\n" % x, s); s = s[:h.start()] + decl + h[0] + f'\tspu_cap(ctx, "{nm}", {k});' + T + nl + s[h.end():]
    else:
        h = re.search(r"^L\d+_%X: ;\r?\n" % x, s, re.M); i = s.rindex("\nstatic void ", 0, h.start()) + 1; body = s[i:h.start()]; n = sorted({int(q) for q in re.search(r"__m128i (r\d+(?:, r\d+)*);", body)[1].replace("r", "").split(", ")})
        s = s[:i] + decl + s[i:h.end()] + "    { " + " ".join(f"SPU_WR(ctx, {q}, r{q});" for q in n if q < 128) + f' spu_cap(ctx, "{nm}", {k}); }}' + T + nl + s[h.end():]
    open(p, "w", encoding="latin-1", newline="").write(s); print("hook", nm, "in", p[len(R) + 1:])
