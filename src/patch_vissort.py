r"""Call vissort_native.c and vis_clear (vis_native.c) from the lifted visibility job (module 50f371dc382d): LS 0x4210, 0x4270, 0x4320 and 0x7E84. Works on the generated spu_recomp_rc.c given as the first argument; safe to run
again, before or after patch_vis.py. --undo takes it out."""
import re, sys
P = sys.argv[1]; N = "jobmod_50f371dc382d_e3D90_rc_spu_func_0000"
s = open(P, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; T = " /* vissort_native.c */" + nl
s = re.sub(r"[^\n]*/\* vissort_native\.c \*/\r?\n", "", s)
if "--undo" not in sys.argv:
    def put(a, decl, line):
        global s
        h = f"void {N}{a}(spu_context* ctx) {{" + nl; assert s.count(h) == 1, a; i = s.index(h); s = s[:i] + decl + T + h + line + T + s[i + len(h):]
    for k, a in enumerate(("4210", "4270", "4320")):
        put(a, "int vissort_native(spu_context* ctx, int which, void (*lifted)(spu_context*));", f"\tif (vissort_native(ctx, {k}, {N}{a})) SPU_RET(ctx);")
    put("7E84", "int vis_clear(spu_context* ctx);", f"\tif (vis_clear(ctx)) {{ ctx->pc = 0x7DDC; SPU_XFER(ctx, {N}7DDC); }}")
open(P, "w", encoding="latin-1", newline="").write(s); print("calls", "removed" if "--undo" in sys.argv else "in place")
