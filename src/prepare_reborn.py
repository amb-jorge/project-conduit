#!/usr/bin/env python3
"""Generate the inFAMOUSreborn tree's game code from our own dump, then apply its patches.

inFAMOUSreborn (https://github.com/whompay/inFAMOUSreborn, cloned in ./reborn, git-ignored) was made
from the European disc (BCES00220). Our American EBOOT.elf (BCUS98119) is byte-identical to theirs
(sha256 095d8514...), so the same pipeline and the same patches apply.

This runs the [[step]] pipeline of reborn/installer/infamous.toml without its Rust installer:
the steps come from that file, every output is checked against installer/generated.lock before and
after patching, and nothing in our dump is written to (the game folder is linked with a junction).

  python src/prepare_reborn.py [--regen] [--only STEP] [--jobs N]

Needs Python 3.11+ to run (tomllib); the lifters run with --python (default: the same one).
"""
import argparse
import glob
import hashlib
import os
import struct
import subprocess
import sys
import time
import tomllib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
R = os.path.join(ROOT, "reborn")
NO_NL = b"\\ No newline at end of file\n"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------ built-in steps
def carve(src, off, size, dst):
    with open(src, "rb") as f:
        f.seek(int(off, 0))
        d = f.read(int(size, 0))
    if len(d) != int(size, 0):
        sys.exit(f"carve {off}+{size} is past the end of {src}")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as f:
        f.write(d)


def extract_jobmods(elf, out):
    d = open(elf, "rb").read()
    os.makedirs(out, exist_ok=True)
    names, i = [], 0x20
    while i + 4 <= len(d):
        if d[i:i + 4] == b"\xC0\xDE\xC0\xDE":
            s = i - 0x20
            w = struct.unpack_from(">6I", d, s)
            entry, size = w[4], w[5]
            if (all(x >> 25 == 0x21 for x in w[:4]) and 0x24 <= size <= 0x40000
                    and s + size <= len(d) and entry < size):
                m = d[s:s + size]
                name = f"jobmod_{hashlib.sha1(m).hexdigest()[:12]}_e{entry:04X}"
                if name not in names:
                    with open(os.path.join(out, name + ".bin"), "wb") as f:
                        f.write(m)
                    names.append(name)
                i = s + max(size, 0x24)
                continue
        i += 4
    if not names:
        sys.exit("no WWS job modules found")
    print(f"  {len(names)} job modules -> {out}")


# ------------------------------------------------------------------ patches (strict, like diff.rs)
def convert_eol(d, crlf):
    d = d.replace(b"\r\n", b"\n")
    return d.replace(b"\n", b"\r\n") if crlf else d


def rng(s):
    a, _, b = s.partition(b",")
    return int(a), int(b) if b else 1


def apply_patch(old, patch):
    if patch.startswith(b"# eol lf\n"):
        old = convert_eol(old, False)
    elif patch.startswith(b"# eol crlf\n"):
        old = convert_eol(old, True)
    src, raw = lines(old), lines(patch)
    out, cur, k = [], 0, 0
    while k < len(raw):
        l = raw[k]
        k += 1
        if not l.startswith(b"@@ "):
            if l.startswith((b"--- ", b"+++ ", b"# ")) or not l.strip():
                continue
            raise ValueError(f"unexpected line in patch: {l[:80]!r}")
        p = l.split()
        os_, oc = rng(p[1][1:])
        _, nc = rng(p[2][1:])
        at = os_ if oc == 0 else os_ - 1
        if at < cur or at > len(src):
            raise ValueError(f"hunk at {os_} out of order")
        out.extend(src[cur:at])
        cur = at
        so = sn = 0
        while so < oc or sn < nc:
            l = raw[k]
            k += 1
            tag, body = l[:1], l[1:]
            if k < len(raw) and raw[k] == NO_NL:
                k += 1
                body = body[:-1]
            if tag == b"+":
                out.append(body)
                sn += 1
                continue
            if src[cur] != body:
                raise ValueError(f"context mismatch at line {cur + 1} (hunk at {os_})")
            if tag == b" ":
                out.append(body)
                sn += 1
            elif tag != b"-":
                raise ValueError(f"bad line in hunk at {os_}")
            so += 1
            cur += 1
    out.extend(src[cur:])
    return b"".join(out)


def lines(d):
    """Split on LF only, keeping terminators (a lone CR is not a line end)."""
    parts = d.split(b"\n")
    out = [x + b"\n" for x in parts[:-1]]
    if parts[-1]:
        out.append(parts[-1])
    return out


def apply_all(loose):
    lock = os.path.join(R, "installer", "generated.lock")
    bad = done = same = 0
    for ln in open(lock, encoding="utf-8"):
        if not ln.startswith("file "):
            continue
        _, base, fin, path = ln.rstrip("\n").split(" ", 3)
        if path in loose:
            continue
        p = os.path.join(R, path)
        cur = sha256(p) if os.path.exists(p) else "-"
        if cur == fin:
            same += 1
            continue
        if cur != base:
            print(f"  MISMATCH {path}: have {cur[:12]}, pipeline gives {base[:12]}")
            bad += 1
            continue
        if fin == "-":
            os.remove(p)
            done += 1
            continue
        old = open(p, "rb").read() if cur != "-" else b""
        new = apply_patch(old, open(os.path.join(R, "installer", "patches", path + ".patch"), "rb").read())
        if hashlib.sha256(new).hexdigest() != fin:
            print(f"  PATCHED FILE DIFFERS {path}")
            bad += 1
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(new)
        done += 1
    print(f"patches: {done} applied, {same} already final, {bad} bad")
    return bad == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--elf", default=os.path.join(ROOT, "Infamous", "PS3_GAME", "USRDIR", "EBOOT.elf"))
    ap.add_argument("--python", default=sys.executable,
                    help="needs capstone, numpy and Pillow")
    ap.add_argument("--jobs", default="8")
    ap.add_argument("--regen", action="store_true")
    ap.add_argument("--only", help="run a single step and stop (no patching)")
    ap.add_argument("--patch-only", action="store_true")
    a = ap.parse_args()

    m = tomllib.load(open(os.path.join(R, "installer", "infamous.toml"), "rb"))
    if sha256(a.elf) not in m["game"]["eboot_sha256"]:
        sys.exit(f"{a.elf} is not the EBOOT this port was made from")

    game = os.path.join(R, m["game"]["link_name"])
    if not os.path.exists(game):
        subprocess.check_call(["cmd", "/c", "mklink", "/J", game, os.path.join(ROOT, "Infamous")])

    work = os.path.join(R, ".installer", "work")
    state = os.path.join(R, ".installer", "steps")
    os.makedirs(work, exist_ok=True)
    os.makedirs(state, exist_ok=True)
    sub = {"root": R, "port": os.path.join(R, "infamous-recomp"), "toolkit": os.path.join(R, "ps3recomp"),
           "game": game, "usrdir": os.path.join(game, "PS3_GAME", "USRDIR"), "elf": a.elf,
           "python": a.python, "work": work, "jobs": a.jobs}

    def ex(s, **kw):
        for k, v in {**sub, **kw}.items():
            s = s.replace("{" + k + "}", v)
        return s

    if not a.patch_only:
        for st in m["step"]:
            if a.only and st["id"] != a.only:
                continue
            mark = os.path.join(state, st["id"])
            if os.path.exists(mark) and not a.regen and not a.only:
                print(f"[done] {st['id']}")
                continue
            t0 = time.time()
            print(f"[{st['id']}] {st['title']}", flush=True)
            for d in st.get("mkdirs", []):
                os.makedirs(ex(d), exist_ok=True)
            if "builtin" in st:
                {"carve": carve, "extract-jobmods": extract_jobmods}[st["builtin"]](*map(ex, st["args"]))
                rc = 0
            else:
                files = sorted(glob.glob(ex(st["for_each"]))) if "for_each" in st else [""]
                env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", **{k: ex(v) for k, v in st.get("env", {}).items()})
                with open(os.path.join(work, st["id"] + ".log"), "w") as log:
                    for f in files:
                        cmd = [ex(x, file=f) for x in st["run"]]
                        rc = subprocess.call(cmd, cwd=ex(st.get("cwd", "{root}")), env=env,
                                             stdout=log, stderr=subprocess.STDOUT)
                        if rc:
                            break
            print(f"    rc={rc} {time.time() - t0:.0f} s", flush=True)
            if rc and not st.get("optional"):
                sys.exit(f"step {st['id']} failed; see {work}\\{st['id']}.log")
            if not rc:
                open(mark, "w").close()
        if a.only:
            return
    if not apply_all(set(m["generated"].get("loose", []))):
        sys.exit(1)
    opd(a)


def opd(a):
    """recompiled/opd.json, which the register analysis of the build reads (PORT_PPU_ABI); the tool comes with reborn-local.patch"""
    tool = os.path.join(R, "ps3recomp", "tools", "ppu_opd.py")
    if not os.path.exists(tool):
        print("apply reborn-local.patch, then run this again with --patch-only: it writes recompiled/opd.json")
        return
    d = open(a.elf, "rb").read()
    entry, off = struct.unpack_from(">QQ", d, 24)
    n, sz = struct.unpack_from(">H", d, 56)[0], struct.unpack_from(">H", d, 54)[0]
    for i in range(n):
        kind, _, at, va, _, size = struct.unpack_from(">IIQQQQ", d, off + i * sz)
        if kind == 1 and va <= entry < va + size:
            toc = struct.unpack_from(">I", d, at + entry - va + 4)[0]
            subprocess.check_call([sys.executable, tool, a.elf, "%X" % toc, os.path.join(R, "infamous-recomp", "recompiled", "opd.json")])
            subprocess.check_call([sys.executable, os.path.join(R, "ps3recomp", "tools", "ppu_toc.py"), a.elf, os.path.join(R, "infamous-recomp", "recompiled", "toc.json")])      # the constant tables of addresses (PORT_PPU_TOC)
            return
    sys.exit("no function descriptor at the entry point")


if __name__ == "__main__":
    main()
