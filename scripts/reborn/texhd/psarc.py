"""list / read a PSARC (zlib). psarc.py <file> list | get <name> <out>"""
import struct, sys, zlib
class Psarc:
    def __init__(s, p):
        s.f = open(p, "rb"); h = s.f.read(32); m, v, c, toc, es, n, bs, fl = struct.unpack(">4sI4sIIIII", h); assert m == b"PSAR"; s.bs = bs; s.fl = fl
        t = s.f.read(toc - 32); s.e = [struct.unpack_from(">16sI", t, i * es) + (int.from_bytes(t[i * es + 20:i * es + 25], "big"), int.from_bytes(t[i * es + 25:i * es + 30], "big")) for i in range(n)]
        w = 2 if bs <= 65536 else 3 if bs <= 1 << 24 else 4; r = t[n * es:]; s.z = [int.from_bytes(r[i:i + w], "big") for i in range(0, len(r) - w + 1, w)]
        s.names = [""] + s.read(0).decode("latin-1").replace("\0", "\n").split("\n"); s.names = s.names[:n]
    def read(s, i, limit=1 << 62):
        _, k, sz, off = s.e[i]; s.f.seek(off); o = []; got = 0
        while got < sz and got < limit:
            z = s.z[k] or s.bs; b = s.f.read(z); k += 1; want = min(s.bs, sz - got)
            if len(b) != want or b[:1] == b"\x78":
                try: b = zlib.decompress(b)
                except zlib.error: pass
            o.append(b); got += len(b)
        return b"".join(o)
if __name__ == "__main__":
    a = Psarc(sys.argv[1]); print(len(a.e), "files", a.bs, a.fl)
    for i in range(1, len(a.e)): print(a.e[i][2], a.names[i])
