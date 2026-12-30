r"""Lifted SPU code as whole C functions instead of one per basic block (runtime side: ps3recomp/runtime/spu/spu_fuse.h).
  spu_fuse.py                                   the job manager: spu/pm_wwsjob, 187 functions -> 3
  spu_fuse.py --mod jobmod_x [--hot <perfil>]   a job module: one function per entry (with --hot only entries with samples in build/<perfil>.perfil.json)
  spu_fuse.py --all [--undo]                    the manager and the eight job modules that gain from it, side by side (about 30 s)
  spu_fuse.py [--mod ...] --undo                takes the hooks out again
  spu_fuse.py [--mod ...] --list                only prints what it would do
writes spu/<module>/spu_fused.inc and hooks it into spu_recomp_rc.c. Run after spu_region.py and patch_ice.py: blocks those two took over stay theirs.
The lifter makes one C function per SPU basic block and every hop stores and reloads registers; computed returns go through the dispatcher.
Here the blocks are followed from each entry with the return addresses known (a block is copied for each different set of return addresses that
matters later), so calls and returns inside the manager become jumps. Every computed jump is still compared with the address at run time; one
that was not foreseen leaves to the old functions with all registers written back. Every SPU operation stays as the lifter wrote it.
The output comes from the game's own code: never into git."""
import collections, os, re, sys
if "--all" in sys.argv:
    import subprocess
    M = ["", "2e6aac", "d466", "e8de", "6cbb", "44377", "542e", "0308", "42f7"]; more = [x for x in sys.argv[1:] if x != "--all"]; bad = 0
    hot = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pgo", "spu_hot.json"); H4 = M[1:5] if os.path.exists(hot) and "--undo" not in more and "--hot" not in more else []   # how often each part ran in our games: only the busy ones are joined
    P = [(m, subprocess.Popen([sys.executable, os.path.abspath(__file__)] + (["--mod", "jobmod_" + m] if m else []) + (["--hot", hot] if m in H4 else []) + more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for m in M]
    for m, p in P:
        out = p.communicate()[0].strip().splitlines(); print("%-13s %s" % (m or "job manager", out[-1] if out else "")); bad += p.returncode != 0
    print("%d of %d done%s" % (len(P) - bad, len(P), "; the others keep their old code, which works as well" if bad else "")); sys.exit(bad == len(P))
H = os.path.dirname(os.path.abspath(__file__)); A_ = sys.argv[1:]; PM = "--mod" not in A_; SPU = os.path.join(H, "..", "reborn", "infamous-recomp", "spu"); MARK = "/* spu_fuse.py */"
MOD = "pm_wwsjob" if PM else [d for d in sorted(os.listdir(SPU)) if d.startswith(A_[A_.index("--mod") + 1]) and os.path.isdir(os.path.join(SPU, d))][0]; D = os.path.join(SPU, MOD); SHORT = MOD.rsplit("_e", 1)[0]
INLINE = 60; INLINE1 = 160; BIG = 2600   # statements: copied into the caller always / when it is the only caller; largest function written
MAIN = [0x2BF0, 0x3258]; IRQ = 0x2360; IRQ_END = 0x2410
SVC = [0x1600, 0x1700, 0x1770, 0x17C8, 0x17D0, 0x17F0, 0x1A88, 0x1AE8, 0x1B08, 0x2F30]   # what a running job may call
G = re.compile(r"ctx->gpr\[(\d+)\]")

def conv(e):
    e = re.sub(r"ctx->gpr\[(\d+)\]\._u32\[0\]", r"SPU_VW0(r\1)", e); e = re.sub(r"ctx->gpr\[(\d+)\]\._u16\[0\]", r"SPU_VX16(r\1, 0)", e)
    return G.sub(r"SPU_U(r\1)", e)

def term(s):
    s = s.strip(); ie = None
    if s.startswith("{") and s.endswith("}"): s = s[1:-1].strip()
    m = re.match(r"ctx->int_enable = (\d); (.*)$", s)
    if m: ie = int(m[1]); s = m[2]
    m = re.match(r"^ctx->pc = (0x[0-9A-F]+); SPU_XFER\(ctx, " + MOD + r"_spu_func_(\w{8})\);$", s)
    if m: assert int(m[1], 16) == int(m[2], 16) and ie is None; return ("jmp", int(m[1], 16))
    m = re.match(r"^ctx->pc = ctx->gpr\[(\d+)\]\._u32\[0\]; g_spu_trampoline_fn = spu_indirect_branch; return;$", s)
    if m: return ("ind", int(m[1]), ie)
    m = re.match(r"^RETSELF\((0x[0-9A-F]+)\) SPU_RET\(ctx\);$", s)
    if m: return ("ret", 0, ie, int(m[1], 16))
    if s == "SPU_RET(ctx);": return ("ret", 0, ie)
    m = re.match(r"^SPU_RET_REG\(ctx, (\d+)\);$", s)
    if m: return ("ret", int(m[1]), ie)
    if "spu_unsupported" in s or "spu_stop(ctx)" in s or "ctx->srr0" in s or "0x3FEC0u" in s: return ("old",)
    return None

def canon(s):
    """a line of the register-cached form back to the plain one"""
    if re.match(r"^(uint8_t\* spu_rc_ls|__m128i r\d+ = |u128 r\d+ = |spu_ibf_top: ;)", s) or "goto spu_ibf_top;" in s and "SPU_IBF_" not in s: return ""
    s = re.sub(r"SPU_WR\(ctx, (\d+), r\1\);\s*", "", s); s = re.sub(r"r(\d+) = SPU_RD\(ctx, \1\);\s*", "", s); s = re.sub(r"spu_rc_ls = ctx->ls;\s*", "", s)
    s = re.sub(r"SPU_IBF_SITE\([^()]*\)\s*", "", s); s = re.sub(r"SPU_IBF_RETSELF\(ctx, (0x[0-9A-F]+)u, \w+\)", r"RETSELF(\1)", s); s = re.sub(r"SPU_IBF_CALL\([^()]*\)", "spu_indirect_branch(ctx);", s)
    s = re.sub(r"SPU_VW0\(r(\d+)\)", r"ctx->gpr[\1]._u32[0]", s); s = re.sub(r"SPU_VX16\(r(\d+), (\d)\)", r"ctx->gpr[\1]._u16[\2]", s); s = re.sub(r"SPU_VX32\(r(\d+), (\d)\)", r"ctx->gpr[\1]._u32[\2]", s)
    s = re.sub(r"SPU_U\(r(\d+)\)", r"ctx->gpr[\1]", s); s = re.sub(r"^r(\d+) = SPU_V\((.*)\);$", r"ctx->gpr[\1] = \2;", s)
    return s.replace("_rc_spu_func_", "_spu_func_").strip()

class Bad(Exception): pass
def parse(body):
    out = []; dead = False; self = None
    for l in body.split("\n"):
        s = re.sub(r"/\*.*?\*/;?", "", l).strip()
        if not PM:
            s = canon(s); m = re.match(r"^if \(\(\(ctx->gpr\[(\d+)\]\._u32\[0\] & SPU_LS_MASK\) == (0x[0-9A-F]+)u\) && SPU_IBF_COND.*goto spu_ibf_top; \}$", s)
            if m: self = (int(m[1]), int(m[2], 16)); continue      # a computed branch back to this very block: the branch behind it says the same
        if not s: continue
        m = re.match(r"^(loc_\w+):$", s)
        if m: dead = False; out.append(("label", m[1])); continue
        if dead: continue
        m = re.match(r"^\{ uint32_t _bt = ctx->gpr\[(\d+)\]\._u32\[0\]; ctx->gpr\[(\d+)\] = spu_link\((0x[0-9A-F]+)\); \{ int32_t _si = \(int32_t\)ctx->image_id; ctx->pc = _bt; ctx->host_depth\+\+; spu_indirect_branch\(ctx\);\s*spu_drain_call\(ctx, \3\); .*\} \}$", s)
        if m:   # the target is read before the link is written
            out.append(("op", 129, {int(m[1])}, "r129 = r%s;" % m[1], ("copy", int(m[1])))); out.append(("op", int(m[2]), set(), "r%s = SPU_V(spu_link(%s));" % (m[2], m[3]), ("const", int(m[3], 16))))
            out.append(("icall", 129, int(m[3], 16), False)); continue
        m = re.match(r"^ctx->gpr\[(\d+)\] = spu_link\((0x[0-9A-F]+)\); (\{ ctx->pc = 0x[0-9A-F]+; SPU_XFER\(ctx, \w+\); \})$", s)
        if m: out.append(("op", int(m[1]), set(), "r%s = SPU_V(spu_link(%s));" % (m[1], m[2]), ("const", int(m[2], 16)))); out.append(("term", term(m[3]))); dead = True; continue
        m = re.match(r"^ctx->gpr\[(\d+)\] = spu_link\((0x[0-9A-F]+)\); \{ (.*) \}$", s)
        if m:
            lr, ret, c = int(m[1]), int(m[2], 16), m[3]; out.append(("op", lr, set(), "r%d = SPU_V(spu_link(0x%X));" % (lr, ret), ("const", ret)))
            f = re.search(r"ctx->host_depth\+\+; " + MOD + r"_spu_func_(\w{8})\(ctx\); spu_drain_call\(ctx, (0x\w+)\);", c)
            if f: assert int(f[2], 16) == ret; out.append(("call", int(f[1], 16), ret)); continue
            f = re.search(r"^int32_t _si = \(int32_t\)ctx->image_id; (ctx->int_enable = 1; )?ctx->pc = ctx->gpr\[(\d+)\]\._u32\[0\]; ctx->host_depth\+\+; spu_indirect_branch\(ctx\); spu_drain_call\(ctx, (0x\w+)\);", c.replace(");  spu_drain", "); spu_drain"))
            assert f and int(f[3], 16) == ret, s; out.append(("icall", int(f[2]), ret, bool(f[1]))); continue
        m = re.match(r"^ctx->gpr\[(\d+)\] = (.*);$", s)
        if m:
            d, e = int(m[1]), m[2]; info = None
            k = re.match(r"^spu_ila?\((0x[0-9A-Fa-f]+|\d+)\)$", e)
            if k: info = ("const", int(k[1], 0))
            k = re.match(r"^spu_(?:ai|ori|rotqbyi|rotqmbyi|shlqbyi|roti)\(ctx->gpr\[(\d+)\], 0\)$", e)
            if k: info = ("copy", int(k[1]))
            k = re.match(r"^spu_selb\(ctx->gpr\[(\d+)\], ctx->gpr\[(\d+)\], ctx->gpr\[\d+\]\)$", e)
            if k: info = ("sel", int(k[1]), int(k[2]))
            k = re.match(r"^spu_ls_read128\(ctx, (0x[0-9A-F]+)\)$", e)
            if k: info = ("load", int(k[1], 16))
            k = re.match(r"^spu_ls_read128\(ctx, ctx->gpr\[1\]\._u32\[0\] \+ (-?0x[0-9A-F]+)\)$", e)
            if k and d != 1: info = ("pop", int(k[1], 16))
            k = re.match(r"^spu_ai\(ctx->gpr\[1\], (-?\d+)\)$", e)
            if k and d == 1: info = ("sp", int(k[1]))
            out.append(("op", d, {int(x) for x in G.findall(e)}, "r%d = SPU_V(%s);" % (d, conv(e)), info)); continue
        m = re.match(r"^spu_ls_write128\(ctx, (.*), ctx->gpr\[(\d+)\]\);$", s)
        if m:
            info = ("store", int(m[1], 16), int(m[2])) if re.match(r"^0x[0-9A-F]+$", m[1]) else None
            k = re.match(r"^ctx->gpr\[1\]\._u32\[0\] \+ (-?0x[0-9A-F]+)$", m[1])
            if k: info = ("push", int(k[1], 16), int(m[2]))
            out.append(("op", None, {int(x) for x in G.findall(s)}, conv(s), info)); continue
        if re.match(r"^spu_wrch\(ctx, \w+, ctx->gpr\[\d+\]\);$", s) or s == "spu_arch_fence();": out.append(("op", None, {int(x) for x in G.findall(s)}, conv(s), None)); continue
        m = re.match(r"^if \((ctx->gpr\[(\d+)\]\._u(?:32|16)\[0\] [=!]= 0)\) (.*)$", s)
        if m:
            g = re.match(r"^goto (\w+);$", m[3]); t = ("goto", g[1]) if g else term(m[3]); assert t, s
            out.append(("br", conv(m[1]), {int(m[2])}, t)); continue
        g = re.match(r"^goto (\w+);$", s)
        if g: out.append(("term", ("goto", g[1]))); dead = True; continue
        t = term(s)
        if not t: raise Bad(s[:200])
        if self and t[0] in ("ind", "ret") and t[1] == self[0] and len(t) == 3: t += (self[1],)
        out.append(("term", t)); dead = True
    return out

sites = [0]
def site(): sites[0] += 1; return sites[0] - 1

def rng(a, b): return ((1 << (b - a + 1)) - 1) << a
TAB = {}   # block that ends in `bi` over a jump table -> the addresses in the table
def tables(F, all_):
    """switches: the compiler lays the table of addresses right behind the `bi` that reads it. Which one is taken is still compared at run time; an address that is not here leaves as before"""
    import struct
    img = os.path.join(SPU, "jobmods", MOD + ".bin")
    if "--notab" in A_ or not os.path.exists(img): return
    img = open(img, "rb").read(); w = lambda a: struct.unpack_from(">I", img, a - 0x4000)[0] if 0x4000 <= a <= 0x4000 + len(img) - 4 else -1
    K = {st[4][1] for b in F.values() for st in b if st[0] == "op" and st[4] and st[4][0] == "const" and not st[4][1] & 3}; T = {}
    for k in K:
        n = 0
        while n < 256 and w(k + 4 * n) in all_: n += 1
        if n >= 3: T[k] = [w(k + 4 * j) for j in range(n)]
    O = sorted(all_)
    for p, b in F.items():
        t = b[-1][1] if b and b[-1][0] == "term" else None
        if not t or t[0] != "ind": continue
        d = [x for x in b if x[0] == "op" and x[1] == t[1]]
        if d and "spu_rotqby(" not in d[-1][3]: continue
        q = [x for x in O if x > p]; k = [x for x in T if p < x < (q[0] if q else 1 << 18) + 4]
        if k: TAB[p] = sorted({x for x in T[min(k)] if x in F})
    if TAB: print("switches: " + " ".join("%X:%d" % (p, len(v)) for p, v in sorted(TAB.items())))

class Job:
    """what the functions of a job module read and change: spu_deadregs.py's view of the module, plus the SPU calling convention (a call keeps
    r1 and r80-r127; behind a return only r0-r11 and r80-r127 mean something). The checking build watches both rules (SPU_FU_KEPT, rubbish)."""
    RETN = rng(0, 11) | rng(80, 127); MODA = 1 | rng(2, 79); IND = rng(0, 31) | rng(80, 127)
    def __init__(s, F, theirs, lab, RET):
        s.F, s.theirs = F, theirs; src = open(os.path.join(H, "spu_deadregs.py"), encoding="utf-8").read(); src = src[:src.rindex("main()")]
        a = "s.oddret = set(); st = [n for n, f in F.items() if f.odd0()]"; assert src.count(a) == 1
        src = src.replace(a, "s.oddret = set(); st = [n for n, f in F.items() if f.odd0() and not any(o[0] == 'self' for o in f.ops)]"); g = {"__name__": "x"}; exec(compile(src, "spu_deadregs.py", "exec"), g); s.g = g
        img = os.path.join(SPU, "jobmods", MOD + ".bin"); pre = os.path.join(D, "spu_recomp_rc.c.pre_dead")
        s.m = {}; s.sz = {}; s.callers = collections.Counter(st[1] for b in F.values() for st in b if st[0] == "call"); s.M = None
        if not os.path.exists(pre): s.RETN = s.MODA = s.IND = (1 << 128) - 1; return
        s.M = g["Module"](pre, 0x4000, 0, open(img, "rb").read() if os.path.exists(img) else None); s.m = {}; s.sz = {}
        s.callers = collections.Counter(st[1] for b in F.values() for st in b if st[0] == "call")
    def f(s, pc): return s.M.by.get(pc) if s.M else None
    def livein(s, pc):
        if not s.M: return (1 << 130) - 1
        if not hasattr(s, "l"): s.l = s.flow("live")
        f = s.f(pc); return (1 << 130) - 1 if not f or f.opaque else s.l[f.name] | 3
    def flow(s, what):
        """what = "uses": registers a call of the function may read before it writes them; "live": those some later code may read at its start"""
        M = s.M; U = {n: 0 for n in M.f}; ch = True; A = (1 << 128) - 1
        def ret(f, k):
            if what == "uses": return 1
            for q in range(k - 1, -1, -1):
                o = f.ops[q]
                if o[0] == "def" and o[3][0] == 0: return s.RETN if re.match(r"spu_(link\(|ls_read128\()", o[3][1]) or any(x[0] == "self" for x in f.ops) else s.RETN | M.ind
            return s.RETN | (M.ind if f.name in M.oddret else 0)
        while ch:
            ch = False
            for n, f in M.f.items():
                if f.opaque: v = A
                else:
                    ops = f.ops; L = [0] * (len(ops) + 1); L[-1] = A; c2 = True
                    while c2:
                        c2 = False
                        for k in range(len(ops) - 1, -1, -1):
                            kind, u, d, a, _ = ops[k]; nx = L[k + 1]
                            if kind == "def": v = (nx & ~d) | u
                            elif kind in ("wb", "rl"): v = nx
                            elif kind == "use": v = nx | u
                            elif kind == "if": v = nx | u | L[a]
                            elif kind == "goto": v = L[f.labels[a]]
                            elif kind == "exit": v = U[a]
                            elif kind == "ret": v = u | ret(f, k)
                            elif kind == "retreg": v = u | s.IND
                            elif kind == "ind":
                                how, tg = f.tg[k]; v = u if how != "any" else u | (s.IND if what == "uses" else M.ind)
                                for g in tg: v |= U[g]
                            elif kind == "self": v = nx | u | U[n]
                            elif kind == "call": v = s.uses(M.f[a].addr) | (nx & ~s.mod(M.f[a].addr)) if what == "live" else U[a] | (nx & ~s.mod(M.f[a].addr))
                            elif kind == "icall": v = (nx & ~s.MODA) | s.IND
                            elif kind == "dead": v = 0
                            else: v = A
                            if v != L[k]: L[k] = v; c2 = True
                    v = L[0]
                if v | U[n] != U[n]: U[n] |= v; ch = True
        return U
    def uses(s, pc):
        if not s.M: return (1 << 130) - 1
        if not hasattr(s, "u"): s.u = s.flow("uses")
        f = s.f(pc); return (1 << 130) - 1 if not f or f.opaque else s.u[f.name] | 3
    def need(s, pc, t, odd):
        f = s.f(pc)
        if not f or f.opaque: return (1 << 130) - 1
        if t[0] == "jmp": return s.livein(t[1])
        if t[0] == "ret": return s.RETN | 1 << t[1] | (s.M.ind if odd else s.IND if t[1] else 0)
        if t[0] == "ind": return s.M.ind | 1 << t[1]
        return (1 << 130) - 1
    def closure(s, e):
        """blocks reached by jumps, statements, and whether all of them are known and only return"""
        if e in s.sz: return s.sz[e]
        S = set(); t = [e]; n = 0; clean = True
        while t:
            x = t.pop()
            if x in S: continue
            S.add(x)
            if x not in s.F: clean = False; continue
            const = {}
            for st in s.F[x]:
                n += st[0] in ("op", "br")
                if st[0] == "op" and st[1] is not None: const[st[1]] = st[4][1] if st[4] and st[4][0] == "const" else None
                if st[0] == "icall": clean = False
                j = st[3] if st[0] == "br" else st[1] if st[0] == "term" else None
                if not j: continue
                if j[0] == "jmp": t.append(j[1])
                elif j[0] == "ind":
                    if const.get(j[1]) in s.F: t.append(const[j[1]])
                    elif x in TAB: t += TAB[x]; clean = False
                    else: clean = False
                elif j[0] == "ret" and (j[1] or len(j) > 3): clean = False
                elif j[0] == "old": clean = False
        s.sz[e] = S, n, clean; return s.sz[e]
    def inline(s, e):
        if not hasattr(s, "inl"): s.inl = {}
        if e in s.inl: return s.inl[e]
        s.inl[e] = False   # while it is being looked at: a function that calls itself stays a call
        S, n, clean = s.closure(e)
        if clean and all(st[0] != "call" or s.inline(st[1]) for x in S for st in s.F[x]):
            n += sum(s.closure(st[1])[1] for x in S for st in s.F[x] if st[0] == "call"); s.inl[e] = n <= INLINE or (s.callers[e] == 1 and n <= INLINE1)
        return s.inl[e]
    def mod(s, e, seen=None):
        """registers a call of e may change"""
        if e in s.m: return s.m[e]
        A = (1 << 130) - 1
        if not s.M: return A
        top = seen is None; seen = seen if seen is not None else set(); m = 0; t = [e]
        while t:
            x = t.pop()
            if x in seen: continue
            seen.add(x); f = s.f(x)
            if not f or f.opaque: m = A; break
            for k, o in enumerate(f.ops):
                if o[0] == "def": m |= o[2]
                elif o[0] == "exit": t.append(s.M.f[o[3]].addr)
                elif o[0] == "call": t.append(s.M.f[o[3]].addr)
                elif o[0] in ("icall", "leave", "retreg", "self"): m = A
                elif o[0] == "ind":
                    how, tg = f.tg[k]
                    if how == "any": m = A
                    else: t += [s.M.f[g].addr for g in tg]
            if m == A: break
        if top: m &= s.MODA; s.m[e] = m
        return m
    def entries(s):
        ref = {st[1] for b in s.F.values() for st in b if st[0] == "call"}; stat = set(ref)
        for b in s.F.values():
            for st in b:
                t = st[3] if st[0] == "br" else st[1] if st[0] == "term" else None
                if t and t[0] == "jmp": stat.add(t[1])
        E = {x for x in ref if x in s.F and not s.inline(x)} | {x for x in s.F if x not in stat}
        for x, b in s.theirs.items(): E |= {int(y, 16) for y in re.findall(r"SPU_XFER\(ctx, " + MOD + r"_rc_spu_func_(\w{8})\)", b)}
        inc = os.path.join(D, "spu_regions.inc")
        if os.path.exists(inc): E |= {int(y, 16) for y in re.findall(r"SPU_XFER\(ctx, " + MOD + r"_rc_spu_func_(\w{8})\)", open(inc, encoding="latin-1").read())}
        E = {x for x in E if x in s.F}
        if "--hot" in A_:
            import json
            hn = A_[A_.index("--hot") + 1]; J = json.load(open(hn if hn.endswith(".json") else os.path.join(H, "..", "build", hn + ".perfil.json"))); hot = collections.Counter({int(x, 16): v for x, v in J.get(MOD, {}).items()})
            for t in J.get("threads", []):
                for f, v in t["f"].items():
                    m = re.match(re.escape(MOD) + r"_rc_spu_func_(\w{8})$", f)
                    if m: hot[int(m[1], 16)] += v
            tot = sum(hot.values()); E = {x for x in E if sum(hot[y] for y in s.closure(x)[0]) > tot * 0.002}
            cold = sum(v for x, v in hot.items() if not any(x in s.closure(e)[0] for e in E)); print("hot: %d entries; %.1f %% of the module's samples lie outside of them" % (len(E), 100.0 * cold / tot))
        E = sorted((e for e in E if s.closure(e)[1] >= 8), key=lambda e: (-s.closure(e)[1], e)); G = []   # entries into much the same code share one function
        size = lambda S: sum(1 for x in S if x in s.F for st in s.F[x] if st[0] in ("op", "br"))
        for e in E:
            S = s.closure(e)[0]
            for g in G:
                if 2 * len(S & g[1]) >= min(len(S), len(g[1])) and size(S | g[1]) <= BIG * 2 // 3: g[0].append(e); g[1] |= S; break
            else: G.append([[e], set(S)])
        return [("%s_fz_%05X" % (SHORT, min(g[0])), sorted(g[0]), False) for g in sorted(G, key=lambda g: min(g[0]))]

def main():
    a = sys.argv[1:]; rc = os.path.join(D, "spu_recomp_rc.c"); s0 = open(rc, encoding="latin-1", newline="").read(); nl = "\r\n" if "\r\n" in s0 else "\n"
    clean = re.sub(r"[^\n]*" + re.escape(MARK) + r"\r?\n", "", s0)
    if "--undo" in a: open(rc, "w", encoding="latin-1", newline="").write(clean); print("undone"); return
    F = {}; theirs = {}; ALL = (1 << 130) - 1
    if PM:
        src = open(os.path.join(D, "spu_recomp.c"), encoding="latin-1").read().replace("\r", "")
        for m in re.finditer(r"^void " + MOD + r"_spu_func_(\w{8})\(spu_context\* ctx\) \{\n(.*?)^\}\n", src, re.S | re.M): F[int(m[1], 16)] = parse(m[2])
    else:
        for m in re.finditer(r"^void " + MOD + r"_rc_spu_func_(\w{8})\(spu_context\* ctx\) \{\n(.*?)^\}\n", clean.replace("\r", ""), re.S | re.M):
            pc = int(m[1], 16)
            if "ice_" in m[2] or "ICE_" in m[2] or "SPU_RGN_ENTER" in m[2]: theirs[pc] = m[2]; continue
            try: F[pc] = parse(m[2])
            except Bad as e: theirs[pc] = m[2]; print("left alone: %X (%s)" % (pc, str(e)[:120])); continue
            if any(st == ("term", ("old",)) or st[0] == "br" and st[3] == ("old",) for st in F[pc]): theirs[pc] = m[2]; del F[pc]   # ends in a stop: the whole block stays old
    everything = set(F) | set(theirs)
    if not PM: tables(F, everything)
    F = {p: b for p, b in F.items() if not (len(b) == 1 and b[0] == ("term", ("old",)))}
    lab = {(p, st[1]): i for p, b in F.items() for i, st in enumerate(b) if st[0] == "label"}
    RET = {st[2]: (p, i + 1) for p, b in F.items() for i, st in enumerate(b) if st[0] in ("call", "icall")}
    at = lambda x: (x, 0) if x in F else RET.get(x)
    refs = set(); job = None if PM else Job(F, theirs, lab, RET)
    for p, b in F.items():
        for st in b:
            if st[0] == "call": refs.add(st[1])
            if st[0] == "op" and st[4] and st[4][0] == "const": refs.add(st[4][1])
            t = st[3] if st[0] == "br" else st[1] if st[0] == "term" else None
            if t and t[0] == "jmp": refs.add(t[1])
    orph = [] if job else sorted(p for p in F if p not in refs and p not in MAIN + SVC + [IRQ, 0xA60, 0xA90, 0xAAC, 0x3FEC0] or p == 0x2310)   # the table of command handlers (LS 0x15B0): the blocks nothing else refers to, and 2310 for the unused numbers
    code = set(F) | set(RET); print("%d blocks%s, %d return points%s" % (len(F), ", %d more left to spu_region.py, patch_ice.py or the old form" % len(theirs) if job else "", len(RET), "" if job else "; command handlers: " + " ".join("%X" % x for x in orph)))
    # reached through a register the exploration does not know
    def explore(entries, irq, most=0):
        """states = (place, constants held by registers and fixed local-store words) -> [(kind, place', constants')]"""
        S = {}; todo = [((e, 0), (("sp", 0),)) if e in F else (RET[e], (("m1500", 0x2CA8), ("sp", 0))) for e in entries]; ent = list(todo)   # 3258 is behind the call of the job, in 31C8
        while todo and not (most and len(S) >= most):
            q = todo.pop()
            if q in S: continue
            (p, i), env = q; b = F[p]; out = []
            if irq and (p, i) == (IRQ_END, 0): S[q] = ("done", []); continue
            if i >= len(b): raise Exception("runs out of %X" % p)
            st = b[i]; E = dict(env); fz = lambda e: tuple(sorted(e.items(), key=str))
            def jump(t, E):
                """-> (kind, [(label for the test or None, state)])"""
                if t[0] == "goto": return [(None, ((p, lab[(p, t[1])]), fz(E)))]
                if t[0] == "jmp":
                    if t[1] not in F: return None
                    return [(None, ((t[1], 0), fz(E)))]
                if t[0] in ("ind", "ret"):
                    c = E.get(t[1])
                    if isinstance(c, tuple):   # one of these, or (-1) something unknown: a loop closed by r = selb(way out, loop head, more)
                        return [(x, (at(x), fz({k: v for k, v in E.items() if k != t[1] and not str(k).startswith("s")}))) for x in c if x != -1 and at(x)]
                    if c is not None and at(c): return [(c, (at(c), fz(E)))]
                    if t[0] == "ind" and p in TAB: return [(c, ((c, 0), fz({k: v for k, v in E.items() if k != t[1]}))) for c in TAB[p]]
                    if t[0] == "ind" and t[1] == 6 and not job: return [(c, ((c, 0), fz({k: v for k, v in E.items() if k != 6}))) for c in orph]
                    if len(t) > 3 and t[3] in F: return [(t[3], ((t[3], 0), fz({k: v for k, v in E.items() if k != t[1] and not str(k).startswith("s")})))]   # `bi $r0` as a loop branch (the stack pointer moves in every turn, taken back by the exit)
                    return []
                return None
            if st[0] == "label": out = [(None, ((p, i + 1), env))]
            elif st[0] == "op":
                _, d, u, txt, info = st; v = None
                if info and info[0] == "const" and info[1] in code: v = info[1]
                elif info and info[0] == "copy": v = E.get(info[1])
                elif info and info[0] == "sel" and job:
                    v = set()
                    for x in info[1:]: q_ = E.get(x, -1); v |= set(q_) if isinstance(q_, tuple) else {q_}
                    v = None if v == {-1} else tuple(sorted(v)) if len(v) > 1 else v.pop()
                elif info and info[0] == "load": v = E.get("m%X" % info[1])
                elif info and info[0] == "pop" and "sp" in E: v = E.get("s%d" % (E["sp"] + info[1]))
                if job and d == 0:
                    E.pop("k0", None)
                    if not (info and info[0] in ("const", "load", "pop", "copy")) and "ls_read128" not in txt and v is None: E["k0"] = 1
                if info and info[0] == "sp" and "sp" in E: E["sp"] += info[1]
                elif d == 1: E.pop("sp", None)
                if abs(E.get("sp", 0)) > 4096: E.pop("sp")
                if info and (info[0] == "store" or info[0] == "push" and "sp" in E):
                    k = "m%X" % info[1] if info[0] == "store" else "s%d" % (E["sp"] + info[1]); x = E.get(info[2]); E.pop(k, None)
                    if x is not None: E[k] = x
                if d is not None:
                    E.pop(d, None)
                    if v is not None: E[d] = v
                out = [(None, ((p, i + 1), fz(E)))]
            elif st[0] == "call" and job and not job.inline(st[1]): out = [(None, ((p, i + 1), fz({k: v for k, v in E.items() if isinstance(k, str) and k != "k0" or not isinstance(k, str) and not (job.mod(st[1]) >> k) & 1})))]
            elif st[0] == "call": out = [(None, ((st[1], 0), env))]
            elif st[0] == "icall": out = [(None, ((p, i + 1), fz({k: v for k, v in E.items() if isinstance(k, str)})))]
            elif st[0] == "br":
                j = jump(st[3], E); out = [(None, ((p, i + 1), env))] + (j if j else [])
            elif st[0] == "term": out = jump(st[1], E) or []
            S[q] = (st[0], out); todo += [x for _, x in out]
        return S, ent
    text = ["/* GENERATED by src/spu_fuse.py from this module's spu_recomp.c -- from the game's code, never into git */", "#if defined(SPU_FUSE_CHECKING)", "#pragma push_macro(\"spu_wrch\")", "#undef spu_wrch", "#define spu_wrch spu_fuchk_w", "#define spu_rdch spu_fuchk_r", "#define spu_rchcnt spu_fuchk_c", "#endif"]
    hooked = []; total = 0; sizes = []; entry_mod = {}; kept_n = [0, 0]
    for name, entries, irq in job.entries() if job else (("irq", [IRQ], True), ("main", MAIN, False), ("svc", SVC, False)):
        S, ent = explore(entries, irq, 60000 if job else 0); states = list(S)
        if job and len(S) >= 60000: print("%s: too many combinations, left alone" % name); continue
        # which known constants matter later: backwards over the explored states
        need = {q: frozenset() for q in S}; pred = collections.defaultdict(set)
        for q, (k, out) in S.items():
            for _, x in out: pred[x].add(q)
        work = collections.deque(states)
        while work:
            q = work.popleft(); (p, i), env = q; k, out = S[q]; st = F[p][i] if i < len(F[p]) else None; n = set()
            for _, x in out: n |= need[x]
            if st and k != "done":
                if st[0] == "op":
                    _, d, u, txt, info = st
                    ssp = env[-1][1] if env and env[-1][0] == "sp" else dict(env).get("sp"); slot = lambda f: "m%X" % f[1] if f[0] in ("store", "load") else "s%d" % (ssp + f[1]) if f[0] in ("push", "pop") and ssp is not None else None
                    if info and info[0] in ("store", "push") and slot(info) in n: n.discard(slot(info)); n.add(info[2])
                    if d == 0: n.discard("k0")
                    if d is not None and d in n:
                        n.discard(d)
                        if info and info[0] == "copy": n.add(info[1])
                        if info and info[0] == "sel": n |= {info[1], info[2]}
                        if info and info[0] in ("load", "pop") and slot(info): n.add(slot(info))
                t = st[3] if st[0] == "br" else st[1] if st[0] == "term" else None
                if t and t[0] in ("ind", "ret"): n.add(t[1])
                if t and t[0] == "ret": n.add("k0")
                if st[0] == "icall": n = {x for x in n if isinstance(x, str)}
                if k == "call" and out[0][1][0] == (p, i + 1): n = {x for x in n if isinstance(x, str) and x != "k0" or not isinstance(x, str) and not (job.mod(st[1]) >> x) & 1}
            if n != need[q]: need[q] = frozenset(n); work.extend(pred[q])
        key = lambda q: (q[0], tuple((k, v) for k, v in q[1] if k in need[q])); M = {}
        for q in states: M.setdefault(key(q), q)
        N = {}   # merged node -> (statement, [(test, node)])
        for k0, q in M.items():
            kd, out = S[q]; N[k0] = (kd, [(c, key(x)) for c, x in out])
        ent = [key(e) for e in ent]
        out_call = lambda k: N[k][0] == "call" and N[k][1][0][1][0] == (k[0][0], k[0][1] + 1)
        if job:   # what each entry's own code can change, path by path, against the rule the callers go by (job.mod): a caller keeps the others in its locals
            for e0, e in zip(entries, ent):
                R = set(); t = [e]; chg = 0
                while t:
                    k = t.pop()
                    if k in R: continue
                    R.add(k); kd, out = N[k]; t += [x for _, x in out]; (p, i), _ = k
                    if kd == "op" and F[p][i][1] is not None and F[p][i][1] < 128: chg |= 1 << F[p][i][1]
                    if kd == "icall": chg |= job.MODA
                    if out_call(k): chg |= job.mod(F[p][i][1])
                entry_mod[e0] = chg & job.MODA; bad = chg & job.MODA & ~job.mod(e0); kept_n[0] += 1
                if bad: kept_n[1] += 1; print("MORE THAN PROMISED: %X changes %s" % (e0, [r for r in range(128) if bad >> r & 1]))
        if job and sum(1 for k in N if N[k][0] in ("op", "br")) > BIG: print("%-8s too big: %d statements" % (name, len(N))); continue
        # registers: changed since the last point where all of them were in ctx->gpr; needed later
        dirty = {k: 0 for k in N}; P = collections.defaultdict(set)
        for k, (kd, out) in N.items():
            for _, x in out: P[x].add(k)
        def leaves(k):
            kd, out = N[k]; (p, i), _ = k
            if kd == "done": return False
            st = F[p][i]; t = st[3] if st[0] == "br" else st[1] if st[0] == "term" else None
            return st[0] == "icall" or out_call(k) or bool(t and t[0] in ("ind", "ret", "old")) or bool(t and t[0] == "jmp" and t[1] not in F)
        work = collections.deque(N)
        while work:
            k = work.popleft(); kd, out = N[k]; (p, i), _ = k; o = dirty[k]
            if kd == "op":
                d = F[p][i][1]; o |= 1 << d if d is not None else 0
            if kd == "icall": o = o & ~(job.MODA | job.IND | 3 << 128) if job else 0
            if out_call(k): o &= ~(job.mod(F[p][i][1]) | job.uses(F[p][i][1]))
            for _, x in out:
                if o & ~dirty[x]: dirty[x] |= o; work.append(x)
        def need_out(k):
            """registers somebody reads behind this way out"""
            if not job: return ALL
            (p, i), _ = k; st = F[p][i]
            if st[0] == "call": return job.uses(st[1])
            if st[0] == "icall": return job.IND | 3 << 128
            return job.need(p, st[3] if st[0] == "br" else st[1], dict(k[1]).get("k0"))
        live = {k: 0 for k in N}; work = collections.deque(N)
        while work:
            k = work.popleft(); kd, out = N[k]; (p, i), _ = k; o = 0
            if kd != "done":
                for _, x in out: o |= live[x]
                st = F[p][i]
                if kd == "icall": o = o & ~job.MODA if job else 0
                if out_call(k): o &= ~job.mod(st[1])
                if not irq and leaves(k): o |= dirty[k] & need_out(k)
                if kd == "op":
                    if st[1] is not None: o &= ~(1 << st[1])
                    for r in st[2]: o |= 1 << r
                if kd == "br":
                    for r in st[2]: o |= 1 << r
                t = st[3] if kd == "br" else st[1] if kd == "term" else None
                if t and t[0] in ("ind", "ret"): o |= 1 << t[1]
                if kd == "icall": o |= 1 << st[1]
            if o != live[k]: live[k] = o; work.extend(P[k])
        bits = lambda m: [r for r in range(130) if (m >> r) & 1]
        used = 0
        for k in N:
            used |= live[k]
            if N[k][0] == "op" and F[k[0][0]][k[0][1]][1] is not None: used |= 1 << F[k[0][0]][k[0][1]][1]
        # layout: follow the fall-through
        order = []; done = set(); stack = list(reversed(ent))
        while stack:
            k = stack.pop()
            while k is not None and k not in done:
                done.add(k); order.append(k); kd, out = N[k]; nx = None
                if out:
                    nx = out[0][1]; stack += [x for _, x in reversed(out[1:])]
                k = nx
        idx = {k: n for n, k in enumerate(order)}; tgt = set(ent); W = []; w = W.append
        L = lambda k: "L%d_%X" % (idx[k], k[0][0])
        wb = lambda k: "" if irq else " ".join("SPU_WR(ctx, %d, r%d);" % (r, r) for r in bits(dirty[k] & need_out(k)) if r < 128)
        def kept(k):    # registers that stay in their locals over a call: written back only in the checking build, which looks whether they come back the same
            kd, out = N[k]
            if not job or kd not in ("call", "icall"): return 0
            return live[out[0][1]] & ~(job.MODA if kd == "icall" else job.mod(F[k[0][0]][k[0][1]][1])) & ((1 << 128) - 1)
        keep_wb = lambda k: " ".join("SPU_WR(ctx, %d, r%d);" % (r, r) for r in bits(kept(k) & dirty[k] & ~need_out(k)))
        keep_ck = lambda k: " ".join("SPU_FU_KEPT(ctx, %d, r%d, 0x%X)" % (r, r, k[0][0]) for r in bits(kept(k)))
        def stale(k):   # registers whose value in ctx->gpr is old and stays old
            m = dirty[k] & ~need_out(k) & ~kept(k); t = "0x%Xull", "0x%Xull"
            if job: t = "SPU_FU_M(0x%Xull, fu_lo)", "SPU_FU_M(0x%Xull, fu_hi)"   # several entries share a function: only what the one that was taken can change
            return ", ".join(t) % (m & ((1 << 64) - 1), (m >> 64) & ((1 << 64) - 1))
        def may(e): m = (entry_mod[e] | ~job.MODA) & ((1 << 128) - 1); return "SPU_FU_WB(fu_lo = 0x%Xull; fu_hi = 0x%Xull;) " % (m & ((1 << 64) - 1), m >> 64)
        def go(k, frm):
            tgt.add(k); g = "goto %s;" % L(k)
            if job and idx[k] <= idx[frm]: g = "{ SPU_FU_BACK(ctx, %s) %s }" % ("SPU_RD(ctx, 1)", g)   # a loop: the next job's interrupt may be waiting
            return g
        def leave(k, t):
            if irq: return "SPU_FUSE_LOST(ctx, 0x%X);" % k[0][0]
            if PM and t[0] == "ret": return "if (SPU_VW0(r%d) - 0xA00u < 0x2D00u) SPU_FUSE_LOST(ctx, 0x%X); " % (t[1], k[0][0]) + leave_(k, t)
            return leave_(k, t)
        def leave_(k, t):
            if t[0] == "ret": return wb(k) + (" ctx->int_enable = %d;" % t[2] if t[2] is not None else "") + " SPU_FU_END(ctx, SPU_FU_RET, SPU_VW0(r%d), %s); %s" % (t[1], stale(k), "SPU_RET(ctx);" if t[1] == 0 else "SPU_RET_REG(ctx, %d);" % t[1])
            if t[0] == "ind" and job: sites[0] += 1; return wb(k) + (" SPU_WR(ctx, %d, r%d);" % (t[1], t[1]) if not (dirty[k] & need_out(k)) >> t[1] & 1 else "") + (" ctx->int_enable = %d;" % t[2] if t[2] is not None else "") + " SPU_FU_END(ctx, SPU_FU_RET, SPU_VW0(r%d), %s); SPU_FU_SITE(ctx, %d, s_fuse_c[%d], %s_ibf_find)" % (t[1], stale(k), t[1], sites[0] - 1, MOD)
            if t[0] == "ind": return wb(k) + (" ctx->int_enable = %d;" % t[2] if t[2] is not None else "") + " SPU_FU_END(ctx, SPU_FU_RET, SPU_VW0(r%d), 0, 0); ctx->pc = SPU_VW0(r%d); g_spu_trampoline_fn = spu_indirect_branch; return;" % (t[1], t[1])
            assert t[0] == "jmp" or not any(q[0] == "op" for q in F[k[0][0]][:k[0][1]]) or PM and k[0][0] in (0x1510,), "%X leaves in the middle" % k[0][0]
            x = t[1] if t[0] == "jmp" else k[0][0]
            if job and t[0] == "jmp": return wb(k) + " SPU_FU_END(ctx, SPU_FU_JMP, 0x%X, %s); ctx->pc = 0x%X; SPU_XFER(ctx, %s_rc_spu_func_%08X);" % (x, stale(k), x, MOD, x)
            return wb(k) + " SPU_FU_LOST(ctx); ctx->pc = 0x%X; g_spu_trampoline_fn = spu_indirect_branch; return;" % x
        def jump(k, t, out, ind):
            """a transfer: out = [(address to compare with, node)]"""
            if t[0] in ("goto", "jmp") and out: w(ind + go(out[0][1], k)); return
            if t[0] in ("ind", "ret") and out:
                ie = t[2]
                if ie == 1: w(ind + "ctx->int_enable = 1; if (SPU_FU_PEND(ctx)) { SPU_FU_WB(%s) SPU_FU_IRQ(ctx, %s, %s, %s, %s); } else SPU_FU_NOIRQ(ctx);" % (" ".join("SPU_WR(ctx, %d, r%d);" % (r, r) for r in bits(dirty[k] & live[k]) if r < 128), "SPU_RD(ctx, 1)" if job else "r1", "SPU_VW0(r%d)" % t[1], "spu_fuse_job_irq" if job else "pm_fuse_irq",
                    (lambda m: "0x%Xull, 0x%Xull" % (m & ((1 << 64) - 1), (m >> 64) & ((1 << 64) - 1)))(dirty[k] & ~live[k])))
                elif ie == 0: w(ind + "ctx->int_enable = 0;")
                if len(out) == 1: w(ind + "if (__builtin_expect(SPU_VW0(r%d) == 0x%X, 1)) %s" % (t[1], out[0][0], go(out[0][1], k)))
                else:
                    w(ind + "switch (SPU_VW0(r%d)) {" % t[1])
                    for c, x in out: w(ind + "case 0x%X: %s" % (c, go(x, k)))
                    w(ind + "default: break; }")
                w(ind + leave(k, ("ind" if t[0] == "ind" else "ret", t[1], None))); return
            w(ind + leave(k, t))
        for n, k in enumerate(order):
            kd, out = N[k]; (p, i), _ = k; w((k,)); nxt = order[n + 1] if n + 1 < len(order) else None
            if kd == "done": w("    SPU_FU_IRQEND(ctx); return;"); continue
            st = F[p][i]
            if kd == "op": w("    " + st[3])
            if kd == "br":
                w("    if (%s) {" % st[1]); jump(k, st[3], out[1:], "        "); w("    }")
            if kd == "term": jump(k, st[1], out, "    "); continue
            if kd == "call" and out_call(k):
                c = st[1]; md = job.mod(c); after = live[out[0][1]]
                w("    " + wb(k)); w("    SPU_FU_WB(%s) SPU_FU_END(ctx, SPU_FU_CALL, 0x%X, %s); { int32_t _si = (int32_t)ctx->image_id; ctx->host_depth++; %s_rc_spu_func_%08X(ctx); spu_drain_call(ctx, 0x%X); ctx->host_depth--; spu_img_restore(ctx, _si); }" % (keep_wb(k), st[2], stale(k), MOD, c, st[2]))
                w("    spu_rc_ls = ctx->ls; SPU_FU_WB(%s) SPU_FU_BEG(ctx, 0x%X); %s" % (keep_ck(k), st[2], " ".join("r%d = SPU_RD(ctx, %d);" % (r, r) for r in bits(after & md) if r < 128)))
            if kd == "icall":
                rl = " ".join("r%d = SPU_RD(ctx, %d);" % (r, r) for r in bits(live[out[0][1]] & (job.MODA if job else ALL)))
                w("    " + wb(k)); w("    " + ("SPU_FU_WB(%s) " % keep_wb(k) if job else "") + "{ int32_t _si = (int32_t)ctx->image_id; const uint32_t _t = SPU_VW0(r%d); SPU_FU_END(ctx, SPU_FU_CALL, 0x%X, %s);" % (st[1], st[2], stale(k)))
                if st[3]: w("      ctx->int_enable = 1; if (SPU_FU_PEND(ctx)) SPU_FU_IRQC(ctx, r1, pm_fuse_irq);")
                w("      ctx->pc = _t; ctx->host_depth++; %s spu_drain_call(ctx, 0x%X); ctx->host_depth--; spu_img_restore(ctx, _si); }" % ("SPU_IBF_CALL(ctx, s_fuse_c[%d], %s_ibf_find)" % (site(), MOD) if job else "spu_indirect_branch(ctx);", st[2]))
                w("    spu_rc_ls = ctx->ls; %sSPU_FU_BEG(ctx, 0x%X); %s" % ("SPU_FU_WB(%s) " % keep_ck(k) if job else "", st[2], rl))
            if out and out[0][1] != nxt: w("    " + go(out[0][1], k))
        body = []
        for x in W:
            if isinstance(x, tuple):
                if x[0] in tgt: body.append("%s: ;" % L(x[0]))
            else: body.append(x)
        regs = bits(used); le = {e: bits(live[e]) for e in ent}
        if irq:
            sv = [x for x in le[ent[0]] if x != 1]; assert set(sv) <= {80, 81}, le   # those two are only saved and given back
            text.append("static __attribute__((noinline)) void pm_fuse_irq(spu_context* ctx, __m128i r1)\n{\n    uint8_t* spu_rc_ls = ctx->ls; __m128i %s;\n    ctx->int_enable = 0; SPU_FU_IRQBEG(ctx, r1, 0x%X); goto %s;" % (", ".join("r%d" % r for r in regs if r != 1), IRQ, L(ent[0])) + "")
            text[-1] = text[-1].replace("    ctx->int_enable = 0;", "    " + " ".join("r%d = _mm_setzero_si128();" % x for x in sv) + " ctx->int_enable = 0;", 1)
        elif job:
            total += len(N); sizes.append((len(N), "%X" % entries[0])); hooked += [(e, name, 8) for e in entries]; text.append("/* %d statements */" % len(N))
            if len(entries) > 1:
                text.append("static void %s(spu_context* ctx)\n{\n    uint8_t* spu_rc_ls = ctx->ls; __m128i %s; SPU_FU_WB(uint64_t fu_lo, fu_hi;)\n    SPU_FU_BEG(ctx, ctx->pc);\n    switch (ctx->pc & SPU_LS_MASK) {" % (name, ", ".join("r%d" % r for r in regs) or "r0"))
                for e, e0 in zip(ent, entries): text.append("    case 0x%X: %s goto %s;" % (e0, may(e0) + " ".join("r%d = SPU_RD(ctx, %d);" % (r, r) for r in le[e]), L(e)))
                text.append("    default: __builtin_unreachable(); }")
            else: text.append("static void %s(spu_context* ctx)\n{\n    uint8_t* spu_rc_ls = ctx->ls; __m128i %s; SPU_FU_WB(uint64_t fu_lo, fu_hi;)\n    SPU_FU_BEG(ctx, 0x%X); %s goto %s;" % (name, ", ".join("r%d" % r for r in regs) or "r0", entries[0], may(entries[0]) + " ".join("r%d = SPU_RD(ctx, %d);" % (r, r) for r in le[ent[0]]), L(ent[0])))
        else:
            text.append("static void pm_fuse_%s(spu_context* ctx)\n{\n    uint8_t* spu_rc_ls = ctx->ls; __m128i %s;\n    SPU_FU_BEG(ctx, ctx->pc);\n    switch (ctx->pc & SPU_LS_MASK) {" % (name, ", ".join("r%d" % r for r in regs)))
            for e, e0 in zip(ent, entries): text.append("    case 0x%X: %s goto %s;" % (e0, " ".join("r%d = SPU_RD(ctx, %d);" % (r, r) for r in le[e]), L(e)))
            text.append("    default: __builtin_unreachable(); }")
        text += body + ["}"]
        if job: continue
        print("%-5s %5d states -> %4d statements of %4d in %3d blocks; loads at entry %s; leaves open: %s" % (name, len(S), len(N), sum(len(F[p]) for p in {k[0][0] for k in N}), len({k[0][0] for k in N}), {"%X" % e0: len(le[e]) for e, e0 in zip(ent, entries)},
              " ".join(sorted({"%X:%s" % (k[0][0], (lambda t: "%s r%s" % (t[0], t[1]) if len(t) > 1 else t[0])(F[k[0][0]][k[0][1]][3] if N[k][0] == "br" else F[k[0][0]][k[0][1]][1])) for k in N if N[k][0] in ("br", "term") and leaves(k) and not (N[k][1][1:] if N[k][0] == "br" else N[k][1])}))))
    if job:
        print("registers: %d entries looked at path by path, %d change more than their callers count on" % tuple(kept_n))
        print("%s: %d functions with %d entries, %d statements, %d computed ways out" % (MOD, len(sizes), len(hooked), total, sites[0])); print("largest: " + " ".join("%s:%d" % (e, n) for n, e in sorted(sizes, reverse=True)[:14]))
        text.insert(1, "#include \"spu_ibf.h\"\nstatic SPU_THREAD_LOCAL uint32_t s_fuse_c[%d];" % max(1, sites[0]))
    if "--list" in a: return
    text += ["#if defined(SPU_FUSE_CHECKING)", "#undef spu_rdch", "#undef spu_rchcnt", "#pragma pop_macro(\"spu_wrch\")", "#endif"]
    open(os.path.join(D, "spu_fused.inc"), "w", encoding="latin-1", newline="").write(("\n".join(text) + "\n").replace("\n", nl))
    c = clean.replace("\r\n", "\n"); first = re.search(r"^void " + MOD + r"_rc_spu_func_\w{8}\(spu_context\* ctx\) \{$", c, re.M).start()
    c = c[:first] + "#include \"spu_fuse.h\"   %s\n#include \"spu_fused.inc\"   %s\n" % (MARK, MARK) + ("" if job else "SPU_FUSE_CTOR(pm_fuse_irq, pm_fuse_main)   %s\n" % MARK) + c[first:]
    for e, f, bit in hooked if job else [(x, "pm_fuse_main", 2) for x in MAIN if x in F] + [(x, "pm_fuse_svc", 4) for x in SVC]:
        h = "void %s_rc_spu_func_%08X(spu_context* ctx) {\n" % (MOD, e); assert c.count(h) == 1, h
        c = c.replace(h, h + "        if (SPU_FUSE_ON(%d)) { ctx->pc = 0x%X; __attribute__((musttail)) return %s(ctx); }   %s\n" % (bit, e, f, MARK))
    open(rc, "w", encoding="latin-1", newline="").write(c.replace("\n", nl)); print("spu_fused.inc written, %d entries hooked" % (len(hooked) if job else len(MAIN) + len(SVC)))
main()
