r"""Call sea_native.c from the lifted surface of the sea (module 0308a0f1346d): LS 0x43B0, 0x8670 and 0x73A8. Works on the generated spu_recomp_rc.c; safe to run again. --undo takes it out.
As patch_draw.py does for draw_native.c: the call stands before the jump to the fused function, so it serves both forms."""
import os, re, sys
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reborn", "infamous-recomp", "spu", "jobmod_0308a0f1346d_e4E10", "spu_recomp_rc.c"); N = "jobmod_0308a0f1346d_e4E10_rc_spu_func_0000"
s = open(P, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; T = " /* sea_native.c */" + nl
s = re.sub(r"[^\n]*/\* sea_native\.c \*/\r?\n", "", s)
if "--undo" not in sys.argv:
    for k, a in enumerate(("43B0", "8670", "73A8")):
        h = f"void {N}{a}(spu_context* ctx) {{" + nl; assert s.count(h) == 1, a; i = s.index(h)
        s = s[:i] + "int sea_native(spu_context* ctx, int which, void (*lifted)(spu_context*));" + T + h + f"\tif (sea_native(ctx, {k}, {N}{a})) SPU_RET(ctx);" + T + s[i + len(h):]
open(P, "w", encoding="latin-1", newline="").write(s); print("calls", "removed" if "--undo" in sys.argv else "in place")
