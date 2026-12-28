r"""Lets helper threads build the characters' animation lists (anim_par.cpp). Works on the generated ppu_recomp_*.cpp; run it after the code has been generated anew; safe to run again. --undo takes it out.

func_000282C8 turns a character's evaluated blend tree into the command list of an SPU job (func_003F6FB8) and queues it (func_00401570). Everything func_003F6FB8 goes through is copied into
ppu_recomp_900.cpp under names of its own (func_00xxxxxx -> func_A0xxxxxx; made from the game: never into git), with two changes: the place of the shared builder comes from r13 instead of the table of
contents (r2), so every helper can bring its own, and calls by pointer (the memory blocks) go to infamous_anim_icall. Functions that ask the system for something are not copied:
infamous_anim_leave gives the list back to the main thread. The three calls in the original code ask anim_par.cpp first."""
import glob, json, os, re, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reborn", "infamous-recomp", "recompiled"); OUT = os.path.join(D, "ppu_recomp_900.cpp")
MARK = "/* anim_par.cpp */"; ROOT = "func_003F6FB8"; MORE = ["func_" + a for a in """000286D8 00029BB8 0002A6E8 0002B6D0 0002CCC0 0002D8C0 0002ECE0 0002FF98
 00031DF8 00033800 000376E0 00038088 00039860 0003D130 003F4510 003F5E20""".split()]   # called by pointer from the copied code: one per kind of node in a blend tree (all functions with a descriptor that write into a list)
HOOK = {ROOT: "infamous_anim_build", "func_00401570": "infamous_anim_queue", "func_004015D8": "infamous_anim_poll"}; WHERE = ("func_000282C8", "func_000282C4", "func_000285A0", "func_0002859C")
DECL = 'extern "C" { int infamous_anim_build(ppu_context*); int infamous_anim_queue(ppu_context*); int infamous_anim_poll(ppu_context*); }   ' + MARK + "\n"
files = [f for f in sorted(glob.glob(os.path.join(D, "ppu_recomp_*.cpp"))) if f != OUT]; text = {f: open(f, encoding="latin-1", newline="").read() for f in files}; old = dict(text); crlf = {f: "\r\n" in text[f] for f in files}; text = {f: t.replace("\r\n", "\n") for f, t in text.items()}
FN = re.compile(r"^void (func_[0-9A-F]{8})\(ppu_context\* ctx\) \{\n(.*?)^\}\n", re.M | re.S)
undo = "--undo" in sys.argv; n = 0
for f in files:
    s = text[f].replace(DECL, ""); s = re.sub(r"if \(!infamous_anim_\w+\(ctx\)\) \{ (func_[0-9A-F]{8}\(ctx\); DRAIN_TRAMPOLINE\(ctx\);) \}", r"\1", s)
    if not undo:
        hit = False
        for w in WHERE:
            i = s.find("\nvoid %s(ppu_context* ctx) {" % w)
            if i < 0: continue
            j = s.index("\n}", i + 1); b = s[i:j]
            for k, h in HOOK.items(): b, c = re.subn(r"(?<!\{ )(%s\(ctx\); DRAIN_TRAMPOLINE\(ctx\);)" % k, r"if (!%s(ctx)) { \1 }" % h, b); n += c; hit |= c > 0
            s = s[:i] + b + s[j:]
        if hit: i = s.index("\nvoid func_") + 1; s = s[:i] + DECL + s[i:]
    text[f] = s
if not undo:
    body = {}
    for f in files:
        for m in FN.finditer(text[f]): body.setdefault(m[1], m[2])
    want, q = [], [ROOT] + MORE
    while q:
        x = q.pop()
        if x in want: continue
        want.append(x)
        if "lv2_syscall" in body[x] or "ps3_hle_call" in body[x]: body[x] = "        infamous_anim_leave(0x%su, ctx);\n" % x[5:]; continue   # the system (memory, locks, messages): not from a helper
        q += [y for y in dict.fromkeys(re.findall(r"\bfunc_[0-9A-F]{8}\b", body[x])) if y not in want]
    f0 = text[files[0]]; pre = f0[:f0.index("\nvoid func_") + 1]; pre = "".join(l + "\n" for l in pre.split("\n") if not re.match(r'(extern "C" .*(patch_|frame_overlap|anim_par).*|void func_\w+\(ppu_context\* ctx\);.*)$', l)).rstrip("\n") + "\n"
    new = lambda x: "func_A" + x[6:]; assert all(x.startswith("func_00") for x in want)
    o = ["/* made by scripts/reborn/patch_anim.py from the game's code */\n", pre, '#include "../anim_mem.h"\nextern "C" uint64_t g_ppu_ctr_mask;\nextern "C" void infamous_anim_icall(ppu_context* ctx); extern "C" void infamous_anim_leave(uint32_t f, ppu_context* ctx);\n#define ps3_indirect_call infamous_anim_icall\n'] + ["void %s(ppu_context* ctx);\n" % new(x) for x in sorted(want)]
    t7960 = 0
    for x in sorted(want):
        b = re.sub(r"\bfunc_00([0-9A-F]{6})\b", r"func_A0\1", body[x]); b, c = re.subn(r"ctx->gpr\[2\] \+ -0x7960\b", "ctx->gpr[13] + -0x7960", b); t7960 += c
        o.append("\nvoid %s(ppu_context* ctx) {\n%s}\n" % (new(x), b))
    o.append('\n/* the copy of the function at guest address a, if there is one */\nextern "C" void (*infamous_anim_copy(uint32_t a))(ppu_context*)\n{\n    switch (a) {\n' + "".join("    case 0x%su: return %s;\n" % (x[5:], new(x)) for x in sorted(want)) + "    default: return nullptr; }\n}\n")
    # functions with a descriptor that only read (small, no store, no call): a helper may call them as they are. What stands behind the last return that a label leads to belongs to the next function.
    opd = [x for x in json.load(open(os.path.join(D, "opd.json"))) if x in body]
    def alive(b):
        L = b.split("\n"); last = max([i for i, l in enumerate(L) if re.match(r"\s*loc_\w+:", l)] + [-1])
        for i in range(last + 1, len(L)):
            if re.match(r"\s*return;", L[i]): return "\n".join(L[:i])
        return b
    pure = sorted(x[5:] for x in opd if alive(body[x]).count("\n") < 80 and not re.search(r"vm_write|ppu_stv|\w+\(ctx\)|g_trampoline_fn|ps3_|lv2_|ppu_st[dw]cx|dcbz|memcpy\(vm_base", alive(body[x])))
    inc = "/* made by scripts/reborn/patch_anim.py: functions that only read */\n" + "".join("0x%su,%s" % (x, "\n" if k % 12 == 11 else " ") for k, x in enumerate(pure)) + "\n"; P = os.path.join(D, "anim_pure.inc")
    if not os.path.exists(P) or open(P).read() != inc: open(P, "w", newline="\n").write(inc)
    s = "".join(o); assert n >= 3 and t7960 >= 4, (n, t7960)
    if not os.path.exists(OUT) or open(OUT, encoding="latin-1", newline="").read() != s: open(OUT, "w", encoding="latin-1", newline="").write(s)
    print("%d calls ask first; %d functions copied, %d lines; %d only read" % (n, len(want), s.count("\n"), len(pure)))
elif os.path.exists(OUT): os.remove(OUT); print("taken out")   # anim_par.cpp is left out of the build then (CMakeLists.txt)
for f in files:
    if crlf[f]: text[f] = text[f].replace("\n", "\r\n")
    if text[f] != old[f]: open(f, "w", encoding="latin-1", newline="").write(text[f]); print(os.path.basename(f), "written")
