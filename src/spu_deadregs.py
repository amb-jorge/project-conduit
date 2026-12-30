#!/usr/bin/env python3
"""spu_deadregs.py -- whole-module register liveness over the lifted, register-cached SPU code (spu_recomp_rc.c).

spu_regcache.py keeps the SPU registers of one lifted function (= one basic block or a few) in locals and writes every
register the block changed back to ctx->gpr[] on every way out. Most of those are temporaries nobody reads again: a leaf
of 90 instructions ends with ~70 stores of 16 bytes, and since the LS is written through a uint8_t* the compiler may not
drop them even after inlining. This pass computes, over all functions of a module, which registers some later code may
read, and removes the write-backs of the others. The guest program is unchanged: a removed value is one it never reads.

  * a transfer to a known block:  what that block needs (fixpoint over the module)
  * a call:                       what the callee needs + what is needed after it
  * a return (SPU_RET):           what is needed after any call that can reach it; for functions that are also entered from
                                  outside (job entry, pointers): EXT_RET (r0-r11, r80-r127: SPU ABI, results and saved regs)
  * a computed branch:            what any block whose address the module holds (jump tables, ila) needs + EXT_IND.
                                  `r0 = selb(link, loop head, more); bi $r0` is one of these, not a return.
  * a computed call:              EXT_ARG (r0-r31, r80-r127) + what is needed after it
  * anything not understood:      every register

--check writes the check version instead: the values are kept, but marked dead in ctx->dead_regs, and every function
reports (once) when it is about to read a marked register, or when a computed branch lands on a block the analysis did not
have as a target. Build that with -DSPU_DEADCHK and play; it must stay silent. --undo restores the sources.

Usage: spu_deadregs.py <spu dir> [--check | --undo | --dry] [--only name,name] [--top N]
"""
import json, os, re, shutil, struct, sys

ALL = (1 << 128) - 1
# hand-written code (pipelined over its whole register file, saves and restores what is not its own): 6 % to gain, and the
# check version finds registers that cross a yield. The WWS plugin and policy module (wwsplug, pm_wwsjob) likewise.
SKIP = ('jobmod_6cbbde2f1bfc',)
def rng(a, b): return ((1 << (b - a + 1)) - 1) << a
SAVED = rng(80, 127)
EXT_RET = SAVED | rng(0, 11)
EXT_IND = SAVED | rng(0, 31)
EXT_ARG = SAVED | rng(0, 31)

FHEAD = re.compile(r'^(?:static\s+)?void\s+(\w+)\(spu_context\*\s*ctx\)\s*\{\s*$')
FADDR = re.compile(r'spu_func_([0-9A-F]{8})$')
REG = re.compile(r'\br(\d{1,3})\b|ctx->gpr\[(\d+)\]')
WB = re.compile(r'^ctx->gpr\[(\d+)\] = r(\d+)$')
RL = re.compile(r'^r(\d+) = ctx->gpr\[(\d+)\]$')
DEF = re.compile(r'^(?:r(\d+)|ctx->gpr\[(\d+)\])\s*=(?!=)\s*(.*)$', re.S)
KNOWN_CTX = re.compile(r'ctx->gpr\[\d+\]|spu_ls_(?:read|write)128\(ctx,|ctx->(?:pc|status|stop_code|int_enable|host_depth|image_id|steps|ls|spu_id)\b'
                       r'|spu_(?:wrch|rdch|rchcnt|drain_call|img_restore|stop|halt)\(ctx\b|\(void\)ctx')

def regs(s):
    m = 0
    for a, b in REG.findall(s): m |= 1 << int(a or b)
    return m

class Opaque(Exception): pass

def match_paren(t, i, o='(', c=')'):
    d = 0
    for j in range(i, len(t)):
        if t[j] == o: d += 1
        elif t[j] == c:
            d -= 1
            if d == 0: return j
    raise Opaque('unbalanced')

class Func:
    def __init__(s, name, l0, l1, text):
        s.name, s.l0, s.l1, s.text = name, l0, l1, text
        m = FADDR.search(name); s.addr = int(m.group(1), 16) if m else None
        s.ops, s.labels, s.live, s.opaque = [], {}, 0, None
        s.after = None

    def op(s, kind, uses=0, d=0, arg=None, span=None): s.ops.append([kind, uses, d, arg, span]); return len(s.ops) - 1

    def parse(s, names):
        t = s.text; n = len(t); s.names = names
        t = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), t, flags=re.S)
        t = re.sub(r'//[^\n]*', lambda m: ' ' * len(m.group(0)), t)
        def pad(m, r): return (r + ' ' * len(m.group(0)))[:max(len(m.group(0)), len(r))]
        t = re.sub(r'SPU_IBF_SITE\([^()]*\)', lambda m: pad(m, '(void)0;'), t)
        t = re.sub(r'SPU_IBF_CALL\([^()]*\)', lambda m: pad(m, 'IBFCALL;'), t)
        t = re.sub(r'SPU_IBF_RETSELF\([^()]*\)', lambda m: pad(m, 'RETSELF;'), t)
        if re.search(r'^\s*#', t, re.M): raise Opaque('preprocessor')
        if re.search(r'\b(else|for|while|do|switch|case)\b', t): raise Opaque('control flow')
        if len(t) != n: raise Opaque('length')
        s.t = t; s.prev = ''
        s.block(0, n)
        s.op('end')

    def block(s, i, e):
        t = s.t
        while True:
            while i < e and t[i] in ' \t\r\n;': i += 1
            if i >= e: return
            i = s.stmt(i, e)

    def stmt(s, i, e):
        t = s.t
        if t[i] == '{': j = match_paren(t, i, '{', '}'); s.block(i + 1, j); return j + 1
        m = re.compile(r'(\w+)\s*:(?!:)').match(t, i, e)
        if m and m.group(1) != 'default': s.labels[m.group(1)] = len(s.ops); return m.end()
        m = re.compile(r'if\s*\(').match(t, i, e)
        if m:
            j = match_paren(t, m.end() - 1); k = s.op('if', regs(t[m.end():j]))
            c = t[m.end():j]
            if re.search(r'\bctx\b', re.sub(r'SPU_IBF_COND\(ctx\)', '', KNOWN_CTX.sub('', c))): raise Opaque('cond: ' + c[:80])
            i = j + 1
            while t[i] in ' \t\r\n': i += 1
            i = s.stmt(i, e); s.ops[k][3] = len(s.ops); return i
        j = i; d = 0
        while j < e and not (t[j] == ';' and d == 0):
            if t[j] in '([{': d += 1
            elif t[j] in ')]}': d -= 1
            j += 1
        if j >= e: raise Opaque('no ; in: ' + t[i:i + 80])
        s.simple(t[i:j].strip(), i, j + 1); return j + 1

    def simple(s, x, i, j):
        prev, s.prev = s.prev, x
        if x.startswith('u128 '):
            for d in x[5:].split(','):
                d = d.strip()
                if not re.fullmatch(r'r(\d+)(?: = ctx->gpr\[\1\])?', d): raise Opaque('decl: ' + d)
            return
        m = WB.match(x)
        if m and m.group(1) == m.group(2): s.op('wb', arg=int(m.group(1)), span=(i, j)); return
        m = RL.match(x)
        if m and m.group(1) == m.group(2): s.op('rl', arg=int(m.group(1))); return
        m = re.fullmatch(r'goto (\w+)', x)
        if m: s.op('goto', arg=m.group(1)); return
        m = re.fullmatch(r'SPU_(?:FAST_|PLUG_)?XFER\(ctx, (\w+)\)|g_spu_trampoline_fn = (\w+_spu_func_\w+)', x)
        if m:
            f = m.group(1) or m.group(2)
            if f not in s.names: raise Opaque('xfer to ' + f)
            s.op('exit', arg=f); return
        if x == 'SPU_RET(ctx)': s.op('ret', 1); return
        m = re.fullmatch(r'SPU_RET_REG\(ctx, (\d+)\)', x)
        if m: s.op('retreg', 1 << int(m.group(1)), arg=int(m.group(1))); return
        if x == 'RETSELF': s.op('self', 1); return
        if x in ('IBFCALL', 'spu_indirect_branch(ctx)'): s.op('icall', span=(i, j)); return
        m = re.fullmatch(r'(\w+)\(ctx\)', x)
        if m and m.group(1) in s.names: s.op('call', arg=m.group(1), span=(i, j)); return
        if x == 'g_spu_trampoline_fn = spu_indirect_branch':
            m = re.fullmatch(r'ctx->pc = ctx->gpr\[(\d+)\]\._u32\[0\]', prev); m2 = re.fullmatch(r'ctx->pc = (0x[0-9A-Fa-f]+)u?', prev)
            s.op('ind', arg=int(m.group(1)) if m else -int(m2.group(1), 16) if m2 else None); return
        if x == 'return':
            if re.match(r'spu_(stop|halt)\(ctx\)', prev): s.op('dead')
            else: s.op('leave')
            return
        if x.startswith(('extern ', 'fprintf(')) : return
        if re.match(r'(lodx_v231_apply|lodx233_test)\(ctx, ', x): s.op('use', regs(x) | 1 << 1 | 1 << 82 | 1 << 87); return
        rest = KNOWN_CTX.sub('', x)
        if re.search(r'\bctx\b|\breturn\b|\bgoto\b|g_spu_trampoline', rest): raise Opaque('stmt: ' + x[:100])
        m = DEF.match(x)
        if m:
            r = int(m.group(1) or m.group(2)); s.op('def', regs(m.group(3)), 1 << r, arg=(r, m.group(3)), span=(i, j)); return
        u = regs(x)
        s.op('use', u)

    # ---- backward pass; fills s.after[k] = live after op k, returns live-in
    def flow(s, M):
        ops = s.ops; n = len(ops); L = s.L if hasattr(s, 'L') else [0] * (n + 1)     # L[k] = live before op k
        L[n] = ALL
        changed = True
        while changed:
            changed = False
            for k in range(n - 1, -1, -1):
                kind, u, d, a, _ = ops[k]; nx = L[k + 1]
                if kind == 'def': v = (nx & ~d) | u
                elif kind in ('wb', 'rl'): v = nx
                elif kind == 'use': v = nx | u
                elif kind == 'if': v = nx | u | L[a]
                elif kind == 'goto': v = L[s.labels[a]]
                elif kind == 'exit': v = M.f[a].live
                elif kind == 'ret': v = u | M.retlive(s)
                elif kind == 'retreg': v = u | M.retlive(s) | M.ind
                elif kind == 'ind':
                    how, tg = s.tg[k]; v = u if how != 'any' else u | M.ind
                    for g in tg: v |= M.f[g].live
                elif kind == 'self': v = nx | u | s.live
                elif kind == 'call': v = nx | M.f[a].live
                elif kind == 'icall': v = nx | EXT_ARG
                elif kind == 'dead': v = 0
                else: v = ALL                      # leave, end
                if v != L[k]: L[k] = v; changed = True
        s.L = L
        return L[0]

class Module:
    def __init__(s, path, base, size, image):
        s.path = path; s.src = open(path, encoding='utf-8', newline='').read()
        lines = s.src.split('\n'); s.f = {}; pos = 0; off = []
        for l in lines: off.append(pos); pos += len(l) + 1
        i = 0; heads = []
        while i < len(lines):
            m = FHEAD.match(lines[i].rstrip('\r'))
            if m and FADDR.search(m.group(1)):
                j = i + 1
                while lines[j].rstrip('\r') != '}': j += 1
                heads.append((m.group(1), off[i + 1], off[j])); i = j
            i += 1
        for name, a, b in heads: s.f[name] = Func(name, a, b, s.src[a:b])
        s.by = {f.addr: f for f in s.f.values()}
        for f in s.f.values():
            try: f.parse(s.f)
            except Opaque as e: f.opaque = str(e); f.ops = []; f.live = ALL
        # block addresses the module holds: jump tables (runs of block addresses in its image), other words, constants
        data = set(); s.tab = set()
        if image:
            w = [x[0] for x in struct.iter_unpack('>I', image[:len(image) & ~3])]; k = 0
            while k < len(w):
                e = k
                while e < len(w) and w[e] in s.by: e += 1
                data |= set(w[k:e])
                if e - k >= 3: s.tab |= {s.by[x].name for x in w[k:e]}
                k = max(e, k + 1)
        used = set(); s.stat = [0, 0, 0]
        for f in s.f.values():
            f.tg = {}
            for k, o in enumerate(f.ops):
                if o[0] != 'ind': continue
                f.tg[k] = how, tg = s.targets(f, k, o[3]); s.stat[0 if how == 'any' else 2 if len(tg) > 4 else 1] += 1
                if how == 'known' and len(tg) <= 4: used |= {(f.name, s.f[g].addr) for g in tg}
        at = set(data)
        for f in s.f.values():
            for m in re.finditer(r'spu_(?:ila|il)\((0x[0-9A-Fa-f]+|\d+)\)', f.text):
                w = int(m.group(1), 0)
                if w in s.by and (f.name, w) not in used: at.add(w)
            for m in re.finditer(r'spu_link\((0x[0-9A-Fa-f]+)\);(?!\s*\{ int32_t _si)', f.text):
                if int(m.group(1), 16) in s.by: at.add(int(m.group(1), 16))
        s.at = {s.by[w].name for w in at}
        s.solve()

    def retlive(s, f): return s.rl.get(f.name, 0)

    def targets(s, f, k, reg):
        """where the computed branch at op k goes: ('known', blocks) = nowhere else, ('any', blocks) = there or anywhere"""
        const = {}; src = {}
        for kk, (kind, u, d, a, _) in enumerate(f.ops[:k]):
            if kind in ('call', 'icall'): const = {}; src = {}
            if kind != 'def': continue
            r, e = a; v = None; m = re.fullmatch(r'spu_(?:ila|il)\((0x[0-9A-Fa-f]+|-?\d+)\)', e)
            if m: v = {int(m.group(1), 0)}
            m = re.fullmatch(r'spu_ai\(r(\d+), (-?\d+)\)', e)
            if m and int(m.group(1)) in const: v = {c + int(m.group(2)) for c in const[int(m.group(1))]}
            m = re.fullmatch(r'spu_(?:ori|rotqbyi|shlqbyi|ai)\(r(\d+), 0\)', e)
            if m: v = const.get(int(m.group(1)))
            m = re.fullmatch(r'spu_selb\(r(\d+), r(\d+), r\d+\)', e)
            if m and int(m.group(1)) in const and int(m.group(2)) in const: v = const[int(m.group(1))] | const[int(m.group(2))]
            if v is None: const.pop(r, None)
            else: const[r] = set(v)
            src[r] = e
        if reg is None: return 'any', []
        if reg < 0: return ('known', [s.by[-reg].name]) if -reg in s.by else ('any', [])
        if reg in const and all(c in s.by for c in const[reg]): return 'known', [s.by[c].name for c in const[reg]]
        # word loaded from [base + index * 4]
        def scaled(r, n=0):
            e = src.get(r, '')
            if re.fullmatch(r'spu_shli\(r\d+, 2\)', e): return True
            m = re.fullmatch(r'spu_a\(r(\d+), r(\d+)\)', e)
            return bool(m) and n < 3 and (scaled(int(m.group(1)), n + 1) or scaled(int(m.group(2)), n + 1))
        m = re.fullmatch(r'spu_rotqby\(r(\d+), r(\d+)\)', src.get(reg, ''))
        if m and s.tab:
            l = re.findall(r'r(\d+)', src.get(int(m.group(1)), '') if 'ls_read128' in src.get(int(m.group(1)), '') else '')
            if any(scaled(int(x)) for x in l) or scaled(int(m.group(2))): return 'known', sorted(s.tab)
        return 'any', []

    def solve(s):
        F = s.f
        # who can be where: roots = functions entered by a call; EXT = entered from outside
        xf = {n: set() for n in F}
        for n, f in F.items():
            for k, u, d, a, _ in f.ops:
                if k == 'exit': xf[n].add(a)
            for k, (how, tg) in getattr(f, 'tg', {}).items(): xf[n] |= set(tg) | (s.at if how == 'any' else set())
            if any(o[0] == 'retreg' for o in f.ops): xf[n] |= s.at
        called = {a for f in F.values() for k, u, d, a, _ in f.ops if k == 'call'}
        static = {a for x in xf.values() for a in x} | called
        ext = {n for n in F if n in s.at or n not in static} | {n for n, f in F.items() if f.opaque}
        if any(f.opaque for f in F.values()): pass
        roots = {n: set() for n in F}
        def spread(r, tag):
            st = [r]
            while st:
                n = st.pop()
                if tag in roots[n]: continue
                roots[n].add(tag); st.extend(xf[n])
        for g in called: spread(g, g)
        for g in ext: spread(g, 'EXT')
        # a return whose r0 may be a loop head or a hand-made link: reached by an r0 that is neither a link nor a load
        s.oddret = set(); st = [n for n, f in F.items() if f.odd0()]
        while st:
            n = st.pop()
            if n in s.oddret: continue
            s.oddret.add(n); st.extend(g for g in xf[n] if not F[g].sets0())
        s.oddret |= {g for n in s.oddret for g in xf[n]}
        s.ind = EXT_IND; after = {g: 0 for g in called}; after['EXT'] = EXT_RET; s.rl = {}
        for it in range(200):
            ch = False
            for n in F:
                v = 0
                for r in roots[n]: v |= after[r]
                if n in s.oddret: v |= s.ind
                if s.rl.get(n, 0) != v: s.rl[n] = v; ch = True
            for n, f in F.items():
                if f.opaque: continue
                v = f.flow(s) | f.live
                if v != f.live: f.live = v; ch = True
                for k, o in enumerate(f.ops):
                    if o[0] == 'call' and after[o[3]] | f.L[k + 1] != after[o[3]]: after[o[3]] |= f.L[k + 1]; ch = True
            v = EXT_IND
            for a in s.at: v |= F[a].live
            if v != s.ind: s.ind = v; ch = True
            if not ch: break
        else: raise SystemExit('no fixpoint: ' + s.path)
        s.iters = it

    def drops(s, f):
        """(register, span in function text) of every write-back nobody reads"""
        r = []
        for k, o in enumerate(f.ops):
            if o[0] == 'wb':
                # live after the group of writes: the exit's needs
                if not (f.L[k + 1] >> o[3]) & 1: r.append((o[3], o[4]))
        return r

def odd0(f):
    """leaves with an r0 that is neither a link nor a load"""
    odd = False
    for k, u, d, a, _ in f.ops:
        if k == 'def' and a[0] == 0:
            if re.match(r'spu_rotqbyi\(r0, 0\)', a[1]): continue
            odd = not re.match(r'spu_(link\(|ls_read128\()', a[1])
            if odd: return True
    return False
def sets0(f): return any(k == 'def' and a[0] == 0 and re.match(r'spu_(link\(|ls_read128\()', a[1]) for k, u, d, a, _ in f.ops) and not f.odd0()
Func.sets0 = sets0
Func.odd0 = odd0

def words(m): return ', '.join('0x%08Xu' % ((m >> (32 * i)) & 0xFFFFFFFF) for i in range(4))

def rewrite(M, check):
    out = []; pos = 0; nd = nw = 0
    for f in sorted(M.f.values(), key=lambda f: f.l0):
        nw += sum(o[0] == 'wb' for o in f.ops)
        if f.opaque: continue
        dr = f_dr = M.drops(f); nd += len(dr)
        if not check:
            for r, (a, b) in dr:
                out.append(M.src[pos:f.l0 + a]); pos = f.l0 + b
                while M.src[pos] == ' ': pos += 1
        else:
            X = f.exposed()
            ed = [(0, '\tSPU_DEADCHK_ENTER(ctx, 0x%05Xu, %s)\n' % (f.addr, words(X[0])))]
            for k, o in enumerate(f.ops):
                if o[0] == 'wb': ed.append((o[4][0], ('SPU_DEADCHK_KILL' if not (f.L[k + 1] >> o[3]) & 1 else 'SPU_DEADCHK_SET') + '(ctx, %d) ' % o[3]))
                elif o[0] == 'def' and f.t[o[4][0]:].startswith('ctx->gpr['): ed.append((o[4][1], ' SPU_DEADCHK_SET(ctx, %d)' % o[3][0]))
                elif o[0] in ('call', 'icall') and X[k + 1]:
                    q = f.t.find('spu_img_restore(ctx, _si);', o[4][0])
                    if q >= 0: ed.append((q + 26, ' SPU_DEADCHK_BACK(ctx, 0x%05Xu, %s)' % (f.addr, words(X[k + 1]))))
            for a, x in sorted(ed, key=lambda e: e[0]): out.append(M.src[pos:f.l0 + a] + x); pos = f.l0 + a
    out.append(M.src[pos:])
    t = ''.join(out)
    if check: t = t.replace('#include "spu_recomp.h"', '#include "spu_recomp.h"\n#include "../../runtime/spu/spu_deadchk.h"', 1)
    return t, nd, nw

def exposed(f):
    """registers this function itself may read before it writes them (up to its first call on each path)"""
    n = len(f.ops); L = [0] * (n + 1); ch = True
    while ch:
        ch = False
        for k in range(n - 1, -1, -1):
            kind, u, d, a, _ = f.ops[k]; nx = L[k + 1]
            if kind == 'def': v = (nx & ~d) | u
            elif kind == 'if': v = nx | u | L[a]
            elif kind == 'goto': v = L[f.labels[a]]
            elif kind in ('wb', 'rl'): v = nx
            elif kind in ('use', 'self'): v = nx | u
            else: v = u
            if v != L[k]: L[k] = v; ch = True
    return L
Func.exposed = exposed

def main():
    av = sys.argv[1:]; d = av[0]; opt = lambda n, df=None: av[av.index(n) + 1] if n in av else df
    only = opt('--only'); only = only.split(',') if only else None; top = int(opt('--top', '0'))
    man = {m['name']: m for m in json.load(open(os.path.join(d, 'jobmods_manifest.json')))}
    names = sorted(n for n in os.listdir(d) if os.path.isfile(os.path.join(d, n, 'spu_recomp_rc.c')) and n in man
                   and not n.startswith(SKIP))
    td = tw = 0
    for n in names:
        if only and not any(o in n for o in only): continue
        p = os.path.join(d, n, 'spu_recomp_rc.c'); bak = p + '.pre_dead'
        if '--undo' in av:
            if os.path.exists(bak): shutil.copyfile(bak, p); os.remove(bak); print('restored', n)
            continue
        img = None
        b = os.path.join(d, 'jobmods', n + '.bin')
        if os.path.exists(b): img = open(b, 'rb').read()
        M = Module(bak if os.path.exists(bak) else p, 0x4000, 0, img)
        txt, nd, nw = rewrite(M, '--check' in av); td += nd; tw += nw
        op = [f for f in M.f.values() if f.opaque]
        print('%-28s %4d funcs, %3d opaque, %3d held, computed branches any/const/table %d/%d/%d, %3d odd returns, ind %3d live: %5d of %5d write-backs dead (%.0f%%)' % (
            n, len(M.f), len(op), len(M.at), *M.stat, len(M.oddret), bin(M.ind).count('1'), nd, nw, 100.0 * nd / max(nw, 1)))
        for f in op[:3]: print('     ?', f.name[-8:], f.opaque)
        for f in sorted(M.f.values(), key=lambda f: -len(M.drops(f)) if not f.opaque else 0)[:top]:
            print('     %s: %d of %d' % (f.name[-8:], len(M.drops(f)), sum(o[0] == 'wb' for o in f.ops)))
        if '--dry' in av: continue
        if not os.path.exists(bak): shutil.copyfile(p, bak)
        open(p, 'w', encoding='utf-8', newline='').write(txt)
    print('total: %d of %d write-backs dead' % (td, tw))

main()
