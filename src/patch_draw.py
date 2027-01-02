r"""Call draw_native.c from the lifted writer of draw commands (module e8de8458194f): LS 0x5DE8, 0xB2C8, 0x5348, 0x9838, 0x8140 and 0x63D8, the block at 0x10000 in its loop over the draws, and its routine for one transfer, 0x11A80. Works on the generated spu_recomp_rc.c and spu_fused.inc; safe to run again. --undo takes it out. --dir=<folder>: on another copy of the two."""
import os, re, sys
P = os.path.join(next((a[6:] for a in sys.argv if a.startswith("--dir=")), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reborn", "infamous-recomp", "spu", "jobmod_e8de8458194f_eDF40")), "spu_recomp_rc.c"); N = "jobmod_e8de8458194f_eDF40_rc_spu_func_0000"
s = open(P, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; T = " /* draw_native.c */" + nl
s = re.sub(r"[^\n]*/\* draw_native\.c \*/\r?\n", "", s)
if "--undo" not in sys.argv:
    for k, a in enumerate(("5DE8", "B2C8", "5348", "9838", "8140", "63D8")):
        h = f"void {N}{a}(spu_context* ctx) {{" + nl; assert s.count(h) == 1, a; i = s.index(h)
        s = s[:i] + "int draw_native(spu_context* ctx, int which, void (*lifted)(spu_context*));" + T + h + f"\tif (draw_native(ctx, {k}, {N}{a})) SPU_RET(ctx);" + T + s[i + len(h):]
    h = f"void {N.replace('0000', '000')}11A80(spu_context* ctx) {{" + nl; assert s.count(h) == 1, "11A80"; i = s.index(h)
    s = s[:i] + "int draw_native_get(spu_context* ctx);" + T + h + "\tif (draw_native_get(ctx)) SPU_RET(ctx);" + T + s[i + len(h):]
open(P, "w", encoding="latin-1", newline="").write(s); print("calls", "removed" if "--undo" in sys.argv else "in place")
# the block at 0x10000 (where the object stands), in the form that runs (spu_fused.inc), in the middle of the loop over the draws: the lifted one stays as the other branch. Marks of its own: this part stands alone.
P = os.path.join(os.path.dirname(P), "spu_fused.inc")
if "--undo" in sys.argv and not os.path.exists(P): sys.exit()      # a new installation: spu_fuse.py has not made it yet
s = open(P, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; T = " /* draw_native.c: place */" + nl; s = re.sub(r"[^\n]*/\* draw_native\.c: place \*/\r?\n", "", s)
if "--undo" not in sys.argv:
    f = "static void jobmod_e8de8458194f_fz_0FAD8(spu_context* ctx)" + nl; assert s.count(f) == 1; i = s.index(f); h = re.compile(r"^L\d+_10000: ;\r?\n", re.M).search(s, i); e = s.index("    if (SPU_VX16(r82, 0) == 0) {" + nl, h.end()); body = s[h.end():e]; rest = s[e:s.index(nl + "}" + nl, e)]
    assert "0x12870" in body and "SPU_VW0(r1) + 0x270, SPU_U(r44)" in body and len(re.findall(r"^\s*r82 = ", body, re.M)) == 1 and "goto" not in body and not re.search(r"^L\d", body, re.M), "the block at 0x10000 is another"
    assert not [c for c in re.findall(r"const uint32_t (\w+) =", body) if re.search(r"\b" + c + r"\b", rest)], "a constant of the block is used behind it"
    s = (s[:h.end()] + "    { const int k_ = draw_native_place(ctx, SPU_VW0(r1), SPU_VW0(r84)); if (k_ >= 0) r82 = _mm_set1_epi32(k_ ? 0 : -1); else {" + T + body
         + "    draw_native_place_check(ctx, SPU_VW0(r1), SPU_VW0(r84)); } }" + T + s[e:])
    s = s[:i] + "int draw_native_place(spu_context* ctx, uint32_t sp, uint32_t X); void draw_native_place_check(spu_context* ctx, uint32_t sp, uint32_t X);" + T + s[i:]
open(P, "w", encoding="latin-1", newline="").write(s); print("place", "as it was" if "--undo" in sys.argv else "in place")
