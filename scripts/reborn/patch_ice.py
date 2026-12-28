r"""Call ice_native.c from the lifted mesh job (module 2e6aac472eee): ice_cull at the culling loop (LS 0xF8C0), ice_xform at the
vertex transform loop (0xF620), ice_fn at six whole functions, ice_quads at the copy 0x9880, ice_fill at the clearing loop 0x483C, ice_cmds.h at the command loop 0x5F28. Works on the generated spu_recomp_rc.c; safe to run again. --undo takes the calls out."""
import os, re, sys
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reborn", "infamous-recomp", "spu", "jobmod_2e6aac472eee_eC2C0", "spu_recomp_rc.c")
N = "jobmod_2e6aac472eee_eC2C0_rc_spu_func_0000"
s = open(P, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"
s = re.sub(r"[^\n]*/\* ice_native\.c \*/\r?\n", "", s); T = " /* ice_native.c */" + nl
if "--undo" not in sys.argv:
    def put(anchor, text, after=True):
        global s
        assert s.count(anchor) == 1, (s.count(anchor), anchor); i = s.index(anchor) + (len(anchor) if after else 0)
        s = s[:i] + text + s[i:]
    put(f"void {N}F8C0(spu_context* ctx) {{" + nl, f"\tconst int ice_c = ice_cull(ctx); if (ice_c == 1) {{ ctx->pc = 0xFDE0; SPU_XFER(ctx, {N}FDE0); }}" + T)
    k = s.index("goto loc_0000F8C0;"); k = s.index("{ ctx->pc = 0xFDE0;", k); k = s.rindex("\n", 0, k) + 1; s = s[:k] + "\tif (ice_c == 2) return;" + T + s[k:]
    put(f"void {N}F620(spu_context* ctx) {{" + nl, "\tconst int ice_done = ice_xform(ctx);" + T)
    put("loc_0000F620:" + nl, "\tif (ice_done == 1) goto ice_after;" + T, after=False)
    put("goto loc_0000F620;" + nl, "ice_after: if (ice_done == 2) return;" + T)
    put(f"void {N}F620(spu_context* ctx) {{" + nl, "int ice_cull(spu_context* ctx); int ice_xform(spu_context* ctx);" + T, after=False)
    # whole functions
    for k, a in enumerate(("DC90", "B900", "AE80", "A7C0", "FED8", "B0E8")):
        put(f"void {N}{a}(spu_context* ctx) {{" + nl, f"\tif (ice_fn(ctx, {k}, {N}{a})) SPU_RET(ctx);" + T)
    put(f"void {N}4000(spu_context* ctx) {{" + nl, "int ice_fn(spu_context* ctx, int which, void (*fn)(spu_context*)); int ice_quads(spu_context* ctx, void (*fn)(spu_context*)); uint32_t ice_fill(uint8_t* ls, uint32_t base, uint32_t at, uint32_t end, uint32_t v);" + T, after=False)
    put(f"void {N}9880(spu_context* ctx) {{" + nl, f"\tif (ice_quads(ctx, {N}9880)) SPU_RET(ctx);" + T)      # the copy of quadwords: computed jumps into its middle, for which the lifter made no entries
    put("loc_0000483C:" + nl, "\tr15 = _mm_add_epi32(r15, _mm_set1_epi32((int)ice_fill(ctx->ls, SPU_VW0(r83), SPU_VW0(r15), SPU_VW0(r6), SPU_VW0(r7))));" + T, after=False)
    k = s.index("\nloc_00005F28:"); k = s.index("{ uint32_t _bt = ctx->gpr[19]", k); call = s[k:s.index("\n", k)].rstrip("\r"); assert "0x6098" in call and "SPU_IBF_CALL" in call   # the command loop's own call
    put("loc_00005F28:" + nl, "\tICE_CMDS(" + call + ")" + T, after=False)
    k = s.index("goto loc_00005F28;"); k = s.index("\n", k) + 1; s = s[:k] + "ice_cmds_done: ;" + T + s[k:]
    put(f"void {N}5F28(spu_context* ctx) {{" + nl, '#include "../../ice_cmds.h"' + T, after=False)
open(P, "w", encoding="latin-1", newline="").write(s); print("calls", "removed" if "--undo" in sys.argv else "in place")
