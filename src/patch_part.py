r"""Call particles_native.c from the lifted particles (module d46637430ef9, function 0x6118): in front of its loop (LS 0x69F0) and, for the check, behind it (0x72D8). Works on the generated spu_fused.inc; safe to run again. --undo takes it out."""
import os, re, sys
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reborn", "infamous-recomp", "spu", "jobmod_d46637430ef9_e5BB8", "spu_fused.inc")
IN = (1, 84, 85, 88, 89, 90, 99, 100, 101, 104, 105, 111, 112, 117, 118, 119, 120, 124, 125, 126, 127); OUT = (84, 89, 100, 101, 112)   # the registers the loop reads, and those it hands on
s = open(P, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; T = " /* particles_native.c */" + nl; s = re.sub(r"[^\n]*/\* particles_native\.c \*/\r?\n", "", s)
if "--undo" not in sys.argv:
    f = "static void jobmod_d46637430ef9_fz_06118(spu_context* ctx)" + nl; assert s.count(f) == 1; i = s.index(f); z = s.index(nl + "}" + nl, i); body = s[i:z]
    go = re.findall(r"^    goto (L\d+)_69F0;\r?\n(?=\1_69F0: ;)", body, re.M); end = re.findall(r"^(L\d+)_72D8: ;\r?\n", body, re.M); assert len(go) == 1 and len(end) == 1, (go, end)
    wr = lambda r: " ".join(f"SPU_WR(ctx, {n}, r{n});" for n in r)
    a = f"    goto {go[0]}_69F0;" + nl; j = body.index(a + go[0]); body = body[:j] + "    { " + wr(IN) + " const int k_ = particles_native(ctx); if (k_) { " + " ".join(f"r{n} = SPU_RD(ctx, {n});" for n in OUT) + f" if (k_ == 1) goto {end[0]}_72D8; }} }}" + T + body[j:]
    a = f"{end[0]}_72D8: ;" + nl; j = body.index(nl + a) + len(nl + a); body = body[:j] + "    { " + wr((1,) + OUT) + " particles_native_end(ctx); }" + T + body[j:]
    s = s[:i] + "int particles_native(spu_context* ctx); void particles_native_end(spu_context* ctx);" + T + body + s[z:]
open(P, "w", encoding="latin-1", newline="").write(s); print("particles", "as they were" if "--undo" in sys.argv else "in place")
