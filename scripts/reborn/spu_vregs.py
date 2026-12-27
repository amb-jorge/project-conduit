r"""SPU registers of the lifted modules as whole vectors (Ronda 14).   spu_vregs.py [--undo] [--check] [module,...]
In spu/<module>/spu_recomp_rc.c (and spu_regions.inc) the cached registers were locals of the union type u128. Its copies are byte
copies, so clang cut every register that is read as a 32-bit number somewhere (all addresses) into a 4-byte and a 12-byte half and
glued them together again at each use: 8 % of the instructions of the module that skins the characters, 20 % of its hottest loops.
Here they become __m128i locals; the operations stay as the lifter wrote them (runtime side: ps3recomp/runtime/spu/spu_vregs.h).
Every file is converted back in memory and compared with its input before it is written. Run spu_region.py only after --undo."""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "..", "reborn", "infamous-recomp", "spu"); INC = '#include "spu_vregs.h"   /* spu_vregs.py */'
PAR = r"\((?:[^()]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))*\)"
AT = re.compile(r"SPU_V(?:W0|X16|X32)\(r\d+(?:, \d+)?\)|(?<![\w.>])r\d{1,3}\b")
wrap = lambda s: AT.sub(lambda m: m[0] if m[0].startswith("SPU_V") else "SPU_U(%s)" % m[0], s)
def conv(t):
    t = re.sub(r"\bu128 (r\d+(?:, r\d+)*);", r"__m128i \1;", t)
    t = re.sub(r"(?<![\w.>\]])(r\d+) = ctx->gpr\[(\d+)\](?=[;,])", r"\1 = SPU_RD(ctx, \2)", t)
    t = re.sub(r"\bctx->gpr\[(\d+)\] = (r\d+);", r"SPU_WR(ctx, \1, \2);", t)
    t = re.sub(r"\bu128 (r\d+ = SPU_RD)", r"__m128i \1", t)
    t = re.sub(r"\b(r\d+)\._u32\[0\]", r"SPU_VW0(\1)", t)
    t = re.sub(r"\b(r\d+)\._u(32|16)\[(\d+)\]", r"SPU_VX\2(\1, \3)", t)
    t = re.sub(r"(?<![\w.>])(r\d+) = (spu_\w+" + PAR + ");", lambda m: "%s = SPU_V(%s);" % (m[1], wrap(m[2])), t)
    return re.sub(r"\b(spu_ls_write128\(ctx, .*, )(r\d+)\);", lambda m: m[1] + "SPU_U(%s));" % m[2], t)
def back(t):
    t = re.sub(r"SPU_VX(32|16)\((r\d+), (\d+)\)", r"\2._u\1[\3]", re.sub(r"SPU_VW0\((r\d+)\)", r"\1._u32[0]", re.sub(r"SPU_U\((r\d+)\)", r"\1", t)))
    t = re.sub(r"= SPU_V\((spu_\w+" + PAR + r")\);", r"= \1;", t)
    t = re.sub(r"SPU_WR\(ctx, (\d+), (r\d+)\);", r"ctx->gpr[\1] = \2;", re.sub(r"= SPU_RD\(ctx, (\d+)\)", r"= ctx->gpr[\1]", t))
    return re.sub(r"\b__m128i (r\d+)(?=[,;]| = )", r"u128 \1", t)
def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; undo = "--undo" in sys.argv; mods = sorted(d for d in os.listdir(R) if os.path.exists(os.path.join(R, d, "spu_recomp_rc.c")))
    if a: mods = [m for m in mods if any(m.startswith(x) for x in a[0].split(","))]
    for m in mods:
        for f in ("spu_recomp_rc.c", "spu_regions.inc"):
            p = os.path.join(R, m, f)
            if not os.path.exists(p): continue
            s = open(p, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; has = INC in s
            if undo:
                if has and "--check" not in sys.argv: open(p, "w", encoding="latin-1", newline="").write(back(s.replace(INC + nl, "", 1))); print("undone", m, f)
                continue
            if has: print("already", m, f); continue
            o = conv(s)
            if back(o) != s: print("NOT REVERSIBLE, left alone:", m, f); continue
            i = o.index(nl, o.rindex('#include "', 0, o.index("\nvoid ") if f.endswith(".c") else 0) if f.endswith(".c") else 0) + len(nl) if f.endswith(".c") else 0
            if "--check" not in sys.argv: open(p, "w", encoding="latin-1", newline="").write(o[:i] + INC + nl + o[i:])
            print("ok %s %s: %d operations, registers left as union: %d" % (m, f, o.count("SPU_V("), len(re.findall(r"\bu128 r\d+", o))))
if __name__ == "__main__": main()
