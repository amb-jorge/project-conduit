r"""Call the host versions of the small jobs from the lifted code. patch_jobs.py <folder with the jobmod_* folders> [--undo] [only these, by C file name without .c ...]
Works on the generated files there; safe to run again; --undo takes the lines out (also of what is there from before). Every line it adds ends in the name of the C file."""
import re, sys, os
D = sys.argv[1]; A = sys.argv[2:]; UNDO = "--undo" in A; ONLY = [a for a in A if not a.startswith("--")]
def edit(name, mod, file, steps):
    if ONLY and name not in ONLY: return
    p = os.path.join(D, mod, file); s = open(p, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; T = " /* %s.c */" % name + nl
    s = re.sub(r"[^\n]*/\* %s\.c \*/\r?\n" % re.escape(name), "", s)
    if not UNDO:
        for where, before, after in steps:
            w = where.replace("\n", nl); assert s.count(w) == 1, (name, where, s.count(w)); i = s.index(w)
            s = s[:i] + "".join(x + T for x in before) + w + "".join(x + T for x in after) + s[i + len(w):]
    open(p, "w", encoding="latin-1", newline="").write(s); print(name, file, "calls", "removed" if UNDO else "in place")
def fn(mod, a): return "void %s_rc_spu_func_0000%s(spu_context* ctx) {\n" % (mod, a)
M = "jobmod_8be4e1baa334_e27D0"
edit("trim_native", M, "spu_recomp_rc.c", [
    (fn(M, "4030"), ["int trim_native(spu_context* ctx); void trim_native_end(spu_context* ctx);"], ["\tif (trim_native(ctx)) SPU_RET(ctx);"]),
    ("        SPU_WR(ctx, 22, r22); \n        SPU_RET(ctx);\n}\n\nvoid %s_rc_spu_func_000041B0(" % M, ["\ttrim_native_end(ctx);"], [])])

M = "jobmod_d46637430ef9_e5BB8"; F = M + "_rc_spu_func_0000"
edit("births", M, "spu_recomp_rc.c", [
    (fn(M, "44E8"), ["int births_native(spu_context* ctx, void (*lifted)(spu_context*));"], ["\t{ const int k_ = births_native(ctx, %s44E8); if (k_ == 2) return; if (k_) SPU_RET(ctx); }" % F])])

M = "jobmod_44377568bd76_e0080"; F = M + "_rc_spu_func_0000"
edit("sound_native", M, "spu_recomp_rc.c", [
    (fn(M, "E100"), ["int sound_native(spu_context* ctx, void (*lifted)(spu_context*));"], ["\t{ const int k_ = sound_native(ctx, %sE100); if (k_ == 2) return; if (k_) SPU_RET(ctx); }" % F])])

M = "jobmod_6cbbde2f1bfc_e9D68"; F = M + "_rc_spu_func_0000"
edit("pose_native", M, "spu_recomp_rc.c", [
    (fn(M, "9C18"), ["int pose_native(spu_context* ctx, void (*lifted)(spu_context*));"], ["\t{ const int k_ = pose_native(ctx, %s9C18); if (k_ == 2) return; if (k_) SPU_RET(ctx); }" % F])])
