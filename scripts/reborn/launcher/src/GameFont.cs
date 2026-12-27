// The game's own typeface, read at run time from assets\ui_font.bin (made on this PC from the player's copy of the game).
// The file holds a bitmap of each letter; the outlines are traced from it, so text is drawn as shapes and stays sharp at any
// size and scale. Letters the file does not have, or everything if it is missing, come from Franklin Gothic Medium (in
// Windows) or another heavy narrow face.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Launcher
{
    enum Look { Plain, Menu, Selected, Good, Evil }

    static class GameFont
    {
        public const double Cap = 61, Base = 82, Em = 100;       // of the game's file: capitals are 61 high, on a line of 100
        sealed class G { public Geometry Shape; public double Adv; public bool Thin; }
        static readonly Dictionary<int, G> glyphs = new Dictionary<int, G>();
        static readonly Dictionary<int, ImageSource> icons = new Dictionary<int, ImageSource>();
        static GlyphTypeface spare; static double spareScale;
        public static bool Loaded { get; private set; }

        /// <summary>file: ui_font.bin on the disk, or data: the same file from memory. Neither: the Windows typeface.</summary>
        public static void Load(string file, byte[] data = null)
        {
            foreach (var f in new[] { new[] { "Franklin Gothic Demi", "" }, new[] { "Franklin Gothic Medium", "" }, new[] { "Arial Narrow", "b" }, new[] { "Segoe UI Semibold", "" }, new[] { "Arial", "b" } })
            {
                var t = new Typeface(new FontFamily(f[0]), FontStyles.Normal, f[1] == "b" ? FontWeights.Bold : FontWeights.Normal, FontStretches.Normal);
                GlyphTypeface g; if (!t.TryGetGlyphTypeface(out g) || !g.FamilyNames.Values.Any(n => f[0].StartsWith(n) || n.StartsWith(f[0]))) continue;
                spare = g; spareScale = Cap / g.CapsHeight; break;
            }
            try { if (data == null && file != null) data = File.ReadAllBytes(file); if (data != null) Read(data); } catch { glyphs.Clear(); icons.Clear(); Loaded = false; }
        }

        static void Read(byte[] b)
        {
            if (b.Length < 40 || Encoding.ASCII.GetString(b, 0, 8) != "IFUIFNT1") return;
            int w = BitConverter.ToInt32(b, 8), h = BitConverter.ToInt32(b, 12), nt = BitConverter.ToInt32(b, 16), ni = BitConverter.ToInt32(b, 24);
            int line = BitConverter.ToInt32(b, 20), px = 40 + 20 * (nt + ni);
            if (w != 1024 || h != 1024 || nt <= 0 || nt + ni > 4096 || b.Length < px + w * h * 4) return;
            double k = Em / line;
            for (int i = 0; i < nt + ni; i++)
            {
                int o = 40 + 20 * i, code = BitConverter.ToInt32(b, o);
                Func<int, int> s = n => BitConverter.ToInt16(b, o + 4 + 2 * n);
                int x = s(0), y = s(1), gw = s(2), gh = s(3), xo = s(4), yo = s(5), adv = s(6);
                if (i < nt)
                {
                    var g = new G { Adv = adv * k };
                    if (gw > 3 && gh > 3) g.Shape = Trace(b, px, w, x, y, gw, gh, xo, yo, k);
                    glyphs[code] = g;
                }
                else if (code >= 0xF080 && code <= 0xF094)
                {
                    var bgra = new byte[gw * gh * 4];
                    for (int r = 0; r < gh; r++) for (int c = 0; c < gw; c++)
                    {
                        int a = px + ((y + r) * w + x + c) * 4, d = (r * gw + c) * 4;
                        bgra[d] = b[a + 2]; bgra[d + 1] = b[a + 1]; bgra[d + 2] = b[a]; bgra[d + 3] = b[a + 3];
                    }
                    var bm = BitmapSource.Create(gw, gh, 96, 96, PixelFormats.Bgra32, null, bgra, gw * 4); bm.Freeze(); icons[code] = bm;
                }
            }
            Loaded = glyphs.Count > 60;
        }

        // ---- outline of a letter: marching squares at half coverage. The bitmap is antialiased, so the crossing between two
        // pixels gives the edge to a fraction of a pixel.
        static readonly int[][] Cases = {
            null, new[]{0,3}, new[]{1,0}, new[]{1,3}, new[]{2,1}, null, new[]{2,0}, new[]{2,3}, new[]{3,2}, new[]{0,2}, null, new[]{1,2}, new[]{3,1}, new[]{0,1}, new[]{3,0}, null };

        static Geometry Trace(byte[] b, int px, int stride, int gx, int gy, int gw, int gh, int xo, int yo, double k)
        {
            Func<int, int, double> v = (x, y) => x < 0 || y < 0 || x >= gw || y >= gh ? 0 : b[px + ((gy + y) * stride + gx + x) * 4 + 3];
            var next = new Dictionary<long, long>(); var at = new Dictionary<long, Point>();
            const double T = 127.5;
            Func<int, int, int, long> key = (x, y, e) =>
            {   // edges shared by neighbouring cells get one name: horizontal ones by their left end, vertical ones by their top end
                int kx = x, ky = y, dir = 0; if (e == 1) { kx++; dir = 1; } else if (e == 2) ky++; else if (e == 3) dir = 1;
                long id = ((long)(ky + 2) << 20) | (long)((kx + 2) << 1) | (long)dir;
                if (!at.ContainsKey(id))
                {
                    double p = v(kx, ky), q = dir == 0 ? v(kx + 1, ky) : v(kx, ky + 1), t = (T - p) / (q - p);
                    at[id] = new Point(kx + 0.5 + (dir == 0 ? t : 0), ky + 0.5 + (dir == 1 ? t : 0));
                }
                return id;
            };
            for (int y = -1; y < gh; y++) for (int x = -1; x < gw; x++)
            {
                double p = v(x, y), q = v(x + 1, y), r = v(x + 1, y + 1), s = v(x, y + 1);
                int c = (p > T ? 1 : 0) | (q > T ? 2 : 0) | (r > T ? 4 : 0) | (s > T ? 8 : 0);
                if (c == 0 || c == 15) continue;
                if (c == 5 || c == 10)
                {
                    bool joined = (p + q + r + s) / 4 > T;
                    int[] m = c == 5 ? (joined ? new[] { 0, 1, 2, 3 } : new[] { 0, 3, 2, 1 }) : (joined ? new[] { 3, 0, 1, 2 } : new[] { 1, 0, 3, 2 });
                    next[key(x, y, m[0])] = key(x, y, m[1]); next[key(x, y, m[2])] = key(x, y, m[3]);
                }
                else next[key(x, y, Cases[c][0])] = key(x, y, Cases[c][1]);
            }
            var geo = new StreamGeometry { FillRule = FillRule.Nonzero };
            using (var g = geo.Open())
                while (next.Count > 0)
                {
                    long start = next.Keys.First(), e = start; var loop = new List<Point>();
                    do { loop.Add(at[e]); long n = next[e]; next.Remove(e); e = n; } while (e != start && next.ContainsKey(e));
                    if (loop.Count < 6) continue;
                    var pts = Simplify(Soften(loop), 0.07);
                    Func<Point, Point> f = z => new Point((z.X + xo) * k, (z.Y + yo) * k);
                    g.BeginFigure(f(pts[0]), true, true); g.PolyLineTo(pts.Skip(1).Select(f).ToList(), true, true);
                }
            geo.Freeze();
            return geo;
        }

        /// <summary>Evens out the pixel steps along curves; corners stay.</summary>
        static List<Point> Soften(List<Point> p)
        {
            for (int pass = 0; pass < 2; pass++)
            {
                int n = p.Count; var q = new List<Point>(n);
                for (int i = 0; i < n; i++)
                {
                    Point a = p[(i + n - 2) % n], b = p[(i + n - 1) % n], c = p[i], d = p[(i + 1) % n], e = p[(i + 2) % n];
                    Vector u = c - a, w = e - c; u.Normalize(); w.Normalize();
                    q.Add(u * w > 0.80 ? new Point((b.X + 2 * c.X + d.X) / 4, (b.Y + 2 * c.Y + d.Y) / 4) : c);
                }
                p = q;
            }
            return p;
        }
        static List<Point> Simplify(List<Point> p, double eps)
        {
            int far = 0; double best = -1; for (int i = 1; i < p.Count; i++) { double d = (p[i] - p[0]).Length; if (d > best) { best = d; far = i; } }
            var keep = new bool[p.Count + 1]; keep[0] = keep[far] = true; p.Add(p[0]);
            Action<int, int> cut = null;
            cut = (a, z) =>
            {
                double m = eps; int at = -1; Vector l = p[z] - p[a]; double len = Math.Max(l.Length, 1e-9);
                for (int i = a + 1; i < z; i++) { double d = Math.Abs(Vector.CrossProduct(l, p[i] - p[a])) / len; if (d > m) { m = d; at = i; } }
                if (at >= 0) { keep[at] = true; cut(a, at); cut(at, z); }
            };
            cut(0, far); cut(far, p.Count - 1);
            return p.Where((z, i) => i < p.Count - 1 && keep[i]).ToList();
        }

        // ---- text
        static G Get(int c)
        {
            if (c == 0x2018 || c == 0x2019) c = '\''; else if (c == 0x201C || c == 0x201D) c = '"'; else if (c == 0x2013 || c == 0x2014) c = '-'; else if (c == 0xA0) c = ' ';
            G g; if (glyphs.TryGetValue(c, out g)) return g;
            ushort id;
            if (spare != null && spare.CharacterToGlyphMap.TryGetValue(c, out id))
            {
                double em = spareScale; var o = spare.GetGlyphOutline(id, em, em).Clone();
                o.Transform = new TranslateTransform(0, Base); var fl = o.GetFlattenedPathGeometry(0.05, ToleranceType.Absolute); fl.Freeze();
                g = new G { Adv = spare.AdvanceWidths[id] * em + 1.5, Shape = fl, Thin = true };
            }
            else g = c == '?' ? new G { Adv = 20 } : Get('?');
            glyphs[c] = g; return g;
        }

        public static double Width(string s, double size) { double w = 0; foreach (char c in s) w += Get(c).Adv; return w * size / Em; }

        static readonly Dictionary<Color, Brush> brushes = new Dictionary<Color, Brush>();
        public static Brush B(Color c) { Brush b; if (!brushes.TryGetValue(c, out b)) { b = new SolidColorBrush(c); b.Freeze(); brushes[c] = b; } return b; }
        static Pen Rim(Color c, double units, double size) { var p = new Pen(B(c), 2 * units * Em / size) { LineJoin = PenLineJoin.Round }; p.Freeze(); return p; }

        /// <summary>Draws a line of text; x, y = pen start and baseline. Returns the width.</summary>
        public static double Draw(DrawingContext dc, string s, double x, double y, double size, Color col, Look look = Look.Plain)
        {
            double k = size / Em; var m = new Matrix(k, 0, 0, k, x, y - Base * k);
            Brush fill = B(col); Pen rim = null, body = null;
            // the menus' heavy letters: the same face, fattened by an outline of its own colour with a thin grey edge around it
            if (look == Look.Menu) { rim = Rim(Color.FromRgb(100, 100, 104), 0.32 + 0.0225 * size, size); body = Rim(col, 0.0150 * size, size); }
            else if (look == Look.Selected) { body = Rim(col, 0.0205 * size, size); }
            else if (look == Look.Good) { fill = B(Color.FromRgb(204, 221, 255)); rim = Rim(Color.FromRgb(45, 87, 171), 1.45, size); }
            else if (look == Look.Evil) { fill = B(Colors.Black); rim = Rim(Color.FromRgb(150, 0, 0), 1.45, size); }
            for (int pass = rim != null ? 0 : 1; pass < 2; pass++)
            {
                double pen = 0;
                foreach (char c in s)
                {
                    var g = Get(c);
                    if (g.Shape != null)
                    {
                        var t = m; t.TranslatePrepend(pen, 0); dc.PushTransform(new MatrixTransform(t));
                        if (pass == 0) dc.DrawGeometry(null, rim, g.Shape);
                        else dc.DrawGeometry(fill, body ?? (g.Thin ? Rim(((SolidColorBrush)fill).Color, size * 0.011, size) : null), g.Shape);
                        dc.Pop();
                    }
                    pen += g.Adv;
                }
            }
            return Width(s, size);
        }
        public static void Center(DrawingContext dc, string s, double cx, double y, double size, Color col, Look look = Look.Plain) { Draw(dc, s, cx - Width(s, size) / 2, y, size, col, look); }
        public static void Right(DrawingContext dc, string s, double x, double y, double size, Color col, Look look = Look.Plain) { Draw(dc, s, x - Width(s, size), y, size, col, look); }

        public static List<string> Wrap(string s, double size, double max)
        {
            var l = new List<string>();
            foreach (string par in s.Split('\n'))
            {
                string cur = "";
                foreach (string w in par.Split(' ')) { string t = cur == "" ? w : cur + " " + w; if (cur != "" && Width(t, size) > max) { l.Add(cur); cur = w; } else cur = t; }
                l.Add(cur);
            }
            return l;
        }
        /// <summary>Two lines of about the same length instead of a full one and a leftover.</summary>
        public static List<string> Balance(string s, double size, double max)
        {
            var l = Wrap(s, size, max); if (l.Count != 2 || s.Contains("\n")) return l;
            for (double m = Width(s, size) / 2; m < max; m += size) { var t = Wrap(s, size, m); if (t.Count == 2) return t; }
            return l;
        }
        /// <summary>Cuts a text that does not fit, with three dots.</summary>
        public static string Fit(string s, double size, double max)
        {
            if (Width(s, size) <= max) return s;
            while (s.Length > 1 && Width(s + "...", size) > max) s = s.Substring(0, s.Length - 1);
            return s.TrimEnd() + "...";
        }
        public static double Block(DrawingContext dc, string s, double x, double y, double size, double max, double step, Color col, int align = 0)
        {
            foreach (string l in align == 1 ? Balance(s, size, max) : Wrap(s, size, max)) { if (align == 0) Draw(dc, l, x, y, size, col); else if (align == 1) Center(dc, l, x, y, size, col); else Right(dc, l, x, y, size, col); y += step; }
            return y;
        }
        public static ImageSource Icon(int code) { ImageSource i; return icons.TryGetValue(code, out i) ? i : null; }
    }
}
