r"""Loops of the lifted SPU job modules as one C function each (runtime side: ps3recomp/runtime/spu/spu_rgn.h).
  spu_region.py <hops.json> [--mod jobmod_x,...] [--min hops per frame] [--list]     writes spu/<module>/spu_regions.inc, hooks it into spu_recomp_rc.c
  spu_region.py --undo [--mod ...]
hops.json: {"frames": n, "window": {"<function> <target pc> <kind>": count}} (kinds 0 direct, 1 computed, 2 return, 3 computed call, 5 `bi r0` loop test).
A region = the blocks of one strongly connected part of the observed hop graph, only blocks without calls and channel ops. The generated C keeps
every SPU operation as the lifter wrote it; only where registers live changes. Nothing depends on the observation for correctness: a branch to a
target that was never seen leaves the region the old way. Constants (--const file) turn registers that always hold the same value on entry into C constants behind a check."""
import collections, json, os, re, sys
sys.setrecursionlimit(1 << 20)
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "..", "reborn", "infamous-recomp", "spu"); MARK = "/* spu_region.py */"
BITS = {}   # module -> bit, in the order of BITORDER
BITORDER = ["jobmod_2e6aac472eee_eC2C0", "jobmod_50f371dc382d_e3D90", "jobmod_e8de8458194f_eDF40", "jobmod_d46637430ef9_e5BB8", "jobmod_44377568bd76_e0080", "jobmod_542edebc6499_e0080",
            "jobmod_42f77b31ebf2_e0080", "jobmod_6cbbde2f1bfc_e9D68", "jobmod_0308a0f1346d_e4E10", "jobmod_54e4b59fdaf0_e2128"]
BAR = re.compile(r"spu_wrch|spu_rdch|spu_rchcnt|spu_drain_call|SPU_IBF_CALL|spu_stop|spu_unsupported|ice_|spu_plug|spu_img_restore")
WB1 = re.compile(r"ctx->gpr\[(\d+)\] = r(\d+);\s*"); REG = re.compile(r"\br(\d{1,3})\b")

def functions(src, mod):
    out = collections.OrderedDict()
    for m in re.finditer(r"^void " + mod + r"_rc_spu_func_(\w{8})\(spu_context\* ctx\) \{\n(.*?)^\}\n", src, re.S | re.M): out[int(m[1], 16)] = m[2]
    return out

class Bad(Exception): pass
def cut_wb(s):
    regs = []
    while True:
        m = WB1.match(s)
        if not m: return regs, s
        if m[1] != m[2]: raise Bad("odd write-back")
        regs.append(int(m[1])); s = s[m.end():]

def term(s, wb):
    """a transfer of control (behind its write-back) -> dict, or None"""
    s = s.strip(); w, s = cut_wb(s); t = {"wb": set(wb) | set(w), "ie": None}
    m = re.match(r"ctx->int_enable = (\d+); (.*)$", s)
    if m: t["ie"] = m[1]; s = m[2]
    m = re.match(r"^(?:\{ )?ctx->pc = (0x[0-9A-Fa-f]+)u?; SPU_XFER\(ctx, (\w+)\);(?: \})?$", s)
    if m: t.update(k="jmp", pc=int(m[1], 16), fn=m[2], text=s); return t
    m = re.match(r"^SPU_IBF_SITE\(ctx, (\d+), (0x[0-9A-F]+)u, (\w+), (s_ibf_c\[\d+\]), (\w+)\) ctx->pc = ctx->gpr\[\1\]\._u32\[0\]; g_spu_trampoline_fn = spu_indirect_branch; return;$", s)
    if m: t.update(k="site", reg=int(m[1]), self=int(m[2], 16), cache=m[4], find=m[5]); return t
    m = re.match(r"^(?:SPU_IBF_RETSELF\(ctx, (0x[0-9A-F]+)u, (\w+)\) )?SPU_RET\(ctx\);$", s)
    if m: t.update(k="ret", self=int(m[1], 16) if m[1] else None); return t
    return None

def parse(pc, body):
    """-> list of statements: ("op", text, def or None, uses) ("label", name) ("br", cond, uses, term or label) ("term", term)"""
    out = []; wb = []; dead = False
    for l in body.split("\n"):
        s = re.sub(r"/\*.*?\*/;?", "", l).strip()
        if not s: continue
        if MARK in l: continue
        m = re.match(r"^(\w+):\s*;?$", s)
        if m: dead = False; wb = []; out.append(("label", m[1])); continue
        if dead: continue
        if s.startswith("uint8_t* spu_rc_ls") or re.match(r"^u128 (r\d+ = ctx->gpr\[\d+\](, |;))+$", s): continue
        if "goto spu_ibf_top;" in s: continue                    # v200 loop-back: the site behind it does the same
        w, rest = cut_wb(s)
        if w and not rest: wb += w; continue
        if BAR.search(s): raise Bad("barrier")
        m = re.match(r"^r(\d+) = (spu_\w+\(.*\));$", s)
        if m:
            if "ctx->" in s: raise Bad("ctx in op: " + s)
            wb = []; out.append(("op", s, int(m[1]), {int(x) for x in REG.findall(m[2])})); continue
        if re.match(r"^spu_ls_write128\(ctx, .*\);$", s): wb = []; out.append(("op", s, None, {int(x) for x in REG.findall(s)})); continue
        m = re.match(r"^if \((r(\d+)\._u(?:32|16)\[\d+\] [=!]= 0)\) (.*)$", s)
        if m:
            g = re.match(r"^goto (\w+);$", m[3])
            if g: out.append(("br", m[1], {int(m[2])}, g[1])); continue
            g = re.match(r"^\{ (.*) \}$", m[3]); t = g and term(g[1], [])
            if not t: raise Bad("branch: " + s[:160])
            out.append(("br", m[1], {int(m[2])}, t)); continue
        g = re.match(r"^goto (\w+);$", s)
        if g: out.append(("goto", g[1])); dead = True; continue
        t = term(s, wb)
        if not t: raise Bad("line: " + s[:200])
        out.append(("term", t)); wb = []; dead = True
    return out

def scc(G):
    idx, low, st, on, out, c = {}, {}, [], set(), [], [0]
    def go(v):
        idx[v] = low[v] = c[0]; c[0] += 1; st.append(v); on.add(v)
        for w in sorted(G.get(v, ())):
            if w not in idx: go(w); low[v] = min(low[v], low[w])
            elif w in on: low[v] = min(low[v], idx[w])
        if low[v] == idx[v]:
            s = []
            while True:
                w = st.pop(); on.discard(w); s.append(w)
                if w == v: break
            out.append(sorted(s))
    for v in sorted(G):
        if v not in idx: go(v)
    return out

def build(mod, F, S, hops, rname, bit, consts):
    """one region: S = its block addresses, F = parsed blocks"""
    inS = set(S); nodes = []; lab = {}; seen = collections.defaultdict(collections.Counter)
    for (a, b, k), v in hops.items():
        if a in inS and b in inS and k in (1, 5): seen[a][b] += v
    for pc in S:
        lab["L_%05X" % pc] = len(nodes); nodes.append((pc, ("label", "L_%05X" % pc)))
        for st in F[pc]:
            if st[0] == "label": lab["l_%05X_%s" % (pc, st[1])] = len(nodes); nodes.append((pc, ("label", "l_%05X_%s" % (pc, st[1]))))
            else: nodes.append((pc, st))
        nodes.append((pc, ("end",)))
    def targets(pc, t):
        """addresses inside the region this transfer can take"""
        if t["k"] == "jmp": return [t["pc"]] if t["pc"] in inS else []
        if t["k"] == "site":
            o = [b for b, _ in seen[pc].most_common()]
            return o
        return [t["self"]] if t["self"] in inS else []
    # local dirtiness: registers a block may have changed since its entry (to see which of them the write-back lists leave out = dead)
    N = len(nodes); nxt = [[] for _ in range(N)]; cross = [[] for _ in range(N)]
    for i, (pc, st) in enumerate(nodes):
        if st[0] in ("op", "label"): nxt[i].append(i + 1)
        elif st[0] == "goto": nxt[i].append(lab["l_%05X_%s" % (pc, st[1])])
        elif st[0] == "br":
            nxt[i].append(i + 1)
            if isinstance(st[3], str): nxt[i].append(lab["l_%05X_%s" % (pc, st[3])])
            else: cross[i] = [lab["L_%05X" % b] for b in targets(pc, st[3])]
        elif st[0] == "term": cross[i] = [lab["L_%05X" % b] for b in targets(pc, st[1])]
    loc = [0] * N; ch = True
    while ch:
        ch = False
        for i, (pc, st) in enumerate(nodes):
            o = loc[i] | (1 << st[2] if st[0] == "op" and st[2] is not None else 0)
            for j in nxt[i]:
                if o & ~loc[j]: loc[j] |= o; ch = True
    tm = lambda st: st[3] if st[0] == "br" and not isinstance(st[3], str) else st[1] if st[0] == "term" else None
    deadat = [0] * N; alldead = 0
    for i, (pc, st) in enumerate(nodes):
        t = tm(st)
        if t: deadat[i] = loc[i] & ~sum(1 << r for r in t["wb"]); alldead |= deadat[i]
    dirty = [0] * N; ch = True
    while ch:
        ch = False
        for i, (pc, st) in enumerate(nodes):
            o = dirty[i] | (1 << st[2] if st[0] == "op" and st[2] is not None else 0)
            for j in nxt[i]:
                if o & ~dirty[j]: dirty[j] |= o; ch = True
            for j in cross[i]:
                p = dirty[i] & ~deadat[i]
                if p & ~dirty[j]: dirty[j] |= p; ch = True
    def exitwb(i): return dirty[i] & ~deadat[i]
    def exituse(i, t): return exitwb(i) | (1 << t["reg"] if t["k"] == "site" else 1 if t["k"] == "ret" else 0)
    live = [0] * (N + 1); ch = True
    while ch:
        ch = False
        for i in range(N - 1, -1, -1):
            pc, st = nodes[i]; t = tm(st); o = 0
            for j in nxt[i] + cross[i]: o |= live[j]
            if t: o |= exituse(i, t)
            if st[0] == "op":
                if st[2] is not None: o &= ~(1 << st[2])
                for r in st[3]: o |= 1 << r
            elif st[0] == "br":
                for r in st[2]: o |= 1 << r
            if o != live[i]: live[i] = o; ch = True
    bits = lambda m: [r for r in range(128) if (m >> r) & 1]
    ent = collections.Counter(); inner = 0
    for (a, b, k), v in hops.items():
        if b in inS and k in (0, 1, 5):
            if a in inS: inner += v
            else: ent[b] += v
        elif b in inS: ent[b] += v
    tot = sum(ent.values()) or 1; entries = sorted(b for b, v in ent.items() if v >= 0.03 * tot) or [S[0]]
    written = 0
    for pc, st in nodes:
        if st[0] == "op" and st[2] is not None: written |= 1 << st[2]
    used = written
    for e in entries: used |= live[lab["L_%05X" % e]]
    kc = {}   # registers that never change here and held one value on every entry
    for r in bits(used & ~written):
        if r in consts: kc[r] = consts[r]
    ctl = set()
    for pc, st in nodes:
        if st[0] == "op":
            m = re.match(r"r\d+ = spu_(?:shufb|selb)\(r\d+, r\d+, r(\d+)\)", st[1])
            if m: ctl.add(int(m[1]))
    kc = {r: v for r, v in kc.items() if r in ctl}
    o = []; w = o.append
    w("static void %s(spu_context* ctx)" % rname); w("{"); w("    uint8_t* spu_rc_ls = ctx->ls; u128 %s;" % ", ".join("r%d" % r for r in bits(used)))
    w("    switch (ctx->pc & SPU_LS_MASK) {")
    for e in entries: w("    case 0x%05Xu: %s goto L_%05X;" % (e, " ".join("r%d = ctx->gpr[%d];" % (r, r) for r in bits(live[lab["L_%05X" % e]]) if r not in kc), e))
    w("    default: __builtin_unreachable(); }")
    if kc: o.insert(3, "    " + " ".join("r%d = spu_rgn_k(0x%08Xu, 0x%08Xu, 0x%08Xu, 0x%08Xu);" % ((r,) + tuple(v)) for r, v in sorted(kc.items())))
    def emit(i, pc, t, ind):
        tg = targets(pc, t); ie = "ctx->int_enable = %s; " % t["ie"] if t["ie"] is not None else ""
        if t["k"] == "jmp" and tg:
            if t["pc"] > pc: w(ind + ie + "goto L_%05X;" % t["pc"]); return
            w(ind + ie + "if (__builtin_expect(SPU_RGN_POLL(ctx), 1)) { ctx->steps++; goto L_%05X; }" % t["pc"])
        elif tg:
            reg = t["reg"] if t["k"] == "site" else 0
            if ie: w(ind + ie)
            w(ind + "{ const uint32_t t_ = r%d._u32[0] & SPU_LS_MASK; if (__builtin_expect(SPU_RGN_POLL(ctx), 1)) { ctx->steps++; %s } }" % (reg, " ".join("if (t_ == 0x%05Xu) goto L_%05X;" % (b, b) for b in tg))); ie = ""
        wbs = "".join("ctx->gpr[%d] = r%d; " % (r, r) for r in bits(exitwb(i)))
        w(ind + wbs + ie + (t["text"] if t["k"] == "jmp" else "SPU_RGN_SITE(ctx, %d, %s, %s)" % (t["reg"], t["cache"], t["find"]) if t["k"] == "site" else "SPU_RET(ctx);"))
    refd = {"L_%05X" % e for e in entries}
    for i, (pc, st) in enumerate(nodes):
        t = tm(st)
        if t: refd |= {"L_%05X" % b for b in targets(pc, t)}
        if st[0] == "goto": refd.add("l_%05X_%s" % (pc, st[1]))
        if st[0] == "br" and isinstance(st[3], str): refd.add("l_%05X_%s" % (pc, st[3]))
    alive = False
    for i, (pc, st) in enumerate(nodes):
        if st[0] == "label":
            if st[1] in refd: alive = True; w("%s: ;" % st[1])
            continue
        if not alive: continue
        if st[0] == "op": w("    " + st[1])
        elif st[0] == "br":
            if isinstance(st[3], str): w("    if (%s) goto l_%05X_%s;" % (st[1], pc, st[3]))
            else: w("    if (%s) {" % st[1]); emit(i, pc, st[3], "        "); w("    }")
        elif st[0] == "goto": w("    goto l_%05X_%s;" % (pc, st[1])); alive = False
        elif st[0] == "term": emit(i, pc, st[1], "    "); alive = False
        elif st[0] == "end": w("    __builtin_unreachable();"); alive = False
    w("}")
    ops = sum(1 for _, st in nodes if st[0] == "op")
    w("#if __has_include(\"spu_rgn_check_on.h\")"); w("static const uint32_t %s_m[] = {%s}, %s_e[] = {%s};" % (rname, ", ".join("0x%Xu" % a for a in S), rname, ", ".join("0x%Xu" % a for a in entries)))
    w("static spu_rgn_info %s_i = {\"%s\", %s, %s_ibf_find, %s_m, %d, %s_e, %d, {0x%Xull, 0x%Xull}};" % (rname, rname, rname, mod, rname, len(S), rname, len(entries), alldead & ((1 << 64) - 1), alldead >> 64)); w("#endif")
    guard = " && ".join("spu_rgn_is(&ctx->gpr[%d], 0x%08Xu, 0x%08Xu, 0x%08Xu, 0x%08Xu)" % ((r,) + tuple(v)) for r, v in sorted(kc.items()))
    w("#define %s_g(ctx) (%s)" % (rname, guard or "1"))
    return "\n".join(o) + "\n", entries, inner, ops, sum(ent.values()), kc

def main():
    a = sys.argv[1:]; opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    only = opt("--mod"); only = only.split(",") if only else None; mn = float(opt("--min", "300")); lst = "--list" in a
    mods = sorted(d for d in os.listdir(R) if os.path.exists(os.path.join(R, d, "spu_recomp_rc.c")))
    if only: mods = [m for m in mods if any(m.startswith(x) for x in only)]
    def clean(p):
        s = open(p, encoding="latin-1", newline="").read(); return s, re.sub(r"[^\n]*" + re.escape(MARK) + r"\r?\n", "", s)
    if "--undo" in a:
        for m in mods:
            p = os.path.join(R, m, "spu_recomp_rc.c"); s, c = clean(p)
            if c != s: open(p, "w", encoding="latin-1", newline="").write(c); print("undone", m)
        return
    J = json.load(open(a[0])); fr = J["frames"]; E = collections.defaultdict(lambda: collections.defaultdict(float)); K = json.load(open(opt("--const"))) if opt("--const") else {}
    for k, v in J["window"].items():
        f, pc, kind = k.split(); m = re.match(r"(.*)_rc_spu_func_(\w+)$", f)
        if m: E[m[1]][(int(m[2], 16), int(pc, 16), int(kind))] += v / fr
    for mod in mods:
        e = E.get(mod)
        if not e or mod not in BITORDER: continue
        p = os.path.join(R, mod, "spu_recomp_rc.c"); s0, s = clean(p); nl = "\r\n" if "\r\n" in s else "\n"; src = s.replace("\r\n", "\n"); fs = functions(src, mod); F = {}; why = collections.Counter()
        for pc, b in fs.items():
            try: F[pc] = parse(pc, b)
            except Bad as x: why[str(x)[:60]] += 1
        G = collections.defaultdict(set)
        for (x, y, k), v in e.items():
            if k in (0, 1, 5) and v >= max(5, mn / 50) and x in F and y in F: G[x].add(y)
        inc = []; hooks = {}; bit = 1 << BITORDER.index(mod); cov = 0; tot = sum(e.values())
        for S in scc(G):
            q = set(S); h = sum(v for (x, y, k), v in e.items() if x in q and y in q and k in (0, 1, 5))
            if h < mn or (len(S) == 1 and S[0] not in G[S[0]]): continue
            rn = "%s_rgn_%05X" % (mod.rsplit("_e", 1)[0], S[0]); txt, ent, inner, ops, out, kc = build(mod, F, S, e, rn, bit, {int(r): v for r, v in K.get(rn, {}).items()})
            cov += inner; inc.append("/* %d blocks, %d operations; %.0f hops per frame inside, %.0f entries */\n" % (len(S), ops, inner, out) + txt)
            for x in ent: hooks[x] = rn
            print("  %-34s %3d blocks %5d ops  %7.0f hops/frame inside, %6.0f entries at %s%s" % (rn, len(S), ops, inner, out, " ".join("%X" % x for x in ent), ", constants r" + " r".join(map(str, sorted(kc))) if kc else ""))
        print("%s: %.0f of %.0f hops per frame now inside regions; blocks left out: %s" % (mod, cov, tot, dict(why.most_common(3))))
        if lst or not inc: continue
        open(os.path.join(R, mod, "spu_regions.inc"), "w", encoding="latin-1", newline="").write(("/* GENERATED by scripts/reborn/spu_region.py */\n" + "\n".join(inc)).replace("\n", nl))
        first = re.search(r"^void " + mod + r"_rc_spu_func_\w{8}\(spu_context\* ctx\) \{$", src, re.M).start()
        src = src[:first] + "#include \"spu_rgn.h\"   %s\n#include \"spu_regions.inc\"   %s\n" % (MARK, MARK) + src[first:]
        for x, rn in hooks.items():
            h = "void %s_rc_spu_func_%08X(spu_context* ctx) {\n" % (mod, x); assert src.count(h) == 1
            src = src.replace(h, h + "        if (%s_g(ctx)) { SPU_RGN_ENTER(ctx, 0x%X, 0x%05Xu, %s, %s_i) }   %s\n" % (rn, bit, x, rn, rn, MARK))
        open(p, "w", encoding="latin-1", newline="").write(src.replace("\n", nl))
main()
