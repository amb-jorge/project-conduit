r"""Put the call to infamous_fov (screen_aspect.cpp, ASPECT=16:10) into guest func_00332740, which sets a view's field of view.
Works on the generated ppu_recomp_*.cpp; safe to run again. --undo takes it out."""
import glob, os, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reborn", "infamous-recomp", "recompiled")
HEAD = "void func_00332740(ppu_context* ctx) {"; DECL = 'extern "C" void infamous_fov(ppu_context* ctx);   /* screen_aspect.cpp */\n'
CALL = "func_00445270(ctx); DRAIN_TRAMPOLINE(ctx);"; ADD = " infamous_fov(ctx);"
for fn in sorted(glob.glob(os.path.join(D, "ppu_recomp_*.cpp"))):
    s = open(fn, encoding="latin-1", newline="").read(); i = s.find("\n" + HEAD)
    if i < 0: continue
    j = s.index("\n}", i + 1); body = s[i + 1:j].replace(CALL + ADD, CALL); pre = s[:i + 1].replace(DECL, "")
    if "--undo" not in sys.argv:
        assert body.count(CALL) == 1; body = body.replace(CALL, CALL + ADD); pre += DECL
    open(fn, "w", encoding="latin-1", newline="").write(pre + body + s[j:]); print(os.path.basename(fn), "taken out" if "--undo" in sys.argv else "patched"); break
else: sys.exit("func_00332740 not found")
