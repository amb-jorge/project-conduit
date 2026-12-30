r"""Records which pieces of lifted SPU code jump to which, in YOUR running game: the input of spu_region.py. Nothing recorded may be shared (it describes the game's code).
  spu_hops.py on                                put the recorder into ps3recomp/runtime/spu/spu_ibf.h (then build; use a separate build folder, it is slow)
  spu_hops.py record <build folder> <out.json> [seconds]     with the game open in a busy scene: watch for 12 s
  spu_hops.py off                               take the recorder out again (then build)
  spu_hops.py consts <out.json> <err log> [<err log> ...]    registers with one value on every entry, from runs of a build made with an empty file
                                                ps3recomp/runtime/spu/spu_rgn_check_on.h ([RGNK] lines); for spu_region.py --const. Delete that file afterwards."""
import json, os, re, struct, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); IBF = os.path.join(ROOT, "reborn", "ps3recomp", "runtime", "spu", "spu_ibf.h")
BEGIN, END = "/* SPU_OBS (spu_hops.py on): hops between lifted fragments, counted */\n", "/* SPU_OBS end */\n"
REC = r'''#define SPU_OBS 1
typedef struct { const char* f; uint32_t pc, kind; uint64_t n; } spu_obs_t;
#define SPU_OBS_N 65536u
#if defined(_MSC_VER) || defined(__clang__)
__declspec(selectany) spu_obs_t g_spu_obs[SPU_OBS_N];
#endif
static inline void spu_obs(const char* f, uint32_t pc, uint32_t kind)
{
    uint32_t h = (uint32_t)(((uint64_t)(uintptr_t)f * 0x9E3779B97F4A7C15ull) >> 32) ^ (pc * 2654435761u) ^ kind;
    for (uint32_t i = 0; i < 64; i++) { spu_obs_t* o = &g_spu_obs[(h + i) & (SPU_OBS_N - 1)];
        if (o->f == f && o->pc == pc && o->kind == kind) { o->n++; return; }
        if (!o->f) { o->pc = pc; o->kind = kind; o->f = f; o->n = 1; return; } }
}
#if !defined(SPU_CHANNELS_IMPL)
#undef SPU_XFER
#define SPU_XFER(ctx, F) do { spu_obs(__func__, (ctx)->pc & SPU_LS_MASK, 0);              \
        if (__builtin_expect(g_spu_dtail > 0, 1) && !g_spu_tlc_slow && !g_yz_lockstep_on && \
            !((ctx)->int_enable && ((ctx)->event_status & (ctx)->event_mask))) {          \
            spu_tlc((ctx), (void*)(F)); __attribute__((musttail)) return F(ctx); }        \
        g_spu_trampoline_fn = (F); return; } while (0)
static inline int spu_obs_cond(spu_context* ctx) { return SPU_IBF_COND(ctx); }
#undef SPU_IBF_COND
#define SPU_IBF_COND(ctx) (0)   /* v200 loop-backs go through the site below and are counted there */
#undef SPU_IBF_RETSELF
#define SPU_IBF_RETSELF(ctx, selfpc, selffn) { spu_obs(__func__, (ctx)->gpr[0]._u32[0] & SPU_LS_MASK, 5); \
      if ((((ctx)->gpr[0]._u32[0] & SPU_LS_MASK) == (selfpc)) && spu_obs_cond(ctx)) { (ctx)->pc = (selfpc); spu_tlc((ctx), (void*)(selffn)); goto spu_ibf_top; } }
#undef SPU_IBF_SITE
#define SPU_IBF_SITE(ctx, n, selfpc, selffn, cache, find)                                                   \
    { const uint32_t _ibt = (ctx)->gpr[n]._u32[0] & SPU_LS_MASK; spu_obs(__func__, _ibt, 1);                \
      if (spu_obs_cond(ctx)) {                                                                              \
          if (_ibt == (selfpc)) { (ctx)->pc = _ibt; spu_tlc((ctx), (void*)(selffn)); goto spu_ibf_top; }    \
          { spu_ibf_fn _ibf = SPU_IBF_RESOLVE(ctx, _ibt, cache, find);                                      \
            if (_ibf) { (ctx)->pc = _ibt; spu_tlc((ctx), (void*)_ibf); SPU_IBF_TAIL(ctx, _ibf); } }         \
      } }
#undef SPU_RET
#define SPU_RET(ctx) do { spu_obs(__func__, (ctx)->gpr[0]._u32[0] & SPU_LS_MASK, 2); (ctx)->pc = (ctx)->gpr[0]._u32[0]; \
        if ((ctx)->host_depth == 0) g_spu_trampoline_fn = spu_indirect_branch; return; } while (0)
#undef SPU_IBF_CALL
#define SPU_IBF_CALL(ctx, cache, find)                                                                     \
    { const uint32_t _ibt = (ctx)->pc & SPU_LS_MASK; spu_ibf_fn _ibf = 0; spu_obs(__func__, _ibt, 3);       \
      if (spu_obs_cond(ctx)) _ibf = SPU_IBF_RESOLVE(ctx, _ibt, cache, find);                                \
      if (_ibf) { (ctx)->pc = _ibt; spu_tlc((ctx), (void*)_ibf); _ibf(ctx); } else spu_indirect_branch(ctx); }
#endif
'''
def load(): s = open(IBF, encoding="latin-1", newline="").read(); return s.replace("\r\n", "\n"), "\r\n" if "\r\n" in s else "\n"
def save(s, nl): open(IBF, "w", encoding="latin-1", newline="").write(s.replace("\n", nl))
def strip(s): return s[:s.index(BEGIN)] + s[s.index(END) + len(END):] if BEGIN in s else s
def record(build, out, sec):
    import ctypes as C
    from ctypes import wintypes as W
    k = C.WinDLL("kernel32", use_last_error=True); k.OpenProcess.restype = W.HANDLE; k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
    p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process inFamousRecomp | Sort-Object WorkingSet64 -Descending | Select-Object -First 1).Id"], capture_output=True, text=True).stdout.split()
    if not p: sys.exit("the game is not open")
    h = W.HANDLE(k.OpenProcess(0x0410, False, int(p[0]))); ps = C.WinDLL("psapi"); ps.EnumProcessModulesEx.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.c_void_p, W.DWORD]
    mods = (C.c_void_p * 4)(); nb = W.DWORD(); ps.EnumProcessModulesEx(h, mods, C.sizeof(mods), C.byref(nb), 3); base = mods[0]; S = {}
    for l in open(os.path.join(ROOT, "reborn", "infamous-recomp", build, "inFamousRecomp.map"), errors="replace"):
        f = l.split()
        if len(f) >= 3 and f[1] in ("g_spu_obs", "g_frames_presented") and re.fullmatch(r"[0-9a-fA-F]{16}", f[2]): S[f[1]] = int(f[2], 16) - 0x140000000
    if "g_spu_obs" not in S: sys.exit("%s was built without the recorder: spu_hops.py on, then build" % build)
    def rd(a, n):
        b = (C.c_char * n)()
        if not k.ReadProcessMemory(h, a, b, n, None): sys.exit("cannot read the game's memory at %#x" % a)
        return b.raw
    N = 65536; names = {}; frames = lambda: struct.unpack("<I", rd(base + S["g_frames_presented"], 4))[0]
    def table(raw):
        o = {}
        for i in range(N):
            f, pc, kind, n = struct.unpack_from("<QIIQ", raw, i * 24)
            if not f: continue
            if f not in names: names[f] = rd(f, 96).split(b"\0")[0].decode()
            key = "%s %05X %d" % (names[f], pc, kind); o[key] = o.get(key, 0) + n
        return o
    f0 = frames(); a = rd(base + S["g_spu_obs"], N * 24); time.sleep(sec); f1 = frames(); b = rd(base + S["g_spu_obs"], N * 24); a, b = table(a), table(b)
    w = {x: v - a.get(x, 0) for x, v in b.items() if v > a.get(x, 0)}; json.dump({"frames": max(1, f1 - f0), "window": w}, open(out, "w"))
    print("%s: %d kinds of jump, %.0f per frame, %d frames" % (out, len(w), sum(w.values()) / max(1, f1 - f0), f1 - f0))
def consts(out, logs):
    last = {}
    for p in logs:
        run = {}
        for l in open(p, encoding="latin-1"):
            f = l.split()
            if len(f) < 3 or f[0] != "[RGNK]": continue
            run[f[1]] = {int(a.split("=")[0][1:]): a.split("=")[1] for a in f[3:] if re.fullmatch(r"r\d+=[0-9A-Fa-f.]{35}", a)}   # the last line of a region counts
        for k, d in run.items(): last[k] = {r: v for r, v in d.items() if last[k].get(r) == v} if k in last else d
    json.dump({k: {str(r): [int(x, 16) for x in v.split(".")] for r, v in d.items()} for k, d in last.items()}, open(out, "w")); print("%s: %d regions, %d constants" % (out, len(last), sum(map(len, last.values()))))
def main():
    a = sys.argv[1:]
    if a[:1] == ["on"]: s, nl = load(); s = strip(s); i = s.rindex("#endif"); save(s[:i] + BEGIN + REC + END + s[i:], nl); print("recorder in")
    elif a[:1] == ["off"]: s, nl = load(); save(strip(s), nl); print("recorder out")
    elif a[:1] == ["record"] and len(a) > 2: record(a[1], a[2], float(a[3]) if len(a) > 3 else 12)
    elif a[:1] == ["consts"] and len(a) > 2: consts(a[1], a[2:])
    else: sys.exit(__doc__)
main()
