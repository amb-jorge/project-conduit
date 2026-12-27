// Button pictures for the hints: the game's own (from ui_font.bin) while they are big enough for the screen, drawn ones otherwise,
// for Xbox and Nintendo pads and for the keyboard.
using System;
using System.Windows;
using System.Windows.Media;

namespace Launcher
{
    enum Family { Keyboard, PlayStation, Xbox, Nintendo }
    enum Btn { Ok, Back, Square, Triangle, UpDown, LeftRight, Tabs, L1, R1, L2, R2, Dpad, Hold }

    static class Icons
    {
        /// <summary>Screen pixels per layout unit, for choosing between the bitmap and the drawn icon.</summary>
        public static double DeviceScale = 1;

        static readonly Color Dark = Color.FromRgb(34, 37, 50), Rim = Color.FromRgb(8, 9, 12);
        static readonly Color Cross = Color.FromRgb(98, 128, 206), Circle = Color.FromRgb(214, 78, 100), Sq = Color.FromRgb(196, 96, 172), Tri = Color.FromRgb(38, 178, 146);

        static Pen P(Color c, double w) { var p = new Pen(GameFont.B(c), w) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round }; p.Freeze(); return p; }

        public static double Width(Btn b, Family f, double s)
        {
            if (f == Family.Keyboard)
                switch (b)
                {
                    case Btn.Ok: return KeyW("Enter", s);
                    case Btn.Back: case Btn.Hold: return KeyW("Esc", s);
                    case Btn.Square: return KeyW("X", s);
                    case Btn.Triangle: return KeyW("Y", s);
                    case Btn.L1: return KeyW("Q", s);
                    case Btn.R1: return KeyW("E", s);
                    default: return 2 * s * 0.92 + s * 0.12;
                }
            if (b == Btn.Tabs) return 2 * s * 1.2 + s * 0.35;
            return b == Btn.L1 || b == Btn.R1 || b == Btn.L2 || b == Btn.R2 ? s * 1.2 : s;
        }
        static double KeyW(string t, double s) { return Math.Max(s * 0.92, GameFont.Width(t, s * 0.62) + s * 0.55); }

        /// <summary>Draws the icon with its left edge at x, centred on cy; s = height.</summary>
        public static void Draw(DrawingContext dc, Btn b, Family f, double x, double cy, double s)
        {
            if (f == Family.Keyboard)
            {
                switch (b)
                {
                    case Btn.Ok: Key(dc, "Enter", x, cy, s); return;
                    case Btn.Back: case Btn.Hold: Key(dc, "Esc", x, cy, s); return;
                    case Btn.Square: Key(dc, "X", x, cy, s); return;
                    case Btn.Triangle: Key(dc, "Y", x, cy, s); return;
                    case Btn.L1: Key(dc, "Q", x, cy, s); return;
                    case Btn.R1: Key(dc, "E", x, cy, s); return;
                    case Btn.Tabs: Key(dc, "Q", x, cy, s); Key(dc, "E", x + s * 1.04, cy, s); return;
                    default:
                        double w = s * 0.92; int d = b == Btn.LeftRight ? 0 : 1;
                        for (int i = 0; i < 2; i++) { Cap(dc, x + i * s * 1.04, cy, w, s); Arrow(dc, new Point(x + i * s * 1.04 + w / 2, cy), s * 0.17, d == 0 ? (i == 0 ? 180 : 0) : (i == 0 ? -90 : 90), Color.FromRgb(236, 236, 236)); }
                        return;
                }
            }
            if (b == Btn.Tabs)
            {
                Draw(dc, Btn.L1, f, x, cy, s); GameFont.Center(dc, "/", x + s * 1.375, cy + s * 0.2, s * 0.62, Color.FromRgb(130, 130, 130)); Draw(dc, Btn.R1, f, x + s * 1.55, cy, s); return;
            }
            if (b == Btn.Hold) b = Btn.Back;
            bool pad = b == Btn.UpDown || b == Btn.LeftRight || b == Btn.Dpad;
            if (f == Family.PlayStation || pad)
            {
                int code = b == Btn.Ok ? 0xF083 : b == Btn.Back ? 0xF080 : b == Btn.Square ? 0xF081 : b == Btn.Triangle ? 0xF082 : b == Btn.L1 ? 0xF084 : b == Btn.L2 ? 0xF085 : b == Btn.R1 ? 0xF086 : b == Btn.R2 ? 0xF087 : 0xF090;
                var im = GameFont.Icon(code);
                if (im != null && s * DeviceScale <= 58)
                {
                    double h = s * 1.12, w = h * im.Width / im.Height; var r = new Rect(x + (Width(b, f, s) - w) / 2, cy - h / 2, w, h);
                    ImageSource a = b == Btn.UpDown ? GameFont.Icon(0xF092) : b == Btn.LeftRight ? GameFont.Icon(0xF093) : null, z = b == Btn.UpDown ? GameFont.Icon(0xF094) : b == Btn.LeftRight ? GameFont.Icon(0xF091) : null;
                    if (a == null || z == null) { dc.DrawImage(im, r); return; }
                    // the font has the cross with one lit arm: half of each picture lights both
                    bool ud = b == Btn.UpDown; var p1 = ud ? new Rect(r.X, r.Y, w, h / 2) : new Rect(r.X, r.Y, w / 2, h); var p2 = ud ? new Rect(r.X, r.Y + h / 2, w, h / 2) : new Rect(r.X + w / 2, r.Y, w / 2, h);
                    dc.PushClip(new RectangleGeometry(p1)); dc.DrawImage(a, r); dc.Pop(); dc.PushClip(new RectangleGeometry(p2)); dc.DrawImage(z, r); dc.Pop(); return;
                }
            }
            if (pad) { DrawDpad(dc, new Point(x + s / 2, cy), s, b); return; }
            if (b == Btn.L1 || b == Btn.R1 || b == Btn.L2 || b == Btn.R2)
            {
                string t = f == Family.Xbox ? (b == Btn.L1 ? "LB" : b == Btn.R1 ? "RB" : b == Btn.L2 ? "LT" : "RT") : f == Family.Nintendo ? (b == Btn.L1 ? "L" : b == Btn.R1 ? "R" : b == Btn.L2 ? "ZL" : "ZR") : b.ToString();
                Badge(dc, t, x, cy, s * 1.2, s * 0.78); return;
            }
            Face(dc, b, f, new Point(x + s / 2, cy), s / 2);
        }

        /// <summary>A face button with its symbol (also used by the controller drawing). disc: with the dark button under it.</summary>
        public static void Face(DrawingContext dc, Btn b, Family f, Point c, double r, bool disc = true)
        {
            if (disc)
            {
                var g = f == Family.Nintendo ? new LinearGradientBrush(Color.FromRgb(116, 119, 123), Color.FromRgb(88, 91, 95), 90) : new LinearGradientBrush(Color.FromRgb(58, 62, 80), Dark, 90); g.Freeze();
                dc.DrawEllipse(g, P(Rim, r * 0.10), c, r * 0.92, r * 0.92);
            }
            double q = r * 0.44;
            if (f == Family.Nintendo)
            {   // by position: the lower button confirms, and that one says B
                string t = b == Btn.Ok ? "B" : b == Btn.Back ? "A" : b == Btn.Square ? "Y" : "X"; double z = r * 1.4; GameFont.Center(dc, t, c.X, c.Y + z * GameFont.Cap / 200, z, Colors.White); return;
            }
            if (f == Family.Xbox)
            {
                string t = b == Btn.Ok ? "A" : b == Btn.Back ? "B" : b == Btn.Square ? "X" : "Y"; double z = r * 1.45;
                var col = b == Btn.Ok ? Color.FromRgb(112, 200, 84) : b == Btn.Back ? Color.FromRgb(226, 82, 74) : b == Btn.Square ? Color.FromRgb(84, 148, 230) : Color.FromRgb(240, 192, 60);
                GameFont.Center(dc, t, c.X, c.Y + z * GameFont.Cap / 200, z, col); return;
            }
            double w = r * 0.13;
            if (b == Btn.Ok) { dc.DrawLine(P(Cross, w), new Point(c.X - q, c.Y - q), new Point(c.X + q, c.Y + q)); dc.DrawLine(P(Cross, w), new Point(c.X - q, c.Y + q), new Point(c.X + q, c.Y - q)); }
            else if (b == Btn.Back) dc.DrawEllipse(null, P(Circle, w), c, q * 1.12, q * 1.12);
            else if (b == Btn.Square) dc.DrawRectangle(null, P(Sq, w), new Rect(c.X - q * 0.95, c.Y - q * 0.95, q * 1.9, q * 1.9));
            else dc.DrawGeometry(null, P(Tri, w), Poly(new Point(c.X, c.Y - q * 1.2), new Point(c.X + q * 1.12, c.Y + q * 0.75), new Point(c.X - q * 1.12, c.Y + q * 0.75)));
        }

        public static Geometry Poly(params Point[] p)
        {
            var g = new StreamGeometry(); using (var c = g.Open()) { c.BeginFigure(p[0], true, true); for (int i = 1; i < p.Length; i++) c.LineTo(p[i], true, true); } g.Freeze(); return g;
        }
        public static void Arrow(DrawingContext dc, Point c, double r, double deg, Color col)
        {
            dc.PushTransform(new RotateTransform(deg, c.X, c.Y));
            dc.DrawGeometry(GameFont.B(col), null, Poly(new Point(c.X + r * 1.05, c.Y), new Point(c.X - r * 0.75, c.Y - r * 1.05), new Point(c.X - r * 0.75, c.Y + r * 1.05))); dc.Pop();
        }
        static void DrawDpad(DrawingContext dc, Point c, double s, Btn b)
        {
            for (int i = 0; i < 4; i++)
            {
                dc.PushTransform(new RotateTransform(i * 90, c.X, c.Y)); double a = s * 0.13, o = s * 0.47, n = s * 0.10;
                bool on = (b == Btn.UpDown && i % 2 == 0) || (b == Btn.LeftRight && i % 2 == 1);
                dc.DrawGeometry(GameFont.B(on ? Color.FromRgb(190, 176, 70) : Color.FromRgb(74, 74, 74)), P(Rim, s * 0.03),
                    Poly(new Point(c.X - a, c.Y - o), new Point(c.X + a, c.Y - o), new Point(c.X + a, c.Y - n - a), new Point(c.X, c.Y - n * 0.6), new Point(c.X - a, c.Y - n - a)));
                dc.Pop();
            }
        }
        static void Cap(DrawingContext dc, double x, double cy, double w, double s)
        {
            double h = s * 0.92; var r = new Rect(x, cy - h / 2, w, h);
            var g = new LinearGradientBrush(Color.FromRgb(74, 78, 90), Color.FromRgb(34, 36, 44), 90); g.Freeze();
            dc.DrawRoundedRectangle(g, P(Color.FromRgb(128, 132, 144), s * 0.045), r, s * 0.13, s * 0.13);
        }
        static void Key(DrawingContext dc, string t, double x, double cy, double s)
        {
            double w = KeyW(t, s), z = s * 0.62; Cap(dc, x, cy, w, s); GameFont.Center(dc, t, x + w / 2, cy + z * GameFont.Cap / 200, z, Color.FromRgb(240, 240, 240));
        }
        static void Badge(DrawingContext dc, string t, double x, double cy, double w, double h)
        {
            var g = new LinearGradientBrush(Color.FromRgb(74, 78, 90), Color.FromRgb(34, 36, 44), 90); g.Freeze();
            dc.DrawRoundedRectangle(g, P(Color.FromRgb(128, 132, 144), h * 0.05), new Rect(x, cy - h / 2, w, h), h * 0.14, h * 0.14);
            double z = h * 0.98; GameFont.Center(dc, t, x + w / 2, cy + z * GameFont.Cap / 200, z, Colors.White, Look.Plain);
        }
    }
}
