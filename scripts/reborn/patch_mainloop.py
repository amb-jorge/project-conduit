r"""Hook the main loop, guest func_00192C90, for frame_overlap.cpp: infamous_mainstep(<guest address>) after every call, and
the mesh wait and the graphics close / open calls can be put off.
Works on the generated ppu_recomp_*.cpp; safe to run again. --undo takes the calls out."""
import glob, os, re, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reborn", "infamous-recomp", "recompiled")
HEAD = "void func_00192C90(ppu_context* ctx) {"
OLD = 'extern "C" void infamous_mainstep(uint32_t id);   /* frame_overlap.cpp */\n'
OLD2 = ('extern "C" { void infamous_mainstep(uint32_t id, ppu_context* ctx); int infamous_ovl_wait(ppu_context* ctx); '
        'int infamous_ovl_skip(ppu_context* ctx, int which); }   /* frame_overlap.cpp */\n')
DECL = 'extern "C" { void infamous_mainstep(uint32_t id, ppu_context* ctx); int infamous_step(ppu_context* ctx, uint32_t id); }   /* frame_overlap.cpp */\n'
DECLF = 'extern "C" void infamous_ovl_flush(ppu_context* ctx);   /* frame_overlap.cpp */\n'
for fn in sorted(glob.glob(os.path.join(D, "ppu_recomp_*.cpp"))):
    s = open(fn, encoding="latin-1", newline="").read(); i = s.find("\n" + HEAD)
    if i < 0: continue
    j = s.index("\n}", i + 1); body = s[i + 1:j]; pre = s[:i + 1]
    body = re.sub(r" infamous_mainstep\(0x[0-9A-F]{8}u(?:, ctx)?\);", "", body)
    body = re.sub(r"if \(infamous_step\(ctx, 0x[0-9A-F]{8}u\)\) \{ (func_[0-9A-F]{8}\(ctx\); DRAIN_TRAMPOLINE\(ctx\);) \}", r"\1", body)
    body = re.sub(r"if \(!infamous_ovl_\w+\(ctx(?:, \d)?\)\) \{ (func_[0-9A-F]{8}\(ctx\); DRAIN_TRAMPOLINE\(ctx\);) \}", r"\1", body)
    for d in DECL, OLD, OLD2: pre = pre.replace(d, "")
    if "--undo" not in sys.argv:
        body, n = re.subn(r"(ctx->lr = (0x[0-9A-F]{8}); )(func_[0-9A-F]{8}\(ctx\); DRAIN_TRAMPOLINE\(ctx\);)", r"\1if (infamous_step(ctx, \2u)) { \3 } infamous_mainstep(\2u, ctx);", body)
        pre += DECL; print(os.path.basename(fn), n, "steps")
    else: print(os.path.basename(fn), "calls removed")
    s = pre + body + s[j:]
    # func_000F29D8 (movies / loading) opens and closes graphics frames in a loop of its own: finish a put-off frame first
    F = "void func_000F29D8(ppu_context* ctx) {"; CALL = " infamous_ovl_flush(ctx);"
    s = s.replace(DECLF, "").replace(F + CALL, F); k = s.index("\n" + F) + 1
    if "--undo" not in sys.argv: s = s[:k] + DECLF + F + CALL + s[k + len(F):]
    open(fn, "w", encoding="latin-1", newline="").write(s); break
else: sys.exit("func_00192C90 not found")
