#!/usr/bin/env python3
"""pgo_pack.py -- the compiler profile that comes with this project (pgo/conduit.proftext.xz): how often each function and each branch ran while we played. Names, checksums and counts, no code.

  pgo_pack.py use <llvm-profdata.exe> <folder of this project> <out.profdata>      unpacks it for this PC (setup.ps1 does it)
  pgo_pack.py make <llvm-profdata.exe> <in.profdata> <folder it was built in>      writes pgo/conduit.proftext.xz from a new one

The compiler names functions that are private to a file by that file's whole path, so a profile would only half fit in another folder: the packed one says @ROOT@ there."""
import lzma, os, re, subprocess, sys
XZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pgo", "conduit.proftext.xz"); T = b"@ROOT@"
def records(b):
    """header, then one record per function: name, checksum, counts"""
    i = b.index(b"\n", b.rindex(b"\n:", 0, 200) + 1) + 1; return b[:i], [r for r in b[i:].split(b"\n\n") if r.strip()]
if __name__ == "__main__":
    if len(sys.argv) != 5: sys.exit(__doc__)
    what, tool = sys.argv[1:3]
    if what == "use":
        root, out = os.path.abspath(sys.argv[3]).encode("utf-8"), sys.argv[4]; b = lzma.open(XZ).read(); n = b.count(T); tmp = out + ".proftext"; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(tmp, "wb").write(b.replace(T, root)); subprocess.check_call([tool, "merge", "-o", out, tmp]); os.remove(tmp); print("profile ready: %.0f MB, %d names set to this folder" % (os.path.getsize(out) / 2**20, n))
    else:
        root = os.path.abspath(sys.argv[4]).encode("utf-8"); tmp = XZ + ".tmp"; os.makedirs(os.path.dirname(XZ), exist_ok=True); subprocess.check_call([tool, "merge", "--text", "-o", tmp, sys.argv[3]])
        b = open(tmp, "rb").read().replace(b"\r\n", b"\n"); os.remove(tmp); h, R = records(b); k = [r for r in R if not re.match(rb"\n*[A-Za-z]:[\\/]", r) or r.lstrip(b"\n").lower().startswith(root.lower() + b"\\")]
        b = h + b"\n\n".join(k).replace(root, T) + b"\n\n"; left = re.findall(rb"(?m)^[A-Za-z]:[\\/][^\n]*", b)
        if left: sys.exit("folder names left: %r" % left[:3])
        lzma.open(XZ, "wb", preset=9 | lzma.PRESET_EXTREME).write(b); print("%d of %d functions kept, %.1f MB -> %.1f MB" % (len(k), len(R), len(b) / 2**20, os.path.getsize(XZ) / 2**20))
