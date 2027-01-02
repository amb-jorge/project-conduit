#!/usr/bin/env python3
"""spu_codelines.py <EBOOT.elf> [--undo] -- which parts of the SPU job modules have to be copied into the local store (Ronda 26, SPU_CODE_SKIP).

The job manager brings a job's module (4 to 110 KB) into the local store before every job. Here the translated functions run instead, so nobody reads the code from there: only the constants between the functions
are needed. The modules lie in the read-only part of the executable, at addresses that never change, so a transfer is recognised by its address alone.
Writes infamous-recomp/spu/jobmods_lines.c: for each module its address, size, a hash (checked against the game's memory before the first use) and the runs of 128-byte lines that are NOT all code reached
by direct branches from its entry or from a function that saves its return address, or that some instruction names as an address. The first line always stays (the dispatcher knows the module by it). Runtime side: runtime/spu/spu_channels.c, spu_code_get / spu_code_fill.
The table comes from the game's own code: never into git."""
import glob, json, os, re, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "reborn", "infamous-recomp", "spu"); OUT = os.path.join(R, "jobmods_lines.c")
if "--undo" in sys.argv:
    if os.path.exists(OUT): os.remove(OUT)
    sys.exit("table taken out: every module is copied whole again")
ALSO = {"jobmod_42f77b31ebf2": [0x6910]}   # LS addresses inside code that the check build (PORT_SPU_SKIP_CHECK) saw being read again and again: a read ahead of the loop's test
WHOLE = ["jobmod_6cbbde2f1bfc"]   # copies pieces of its own code into the fragments it builds
# Only the mesh module: nearly all the copying is its (a job every few microseconds), and it is the one that was proven, at the bridge and 12 minutes in the city with fights (Ronda 27, build/skip_cidade.sh):
# just one loop (B380) reads what was left out, ahead of its test; run twice, with and without the code, the local store came out the same and only r75 differed, which nobody reads behind it.
# 542edebc6499 looks into a table with an index that may pass its end (0x13800) and falls on its own code: not proven harmless, so it and the others stay whole. --all takes them in again, for testing.
ONLY = [] if "--all" in sys.argv else ["jobmod_2e6aac472eee"]
def prologue(b, o):
    for k in range(o, min(o + 48, len(b) - 3), 4):
        w = struct.unpack_from(">I", b, k)[0]
        if w == 0x24004080: return True
        if w >> 23 in (0x64, 0x66, 0x60, 0x62, 0x40, 0x42, 0x44, 0x46) or w >> 21 in (0x1A8, 0x1A9, 0x1AA, 0): return False
    return False
def reach(b, lo, start):
    """addresses of the instructions that direct branches reach from the entry; functions only called through a pointer are not among them, so they stay copied"""
    hi = lo + len(b) & ~3; code = set(); todo = list(start)
    while todo:
        a = todo.pop()
        while lo <= a <= hi - 4 and a not in code:
            w = struct.unpack_from(">I", b, a - lo)[0]; code.add(a); o9 = w >> 23; o11 = w >> 21; i16 = w >> 7 & 0xFFFF; i16 -= (i16 & 0x8000) << 1
            if o9 in (0x64, 0x66, 0x40, 0x42, 0x44, 0x46): todo.append(a + 4 * i16)
            elif o9 in (0x60, 0x62): todo.append(4 * i16 & 0x3FFFF)
            if o9 in (0x64, 0x60) or o11 in (0x1A8, 0x1AA, 0): break      # br, bra, bi, iret, stop: what follows is only code if something jumps there
            a += 4
    return code
d = open(sys.argv[1], "rb").read(); ph = struct.unpack_from(">Q", d, 32)[0]; S = [struct.unpack_from(">IIQQQQQQ", d, ph + 56 * i) for i in range(struct.unpack_from(">H", d, 56)[0])]; rows = []; tb = tk = 0
for m in json.load(open(os.path.join(R, "jobmods_manifest.json"))):
    n = m["name"]; b = open(os.path.join(R, "jobmods", n + ".bin"), "rb").read(); lo = m["base"]; o = d.find(b); src = [s for s in S if s[0] == 1 and s[2] <= o < s[2] + s[5] and not s[1] & 2]; f = os.path.join(R, n, "spu_recomp_rc.c")
    if o < 0 or not src or lo != 0x4000 or not os.path.exists(f) or d.find(b, o + 1) >= 0: print("%-32s left alone" % n); continue
    ea = src[0][3] + o - src[0][2]
    if ea & 127: print("%-32s left alone (address not on a line)" % n); continue
    t = open(f, encoding="latin-1").read(); hi = lo + len(b); fs = {int(x, 16) for x in re.findall(r"_spu_func_(\w{8})\(spu_context\* ctx\) \{", t)}
    # the entry, and the functions that save their return address (stqd r0, 16(r1)) near their start: most are called through pointers
    code = reach(b, lo, [m["entry"]] + [x for x in fs if lo <= x < hi and prologue(b, x - lo)] + [lo + k for k in range(0, len(b) & ~3, 4) if struct.unpack_from(">I", b, k)[0] in (0x24004080, 0x34004080)])
    if any(n.startswith(x) for x in WHOLE): print("%-32s left alone (reads its own code)" % n); continue
    if any(n.startswith(x) for x in ONLY):   # Ronda 27: every block the lifter translated is code, also those only reached through pointers; the check build says if somebody reads one
        code |= reach(b, lo, [x for x in fs if lo <= x < hi]); links = {int(x, 16) for x in re.findall(r"spu_link\((0x[0-9A-Fa-f]+)\)", t)}
    else: links = set()
    named = {int(x, 16) for x in re.findall(r"(?:spu_ls_(?:read|write)128\(ctx|SPU_LSK\(ctx|spu_ila\(|spu_il\(|spu_ilhu\()(?:, )?(0x[0-9A-Fa-f]+)", t)} | {int(x) for x in re.findall(r"spu_il[ah]?\((\d{5,6})\)", t)}
    if links: named = {x for x in named if x not in code or x & 15 == 0 and re.search(r"(?:128|LSK)\(ctx, 0x%X[,)]" % x, t)}   # the name of a piece of code (a way back, a jump) is not data
    keep = {(x - lo) >> 7 for x in named if lo <= x < hi} | {(x - lo) >> 7 for k, v in ALSO.items() if n.startswith(k) for x in v} | {0}; L = (len(b) + 127) >> 7
    keep |= {l for l in range(L) if any(a not in code for a in range(lo + 128 * l, min(lo + 128 * l + 128, hi) & ~3, 4))}; runs = []
    for l in sorted(keep):
        if runs and l - (runs[-1][0] + runs[-1][1]) < 2: runs[-1][1] = l + 1 - runs[-1][0]
        else: runs.append([l, 1])
    h = 1469598103934665603
    for (w,) in struct.iter_unpack("<I", b[:len(b) & ~3]): h = ((h ^ w) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    k = sum(r[1] for r in runs) * 128; tb += len(b); tk += k; keep_ = int(bool(ONLY) and not any(n.startswith(x) for x in ONLY)); rows.append((n, ea, len(b), h, runs, keep_)); print("%-32s %06X %6d bytes, %6d still copied in %3d pieces%s" % (n, ea, len(b), k, len(runs), ", the rest once (SPU_CODE_KEEP)" if keep_ else ""))
c = "/* GENERATED by src/spu_codelines.py from the game's executable: do not publish */\n#include <stdint.h>\n#include \"spu_code_skip.h\"\n"
for i, r in enumerate(rows): c += "static const uint16_t r%d[] = {%s};\n" % (i, ",".join("%d,%d" % tuple(x) for x in r[4]))
c += "static const spu_code_mod M[] = {\n" + "".join("  {0x%Xu, %du, %du, r%d, 0x%016XULL, %du},   /* %s */\n" % (r[1], r[2], len(r[4]), i, r[3], r[5], r[0]) for i, r in enumerate(rows)) + "};\n__attribute__((constructor)) static void reg(void) { spu_code_mods_set(M, %d); }\n" % len(rows)
open(OUT, "w", newline="\n").write(c); print("%d modules, %d of %d bytes still copied (%.0f %%)" % (len(rows), tk, tb, 100.0 * tk / max(tb, 1)))
