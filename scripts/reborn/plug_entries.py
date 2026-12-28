r"""plug_entries.py <EBOOT.elf> [--list | --undo] : the functions of the WWS plugins (spu/wwsplug, written by ps3recomp/tools/plug_lift.py) that the lifter
left out, added to the generated files. The lifter begins no function at code that follows a jump and padding, but that is where a plugin's main lies
(called through a computed address) and the cases of its switches; all of those ran in the interpreter. plug_lift.py is run into a scratch
folder with these places as extra entries and only the functions the port does not have are taken over; what is there stays as it is. --undo puts the
copies *.pre_entries back. The output comes from the game's own code: never into git."""
import json, os, re, shutil, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); RB = os.path.join(H, "..", "..", "reborn"); T = os.path.join(RB, "ps3recomp", "tools"); D = os.path.join(RB, "infamous-recomp", "spu", "wwsplug")
MORE = {7: [0x11A8]}   # reached through a table; seen with SPU_SMC_STAT=1
sys.path.insert(0, T); sys.path.insert(0, H); FILES = ("spu_recomp.c", "spu_recomp.h", "spu_recomp_rc.c")
rd = lambda p: open(p, encoding="latin-1", newline="").read()
def wr(p, s): open(p, "w", encoding="latin-1", newline="").write(s)
ENT = re.compile(r"^    \{ 0x(\w{8})u, 0x(\w+)u, (\d+), 0x(\w+), (\w+), (\w+) \},\n", re.M)
def fn(s, name):
    m = re.search(r"^void " + name + r"\(spu_context\* ctx\) \{\n.*?^\}\n", s, re.S | re.M); assert m, name; return m[0]
def main():
    if "--undo" in sys.argv:
        for f in FILES:
            p = os.path.join(D, f)
            if os.path.exists(p + ".pre_entries"): shutil.copyfile(p + ".pre_entries", p); print("undone", f)
        return
    import plug_lift as P; from spu_disasm import disassemble_spu
    elf = [a for a in sys.argv[1:] if not a.startswith("--")][0]; eb = open(elf, "rb").read(); obs = {int(k): set(v) for k, v in json.load(open(os.path.join(T, "plug_obs.json"))).items()}
    for k, b in enumerate(P.find_blobs(eb)):
        raw = eb[b["file"]:b["file"] + b["size"]]; I = {i.addr: i for i in disassemble_spu(raw, 0) if 0x30 <= i.addr < b["code"]}
        for a, i in I.items():   # behind a jump that never falls through: the next address on 8 bytes, if only padding lies between
            q = (a + 11) & ~7
            if i.mnemonic in ("br", "bi") and q in I and all(I[x].mnemonic in ("nop", "lnop") for x in range(a + 4, q, 4)) and any(I[x].mnemonic not in ("nop", "lnop") for x in (q, q + 4) if x in I): obs.setdefault(k, set()).add(q)
        obs.setdefault(k, set()).update(MORE.get(k, []))
    cur = {f: rd(os.path.join(D, f)) for f in FILES}; assert "\r\n" not in cur["spu_recomp.c"]; have = {(int(m[3]), int(m[2], 16)) for m in ENT.finditer(cur["spu_recomp.c"])}
    w = tempfile.mkdtemp(); j = os.path.join(w, "obs.json"); json.dump({str(k): sorted(v) for k, v in obs.items()}, open(j, "w")); run = lambda *a: subprocess.run([sys.executable, *a], check=True, stdout=subprocess.DEVNULL)
    run(os.path.join(T, "plug_lift.py"), elf, w, j); run(os.path.join(T, "spu_v200.py"), os.path.join(w, "spu_recomp_rc.c")); new = {f: rd(os.path.join(w, f)).replace("\r\n", "\n") for f in FILES}; shutil.rmtree(w)
    import spu_vregs as V
    rc = V.conv(new["spu_recomp_rc.c"]); add = [m for m in ENT.finditer(new["spu_recomp.c"]) if (int(m[3]), int(m[2], 16)) not in have]; add.sort(key=lambda m: (int(m[3]), int(m[2], 16)))
    lost = have - {(int(m[3]), int(m[2], 16)) for m in ENT.finditer(new["spu_recomp.c"])}; print("%d functions there, %d new: %s%s" % (len(have), len(add), " ".join("%s:%s" % (m[3], m[2]) for m in add), "; NOT IN THE NEW ONE: %s" % sorted(lost) if lost else ""))
    if "--list" in sys.argv or not add: return
    for f in FILES:
        if not os.path.exists(os.path.join(D, f + ".pre_entries")): shutil.copyfile(os.path.join(D, f), os.path.join(D, f + ".pre_entries"))
    names = [(m[5], m[6]) for m in add]; X = lambda s: s.replace("SPU_XFER(ctx, wwsplug", "SPU_PLUG_XFER(ctx, wwsplug")
    c = cur["spu_recomp.c"]; a = "/* ---- blob images (verification) ---- */"; assert c.count(a) == 1
    c = c.replace(a, "/* ---- plug_entries.py ---- */\n" + "".join(X(fn(new["spu_recomp.c"], n[0])) + "\n" for n in names) + a)
    E = sorted((int(m[1], 16), int(m[3]), int(m[2], 16), m[0]) for m in list(ENT.finditer(c)) + add); i = ENT.search(c).start(); e = [m.end() for m in ENT.finditer(c)][-1]
    c = c[:i] + "".join(x[3] for x in E) + c[e:]; c, q = re.subn(r"s_plug_tab\[\d+\] = \{", "s_plug_tab[%d] = {" % len(E), c); assert q == 1
    m = re.search(r"static const uint32_t s_plug_pf\[2048\] = \{\n(.*?)\n\};", new["spu_recomp.c"], re.S); o = re.search(r"static const uint32_t s_plug_pf\[2048\] = \{\n(.*?)\n\};", c, re.S)
    val = lambda s: [int(x, 16) for x in re.findall(r"0x(\w{8})u", s)]; pf = [x | y for x, y in zip(val(m[1]), val(o[1]))]; assert len(pf) == 2048
    c = c[:o.start(1)] + "\n".join("    " + ",".join("0x%08Xu" % x for x in pf[i:i + 16]) + "," for i in range(0, 2048, 16)) + c[o.end(1):]
    h = cur["spu_recomp.h"]; protos = set(re.findall(r"^void (\w+)\(spu_context\* ctx\);", h, re.M)); want = set(re.findall(r"\bwwsplug\d\d_(?:rc_)?spu_func_\w{8}\b", "".join(fn(new["spu_recomp.c"], n[0]) + fn(rc, n[1]) for n in names))) | {x for n in names for x in n}
    p = h.rindex("void wwsplug"); p = h.index("\n", p) + 1; h = h[:p] + "/* plug_entries.py */\n" + "".join("void %s(spu_context* ctx);\n" % x for x in sorted(want - protos)) + h[p:]
    r = cur["spu_recomp_rc.c"]; r = r.rstrip("\n") + "\n/* ---- plug_entries.py ---- */\n" + "".join(X(fn(rc, n[1])) + "\n" for n in names)
    for f, s in zip(FILES, (c, h, r)): wr(os.path.join(D, f), s)
    print("written")
if __name__ == "__main__": main()
