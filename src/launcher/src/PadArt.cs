// The controller drawings (art\pad_*.txt, made by make_pads.py from the Gamepad Asset Pack by AL2009man, MIT) and the live view
// of the Comando page. A drawing is a list of shapes in paint order; each belongs to a part (a button, a stick, the body) and
// the faces of a part take the accent colour while it is pressed.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Windows;
using System.Windows.Media;

namespace Launcher
{
    sealed class PadArt
    {
        internal sealed class Shape { public string Part; public char Role; public Color? Fill, Line; public double Width, Opacity; public Geometry Geo; public Rect Box; public Brush Brush; public Pen Pen; }
        public double W, H; internal readonly List<Shape> Shapes = new List<Shape>(); readonly Dictionary<string, Rect> boxes = new Dictionary<string, Rect>();
        internal readonly List<Geometry> Outline = new List<Geometry>();         // the big shapes, whose edge is the controller's silhouette
        static readonly Dictionary<string, PadArt> cache = new Dictionary<string, PadArt>();

        public Rect Box(string part) { Rect r; return boxes.TryGetValue(part, out r) ? r : Rect.Empty; }
        public static PadArt For(PadState p)
        {
            var k = p == null ? PadKind.PS4 : p.Kind;
            return Get(k == PadKind.PS4 || k == PadKind.PS3 ? "ds4" : k == PadKind.PS5 || k == PadKind.Edge ? "dualsense" : k == PadKind.Switch || k == PadKind.JoyCon ? "switch" : k == PadKind.Xbox360 ? "xbox360" : "xbox");
        }
        static Color? Col(string s) { if (s == "-") return null; uint v = uint.Parse(s, NumberStyles.HexNumber, CultureInfo.InvariantCulture); return Color.FromArgb((byte)(v >> 24), (byte)(v >> 16), (byte)(v >> 8), (byte)v); }
        static PadArt Get(string name)
        {
            PadArt a; if (cache.TryGetValue(name, out a)) return a; a = new PadArt(); var ic = CultureInfo.InvariantCulture;
            using (var s = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("pad_" + name + ".txt")))
                for (string l; (l = s.ReadLine()) != null; )
                {
                    if (l[0] == 'V') { string[] v = l.Split(' '); a.W = double.Parse(v[1], ic); a.H = double.Parse(v[2], ic); continue; }
                    string[] f = l.Split(new[] { ' ' }, 8); var x = new Shape { Part = f[1], Role = f[2][0], Fill = Col(f[3]), Line = Col(f[4]), Width = double.Parse(f[5], ic), Opacity = double.Parse(f[6], ic), Geo = Geometry.Parse(f[7]) };
                    x.Geo.Freeze(); x.Box = x.Geo.Bounds; if (x.Fill != null) x.Brush = GameFont.B(Fade(x.Fill.Value, x.Opacity));
                    if (x.Line != null) { x.Pen = new Pen(GameFont.B(Fade(x.Line.Value, x.Opacity)), x.Width) { LineJoin = PenLineJoin.Round }; x.Pen.Freeze(); }
                    a.Shapes.Add(x); Rect b; a.boxes[x.Part] = a.boxes.TryGetValue(x.Part, out b) ? Rect.Union(b, x.Box) : x.Box;
                }
            foreach (var x in a.Shapes) if (x.Role != 'z' && x.Fill != null && (x.Part == "body" || x.Part[0] == 'l' || x.Part[0] == 'r') && x.Box.Width * x.Box.Height > a.W * a.H * 0.012 && x.Part != "ls" && x.Part != "rs") a.Outline.Add(x.Geo);
            return cache[name] = a;
        }
        static Color Fade(Color c, double o) { return Color.FromArgb((byte)(c.A * o), c.R, c.G, c.B); }
    }

    /// <summary>The connected controller, doing what the real one does: buttons, sticks, triggers, touchpad, light bar, tilt.</summary>
    sealed class PadView : FrameworkElement
    {
        PadState p; readonly Config cfg; const double VW = 560, VH = 360;
        static readonly Color Hot = Color.FromRgb(58, 124, 232), Halo = Color.FromArgb(110, 96, 160, 255);
        public PadView(Config c) { cfg = c; Width = VW; Height = 420; }
        public void Update(PadState s) { p = s; InvalidateVisual(); }

        static readonly KeyValuePair<string, PB>[] Buttons = {
            B("south", PB.Cross), B("east", PB.Circle), B("west", PB.Square), B("north", PB.Triangle), B("l1", PB.L1), B("r1", PB.R1), B("select", PB.Select), B("start", PB.Start), B("home", PB.Home),
            B("up", PB.Up), B("down", PB.Down), B("left", PB.Left), B("right", PB.Right), B("touch", PB.Touch), B("ls", PB.L3), B("rs", PB.R3) };
        static KeyValuePair<string, PB> B(string k, PB v) { return new KeyValuePair<string, PB>(k, v); }

        protected override void OnRender(DrawingContext dc)
        {
            var s = p ?? new PadState(); bool none = p == null; var art = PadArt.For(p);
            double roll = s.HasMotion ? Math.Atan2(-s.AX, Math.Sqrt(s.AY * s.AY + s.AZ * s.AZ)) * 57.3 : 0; roll = Math.Sign(roll) * Math.Max(0, Math.Min(40, Math.Abs(roll) - 1.5));      // held about level: drawn level
            // the drawing in the middle of its area, turned with the controller; turning needs a little room
            double k = Math.Min(VW / art.W, VH / art.H) * 0.965, u = 1 / k;                         // u = one page unit in the drawing's own
            dc.PushTransform(new TranslateTransform(VW / 2, VH / 2)); dc.PushTransform(new RotateTransform(roll));
            dc.PushTransform(new ScaleTransform(k, k)); dc.PushTransform(new TranslateTransform(-art.W / 2, -art.H / 2)); if (none) dc.PushOpacity(0.30);

            // on the paper: a soft shadow and an uneven ink line around the silhouette
            if (!none)
            {
                dc.PushTransform(new TranslateTransform(3 * u, 6 * u));
                foreach (double w in new[] { 22.0, 15, 9, 4 }) { var pen = new Pen(GameFont.B(Color.FromArgb(9, 0, 0, 0)), w * u) { LineJoin = PenLineJoin.Round }; foreach (var g in art.Outline) dc.DrawGeometry(null, pen, g); }
                dc.Pop();
            }
            var ink = new Pen(GameFont.B(Color.FromArgb(235, 12, 12, 14)), 3.4 * u) { LineJoin = PenLineJoin.Round };
            foreach (var g in art.Outline) dc.DrawGeometry(null, ink, g);
            dc.PushTransform(new TranslateTransform(0.9 * u, 0.7 * u)); foreach (var g in art.Outline) dc.DrawGeometry(null, ink, g); dc.Pop();

            var lit = new HashSet<string>(); foreach (var b in Buttons) if ((s.Buttons & b.Value) != 0) lit.Add(b.Key);
            Color? light = none ? null : Light();
            foreach (var x in art.Shapes)
            {
                bool on = lit.Contains(x.Part), stick = x.Part == "ls" || x.Part == "rs";
                if (stick)
                {
                    double sx = x.Part == "ls" ? s.LX : s.RX, sy = x.Part == "ls" ? s.LY : s.RY, m = Math.Sqrt(sx * sx + sy * sy), n = m > 1 ? 1 / m : 1, r = art.Box(x.Part).Width * 0.17;
                    dc.PushTransform(new TranslateTransform(sx * n * r, sy * n * r));
                }
                if (x.Role == 'l' || x.Role == 'f') LightShape(dc, x, light, u);
                else if (x.Role == 'z') { if (on) Lit(dc, x.Geo, u, 0.62); }
                else
                {
                    dc.DrawGeometry(x.Role == 's' && on && x.Brush != null ? Brushes.White : x.Brush, x.Pen, x.Geo);
                    if (x.Role == 'c')
                    {
                        if (on) Lit(dc, x.Geo, u, 1);
                        float t = x.Part == "l2" ? s.L2 : x.Part == "r2" ? s.R2 : 0;
                        if (t > 0.02f)
                        {   // the trigger fills up as far as it is pulled
                            // (its lower end is behind the bumper: count from where it comes out)
                            var c = x.Box; double low = c.Bottom, b = art.Box(x.Part == "l2" ? "l1" : "r1").Top; if (b > c.Top && b < low) low = b + (low - b) * 0.45; c = new Rect(c.X, low - (low - c.Top) * t, c.Width, x.Box.Bottom - low + (low - c.Top) * t); dc.PushClip(new RectangleGeometry(c)); dc.DrawGeometry(GameFont.B(Hot), null, x.Geo); dc.Pop();
                        }
                        if (x.Part == "dpad") for (int i = 0; i < 4; i++) if (((s.Buttons & new[] { PB.Up, PB.Right, PB.Down, PB.Left }[i]) != 0)) { dc.PushClip(Wedge(x.Box, i)); dc.DrawGeometry(GameFont.B(Hot), null, x.Geo); dc.Pop(); }
                    }
                }
                if (stick) dc.Pop();
            }
            if (s.TouchDown && !art.Box("touch").IsEmpty)
            {   // where the finger is
                var t = art.Box("touch"); var c = new Point(t.X + t.Width * s.TouchX, t.Y + t.Height * s.TouchY); dc.DrawEllipse(GameFont.B(Halo), null, c, 13 * u, 13 * u); dc.DrawEllipse(GameFont.B(Hot), new Pen(Brushes.White, 1.4 * u), c, 7 * u, 7 * u);
            }
            if (!none) { Reading(dc, art.Box("ls"), s.LX, s.LY, u); Reading(dc, art.Box("rs"), s.RX, s.RY, u); }
            if (none) dc.Pop(); for (int i = 0; i < 4; i++) dc.Pop();

            if (s.HasMotion)
            {   // a level: the dot is where a marble would roll
                var c = new Point(VW / 2, 392); const double R = 22; var thin = new Pen(GameFont.B(Color.FromRgb(170, 170, 170)), 1); dc.DrawEllipse(GameFont.B(Color.FromArgb(150, 255, 255, 255)), new Pen(GameFont.B(Ink.Line), 1.6), c, R, R);
                dc.DrawLine(thin, new Point(c.X - R, c.Y), new Point(c.X + R, c.Y)); dc.DrawLine(thin, new Point(c.X, c.Y - R), new Point(c.X, c.Y + R));
                var v = new Vector(-s.AX, s.AZ); if (v.Length > 1) v.Normalize(); dc.DrawEllipse(GameFont.B(Ink.Blue), null, c + v * (R - 5), 5, 5);
            }
        }

        Color? Light()
        {
            string v = cfg.Get("PAD_LIGHTBAR", "karma"); if (v == "off") return null; uint c; if (v == "karma" || !uint.TryParse(v, NumberStyles.HexNumber, CultureInfo.InvariantCulture, out c)) return Color.FromRgb(46, 104, 255);
            return Color.FromRgb((byte)(c >> 16), (byte)(c >> 8), (byte)c);
        }
        static void LightShape(DrawingContext dc, PadArt.Shape x, Color? on, double u)
        {
            var c = on ?? Color.FromRgb(74, 76, 82);
            if (x.Role == 'f')
            {
                if (on == null) return; var g = new LinearGradientBrush { StartPoint = new Point(0, 0), EndPoint = new Point(1, 0) }; var t = Color.FromArgb(0, c.R, c.G, c.B);
                g.GradientStops.Add(new GradientStop(t, 0)); g.GradientStops.Add(new GradientStop(c, 0.5)); g.GradientStops.Add(new GradientStop(t, 1)); dc.DrawGeometry(g, null, x.Geo); return;
            }
            if (on != null) foreach (double w in new[] { 13.0, 7 }) dc.DrawGeometry(null, new Pen(GameFont.B(Color.FromArgb(44, c.R, c.G, c.B)), w * u) { LineJoin = PenLineJoin.Round }, x.Geo);
            dc.DrawGeometry(GameFont.B(c), null, x.Geo);
        }
        static void Lit(DrawingContext dc, Geometry g, double u, double o)
        {
            dc.DrawGeometry(null, new Pen(GameFont.B(Halo), 5 * u) { LineJoin = PenLineJoin.Round }, g); dc.DrawGeometry(GameFont.B(Color.FromArgb((byte)(255 * o), Hot.R, Hot.G, Hot.B)), null, g);
        }
        /// <summary>The quarter of a cross that belongs to one direction (0 up, 1 right, 2 down, 3 left).</summary>
        static Geometry Wedge(Rect r, int i)
        {
            Point c = new Point(r.X + r.Width / 2, r.Y + r.Height / 2); double w = r.Width, h = r.Height;
            Point[] q = { new Point(c.X - w, c.Y - h), new Point(c.X + w, c.Y - h), new Point(c.X + w, c.Y + h), new Point(c.X - w, c.Y + h) }; return Icons.Poly(c, q[i], q[(i + 1) % 4]);
        }
        /// <summary>On the cap: the circle is the dead zone, the dot the stick.</summary>
        void Reading(DrawingContext dc, Rect box, float x, float y, double u)
        {
            double dz; if (!double.TryParse(cfg.Get("PAD_DEADZONE", "10"), NumberStyles.Float, CultureInfo.InvariantCulture, out dz)) dz = 10; dz /= 100;
            double m = Math.Sqrt(x * x + y * y), n = m > 1 ? 1 / m : 1, r = box.Width * 0.17, R = box.Width * 0.24; var c = new Point(box.X + box.Width / 2 + x * n * r, box.Y + box.Height / 2 + y * n * r);
            if (dz > 0.005) dc.DrawEllipse(GameFont.B(Color.FromArgb(60, 235, 235, 245)), null, c, Math.Max(R * dz, 1.5 * u), Math.Max(R * dz, 1.5 * u));
            dc.DrawEllipse(GameFont.B(m > dz ? Color.FromRgb(110, 178, 255) : Color.FromRgb(176, 176, 182)), null, new Point(c.X + x * n * R, c.Y + y * n * R), 2.8 * u, 2.8 * u);
        }
    }
}
