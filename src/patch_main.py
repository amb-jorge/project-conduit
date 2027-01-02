r"""Calls main_native.cpp at the head of the functions it has by hand. Works on the generated ppu_recomp_*.cpp; run it after the code has been generated anew; safe to run again. --undo takes it out."""
import glob, os, re, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reborn", "infamous-recomp", "recompiled"); MARK = "/* main_native.cpp */"
HOOK = {"func_00332570": "infamous_bucket_put", "func_00369118": "infamous_ray", "func_00544B90": "infamous_bink_frame", "func_000786D8": "infamous_clock_ff", "func_00195E68": "infamous_name_index", "func_00217760": "infamous_gather", "func_0003DE08": "infamous_detach", "func_00078AA0": "infamous_frame_clock", "func_000A84F8": "infamous_pack_begin",
        "func_0012BD58": "infamous_blocks_slots", "func_00361FD8": "infamous_blocks_mine", "func_00391688": "infamous_map_move", "func_002B46B8": "infamous_mover",
        "func_000A5F68": "infamous_pack_enter", "func_000A5520": "infamous_pack_state", "func_0016EFF0": "infamous_object_gone", "func_0009D0D8": "infamous_loader_turn"}; room = budget = 0; left = dict(HOOK)   # the last two: cutscene.cpp
SPOT = [("func_001523C0", r"ctx->fpr\[13\] = [^\n]*ppu_fsub\(ctx->fpr\[12\], ctx->fpr\[13\]\)", "ctx->fpr[13] = infamous_dead(ctx->fpr[12], ctx->fpr[13]);", 1),
        ("func_0015D200", r"func_00155448\(ctx\)", "ctx->gpr[3] = infamous_grab(ctx);", 1), ("func_00073AB8", r"ctx->lr = 0x000740CC;", "infamous_cam_step(ctx);", 0),
        ("func_000A84F8", r"loc_000A8570:", "if (infamous_load_yield()) goto loc_000A8608;", 1), ("func_000A5C58", r"func_0016F240\(ctx\)", "if (infamous_load_over((uint32_t)ctx->gpr[28])) goto loc_000A5E80;", 1), ("func_000A5C58", r"func_000257F0\(ctx\)", "if (infamous_load_over((uint32_t)ctx->gpr[28])) goto loc_000A5E80;", 1), ("func_000A5F68", r"func_0006C040\(ctx\)", "if (infamous_start_again(ctx)) goto loc_000A60E0;", 1),
        ("func_000A5F68", r"loc_000A60E0:[\s\S]*?ps3_indirect_call\(ctx\)", "if (infamous_start_over(ctx)) goto loc_000A61CE;", 1), ("func_000A5F68", r"ctx->lr = 0x000A61CC;", "loc_000A61CE: ;", 1), ("func_0009EB30", r"ps3_indirect_call\(ctx\)", "infamous_load_item(ctx, 0);", 0), ("func_0009EB30", r"ctx->gpr\[2\] = 0x0078BFC0ULL;", "infamous_load_item(ctx, 1);", 1),
        # more_blocks.cpp: the loader has made its places; the blocks' update: slots in use, its three lists, how many blocks it may want
        ("func_000A0350", r"ctx->gpr\[0\] = vm_read64\(ctx->gpr\[1\] \+ 0xE0\)", "infamous_blocks_places(ctx, (uint32_t)ctx->gpr[25]);", 0),
        ("func_0012FD88", r"ctx->gpr\[27\] = vm_read32\(ctx->gpr\[22\] \+ 0x4\)", "ctx->gpr[27] = infamous_blocks_use(ctx);", 1),
        ("func_0012FD88", r"ctx->gpr\[31\] = ctx->gpr\[1\] \+ \(int64_t\)\(0x9C\)", "ctx->gpr[31] = infamous_blocks_list(ctx->gpr[31], 0);", 1),
        ("func_0012FD88", r"ctx->gpr\[0\] = ctx->gpr\[1\] \+ \(int64_t\)\(0xF0\)", "ctx->gpr[0] = infamous_blocks_list(ctx->gpr[0], 1);", 1),
        ("func_0012FD88", r"ctx->gpr\[31\] = ctx->gpr\[1\] \+ \(int64_t\)\(0xBC\)", "ctx->gpr[31] = infamous_blocks_list(ctx->gpr[31], 2);", 1),
        ("func_0012FD88", r"ctx->gpr\[24\] = \(int64_t\)\(int32_t\)\(8\)", "ctx->gpr[24] = infamous_blocks_most(ctx->gpr[7]);", 1),
        ("func_0012FD88", r"ctx->gpr\[7\] = \(int64_t\)\(int32_t\)\(8\)", "ctx->gpr[7] = infamous_blocks_most(99);", 1),
        ("func_00305D00", r"ctx->gpr\[24\] = ctx->gpr\[31\] \| ctx->gpr\[31\]", "infamous_traffic_blocks(ctx);", 1),
        # into how many pieces the draws of one kind are cut for the SPU (DRAW_SPLIT): once to count them, once to make them
        ("func_000B0ED0", r"_a=\(int32_t\)ctx->gpr\[9\], _b=\(int32_t\)ctx->gpr\[24\]", "ctx->gpr[9] = infamous_draw_split(ctx->gpr[9]);", 0),
        ("func_000B0ED0", r"_a=\(int32_t\)ctx->gpr\[9\], _b=\(int32_t\)ctx->gpr\[0\]", "ctx->gpr[9] = infamous_draw_split(ctx->gpr[9]);", 0),
        # pack_entry.cpp: an object that is switched on but not set up yet is not updated
        ("func_00287058", r"loc_002876F8:[\s\S]*?ctx->gpr\[2\] = vm_read32\(ctx->gpr\[10\] \+ 0x4\);", "if (infamous_item_waits(ctx)) ctx->gpr[3] = 1; else", 1)] + [
        (fn, r"loc_%s:" % l, "infamous_rsx_wait(%d);" % e, 1) for fn in ("func_001167C4", "func_001167C8") for l, e in (("00116860", 0), ("00116884", 1))]
spots = set(); sticks = 0
for f in sorted(glob.glob(os.path.join(D, "ppu_recomp_*.cpp"))):
    if f.endswith("_900.cpp"): continue
    s = old = open(f, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"; s = re.sub(r"[^\n]*/\* main_native\.cpp \*/\r?\n", "", s)
    if "--undo" not in sys.argv:
        i = s.find("void func_00116570(ppu_context* ctx) {" + nl)      # cmd_room.cpp: a frame's drawing commands begin
        if i >= 0:
            a = "void func_00116570(ppu_context* ctx) {" + nl; b = "        ctx->gpr[5] = ctx->gpr[5] + ctx->gpr[11];" + nl; j = s.index(b, i); assert j < s.index(nl + "}", i), "func_00116570"; j += len(b)
            s = s[:j] + "        ctx->gpr[5] = infamous_cmd_end(ctx->gpr[11], ctx->gpr[5]); " + MARK + nl + s[j:]
            s = s[:i] + 'extern "C" void infamous_cmd_open(ppu_context* ctx); extern "C" uint64_t infamous_cmd_end(uint64_t start, uint64_t end); ' + MARK + nl + a + "        infamous_cmd_open(ctx); " + MARK + nl + s[i + len(a):]; room = 1
        i = s.find("void func_0009D0D8(ppu_context* ctx) {" + nl)      # the loader of the city: how long it may hold up a frame (main_native.cpp)
        if i >= 0:
            a = "        ctx->gpr[11] = ctx->gpr[11] + ctx->gpr[0];" + nl; j = s.index(a, i); assert j < s.index(nl + "}", i), "func_0009D0D8"
            s = s[:j] + "        ctx->gpr[0] = infamous_load_budget(ctx->gpr[0], (uint32_t)ctx->gpr[8]); " + MARK + nl + s[j:]
            s = s[:i] + 'extern "C" uint64_t infamous_load_budget(uint64_t ticks, uint32_t loading); ' + MARK + nl + s[i:]; budget = 1
        for fn, line, put, after in SPOT:      # single lines inside functions (main_native.cpp: settings for the sticks, the jump, the delay)
            i = s.find("void %s(ppu_context* ctx) {%s" % (fn, nl))
            if i < 0: continue
            e = s.index(nl + "}", i); m = re.compile(line).search(s, i, e); assert m, (fn, line); j = s.index(nl, m.end()) + len(nl) if after else s.rfind("\n", 0, m.start()) + 1
            s = s[:j] + "        " + put + " " + MARK + nl + s[j:]; spots.add(fn + line)
        for lr, side in (("0x0015390C", 0), ("0x00153968", 1)):      # the two sticks
            s, n = re.subn(r"(?m)^(        ctx->lr = %s; func_001523C0)" % lr, lambda m: "        infamous_stick(%d); %s%s%s" % (side, MARK, nl, m[1]), s); sticks += n
        if re.search(r"infamous_(rsx_wait|dead|grab|cam_step|stick|load_item|load_yield|load_over|start_again|start_over|blocks_places|blocks_use|blocks_list|blocks_most|traffic_blocks|draw_split|item_waits)\(", s):
            j = s.index("void func_"); s = s[:j] + 'extern "C" { void infamous_stick(int); double infamous_dead(double, double); void infamous_cam_step(ppu_context*); uint64_t infamous_grab(ppu_context*); void infamous_rsx_wait(int); void infamous_load_item(ppu_context*, int); int infamous_load_yield(void); int infamous_load_over(uint32_t); int infamous_start_again(ppu_context*); int infamous_start_over(ppu_context*); void infamous_blocks_places(ppu_context*, uint32_t); uint64_t infamous_blocks_use(ppu_context*); uint64_t infamous_blocks_list(uint64_t, int); uint64_t infamous_blocks_most(uint64_t); void infamous_traffic_blocks(ppu_context*); uint64_t infamous_draw_split(uint64_t); int infamous_item_waits(ppu_context*); } ' + MARK + nl + s[j:]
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
assert "--undo" in sys.argv or (room and budget and not left and len(spots) == 26 and sticks >= 2), (left, spots, sticks)
