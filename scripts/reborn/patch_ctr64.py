r"""CTR is 64 bits: in the lifted functions that read CTR back (mfctr, i.e. use it as a spare register) let mtctr keep the high
half. `ctx->ctr = (uint32_t)ctx->gpr[N];` -> `ctx->ctr = ctx->gpr[N] & g_ppu_ctr_mask;` (runtime/ppu/ppu_loader.cpp; the
environment variable PPU_CTR64=0 puts the 32-bit value back at run time). Functions without mfctr are not touched.
Works on the generated ppu_recomp_*.cpp, after prepare_reborn.py; safe to run again. --undo takes it out; --dir <folder>."""
import glob, os, re, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reborn", "infamous-recomp", "recompiled")
if "--dir" in sys.argv: D = sys.argv[sys.argv.index("--dir") + 1]
DECL = 'extern "C" uint64_t g_ppu_ctr_mask;   /* patch_ctr64.py */\n'
NEW = re.compile(r"ctx->ctr = ctx->gpr\[(\d+)\] & g_ppu_ctr_mask;")
OLD = re.compile(r"ctx->ctr = \(uint32_t\)ctx->gpr\[(\d+)\];")
FN = re.compile(r"^void (func_[0-9A-F]+)\(ppu_context\* ctx\) \{.*?^\}", re.M | re.S)
total = 0
for fn in sorted(glob.glob(os.path.join(D, "ppu_recomp_[0-9]*.cpp"))):
    s0 = open(fn, encoding="latin-1", newline="").read()
    s = NEW.sub(r"ctx->ctr = (uint32_t)ctx->gpr[\1];", re.sub(re.escape(DECL[:-1]) + "\r?\n", "", s0)); names = []
    if "--undo" not in sys.argv:
        def fix(m):
            b = m.group(0)
            if "= ctx->ctr;" not in b: return b
            names.append(m.group(1)); return OLD.sub(r"ctx->ctr = ctx->gpr[\1] & g_ppu_ctr_mask;", b)
        s = FN.sub(fix, s)
        if names:
            k = s.index("\n", s.index('#include "ppu_recomp.h"')) + 1
            s = s[:k] + DECL.replace("\n", "\r\n" if s[k - 2] == "\r" else "\n") + s[k:]
    total += len(names)
    if s != s0: open(fn, "w", encoding="latin-1", newline="").write(s)
    print(os.path.basename(fn), len(names), "functions", "" if s != s0 else "(unchanged)", " ".join(names[:12]))
if "--undo" not in sys.argv and not total: sys.exit("no function with mfctr found")
