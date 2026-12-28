r"""Call vis_native.c from the lifted visibility job (module 50f371dc382d): the whole walk at LS 0x4A90, the check at 0x4460. Works on the generated spu_recomp_rc.c; safe to run again. --undo takes it out.
Also writes vis_op10.inc beside it, which that file then includes: the job's rare operation 10, the lifted lines as one function (made from the game: never into git)."""
import os, re, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reborn", "infamous-recomp", "spu", "jobmod_50f371dc382d_e3D90"); P = os.path.join(D, "spu_recomp_rc.c"); N = "jobmod_50f371dc382d_e3D90_rc_spu_func_0000"
s = open(P, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; T = " /* vis_native.c */" + nl
s = re.sub(r"[^\n]*/\* vis_native\.c \*/\r?\n", "", s)
if "--undo" not in sys.argv:
    def head(a): h = f"void {N}{a}(spu_context* ctx) {{" + nl; assert s.count(h) == 1, a; return s.index(h), h
    i, h = head("5A58"); b = s[i + len(h):s.index(nl + "}", i)].replace("\r", "").split("\n"); k = next(j for j, l in enumerate(b) if "return" in l or "SPU_XFER" in l); test = re.search(r"if \(SPU_VW0\((r\d+)\) != 0\)", b[k]); assert test and "51A0" in b[k], b[k][:200]
    body = "\n".join(l for l in b[:k] if "lodx" not in l)
    regs = dict(re.findall(r"\b(r\d+) = SPU_RD\(ctx, (\d+)\)", body)); put = "".join("    SPU_WR(ctx, %s, %s);\n" % x for x in ((1, "a1"), (82, "a82"), (99, "a99"), (107, "a107")))
    given = {"r1", "r82", "r99", "r107", "r100", "r101"}; first = body.split("SPU_V(", 1)[0]
    inc = "/* made by scripts/reborn/patch_vis.py */\n__declspec(noinline) int vis_away(spu_context* ctx, __m128i a1, __m128i a82, __m128i a99, __m128i a107)\n{\n    uint8_t* spu_rc_ls = ctx->ls; u128 keep[6]; static const int k[6] = { 1, 82, 99, 100, 101, 107 }; for (int i = 0; i < 6; i++) keep[i] = ctx->gpr[k[i]];\n" + put
    inc += "    ctx->gpr[100] = spu_ls_read128(ctx, 0x8110); ctx->gpr[101] = spu_ls_read128(ctx, 0x8020); int away;\n    {\n" + body + f"\n    away = SPU_VW0({test[1]}) != 0;\n    }}\n    for (int i = 0; i < 6; i++) ctx->gpr[k[i]] = keep[i];\n    return away;\n}}\n"
    open(os.path.join(D, "vis_op10.inc"), "w", encoding="latin-1", newline="\n").write(inc)
    s = s.rstrip("\r\n") + nl + '#include "vis_op10.inc"' + T
    i, h = head("4460"); s = s[:i] + "int vis_native(spu_context* ctx, void (*out)(spu_context*)); void vis_check(spu_context* ctx);" + T + h + "\tvis_check(ctx);" + T + s[i + len(h):]
    i, h = head("4A90"); j = s.index("lodx_v231_apply(ctx", i); j = s.index("\n", j) + 1; s = s[:j] + f"\tif (vis_native(ctx, {N}4460)) SPU_RET(ctx);" + T + s[j:]
open(P, "w", encoding="latin-1", newline="").write(s); print("calls", "removed" if "--undo" in sys.argv else "in place")
