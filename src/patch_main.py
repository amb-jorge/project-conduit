r"""Calls main_native.cpp at the head of the functions it has by hand. Works on the generated ppu_recomp_*.cpp; run it after the code has been generated anew; safe to run again. --undo takes it out."""
import glob, os, re, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reborn", "infamous-recomp", "recompiled"); MARK = "/* main_native.cpp */"
HOOK = {"func_00332570": "infamous_bucket_put", "func_00369118": "infamous_ray", "func_00544B90": "infamous_bink_frame", "func_000786D8": "infamous_clock_ff"}; left = dict(HOOK)   # the last two: cutscene.cpp
for f in sorted(glob.glob(os.path.join(D, "ppu_recomp_*.cpp"))):
    if f.endswith("_900.cpp"): continue
    s = old = open(f, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; s = re.sub(r"[^\n]*/\* main_native\.cpp \*/\r?\n", "", s)
    if "--undo" not in sys.argv:
        for k, h in HOOK.items():
            a = "void %s(ppu_context* ctx) {%s" % (k, nl); i = s.find(a)
            if i < 0: continue
            s = s[:i] + 'extern "C" int %s(ppu_context* ctx); %s%s' % (h, MARK, nl) + a + "        if (%s(ctx)) return; %s%s" % (h, MARK, nl) + s[i + len(a):]; left.pop(k)
    if s != old: open(f, "w", encoding="latin-1", newline="").write(s); print("written", os.path.basename(f))
h = os.path.join(D, "ppu_recomp.h"); s = old = open(h, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; s = re.sub(r"[^\n]*/\* main_native\.cpp \*/\r?\n", "", s)
if "--undo" not in sys.argv:   # the same field as in runtime/ppu/ppu_context.h: both describe one structure
    m = re.search(r"typedef struct ppu_context \{.*?\n(\s*int\s+reserve_valid;[^\n]*\n)", s, re.S); assert m, "ppu_context"
    s = s[:m.end()] + "    void   (*tramp)(void*); " + MARK + nl + s[m.end():]; e = s.index("} ppu_context;", m.end()); e = s.index("\n", e) + 1
    s = s[:e] + "".join(x + " " + MARK + nl for x in ("#ifdef PORT_PPU_LEAN_CALLS", "#define PPU_TRAMP(c) ((c)->tramp)", "#else", "#define PPU_TRAMP(c) g_trampoline_fn", "#endif")) + s[e:]
if s != old: open(h, "w", encoding="latin-1", newline="").write(s); print("written ppu_recomp.h")
assert "--undo" in sys.argv or not left, left
