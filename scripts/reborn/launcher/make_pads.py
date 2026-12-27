"""Turns the layered controller drawings of the Gamepad Asset Pack (AL2009man, MIT, see THIRD-PARTY.txt) into art\\pad_*.txt,
which the launcher draws as shapes. Only needed again if a drawing changes: the results are kept in art\\.

usage: python -I make_pads.py <folder of https://github.com/AL2009man/Gamepad-Asset-Pack> [--boxes]

Output, one item per line:   V <width> <height>
                             P <part> <role> <fill> <stroke> <stroke width> <opacity> <path data, already in place>
part = what lights up or moves together (body = never); role: c = the face that takes the accent colour, l = light bar,
f = light that fades to its ends, s = what is printed on it (white while lit), z = invisible until lit, o = anything else.
"""
import math
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
INK = "{http://www.inkscape.org/namespaces/inkscape}"
ROOT = "Controller Asset Pack/"

# ids of the groups / shapes of each part; what is not listed belongs to the body
PADS = {
    "ds4": ("DualShock 4 Controller Images/Default Theme/Theme SVG/DS4 V2 VSC SVG.svg", {
        "g2888": "l2", "g4285": "r2", "g2888-6": "l1", "g4285-6": "r1", "g3194": "up", "g3206": "right", "g3221": "down", "g3214": "left",
        "g3134": "north", "g3127": "west", "g3098": "east", "g3091": "south", "g2827": "select", "g2810": "start", "g4305": "ls", "g4295": "rs",
        "g3630": "home", "g4867": "touch"}, {"path2171": "l", "rect3340": "f", "path2189": "c"}, ()),
    "dualsense": ("DualSense Controller Image/Default/Theme SVG/DualSense VSCView SVG.svg", {
        "g51182-0": "l2", "g51166-6": "r2", "g1288": "l1", "g59279": "r1", "g50669": "up", "g50675": "right", "g50681": "down", "g50644": "left",
        "g50483": "north", "g50501": "west", "g50489": "east", "g50495": "south", "g50533": "select", "g50517": "start", "g5800": "ls", "g5696": "rs",
        "path1961": "home"}, {"path547-7": "l", "path1961": "c"}, ()),
    "switch": ("Nintendo Switch Controller Images/Switch Pro Controller/Default Theme/Theme SVG/Switch Pro Controller VSCView.svg", {
        "path8519": "l2", "path1458": "r2", "path2365": "l1", "path5183": "r1", "g1435": "dpad", "g10427": "north", "g10432": "west", "g10422": "east",
        "g10417": "south", "g1445": "select", "g1440": "start", "g1458": "home", "g2489": "ls", "g2495": "rs"},
        {"path8519": "c", "path1458": "c", "path2365": "c", "path5183": "c"}, ("g3754",)),
    "xbox": ("Xbox Wireless Controller Images/Default Theme/Theme SVG/Xbox Series X Color/Xbox Series X Controller VSCView Black.svg", {
        "path17344": "l2", "g27170": "r2", "g26670": "dpad", "g13169": "north", "g13174": "west", "g13164": "east", "g13159": "south",
        "g8820": "select", "g8857": "start", "g13092": "home", "g95973": "ls", "g4173": "rs"}, {"path23416-7": "c"}, ()),
    "xbox360": ("Xbox 360 Controller Images/Default Theme/Theme SVG/Xbox 360 VSCView - Black.svg", {
        "g8117": "l2", "g8124": "r2", "g28984": "l1", "g28988": "r1", "g22773": "dpad", "g3573": "north", "g3567": "west", "g3555": "east", "g3561": "south",
        "g48908": "select", "g48898": "start", "g124528": "home", "g8690": "ls", "g95973": "rs"}, {"path6856": "c", "ellipse10796": "c", "path10796": "c", "ellipse8678": "c", "path29311": "c"}, ("g85681",)),
}


# parts the drawings do not have on their own: the n-th outline inside a shape, drawn over the body only while lit
CUT = {"dualsense": (("touch", "path12679-4", 5),), "xbox": (("l1", "path10543", 2), ("r1", "path10543", 1))}


# ---- geometry
def mul(a, b):
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


def app(m, x, y):
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def transform(s):
    m = (1, 0, 0, 1, 0, 0)
    for name, arg in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = [float(x) for x in NUM.findall(arg)]
        if name == "matrix":
            t = tuple(v)
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            c, s_ = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            t = (c, s_, -s_, c, 0, 0)
            if len(v) > 2:
                t = mul(mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        else:
            raise SystemExit("transform " + name)
        m = mul(m, t)
    return m


def arc(x0, y0, rx, ry, phi, large, sweep, x1, y1):
    """An SVG arc as cubic Beziers (SVG 1.1, appendix F.6)."""
    if rx == 0 or ry == 0 or (x0 == x1 and y0 == y1):
        return [("L", (x1, y1))]
    rx, ry, p = abs(rx), abs(ry), math.radians(phi)
    c, s = math.cos(p), math.sin(p)
    dx, dy = (x0 - x1) / 2, (y0 - y1) / 2
    xp, yp = c * dx + s * dy, -s * dx + c * dy
    k = xp * xp / rx / rx + yp * yp / ry / ry
    if k > 1:
        rx, ry = rx * math.sqrt(k), ry * math.sqrt(k)
    n = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp
    q = math.sqrt(max(0, n / (rx * rx * yp * yp + ry * ry * xp * xp))) * (-1 if large == sweep else 1)
    cxp, cyp = q * rx * yp / ry, -q * ry * xp / rx
    cx, cy = c * cxp - s * cyp + (x0 + x1) / 2, s * cxp + c * cyp + (y0 + y1) / 2
    a0 = math.atan2((yp - cyp) / ry, (xp - cxp) / rx)
    d = math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx) - a0
    if sweep and d < 0:
        d += 2 * math.pi
    if not sweep and d > 0:
        d -= 2 * math.pi
    out, k = [], max(1, math.ceil(abs(d) / (math.pi / 2) - 1e-6))
    st = d / k
    t = 4 / 3 * math.tan(st / 4)
    pt = lambda u, v: (cx + c * rx * u - s * ry * v, cy + s * rx * u + c * ry * v)
    for i in range(k):
        a, b = a0 + i * st, a0 + (i + 1) * st
        out.append(("C", pt(math.cos(a) - t * math.sin(a), math.sin(a) + t * math.cos(a)) + pt(math.cos(b) + t * math.sin(b), math.sin(b) - t * math.cos(b)) + pt(math.cos(b), math.sin(b))))
    return out


def parse(d):
    """Path data as absolute M, L, C, Z."""
    tok = re.findall(r"[a-zA-Z]|" + NUM.pattern, d)
    i, out, cmd = 0, [], None
    x = y = sx = sy = 0.0
    last = None                                   # control point for the smooth forms

    def flag():                                   # arc flags may be glued to what follows ("01.5")
        nonlocal i
        t = tok[i]
        if t in ("0", "1"):
            i += 1
            return int(t)
        tok[i] = t[1:]
        return int(t[0])

    def num():
        nonlocal i
        i += 1
        return float(tok[i - 1])

    while i < len(tok):
        if re.fullmatch(r"[a-zA-Z]", tok[i]):
            cmd = tok[i]
            i += 1
        r, c = cmd.islower(), cmd.upper()
        bx, by = (x, y) if r else (0.0, 0.0)
        if c == "Z":
            out.append(("Z", ()))
            x, y, last = sx, sy, None
            continue
        if c == "M":
            x, y = bx + num(), by + num()
            sx, sy, last = x, y, None
            out.append(("M", (x, y)))
            cmd = "l" if r else "L"
        elif c in "LHV":
            if c == "L":
                x, y = bx + num(), by + num()
            elif c == "H":
                x = bx + num()
            else:
                y = by + num()
            out.append(("L", (x, y)))
            last = None
        elif c in "CS":
            if c == "C":
                a = (bx + num(), by + num())
            else:
                a = (2 * x - last[1][0], 2 * y - last[1][1]) if last and last[0] == "C" else (x, y)
            b = (bx + num(), by + num())
            x, y = bx + num(), by + num()
            out.append(("C", a + b + (x, y)))
            last = ("C", b)
        elif c in "QT":
            if c == "Q":
                q = (bx + num(), by + num())
            else:
                q = (2 * x - last[1][0], 2 * y - last[1][1]) if last and last[0] == "Q" else (x, y)
            nx, ny = bx + num(), by + num()
            out.append(("C", (x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y), nx + 2 / 3 * (q[0] - nx), ny + 2 / 3 * (q[1] - ny), nx, ny)))
            x, y, last = nx, ny, ("Q", q)
        elif c == "A":
            rx, ry, ph = num(), num(), num()
            la, sw = flag(), flag()
            nx, ny = bx + num(), by + num()
            out += arc(x, y, rx, ry, ph, la, sw, nx, ny)
            x, y, last = nx, ny, None
        else:
            raise SystemExit("path command " + cmd)
    return out


def shape(e, tag):
    f = lambda k: float(NUM.match(e.get(k, "0")).group())
    if tag == "path":
        return parse(e.get("d", ""))
    if tag in ("ellipse", "circle"):
        rx, ry = (f("rx"), f("ry")) if tag == "ellipse" else (f("r"), f("r"))
        cx, cy = f("cx"), f("cy")
        return [("M", (cx + rx, cy))] + arc(cx + rx, cy, rx, ry, 0, 0, 1, cx - rx, cy) + arc(cx - rx, cy, rx, ry, 0, 0, 1, cx + rx, cy) + [("Z", ())]
    x, y, w, h = f("x"), f("y"), f("width"), f("height")
    rx, ry = f("rx") or f("ry"), f("ry") or f("rx")
    rx, ry = min(rx, w / 2), min(ry, h / 2)
    p = [("M", (x + rx, y)), ("L", (x + w - rx, y))]
    for ax, ay, bx, by, lx, ly in ((x + w - rx, y, x + w, y + ry, x + w, y + h - ry), (x + w, y + h - ry, x + w - rx, y + h, x + rx, y + h),
                                   (x + rx, y + h, x, y + h - ry, x, y + ry), (x, y + ry, x + rx, y, None, None)):
        p += arc(ax, ay, rx, ry, 0, 0, 1, bx, by) if rx else []
        if lx is not None:
            p.append(("L", (lx, ly)))
    return p + [("Z", ())]


def split(p):
    out = []
    for c in p:
        if c[0] == "M":
            out.append([])
        out[-1].append(c)
    return out


def box(p):
    xs = [v for _, a in p for v in a[0::2]]
    ys = [v for _, a in p for v in a[1::2]]
    return min(xs), min(ys), max(xs), max(ys)


def text(p, rule):
    n = lambda v: ("%.2f" % v).rstrip("0").rstrip(".")
    return ("F0" if rule == "evenodd" else "F1") + "".join(c + " ".join(n(v) for v in a) for c, a in p)


# ---- styles
def style(e, css):
    d = {}
    for k in ("fill", "stroke", "stroke-width", "opacity", "fill-opacity", "stroke-opacity", "fill-rule", "display"):
        if e.get(k):
            d[k] = e.get(k)
    for c in (e.get("class") or "").split():
        d.update(css.get(c, {}))
    d.update({k.strip(): v.strip() for k, v in (x.split(":", 1) for x in e.get("style", "").split(";") if ":" in x)})
    return d


def colour(v, a):
    if v in (None, "none"):
        return "-"
    if v.startswith("url"):
        v = "#ffffff"
    v = v.lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return "%02x%s" % (round(255 * a), v.lower())


def convert(svg, parts, roles, drop, boxes):
    r = ET.fromstring(svg)
    css = {}
    for e in r.iter():
        if e.tag.endswith("}style"):
            for n, b in re.findall(r"\.([\w-]+)\s*\{([^}]*)\}", e.text or ""):
                css[n] = {k.strip(): v.strip() for k, v in (x.split(":", 1) for x in b.split(";") if ":" in x)}
    vb = [float(x) for x in r.get("viewBox").replace(",", " ").split()]
    items = []

    def walk(e, m, inh, part, op):
        tag = e.tag.split("}")[-1]
        if tag not in ("g", "path", "rect", "circle", "ellipse") or e.get("id") in drop:
            return
        s = style(e, css)
        if s.get("display") == "none":
            return
        part = parts.get(e.get("id"), part)
        m = mul(m, transform(e.get("transform")))
        op *= float(s.get("opacity", 1))
        now = dict(inh)
        now.update({k: v for k, v in s.items() if k in ("fill", "stroke", "stroke-width", "fill-opacity", "stroke-opacity", "fill-rule")})
        if tag == "g":
            for c in e:
                walk(c, m, now, part, op)
            return
        p = [(c, tuple(v for i in range(0, len(a), 2) for v in app(m, a[i], a[i + 1]))) for c, a in shape(e, tag)]
        k = math.sqrt(abs(m[0] * m[3] - m[1] * m[2]))
        fill = colour(now.get("fill", "#000000"), float(now.get("fill-opacity", 1)))
        stroke = colour(now.get("stroke"), float(now.get("stroke-opacity", 1)))
        w = float(NUM.match(str(now.get("stroke-width", 1))).group()) * k if stroke != "-" else 0
        if fill == "-" and (stroke == "-" or w == 0):
            return
        lab = (e.get(INK + "label") or "").lower()
        role = roles.get(e.get("id")) or ("c" if part != "body" and lab.startswith("color") else
                                                                                       "s" if part != "body" and re.search(r"symbol|text|icon|^[xy]$", lab) else "o")
        items.append([part, role, fill, stroke, w, op, now.get("fill-rule", "nonzero"), p, e.get("id")])
        if boxes and len(split(p)) > 1 and part == "body":
            for i, q in enumerate(split(p)):
                b = box(q)
                if (b[2] - b[0]) * (b[3] - b[1]) > vb[2] * vb[3] * 0.002:
                    print("   ", e.get("id"), i, [round(v) for v in b])

    for e in r:
        walk(e, (1, 0, 0, 1, -vb[0], -vb[1]), {}, "body", 1.0)
    return vb, items


def main():
    pack, boxes = sys.argv[1], "--boxes" in sys.argv
    for name, (path, parts, roles, drop) in PADS.items():
        # out of the repository itself: the folder may lack files whose names are too long for Windows
        svg = subprocess.run(["git", "-C", pack, "show", "HEAD:" + ROOT + path], capture_output=True, check=True).stdout
        if boxes:
            print(name)
        vb, items = convert(svg, parts, roles, drop, boxes)
        missing = set(parts.values()) - {i[0] for i in items}
        if missing:
            raise SystemExit(f"{name}: no shapes for {missing}")
        for part, src, n in CUT.get(name, ()):
            q = split(next(i[7] for i in items if i[8] == src))[n]
            items.append([part, "z", "ff808080", "-", 0, 1, "nonzero", q, ""])
        # a symbol printed beside its button stays as it is when the button lights up
        for i in items:
            if i[1] == "s":
                b, faces = box(i[7]), [box(f[7]) for f in items if f[0] == i[0] and f[1] == "c"]
                x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                if not any(f[0] < x < f[2] and f[1] < y < f[3] for f in faces):
                    i[1] = "o"
        if boxes:
            for part in ("ls", "rs", "l1", "l2", "r1", "r2", "touch", "dpad"):
                b = [box(i[7]) for i in items if i[0] == part]
                if b:
                    print("   ", part, [round(f(v[j] for v in b)) for j, f in enumerate((min, min, max, max))])
        out = ["V %g %g" % (vb[2], vb[3])]
        for part, role, fill, stroke, w, op, rule, p, _ in items:
            out.append(" ".join(("P", part, role, fill, stroke, "%.3f" % w, "%.3g" % op, text(p, rule))))
        f = os.path.join(HERE, "art", f"pad_{name}.txt")
        open(f, "w", newline="\n").write("\n".join(out) + "\n")
        print(f"{name}: {len(items)} shapes, {os.path.getsize(f) // 1024} KB")


main()
