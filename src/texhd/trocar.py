"""trocar.py <pack> <pack with new pictures> <out pack>   The first pack with the entries of the second one in place of its own (or added); the rest is copied byte for byte.
The new file is written beside and checked with verificar.py's rules by whoever calls it; the first pack is only read."""
import os, struct, sys
R = struct.Struct("<QQIHHHHBBHI")
def table(p):
    f = open(p, "rb"); assert f.read(8) == b"IFTEXHD1", p + ": not a pack"; c, z = struct.unpack("<II", f.read(8)); return f, {e[0]: e for e in (R.unpack(f.read(R.size)) for _ in range(c))}
a, b, out = sys.argv[1:4]; assert not os.path.exists(out), out + " exists"; fa, A = table(a); fb, B = table(b); K = sorted(set(A) | set(B)); at = 16 + len(K) * R.size
new = sum(k not in A for k in K); T = []
for k in K: e = (B if k in B else A)[k]; T.append((k, at) + e[2:]); at += e[2]
with open(out, "wb") as o:
    o.write(b"IFTEXHD1" + struct.pack("<II", len(K), 0)); [o.write(R.pack(*e)) for e in T]
    for e in T:
        f, s = (fb, B[e[0]]) if e[0] in B else (fa, A[e[0]]); f.seek(s[1]); d = f.read(s[2]); assert len(d) == e[2] and o.tell() == e[1]; o.write(d)
    assert o.tell() == at; o.flush(); os.fsync(o.fileno())
print("%d textures: %d replaced, %d added, %.0f MB" % (len(K), len(B) - new, new, at / 1e6))
