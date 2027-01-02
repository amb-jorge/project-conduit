// The pages. Each one draws itself in the stage's 1280 x 720 units, with the sizes and colours measured on the game's menus:
// 40-unit letters every 55 on the main menu, 29 every 50 on the option pages, the selected row 14.5 to the left.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using System.Xml;

namespace Launcher
{
    static class Ink
    {
        public static readonly Color Orange = Color.FromRgb(150, 72, 0), Black = Colors.Black, Value = Color.FromRgb(10, 10, 10), Grey = Color.FromRgb(100, 100, 100), White = Color.FromRgb(240, 240, 240),
            Blue = Color.FromRgb(45, 87, 171), Red = Color.FromRgb(150, 0, 0), Line = Color.FromRgb(118, 118, 118);
        /// <summary>A thin rule; fade: which end dissolves (-1 left, 1 right, 0 none).</summary>
        public static void Rule(DrawingContext dc, double x0, double x1, double y, Color c, int fade = 0, double h = 1.6)
        {
            Brush b = GameFont.B(c); var t = Color.FromArgb(0, c.R, c.G, c.B);
            if (fade != 0) { var g = new LinearGradientBrush(); g.StartPoint = new Point(0, 0); g.EndPoint = new Point(1, 0); g.GradientStops.Add(new GradientStop(fade < 0 ? t : c, 0)); g.GradientStops.Add(new GradientStop(c, fade < 0 ? 0.35 : 0.65)); g.GradientStops.Add(new GradientStop(fade < 0 ? c : t, 1)); g.Freeze(); b = g; }
            dc.DrawRectangle(b, null, new Rect(x0, y - h / 2, x1 - x0, h));
        }
        /// <summary>A picture in the frame the powers page uses: a pale line, a dark mat.</summary>
        public static void Framed(DrawingContext dc, ImageSource im, Rect r)
        {
            dc.DrawRectangle(GameFont.B(Color.FromRgb(214, 214, 214)), new Pen(GameFont.B(Color.FromRgb(136, 136, 136)), 1.2), Rect.Inflate(r, 4.6, 4.6));
            dc.DrawRectangle(GameFont.B(Color.FromRgb(18, 14, 20)), null, Rect.Inflate(r, 2.4, 2.4));
            if (im != null) dc.DrawImage(im, r);
        }
    }

    abstract class Page : Canvas
    {
        protected Stage St; protected Config Cfg;
        protected Page() { Width = Stage.W; Height = Stage.H; IsHitTestVisible = false; RenderOptions.SetBitmapScalingMode(this, BitmapScalingMode.HighQuality); }
        public void Attach(Stage s) { bool first = St == null; St = s; Cfg = s.Cfg; if (first) Build(); }
        protected virtual void Build() { }
        public virtual string Title { get { return "Project Conduit"; } }
        public virtual bool Hero { get { return false; } }
        public virtual bool Veil { get { return false; } }
        public virtual void Enter() { }
        public virtual void Leave() { }
        public virtual void Focused() { }
        public virtual void On(Nav n) { if (n == Nav.Back) St.Pop(); }
        public virtual Hint[] Hints() { return new[] { new Hint(Btn.Back, L.S("h.back"), Nav.Back) }; }
        public virtual void DrawBand(DrawingContext dc) { }
        public virtual bool Over(Point p) { return false; }
        public virtual bool Click(Point p, bool right) { return false; }
        public virtual void PlaceStroke(bool wipe) { St.Stroke(null, 1, 1, false); }
        /// <summary>The controllers changed; other = a different one, or its connection or battery.</summary>
        public virtual void PadsMoved(bool other) { if (other) InvalidateVisual(); }
        /// <summary>True while the page keeps the controller's buttons for itself.</summary>
        public virtual bool TakesPad(PadState p) { return false; }
        protected static void BandText(DrawingContext dc, string s)
        {
            if (string.IsNullOrEmpty(s)) return; const double z = 22; var l = GameFont.Balance(s, z, 980); double y = l.Count > 1 ? 637 : 647;
            foreach (string t in l.Take(2)) { GameFont.Center(dc, t, 640, y, z, Ink.White); y += 26; }
        }
    }

    sealed class Row
    {
        public string Label; public Func<string> Value, Desc; public Action Ok; public Action<int> Change;
        public Row(string label, Func<string> desc, Action ok) { Label = label; Desc = desc; Ok = ok; }
        public Row(string label, Func<string> desc, Func<string> value, Action<int> change) { Label = label + ":"; Desc = desc; Value = value; Change = change; }
    }

    abstract class ListPage : Page
    {
        protected readonly List<Row> Rows = new List<Row>(); protected int Sel; protected string Note;       // Note: a message that takes the description's place once
        protected double X = 196, VX = 683, Y0 = 186, Step = 50, Size = 29; protected double RowRight = 1100;
        public static readonly DependencyProperty SlideProperty = DependencyProperty.Register("Slide", typeof(double), typeof(ListPage), new FrameworkPropertyMetadata(1.0, FrameworkPropertyMetadataOptions.AffectsRender));
        double Slide { get { return (double)GetValue(SlideProperty); } }
        int prev = -1, arrow;

        protected Row Cur { get { return Sel >= 0 && Sel < Rows.Count ? Rows[Sel] : null; } }
        protected virtual double CY(int i) { return Y0 + Step * i; }

        protected override void OnRender(DrawingContext dc)
        {
            Extra(dc);
            double drop = Size * GameFont.Cap / 200;
            for (int i = 0; i < Rows.Count; i++)
            {
                var r = Rows[i]; bool on = i == Sel; double dx = on ? -14.5 * Slide : i == prev ? -14.5 * (1 - Slide) : 0, y = CY(i) + drop;
                GameFont.Draw(dc, r.Label, X + dx, y, Size, on ? Ink.Black : Ink.Orange, on ? Look.Selected : Look.Menu);
                if (r.Value == null) continue;
                string v = r.Value(); double w = GameFont.Draw(dc, v, VX + dx, y, Size, Ink.Value);
                if (on && r.Change != null)
                {
                    Icons.Arrow(dc, new Point(VX + dx - 15, CY(i)), Size * 0.20, 180, arrow < 0 ? Ink.Black : Ink.Orange);
                    Icons.Arrow(dc, new Point(VX + dx + w + 15, CY(i)), Size * 0.20, 0, arrow > 0 ? Ink.Black : Ink.Orange);
                }
            }
        }
        protected virtual void Extra(DrawingContext dc) { }
        public override void DrawBand(DrawingContext dc) { BandText(dc, Note ?? (Cur == null || Cur.Desc == null ? null : Cur.Desc())); }

        public override void PlaceStroke(bool wipe)
        {
            if (Cur == null) { St.Stroke(null, 1, 1, false); return; }
            double k = Size / 40, kx = Math.Max(k, Size >= 38 ? 1 : 0.97), left = Size >= 38 ? 37 : 28;
            // long labels get a longer stroke
            kx = Math.Max(kx, (GameFont.Width(Cur.Label, Size) + 70) / 300); if (Cur.Value != null) kx = Math.Min(kx, (VX - X - 4) / 262);
            St.Stroke(new Rect(X - left, CY(Sel) - 54.5 * k, 300, 90), kx, k, wipe);
        }
        protected void Select(int i)
        {
            if (i == Sel || Rows.Count == 0) return; prev = Sel; Sel = i; Note = null; Selected();
            if (!St.Still) BeginAnimation(SlideProperty, Ease.To(1, 110, 0));
            InvalidateVisual(); PlaceStroke(true);
        }
        protected virtual void Selected() { }
        public override void Enter() { prev = -1; PlaceStroke(true); }

        public override void On(Nav n)
        {
            var r = Cur; arrow = 0;
            switch (n)
            {
                case Nav.Up: if (Rows.Count > 0) Select((Sel + Rows.Count - 1) % Rows.Count); break;
                case Nav.Down: if (Rows.Count > 0) Select((Sel + 1) % Rows.Count); break;
                case Nav.Left: case Nav.Right: if (r != null && r.Change != null) { Note = null; r.Change(n == Nav.Left ? -1 : 1); InvalidateVisual(); } break;
                case Nav.Ok: if (r == null) break; Note = null; if (r.Ok != null) r.Ok(); else if (r.Change != null) r.Change(1); InvalidateVisual(); break;
                case Nav.Back: St.Pop(); break;
            }
        }
        public override Hint[] Hints()
        {
            var l = new List<Hint>(); if (Rows.Count > 1) l.Add(new Hint(Btn.UpDown, L.S("h.move"), Nav.None));
            if (Cur != null) l.Add(Cur.Change != null ? new Hint(Btn.LeftRight, L.S("h.change"), Nav.Right) : new Hint(Btn.Ok, L.S("h.ok"), Nav.Ok));
            l.Add(new Hint(Btn.Back, L.S("h.back"), Nav.Back)); return l.ToArray();
        }

        // ---- mouse
        int At(Point p)
        {
            for (int i = 0; i < Rows.Count; i++) if (Math.Abs(p.Y - CY(i)) < Step / 2 && p.X > X - 40 && p.X < (Rows[i].Value != null ? RowRight : X + GameFont.Width(Rows[i].Label, Size) + 60)) return i;
            return -1;
        }
        int ArrowAt(Point p)
        {
            var r = Cur; if (r == null || r.Change == null || Math.Abs(p.Y - CY(Sel)) > Step / 2) return 0;
            double w = GameFont.Width(r.Value(), Size), x = VX - 14.5; return p.X > x - 34 && p.X < x + 4 ? -1 : p.X > x + w && p.X < x + w + 34 ? 1 : 0;
        }
        public override bool Over(Point p) { int i = At(p); if (i >= 0) Select(i); int a = ArrowAt(p); if (a != arrow) { arrow = a; InvalidateVisual(); } return i >= 0; }
        public override bool Click(Point p, bool right)
        {
            int i = At(p); if (i < 0) return false; Select(i); var r = Cur;
            if (r.Change != null) { Note = null; r.Change(right || ArrowAt(p) < 0 ? -1 : 1); InvalidateVisual(); } else if (!right) On(Nav.Ok);
            return true;
        }

        // ---- option rows backed by a switch
        protected Row Opt(string id, string key, string fallback, string[] values, string[] names, Func<string> desc = null, Action<string> changed = null)
        {
            Func<int> at = () =>
            {
                string v = Cfg.Get(key, fallback); int i = Array.IndexOf(values, v); if (i >= 0) return i;
                double a, b; if (double.TryParse(v, NumberStyles.Float, CultureInfo.InvariantCulture, out a))
                    for (i = 0; i < values.Length; i++) if (double.TryParse(values[i], NumberStyles.Float, CultureInfo.InvariantCulture, out b) && Math.Abs(a - b) < 0.01) return i;
                return -1;
            };
            return new Row(L.S(id), desc ?? (() => L.S(id + ".d")), () => { int i = at(); return i < 0 ? Cfg.Get(key, fallback) : L.S(names[i]); }, d =>
            {
                int i = at(); i = i < 0 ? Math.Max(0, Array.IndexOf(values, fallback)) : (i + d + values.Length) % values.Length; Cfg.Set(key, values[i], fallback); if (changed != null) changed(values[i]);
            });
        }
    }

    // ================================================================ main menu
    sealed class MainPage : ListPage
    {
        protected override void Build()
        {
            X = 324; Y0 = 148; Step = 53; Size = 39.5; Fill();
        }
        void Fill()
        {
            Rows.Clear();
            Rows.Add(new Row(L.S("play"), null, () => St.Play())); if (St.News.State == NewState.Found) Rows.Add(new Row(L.F("u.main", St.News.New), null, () => St.Push(new UpdatePage()))); Rows.Add(new Row(L.S("settings"), null, () => St.Push(new SettingsPage())));
            Rows.Add(new Row(L.S("saves"), null, () => St.Push(new SavesPage()))); Rows.Add(new Row(L.S("parts"), null, () => St.Push(new PartsPage()))); Rows.Add(new Row(L.S("extras"), null, () => St.Push(new ExtrasPage()))); Rows.Add(new Row(L.S("bench"), null, () => St.Push(new BenchPage())));
            Rows.Add(new Row(L.S("quit"), null, () => St.Quit()));
        }
        public override bool Hero { get { return true; } }
        Action moved;
        public override void Enter()
        {
            Fill(); base.Enter(); if (St.Still) return;
            if (moved == null) { var d = Dispatcher; moved = () => d.BeginInvoke(new Action(() => { if (St.Page == this && St.News.State == NewState.Found && Rows.Count == 7) { int at = Sel; Fill(); Sel = at > 0 ? at + 1 : 0; St.Refresh(); } })); }
            St.News.Changed -= moved; St.News.Changed += moved; St.News.LookToday();
        }
        public override void Leave() { if (moved != null) St.News.Changed -= moved; }
        public override void On(Nav n) { if (n == Nav.Back) { if (Sel == Rows.Count - 1) St.Quit(); else Select(Rows.Count - 1); } else base.On(n); }
        public override Hint[] Hints() { return new[] { new Hint(Btn.UpDown, L.S("h.move"), Nav.None), new Hint(Btn.Ok, L.S("h.ok"), Nav.Ok) }; }
        // the facts sit where the game shows the hero's progress
        public override void DrawBand(DrawingContext dc)
        {
            int w, h, hz; Native.Screen(out w, out h, out hz); const double z = 24; string g = Host.GpuShort;
            GameFont.Draw(dc, g == "" ? L.S("nogpu") : g, 319, 630, z, Ink.White); Ink.Rule(dc, 316, 676, 636, Color.FromRgb(70, 70, 70), 1);
            GameFont.Draw(dc, L.F("screenline", w, h, hz), 319, 660, z * 0.92, Ink.White);
            var p = St.Pad;
            GameFont.Right(dc, p == null ? L.S("nopad") : p.Title, 1028, 630, z, Ink.White);
            GameFont.Right(dc, p == null ? L.S("nopad2") : p.Link, 1028, 660, z * 0.92, Ink.White);
        }
    }

    // ================================================================ settings: the list of its pages
    sealed class SettingsPage : ListPage
    {
        public override string Title { get { return L.S("settings"); } }
        protected override void Build() { Y0 = 156; Step = 47; Fill(); }
        void Fill()
        {
            Rows.Clear();
            for (int i = 0; i < OptionsPage.Names.Length; i++)
            {
                int k = i; string id = OptionsPage.Names[i]; if (id == "o.keys") Rows.Add(new Row(L.S("pad"), () => L.S("o.pad.d"), () => St.Push(new PadPage())));
                Rows.Add(new Row(L.S(id), () => L.S(id + ".d"), () => St.Push(new OptionsPage(k))));
            }
            Rows.Add(new Row(L.S("x.reset"), () => L.S("x.reset.d"), () => St.Push(new AskPage(L.S("x.reset.q"), L.S("x.reset.d"), L.S("x.reset.yes"), () => { Cfg.Reset(); St.Pop(); Note = L.S("x.reset.ok"); St.Refresh(); }))));
        }
        public override void Enter() { Fill(); base.Enter(); }      // the language may have changed
    }

    // one page of options; L1 and R1 go to the next one
    sealed class OptionsPage : ListPage
    {
        // the same pages as in the game's own menu (s_page in rsx_ui_overlay.c); there is nothing that only shows with another choice, but for the rows of an upscaler
        public const int Display = 0, Picture = 1, Detail = 2, Upscaling = 3, Keys = 4, Game = 5, Advanced = 6;
        public static readonly string[] Names = { "o.display", "o.picture", "o.quality", "o.upscaling", "o.keys", "o.game", "o.adv" };
        int tab; public OptionsPage(int t) { tab = t; }
        // the "Look" row sets these together (the same table as in the game's own menu, rsx_ui_overlay.c). The last two are on the page Quality and may be changed without leaving the look
        static readonly string[] LookKeys = { "LOOK", "LIGHTS", "MODERN", "MATERIALS", "BLOOM", "HAZE", "FAR_BLUR", "SHADOW_HD", "TEX_HD" }; const int LookOwn = 7;
        /// <summary>The look in English, for a result that is sent (Share.cs).</summary>
        public static string LookName(Config c)
        {
            string[] n = { "Original", "Remaster Light", "Remaster", "Remaster Classic" };
            for (int k = 0; k < LookSets.Length; k++) if (Enumerable.Range(0, LookOwn).All(i => c.Get(LookKeys[i], "0") == LookSets[k][i])) return n[k];
            return "Custom";
        }
        static readonly string[][] LookSets = { new[] { "0", "0", "0", "0", "0", "0", "0", "0", "0" }, new[] { "0", "0", "4", "1", "2", "1", "2", "1", "1" }, new[] { "0", "0", "4", "2", "2", "1", "2", "2", "2" }, new[] { "6", "2", "3", "2", "2", "1", "2", "2", "2" } };
        string SetOf(int k, int i) { string v = LookSets[k][i]; int p = Cfg.P.TexPacks; return LookKeys[i] != "TEX_HD" || v == "0" || p == 3 ? v : p.ToString(); }   // one pack only: that one
        int LookNow()
        {
            for (int k = 0; k < LookSets.Length; k++) if (Enumerable.Range(0, LookOwn).All(i => Cfg.Get(LookKeys[i], "0") == LookSets[k][i])) return k;
            return LookSets.Length;      // none of them: "Custom", which is what the rows below make of a look and not something to choose
        }
        /// <summary>A row that belongs to the look: changing it may turn the first row into "Custom".</summary>
        Row Part(string id, string key) { return Opt(id, key, "0", new[] { "0", "1", "2" }, new[] { "look.0", "soft.1", "off" }, null, v => St.Refresh()); }
        Row LookRow()
        {
            string[] names = { "look.0", "style.1", "style.2", "style.old", "style.3" };
            return new Row(L.S("style"), () => L.S("style.d"), () => L.S(names[LookNow()]), d =>
            {
                int k = (LookNow() + d + names.Length) % names.Length; if (k == LookSets.Length) k = (k + d + names.Length) % names.Length;
                for (int i = 0; i < LookKeys.Length; i++) if (LookKeys[i] != "TEX_HD" || Cfg.P.HasTexHd) Cfg.Set(LookKeys[i], SetOf(k, i), "0");
                Fill(); St.Refresh();
            });
        }
        public override string Title { get { return L.S("settings"); } }
        protected override void Build() { Y0 = 194; Fill(); }
        void Fill()
        {
            Rows.Clear(); string[] onoff = { "1", "0" };
            switch (tab)
            {
                case Display:
                    Rows.Add(Opt("screen", "FULLSCREEN", "1", onoff, new[] { "full", "window" }));
                    Rows.Add(Opt("res", "RES_SCALE", "2", new[] { "1", "1.5", "2", "2.5", "3" }, new[] { "720p", "1080p", "1440p", "1800p", "2160p (4K)" }, () => L.F("res.d", Host.IsApu ? "1080p" : "1440p (2K)")));
                    Rows.Add(Opt("shape", "ASPECT", "auto", new[] { "auto", "16:9", "16:10" }, new[] { "shape.auto", "16:9", "16:10" }));
                    int now = Native.RefreshRate(), max = Native.MaxRefresh();      // SCREEN_HZ (main.cpp): the screen's highest rate only while the game runs
                    if (max > now + 1 || Cfg.Get("SCREEN_HZ", "0") != "0") Rows.Add(Opt("hz", "SCREEN_HZ", "0", new[] { "0", "max" }, new[] { now + " Hz (Windows)", max + " Hz" }, () => L.F("hz.d", now, max)));
                    Rows.Add(Opt("fps", "UI_FPS_CAP", "0", new[] { "0", "999", "240", "200", "180", "165", "144", "120", "90", "72", "60", "50", "48", "45", "40", "30" }, new[] { "fps.mon", "fps.none", "240", "200", "180", "165", "144", "120", "90", "72", "60", "50", "48", "45", "40", "30" }, () => L.F("fps.d", Native.RefreshRate())));
                    Rows.Add(Opt("vsync", "PRESENT_VSYNC", "1", new[] { "0", "1" }, new[] { "off", "on" }));
                    Rows.Add(Opt("fpsc", "SHOW_FPS", "0", new[] { "0", "1", "2" }, new[] { "off", "on", "fpsc.2" }));
                    break;
                case Picture:
                    Rows.Add(LookRow());
                    Rows.Add(Part("bloom", "BLOOM")); Rows.Add(Part("haze", "HAZE")); Rows.Add(Part("farb", "FAR_BLUR"));      // the game's own glare, haze and blur of the distance: one row until 0.3.6, and only with "Custom"
                    Rows.Add(Opt("look", "LOOK", "0", new[] { "0", "6", "1", "2", "3", "4", "5" }, new[] { "look.0", "look.6", "look.1", "look.2", "look.3", "look.4", "look.5" }, null, v => St.Refresh()));
                    Rows.Add(Opt("lights", "LIGHTS", "0", new[] { "0", "1", "2", "3" }, new[] { "off", "lights.1", "lights.2", "lights.3" }, null, v => St.Refresh()));
                    Rows.Add(Opt("modern", "MODERN", "0", new[] { "0", "4", "1", "2", "3" }, new[] { "modern.0", "modern.4", "modern.1", "modern.2", "modern.3" }, null, v => St.Refresh()));
                    Rows.Add(Opt("mat", "MATERIALS", "0", new[] { "0", "1", "2" }, new[] { "look.0", "mat.1", "mat.2" }, null, v => St.Refresh()));
                    break;
                case Detail:
                    int tp = Cfg.P.TexPacks; if (tp != 0) Rows.Add(Opt("texhd", "TEX_HD", "0", tp == 3 ? new[] { "0", "1", "2" } : new[] { "0", tp.ToString() }, tp == 3 ? new[] { "texhd.0", "texhd.1", "texhd.2" } : new[] { "texhd.0", "texhd." + tp }));
                    else if (St.Tex.Can) Rows.Add(new Row(L.S("tx.row"), () => L.S("tx.row.d"), () => St.Push(new TexPage())));
                    Rows.Add(Opt("aniso", "TEX_ANISO", "-1", new[] { "-1", "0", "4", "8", "16" }, new[] { "aniso.game", "aniso.bi", "4x", "8x", "16x" }));
                    Rows.Add(Opt("shadows", "SHADOWS", "1", onoff, new[] { "on.fp", "off.fp" }));
                    Rows.Add(Opt("sunsh", "SHADOW_HD", "0", new[] { "0", "1", "2" }, new[] { "look.0", "sunsh.1", "sunsh.2" }));
                    Rows.Add(Opt("shdist", "SHADOW_DIST", "1", new[] { "1", "1.5", "2", "3" }, new[] { "look.0", "x15", "2x", "3x" }));
                    Rows.Add(Opt("lod", "LOD_CLASS_SCALE", "1", new[] { "1", "1.5", "2", "10" }, new[] { "lod.ps3", "x15", "2x", "lod.max" }));
                    Rows.Add(Opt("far", "LOD_LIGHT", "0", new[] { "0", "1", "2", "3" }, new[] { "look.0", "far.1", "far.2", "far.3" }));
                    Rows.Add(Opt("blocks", "CITY_BLOCKS", "8", new[] { "8", "10", "12", "16" }, new[] { "blocks.8", "10", "12", "16" }));
                    Rows.Add(Opt("crowd", "CROWD", "0", new[] { "0", "1", "2" }, new[] { "look.0", "crowd.1", "crowd.2" }));
                    Rows.Add(Opt("cars", "CAR_PARK_SCALE", "1", new[] { "1", "1.5", "2", "3" }, new[] { "lod.ps3", "x15", "2x", "3x" }));
                    break;
                case Upscaling:
                    // first whose, then how. Only what this PC's graphics card can use (rsx_dlss.cpp): DLSS on NVIDIA RTX only; XeSS and FSR on all with new enough shaders; more than 2x by XeSS on Intel Arc only
                    Rows.Add(Pick("upsc", UpNow, d => { int was = UpNow(), t = Next(new[] { true, Host.HasDlss, Host.HasXess, Host.HasFsr }, was, d); int q = was == 0 ? 1 : Quality(); SetUp(t, q); }, () => L.S("maker." + UpNow()), () => (UpNow() == 0 ? null : Needs(Makers[UpNow()])) ?? UpText()));
                    if (UpNow() != 0) Rows.Add(Pick("upq", UpNow, d => SetUp(UpNow(), (Quality() + d + 4) % 4), () => L.S(UpNow() == 1 && Quality() == 0 ? "upq.dlaa" : "upq." + Quality()), () => L.S("upq.d")));
                    if (UpNow() != 0) Rows.Add(Opt("hudn", "HUD_NATIVE", "0", new[] { "0", "1" }, new[] { "off", "on" }));
                    Rows.Add(Pick("fgen", FgNow, d => { int t = Next(new[] { true, NvFrames, Host.HasXess, Host.HasFsr }, FgNow(), d); Cfg.Set("FSR_FG", t == 0 ? "0" : Rates(t)[0], "0"); }, () => FgNow() == 1 ? "NVIDIA DLSS (mod)" : L.S(FgNow() == 0 ? "off.f" : "maker." + FgNow()), FgText));
                    if (FgNow() != 0 && Rates(FgNow()).Length > 1) Rows.Add(Pick("fgx", FgNow, d => { var r = Rates(FgNow()); Cfg.Set("FSR_FG", r[(Math.Max(0, Array.IndexOf(r, Cfg.Get("FSR_FG", "0"))) + d + r.Length) % r.Length], "0"); }, () => 2 + Math.Max(0, Array.IndexOf(Rates(FgNow()), Cfg.Get("FSR_FG", "0"))) + "x", () => L.S("fgx.d")));
                    Rows.Add(Opt("sharp", "OUT_SHARP", "0.35", new[] { "0", "0.2", "0.35", "0.6", "1" }, new[] { "sharp.off", "sharp.low", "sharp.def", "sharp.high", "sharp.max" }));
                    break;
                case Keys:
                    Rows.Add(Opt("x.mouse", "PAD_MOUSE_SPEED", "450", new[] { "0", "900", "650", "450", "325", "225" }, new[] { "off", "x.slow", "2", "3", "4", "x.fast" }));
                    Rows.Add(Opt("x.inv", "PAD_MOUSE_INVERT_Y", "0", new[] { "0", "1" }, new[] { "no", "yes" }));
                    Rows.Add(Opt("x.glyphs", "KBM_GLYPHS", "1", new[] { "1", "0", "3", "6", "7", "8", "4", "9", "5", "2" }, new[] { "x.auto", "x.pad", "DualShock 3", "DualShock 4", "DualSense", "Xbox 360", "Xbox One", "Xbox Series", "Switch Pro", "x.kbm" }));
                    break;
                case Game:
                    var langs = Cfg.P.Languages();      // only what this disc has
                    Rows.Add(Opt("lang", "PS3_LANG", "english", langs.ToArray(), langs.Select(x => "l." + x).ToArray(), () => { string v = Cfg.Get("PS3_LANG", "english"); return L.S(langs.Contains(v) && !Cfg.P.Spoken(v) ? "lang.text" : "lang.d"); }));
                    Rows.Add(new Row(L.S("uilang"), () => L.S("uilang.d"), () => L.Lang == "pt" ? "Português" : "English", d => { L.Set(L.Lang == "pt" ? "en" : "pt"); Cfg.Note("LAUNCHER_LANG", L.Lang); Fill(); St.Refresh(); }));
                    Rows.Add(Opt("mapic", "MAP_ICONS", "1", onoff, new[] { "mapic.1", "look.0" }));
                    Rows.Add(Opt("intro", "SKIP_INTRO", "0", new[] { "0", "1" }, new[] { "off", "on" }));
                    break;
                case Advanced:
                    Rows.Add(Host.HasDlss ? Opt("lat", "LOW_LATENCY", "0", new[] { "0", "1", "2", "3" }, new[] { "off", "on", "lat.2", "lat.3" }) : Opt("lat", "LOW_LATENCY", "0", new[] { "0", "1" }, new[] { "off", "on" }));
                    Rows.Add(Opt("bufs", "PRESENT_BUFFERS", "3", new[] { "3", "2" }, new[] { "bufs.3", "bufs.2" }));
                    if (Host.HasDlss) Rows.Add(Opt("dlssm", "DLSS_PRESET", "0", new[] { "0", "E" }, new[] { "dlssm.best", "dlssm.fast" }));
                    Rows.Add(Opt("mips", "TEX_MIPS", "1", onoff, new[] { "on.mp", "off.mp" }));
                    Rows.Add(Opt("grab", "JUMP_HZ", "0", new[] { "0", "120", "90", "60", "30" }, new[] { "grab.0", "120/s", "90/s", "60/s", "30/s" }));
                    break;
            }
            Step = Rows.Count > 10 ? 394 / (Rows.Count - 1) : Rows.Count > 9 ? 42 : Rows.Count > 8 ? 46 : 50;
        }
        // ---- upscaling and generated frames: 0 off, 1 NVIDIA, 2 Intel, 3 AMD. The settings themselves (UPSCALER, FSR_FG) hold both answers in one word
        static readonly string[] Makers = { "off", "dlss", "xess", "fsr" }, Qualities = { "native", "quality", "balanced", "performance" };
        /// <summary>The maker in force. One that this card cannot use counts as what the engine takes instead.</summary>
        int UpNow() { string v = Cfg.Get("UPSCALER", "off"); int t = v.StartsWith("dl") ? 1 : v.StartsWith("x") ? 2 : v.StartsWith("fsr") ? 3 : 0; return t == 1 && !Host.HasDlss ? (Host.HasXess ? 2 : Host.HasFsr ? 3 : 0) : t == 2 && !Host.HasXess || t == 3 && !Host.HasFsr ? 0 : t; }
        int Quality() { string v = Cfg.Get("UPSCALER", "off"); int i = Array.IndexOf(Qualities, v.Substring(v.IndexOf('_') + 1)); return Math.Max(0, i); }
        void SetUp(int t, int q) { Cfg.Set("UPSCALER", t == 0 ? "off" : t == 1 && q == 0 ? "dlaa" : Makers[t] + "_" + Qualities[q], "off"); }
        /// <summary>NVIDIA's generator by MFG-Unlocker (mfg\ in the engine's folder): an RTX card and driver 621.24 or newer; with an older one the engine takes Intel's.</summary>
        bool NvFrames { get { return Host.HasDlss && Cfg.P.HasMfg && !OldDriver; } }
        static bool OldDriver { get { double v = Host.NvidiaDriver; return v > 0 && v < 621.24; } }
        int FgNow() { string v = Cfg.Get("FSR_FG", "0"); int t = v == "5" || v == "6" || v == "7" ? 1 : v == "2" || v == "3" || v == "4" ? 2 : v == "1" ? 3 : 0; return t == 1 && !NvFrames ? (Host.HasXess ? 2 : 0) : t == 2 && !Host.HasXess || t == 3 && !Host.HasFsr ? 0 : t; }
        static string[] Rates(int t) { return t == 1 ? new[] { "5", "6", "7" } : t == 2 ? (Host.IsArc ? new[] { "2", "3", "4" } : new[] { "2" }) : new[] { "1" }; }
        static int Next(bool[] can, int at, int d) { d = d < 0 ? -1 : 1; do at = (at + d + can.Length) % can.Length; while (!can[at]); return at; }
        /// <summary>What this card has and what it has not, so that nobody looks for a choice that is missing.</summary>
        static string UpText() { var no = new List<string>(); if (!Host.HasDlss) no.Add(L.S("upsc.nodlss")); if (!Host.HasXess) no.Add(L.S("upsc.noxess")); if (!Host.HasFsr) no.Add(L.S("upsc.nofsr")); if (Host.OldCard && (Host.HasXess || Host.HasFsr)) { no.Clear(); no.Add(L.S("upsc.old")); } return no.Count == 0 ? L.S("upsc.d") : string.Join(" ", no); }
        string FgText()
        {
            int t = FgNow(); string lack = t == 3 ? Needs("fsr") : t == 2 ? Needs("xess") : null; if (lack != null) return lack;
            return t == 1 ? L.S("fgen.mod") : Host.HasDlss && Cfg.P.HasMfg && OldDriver ? L.F("fgen.old", Host.NvidiaDriver.ToString("0.00", CultureInfo.InvariantCulture)) : L.S("fgen.d");
        }
        /// <summary>A row that adds or takes away the ones below it.</summary>
        Row Pick(string id, Func<int> state, Action<int> change, Func<string> value, Func<string> desc) { return new Row(L.S(id), desc, value, d => { change(d < 0 ? -1 : 1); int s = Sel; Fill(); Sel = Math.Min(s, Rows.Count - 1); PlaceStroke(false); St.Refresh(); }); }
        /// <summary>The chosen upscaler has nothing to run with: says so where its description would be.</summary>
        string Needs(string id) { var p = Cfg.Parts.Find(id); return p == null || Cfg.Parts.Here(id) ? null : L.F(Cfg.Parts.Built(p) ? "k.needs" : "k.nobuild.d", p.Name); }
        // the page before, this one and the next, like the powers strip of the game
        const double Side = 24, Mid = 34, Gap = 58; static readonly Color Pale = Color.FromRgb(150, 150, 150);
        static int Near(int t, int d) { return (t + d + Names.Length) % Names.Length; }
        void Strip(out double left, out double mid, out double right, out double end)
        {
            double a = GameFont.Width(L.S(Names[Near(tab, -1)]), Side), m = GameFont.Width(L.S(Names[tab]), Mid), b = GameFont.Width(L.S(Names[Near(tab, 1)]), Side); mid = 640 - m / 2; left = mid - Gap - a; right = mid + m + Gap; end = right + b;
        }
        protected override void Extra(DrawingContext dc)
        {
            double a, m, b, end; Strip(out a, out m, out b, out end);
            Icons.Draw(dc, Btn.L1, St.Input, a - 34, 122, 27); Icons.Draw(dc, Btn.R1, St.Input, end + 34, 122, 27);
            GameFont.Draw(dc, L.S(Names[Near(tab, -1)]), a, 131, Side, Pale); GameFont.Draw(dc, L.S(Names[tab]), m, 133, Mid, Ink.Black); GameFont.Draw(dc, L.S(Names[Near(tab, 1)]), b, 131, Side, Pale);
            Ink.Rule(dc, 0, 1180, 150, Ink.Line, 1);
        }
        void Turn(int t) { if (t == tab) return; tab = t; Sel = 0; Note = null; Fill(); St.Refresh(); PlaceStroke(true); }
        public override void On(Nav n) { if (n == Nav.Prev || n == Nav.Next) Turn(Near(tab, n == Nav.Prev ? -1 : 1)); else base.On(n); }
        int TabAt(Point p)
        {
            double a, m, b, end; if (p.Y < 98 || p.Y > 148) return -1; Strip(out a, out m, out b, out end);
            return p.X > a - 60 && p.X < m - Gap / 2 ? Near(tab, -1) : p.X > b - Gap / 2 && p.X < end + 60 ? Near(tab, 1) : -1;
        }
        public override bool Over(Point p) { return base.Over(p) || TabAt(p) >= 0; }
        public override bool Click(Point p, bool right) { int t = TabAt(p); if (t >= 0) { Turn(t); return true; } return base.Click(p, right); }
        public override Hint[] Hints() { var h = base.Hints().ToList(); h.Insert(h.Count - 1, new Hint(Btn.Tabs, L.S("h.tabs"), Nav.Next)); return h.ToArray(); }
    }

    // ================================================================ controller
    sealed class PadPage : ListPage
    {
        PadView view; bool testing; int circleAt; DispatcherTimer hold, second;
        static readonly string[] LightV = { "karma", "0040FF", "FF0A00", "FFFFFF", "00C040", "8000FF", "FF6000", "off" }, LightN = { "p.light.karma", "c.blue", "c.red", "c.white", "c.green", "c.purple", "c.orange", "off.f" };
        public override string Title { get { return L.S("pad"); } }
        public override bool Veil { get { return true; } }
        protected override void Build()
        {
            X = 96; VX = 374; Y0 = 140; Step = 44; RowRight = 600; Size = 28;
            string[] pc = { "0", "5", "10", "15", "20", "25", "30", "40" }, gz = { "35", "0", "5", "10", "15", "20", "25", "30", "40", "50" }, gn = gz.Select(x => x == "35" ? "35% (PS3)" : x + "%").ToArray();
            Rows.Add(Opt("p.rumble", "PAD_RUMBLE", "1", new[] { "1", "0" }, new[] { "on.f", "off.f" }));
            Rows.Add(Opt("p.dead", "PAD_DEADZONE", "10", pc, pc.Select(x => x + "%").ToArray(), null, v => view.Update(St.Pad)));
            Rows.Add(Opt("p.dzl", "PAD_DZ_LEFT", "35", gz, gn)); Rows.Add(Opt("p.dzr", "PAD_DZ_RIGHT", "35", gz, gn));
            Rows.Add(Opt("p.acc", "PAD_CAM_ACCEL", "100", new[] { "100", "50", "25", "0" }, new[] { "look.0", "p.acc.50", "p.acc.25", "off.f" }));
            Rows.Add(Opt("p.motion", "PAD_MOTION", "1", new[] { "1", "0" }, new[] { "on.mp", "off.mp" }));
            Rows.Add(Opt("p.light", "PAD_LIGHTBAR", "karma", LightV, LightN, null, v => { Light(v); view.Update(St.Pad); }));
            Rows.Add(Opt("p.touch", "PAD_TOUCHPAD", "1", new[] { "1", "0" }, new[] { "p.touch.sel", "off.f" }));
            Rows.Add(new Row(L.S("p.mouse"), () => L.S("p.mouse.d"), () => L.S(MouseOff ? "off" : "on"), d =>
            {
                string v = Cfg.Get("PAD_MOUSE_SPEED", "450"); if (!MouseOff) speed = v; Cfg.Set("PAD_MOUSE_SPEED", MouseOff ? speed : "0", "450");
            }));
            Rows.Add(new Row(L.S("p.testrumble"), () => L.S("p.testrumble.d"), Shake)); Rows.Add(new Row(L.S("p.test"), () => L.S("p.test.d"), () => Test(true)));
            view = new PadView(Cfg); Canvas.SetLeft(view, 640); Canvas.SetTop(view, 164); Children.Add(view); view.Update(St.Pad);
        }
        static string speed = "450"; bool MouseOff { get { return Cfg.Get("PAD_MOUSE_SPEED", "450") == "0"; } }      // the same setting as Keyboard & Mouse > Mouse Speed
        static uint Rgb(string v) { uint c; return v == "karma" ? 0x8CB4FFu : v == "off" ? 0 : uint.TryParse(v, NumberStyles.HexNumber, CultureInfo.InvariantCulture, out c) ? c : 0; }
        void Light(string v) { if (St.Service != null) St.Service.Led(Rgb(v)); }
        void Shake()
        {
            var p = St.Pad; if (p == null || St.Service == null) return;
            St.Service.Rumble(p.Id, 0.85f, 0, 420); if (second != null) second.Stop();
            second = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(560) }; second.Tick += (s, e) => { second.Stop(); St.Service.Rumble(p.Id, 0, 0.85f, 420); }; second.Start();
        }
        void Test(bool on)
        {
            if (on && St.Pad == null) return; testing = on; circleAt = 0;
            if (hold == null) { hold = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(80) }; hold.Tick += (s, e) => { if (circleAt != 0 && Environment.TickCount - circleAt > 1000) Test(false); }; }
            if (on) hold.Start(); else hold.Stop(); St.Refresh(); if (testing) St.Stroke(null, 1, 1, false);
        }
        public override void PlaceStroke(bool wipe) { if (!testing) base.PlaceStroke(wipe); }
        public override void Leave() { if (testing) Test(false); }
        // the button that opened the test only counts after it has been let go
        public override bool TakesPad(PadState p) { return testing; }
        public override void PadsMoved(bool other)
        {
            var p = St.Pad; view.Update(p); if (testing) { if (p == null) Test(false); else if ((p.Buttons & PB.Circle) == 0) circleAt = 0; else if (circleAt == 0) circleAt = Environment.TickCount; }
            if (other) St.Refresh();
        }
        public override void On(Nav n) { if (testing) { if (n == Nav.Back) Test(false); return; } base.On(n); }
        public override bool Over(Point p) { return !testing && base.Over(p); }
        public override bool Click(Point p, bool right) { return !testing && base.Click(p, right); }
        public override Hint[] Hints() { return testing ? new[] { new Hint(Btn.Hold, L.S(St.Input == Family.Keyboard ? "h.leavekey" : "h.leave"), Nav.Back) } : base.Hints(); }
        public override void DrawBand(DrawingContext dc) { if (testing) BandText(dc, L.S("p.test.d")); else base.DrawBand(dc); }
        protected override void Extra(DrawingContext dc)
        {
            var p = St.Pad; const double cx = 920;
            GameFont.Center(dc, p == null ? L.S("p.none") : p.Title, cx, 126, 33, Ink.Black);
            string sub = p != null ? p.Link : null;
            if (St.Service != null && !St.Service.SdlOk) sub = L.S("p.nosdl");
            if (!string.IsNullOrEmpty(sub)) GameFont.Center(dc, sub, cx, 151, 20, Ink.Grey);
            if (p == null) GameFont.Block(dc, L.S("p.none2"), cx, 556, 20, 480, 25, Ink.Grey, 1);
            else GameFont.Center(dc, p.HasMotion ? L.S("p.tilt") : L.S("p.notilt"), cx, p.HasMotion ? 594 : 576, 17, Ink.Grey);
        }
    }

    // ================================================================ saves
    static class SlotCards
    {
        static readonly Dictionary<string, KeyValuePair<DateTime, BitmapSource>> pics = new Dictionary<string, KeyValuePair<DateTime, BitmapSource>>();
        static BitmapSource Pic(Slot s)
        {
            KeyValuePair<DateTime, BitmapSource> k; if (pics.TryGetValue(s.Dir, out k) && k.Key == s.When) return k.Value;
            var b = Art.Load(s.Icon); pics[s.Dir] = new KeyValuePair<DateTime, BitmapSource>(s.When, b); return b;
        }
        public static void Draw(DrawingContext dc, List<Slot> l, double x, double y)
        {
            if (l.Count == 0) return; double right = 1170;
            for (int i = 0; i < Math.Min(3, l.Count); i++)
            {
                var s = l[i]; double t = y + i * 150, tx = x + 232, w = right - tx;
                Ink.Framed(dc, Pic(s), new Rect(x, t, 207, 114));
                GameFont.Draw(dc, GameFont.Fit(s.Mission, 28, w), tx, t + 17, 28, Ink.Black); Ink.Rule(dc, tx, right, t + 27, Ink.Line, 1);
                Color side = s.Side > 0 ? Ink.Blue : s.Side < 0 ? Ink.Red : Ink.Grey; double ty = t + 51;
                if (!string.IsNullOrEmpty(s.Karma)) { GameFont.Draw(dc, GameFont.Fit(s.Karma, 23, w), tx, ty, 23, side); ty += 25; }
                if (s.Details.Count > 0) { GameFont.Draw(dc, GameFont.Fit(string.Join(", ", s.Details), 19, w), tx, ty, 19, Ink.Grey); }
                GameFont.Draw(dc, L.S(s.Auto ? "s.auto" : "s.manual") + ", " + s.When.ToString("dd/MM/yyyy HH:mm", L.Culture), tx, t + 111, 19, Ink.Grey);
            }
            if (l.Count > 3) GameFont.Right(dc, L.F("s.more", l.Count - 3), right, 590, 19, Ink.Grey);
        }
    }

    sealed class SavesPage : ListPage
    {
        List<Slot> slots; int copies;
        public override string Title { get { return L.S("saves"); } }
        public override bool Veil { get { return true; } }
        protected override void Build()
        {
            X = 96; Y0 = 176; Step = 55; Size = 34;
            Rows.Add(new Row(L.S("s.now"), () => L.S("s.now.d"), Now)); Rows.Add(new Row(L.S("s.restore"), () => copies == 0 ? L.S("s.restore.0") : L.F("s.restore.d", copies), () => { if (copies > 0) St.Push(new CopiesPage()); }));
            Rows.Add(new Row(L.S("s.folder"), () => L.S("s.folder.d"), () => St.OpenFolder(Cfg.P.Saves)));
        }
        void Read() { slots = SaveStore.Read(Cfg.P.Saves); copies = SaveStore.Copies(Cfg.P).Count; }
        public override void Enter() { Read(); base.Enter(); }
        public override void Focused() { Read(); St.Refresh(); }
        void Now()
        {
            try { string d = SaveStore.Backup(Cfg.P, null); Read(); var t = d == null ? null : SaveStore.CopyTime(d); Note = d == null ? L.S("s.nothing") : L.F("s.done", t.Value.ToString("dd/MM/yyyy HH:mm:ss", L.Culture)); }
            catch (Exception e) { Note = L.F("s.fail", e.Message); }
        }
        protected override void Extra(DrawingContext dc)
        {
            if (slots.Count == 0) { GameFont.Center(dc, L.S("s.none"), 860, 300, 34, Ink.Black); Ink.Rule(dc, 700, 1020, 316, Ink.Line); GameFont.Center(dc, L.S("s.none.d"), 860, 346, 22, Ink.Grey); }
            else SlotCards.Draw(dc, slots, 520, 120);
        }
    }

    sealed class CopiesPage : ListPage
    {
        List<string> dirs; readonly Dictionary<string, List<Slot>> seen = new Dictionary<string, List<Slot>>();
        public override string Title { get { return L.S("s.copies"); } }
        public override bool Veil { get { return true; } }
        protected override void Build() { X = 96; Y0 = 130; Step = 47; Size = 28; }
        static string DateOf(string d) { var t = SaveStore.CopyTime(d); return t == null ? Path.GetFileName(d) : t.Value.ToString("dd/MM/yyyy  HH:mm", L.Culture); }
        public override void Enter()
        {
            dirs = SaveStore.Copies(Cfg.P).Take(10).ToList(); Rows.Clear(); foreach (string d in dirs) { string c = d; Rows.Add(new Row(DateOf(c), () => L.S("s.pick"), () => Ask(c))); }
            Sel = Math.Min(Sel, Math.Max(0, Rows.Count - 1)); base.Enter();
        }
        void Ask(string d)
        {
            St.Push(new AskPage(L.S("s.ask"), L.F("s.ask.d", DateOf(d)), L.S("s.yes"), () =>
            {
                string note; try { SaveStore.Restore(Cfg.P, d); note = L.F("s.restored", DateOf(d)); } catch (Exception e) { note = L.F("s.fail", e.Message); }
                St.Pop(); Sel = 0; Enter(); Note = note; St.Refresh();
            }));
        }
        protected override void Extra(DrawingContext dc)
        {
            if (dirs.Count == 0) return; List<Slot> l; string d = dirs[Sel]; if (!seen.TryGetValue(d, out l)) seen[d] = l = SaveStore.Read(d);
            if (l.Count == 0) GameFont.Center(dc, L.S("s.empty"), 860, 320, 30, Ink.Grey); else SlotCards.Draw(dc, l, 520, 120);
        }
    }

    // ================================================================ components
    /// <summary>DLSS, XeSS, FSR and the mod: which are here and right, and getting them from their makers.</summary>
    sealed class PartsPage : ListPage
    {
        List<Part> want, more; Action moved; static readonly Color Green = Color.FromRgb(46, 104, 38);
        public override string Title { get { return L.S("parts"); } }
        public override bool Veil { get { return true; } }
        const double Left = 110, End = 1076, Head = 40, Item = 69;
        protected override void Build()
        {
            X = Left; VX = 900; Size = 27; Step = Item; RowRight = End + 20;
            var all = Cfg.Parts.All.Where(Parts.Fits).ToList(); want = all.Where(Parts.Recommended).ToList(); more = all.Except(want).ToList();
            foreach (var x in want.Concat(more)) { var p = x; Rows.Add(new Row(p.Name, () => About(p), () => Open(p))); }
            Rows.Add(new Row(L.S("k.all"), () => L.S("k.all.d"), () => { foreach (var p in Cfg.Parts.All) if (p.State != PartState.Busy) p.State = PartState.Unknown; Cfg.Parts.LookAll(); }));
        }
        string About(Part p) { return p.Error != null ? p.Error : !Cfg.Parts.Built(p) ? L.F("k.nobuild.d", p.Name) : p.State == PartState.Other ? L.F("k.other.d", p.OtherName) : L.S("k." + p.Id + ".d"); }
        protected override double CY(int i)
        {
            double y = 120 + Head + 4; if (i < want.Count) return y + Item * i; y += Item * want.Count + Head + 16; i -= want.Count;
            return i < more.Count ? y + Item * i : 574;
        }
        public override void Enter()
        {
            if (moved == null) { var d = Dispatcher; moved = () => d.BeginInvoke(new Action(() => { if (St.Page == this) St.Refresh(); })); }
            Cfg.Parts.Changed -= moved; Cfg.Parts.Changed += moved; if (St.Still) foreach (var p in Cfg.Parts.All) { if (p.State == PartState.Unknown) Cfg.Parts.Look(p); } else Cfg.Parts.LookAll(); base.Enter();
        }
        public override void Leave() { if (moved != null) Cfg.Parts.Changed -= moved; }

        static string Mb(long n) { return L.F("k.mb", Math.Max(1, Math.Round(n / 1e6))); }
        void Open(Part p)
        {
            if (p.State == PartState.Busy || p.State == PartState.Unknown) return;
            if (p.State == PartState.Fine) { St.Push(new PartPage(p, null, Again, Cfg.Parts.Packed(p) ? (Action)null : () => Forget(p))); return; }
            St.Push(new PartPage(p, Cfg.Parts.Lacking(p), Again, null));
        }
        void Again(Part p) { St.Pop(); foreach (var n in Cfg.Parts.Lacking(p)) Cfg.Parts.Get(n); Cfg.Parts.Get(p); }
        void Forget(Part p) { St.Pop(); try { Cfg.Parts.Remove(p); Note = L.F("k.gone", p.Name); } catch (Exception e) { var t = Trouble.From(e, null); Note = t != null ? t.Head + ". " + t.Advice : e.Message; Cfg.Parts.Look(p); } St.Refresh(); }

        protected override void OnRender(DrawingContext dc)
        {
            Group(dc, L.S("k.want"), want, 120); if (more.Count > 0) Group(dc, L.S("k.more"), more, CY(want.Count) - Head - 4);
            for (int i = 0; i < Rows.Count; i++)
            {
                bool on = i == Sel; double y = CY(i); if (i == Rows.Count - 1) { GameFont.Draw(dc, Rows[i].Label, X, y + Size * GameFont.Cap / 200, Size, on ? Ink.Black : Ink.Orange, on ? Look.Selected : Look.Menu); break; }
                var p = i < want.Count ? want[i] : more[i - want.Count]; double b = y + Size * GameFont.Cap / 200, w = GameFont.Draw(dc, p.Name, X, b, Size, on ? Ink.Black : Ink.Orange, on ? Look.Selected : Look.Menu);
                GameFont.Draw(dc, p.Version, X + w + 14, b, 20, Ink.Grey); GameFont.Draw(dc, L.S("k." + p.Id), X, b + 28, 18, Ink.Grey);
                Color c; string s = Say(p, out c); GameFont.Right(dc, s, End, b, 23, c); double sw = GameFont.Width(s, 23);
                if (p.State == PartState.Fine) Tick(dc, new Point(End - sw - 24, y + 1), c);
                if (p.State == PartState.Busy) { const double bar = 210; dc.DrawRectangle(GameFont.B(Color.FromRgb(190, 190, 190)), null, new Rect(End - bar, b + 14, bar, 3)); dc.DrawRectangle(GameFont.B(Ink.Black), null, new Rect(End - bar, b + 13, bar * p.Done, 5)); }
                if (i != want.Count - 1 && i != Rows.Count - 2) Ink.Rule(dc, X, End, y + 47, Color.FromArgb(90, 118, 118, 118), 0, 1);
            }
        }
        void Group(DrawingContext dc, string name, List<Part> l, double y)
        {
            int ok = l.Count(p => p.State == PartState.Fine || p.State == PartState.Other);
            GameFont.Draw(dc, name, Left - 14, y, 24, Color.FromRgb(40, 40, 40)); GameFont.Right(dc, L.F("k.count", ok, l.Count), End, y, 20, ok == l.Count ? Green : Ink.Grey); Ink.Rule(dc, Left - 14, End, y + 12, Ink.Line);
        }
        string Say(Part p, out Color c)
        {
            c = Ink.Grey;
            switch (p.State)
            {
                case PartState.Fine: c = Green; return L.S("k.fine");
                case PartState.Other: c = Ink.Blue; return L.S("k.other");
                case PartState.Broken: c = Ink.Red; return L.S("k.broken");
                case PartState.Busy: c = Ink.Black; return L.F("k.busy", (int)(p.Done * 100));
                case PartState.Missing: c = p.Error != null ? Ink.Red : Ink.Value; return p.Error != null ? L.S("k.failed") : L.F("k.get", Mb(p.Size));
                default: return L.S("k.look");
            }
        }
        public static void Tick(DrawingContext dc, Point c, Color col)
        {
            var g = new StreamGeometry(); using (var x = g.Open()) { x.BeginFigure(new Point(c.X - 9, c.Y), false, false); x.LineTo(new Point(c.X - 3, c.Y + 7), true, true); x.LineTo(new Point(c.X + 10, c.Y - 9), true, true); }
            g.Freeze(); dc.DrawGeometry(null, new Pen(GameFont.B(col), 3.4) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round }, g);
        }
        public override Hint[] Hints() { return new[] { new Hint(Btn.UpDown, L.S("h.move"), Nav.None), new Hint(Btn.Ok, L.S("h.ok"), Nav.Ok), new Hint(Btn.Back, L.S("h.back"), Nav.Back) }; }
    }

    /// <summary>One component: from where, how large, whose licence; download, repair or remove.</summary>
    sealed class PartPage : AskPage
    {
        public PartPage(Part p, List<Part> also, Action<Part> get, Action drop) : base(L.F(p.State == PartState.Missing ? "k.ask" : p.State == PartState.Fine ? "k.here" : "k.fix", p.Name + " " + p.Version),
            L.F("k.ask.d", Math.Max(1, Math.Round(p.Size / 1e6)), p.Site) + (also != null && also.Count > 0 ? " " + L.F("k.also", string.Join(" + ", also.Select(x => x.Name + " (" + Math.Round(x.Size / 1e6) + " MB)"))) : "") + (p.Id == "mfg" ? " " + L.S("k.mod") : ""), null, null)
        {
            if (p.State != PartState.Fine) Rows.Add(new Row(L.S("k.go"), () => L.S("k.go.d"), () => get(p)));
            Rows.Add(new Row(L.S("k.licence"), () => p.Licence, () => St.OpenLink(p.Licence))); if (drop != null) Rows.Add(new Row(L.S("k.drop"), () => L.S("k.drop.d"), drop));
            Rows.Add(new Row(L.S(p.State == PartState.Fine ? "h.back" : "cancel"), null, () => St.Pop())); Sel = 0;
        }
    }

    // ================================================================ extras
    sealed class ExtrasPage : ListPage
    {
        public override string Title { get { return L.S("extras"); } }
        protected override void Build()
        {
            Y0 = 160; Step = 51;
            Rows.Add(Opt("x.trainer", "TRAINER", "1", new[] { "1", "0" }, new[] { "x.f10", "off.mp" }));
            Rows.Add(new Row(L.S("x.troph"), () => L.S("x.troph.d"), () => St.Push(new TrophyPage())));
            if (St.Tex.Can) Rows.Add(new Row(L.S("tx.title"), () => St.Tex.State == MakeState.Nothing ? L.S("tx.title.d") : L.F("tx.title.at", (int)(St.Tex.Done * 100)), () => St.Push(new TexPage())));
            Rows.Add(new Row(L.S("x.logs"), () => L.S("x.logs.d"), () => St.OpenFolder(Cfg.P.Logs)));
            if (St.News.Can) { Rows.Add(new Row(L.S("u.title"), () => L.S("u.title.d"), () => St.Push(new UpdatePage()))); }
            if (Cfg.P.Packed) Rows.Add(new Row(L.S("x.verify"), () => L.S("x.verify.d"), () => St.Verify()));
        }
        public void Tell(string s) { Note = s; St.Refresh(); }
        protected override void Extra(DrawingContext dc)
        {
            double t; if (double.TryParse(Cfg.Note("PLAY_SECONDS"), out t) && t >= 60) GameFont.Draw(dc, L.F("x.time", (int)(t / 3600), (int)(t / 60) % 60), 196, 548, 22, Ink.Grey);
            GameFont.Draw(dc, L.S("x.credit"), 196, 580, 16, Color.FromRgb(140, 140, 140));
        }
    }

    sealed class Trophy { public int Id; public string Name, Detail, Grade; public bool Hidden; public DateTime? On; public byte[] Png; public BitmapSource Pic, Dim; }

    /// <summary>The trophies, read from the player's own disc copy (TROPHY.TRP) and the list the game keeps of the unlocked ones.</summary>
    sealed class TrophyPage : Page
    {
        List<Trophy> all = new List<Trophy>(); int sel; const int Cols = 10; const double X0 = 92, Y0 = 118, Pitch = 64, Pic = 54;
        public override string Title { get { return L.S("x.troph"); } }
        public override bool Veil { get { return true; } }
        protected override void Build() { try { Read(); } catch { all.Clear(); } }
        void Read()
        {
            string dir = Cfg.P.GameDir + @"\PS3_GAME\TROPDIR"; if (!Directory.Exists(dir)) return; string f = Directory.GetFiles(dir, "TROPHY.TRP", SearchOption.AllDirectories).FirstOrDefault(); if (f == null) return;
            byte[] b = File.ReadAllBytes(f); Func<int, uint> be = i => (uint)(b[i] << 24 | b[i + 1] << 16 | b[i + 2] << 8 | b[i + 3]);
            if (be(0) != 0xDCA24D00) return; var files = new Dictionary<string, byte[]>(); int n = (int)be(16);
            for (int i = 0, o = 64; i < n; i++, o += 64) { var c = new byte[be(o + 44)]; Buffer.BlockCopy(b, (int)be(o + 36), c, 0, c.Length); files[Encoding.ASCII.GetString(b, o, 32).TrimEnd('\0')] = c; }
            byte[] x; if (!files.TryGetValue(L.Lang == "pt" ? "TROP_07.SFM" : "TROP_01.SFM", out x) && !files.TryGetValue("TROP.SFM", out x)) return;
            var doc = new XmlDocument { XmlResolver = null }; doc.LoadXml(Encoding.UTF8.GetString(x).TrimStart('\uFEFF').TrimEnd('\0'));
            foreach (XmlElement e in doc.GetElementsByTagName("trophy"))
            {
                var t = new Trophy { Id = int.Parse(e.GetAttribute("id")), Hidden = e.GetAttribute("hidden") == "yes", Grade = e.GetAttribute("ttype"), Name = Child(e, "name"), Detail = Child(e, "detail") };
                files.TryGetValue("TROP" + t.Id.ToString("000") + ".PNG", out t.Png); all.Add(t);
            }
            string got = Cfg.P.Cwd + @"\gamedata\trophies"; if (!Directory.Exists(got)) return;
            foreach (string j in Directory.GetFiles(got, "*.json")) foreach (Match m in Regex.Matches(File.ReadAllText(j), "\"id\":\\s*(\\d+),\\s*\"timestamp\":\\s*(\\d+)"))
            { var t = all.Find(q => q.Id == int.Parse(m.Groups[1].Value)); if (t != null) t.On = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).AddSeconds(double.Parse(m.Groups[2].Value)).ToLocalTime(); }
        }
        static string Child(XmlElement e, string n) { var c = e[n]; return c == null ? "" : c.InnerText.Trim(); }
        static BitmapSource PicOf(Trophy t)
        {
            if (t.Pic == null && t.Png != null)
            {
                using (var s = new MemoryStream(t.Png)) { var i = new BitmapImage(); i.BeginInit(); i.CacheOption = BitmapCacheOption.OnLoad; i.DecodePixelWidth = 240; i.StreamSource = s; i.EndInit(); i.Freeze(); t.Pic = i; }
                var b = new FormatConvertedBitmap(t.Pic, PixelFormats.Bgra32, null, 0); int w = b.PixelWidth, h = b.PixelHeight; var q = new byte[w * h * 4]; b.CopyPixels(q, w * 4, 0);
                for (int i = 0; i < q.Length; i += 4) q[i] = q[i + 1] = q[i + 2] = (byte)((q[i] * 29 + q[i + 1] * 150 + q[i + 2] * 77) >> 8);
                t.Dim = BitmapSource.Create(w, h, 96, 96, PixelFormats.Bgra32, null, q, w * 4); t.Dim.Freeze(); t.Png = null;
            }
            return t.On != null ? t.Pic : t.Dim;
        }
        static Color GradeColor(string g) { return g == "P" ? Ink.Blue : g == "G" ? Color.FromRgb(160, 112, 0) : g == "S" ? Color.FromRgb(96, 100, 108) : Ink.Orange; }
        protected override void OnRender(DrawingContext dc)
        {
            if (all.Count == 0) { GameFont.Center(dc, L.S("t.none"), 640, 340, 28, Ink.Grey); return; }
            for (int i = 0; i < all.Count; i++)
            {
                var t = all[i]; var r = new Rect(X0 + i % Cols * Pitch, Y0 + i / Cols * Pitch, Pic, Pic); bool secret = t.Hidden && t.On == null;
                if (i == sel) { dc.DrawRectangle(GameFont.B(Color.FromRgb(96, 170, 255)), null, Rect.Inflate(r, 5, 5)); dc.DrawRectangle(GameFont.B(Colors.Black), null, Rect.Inflate(r, 2.2, 2.2)); }
                if (secret) { dc.DrawRectangle(GameFont.B(Color.FromRgb(70, 70, 72)), null, r); GameFont.Center(dc, "?", r.X + Pic / 2, r.Y + 41, 44, Color.FromRgb(170, 170, 170)); continue; }
                if (t.On == null) dc.PushOpacity(0.42); dc.DrawImage(PicOf(t), r); if (t.On == null) dc.Pop();
            }
            var c = all[sel]; bool hid = c.Hidden && c.On == null; const double x = 790, w = 400; var big = new Rect(x, 124, 150, 150);
            Ink.Framed(dc, hid ? null : PicOf(c), big); if (hid) GameFont.Center(dc, "?", x + 75, 236, 120, Color.FromRgb(150, 150, 150));
            GameFont.Draw(dc, L.S("t." + c.Grade), x + 172, 162, 28, GradeColor(c.Grade)); double y = 196;
            y = GameFont.Block(dc, c.On == null ? L.S("t.locked") : L.F("t.on", c.On.Value.ToString("dd/MM/yyyy", L.Culture)), x + 172, y, 20, 230, 24, Ink.Grey);
            y = GameFont.Block(dc, hid ? L.S("t.hidden") : c.Name, x, 322, 31, w, 35, Ink.Black); Ink.Rule(dc, x - 4, x + w, y - 24, Ink.Line, 1); GameFont.Block(dc, hid ? L.S("t.hidden.d") : c.Detail, x, y + 6, 22, w, 27, Ink.Grey);
            int have = all.Count(q => q.On != null); double bx = X0, bw = Cols * Pitch - 10, by = 474; GameFont.Draw(dc, L.F("t.count", have, all.Count), bx, by + 36, 27, Ink.Black);
            dc.DrawRectangle(GameFont.B(Color.FromRgb(170, 170, 170)), null, new Rect(bx, by, bw, 7)); dc.DrawRectangle(GameFont.B(Ink.Blue), null, new Rect(bx, by, bw * have / all.Count, 7));
        }
        public override void On(Nav n)
        {
            int c = all.Count; if (n == Nav.Back) { St.Pop(); return; } if (c == 0) return;
            if (n == Nav.Left) sel = (sel + c - 1) % c; else if (n == Nav.Right) sel = (sel + 1) % c; else if (n == Nav.Up && sel >= Cols) sel -= Cols; else if (n == Nav.Down && sel + Cols < c) sel += Cols; else return; InvalidateVisual();
        }
        int At(Point p) { double a = (p.X - X0) / Pitch, b = (p.Y - Y0) / Pitch; int i = (int)Math.Floor(b) * Cols + (int)Math.Floor(a); return a >= 0 && a < Cols && b >= 0 && i < all.Count ? i : -1; }
        public override bool Over(Point p) { int i = At(p); if (i >= 0 && i != sel) { sel = i; InvalidateVisual(); } return false; }
        public override Hint[] Hints() { return new[] { new Hint(St.Input == Family.Keyboard ? Btn.LeftRight : Btn.Dpad, L.S("h.move"), Nav.None), new Hint(Btn.Back, L.S("h.back"), Nav.Back) }; }
    }

    // ================================================================ performance test
    sealed class BenchPage : ListPage
    {
        List<Result> past;
        public override string Title { get { return L.S("bench"); } }
        public override bool Veil { get { return true; } }
        protected override void Build()
        {
            X = 96; VX = 292; Y0 = 176; Step = 52; Size = 32; RowRight = 500; Fill();
        }
        void Fill()
        {
            Rows.Clear();
            Rows.Add(new Row(L.S("b.start"), () => L.S("b.start.d"), () => St.Bench())); Rows.Add(Opt("res", "RES_SCALE", "2", new[] { "1", "1.5", "2", "2.5", "3" }, new[] { "720p", "1080p", "1440p", "1800p", "4K" }, () => L.S("b.res.d")));
            Rows.Add(new Row(L.S("b.copy"), () => past.Count == 0 ? L.S("b.none") : L.S("b.copy.d"), () => { if (past.Count == 0) return; try { Clipboard.SetText(past[past.Count - 1].Text()); Note = L.S("b.copied"); } catch (Exception e) { Note = L.F("s.fail", e.Message); } }));
            if (Share.Read(Cfg.P) != null) Rows.Add(new Row(L.S("b.share"), () => L.S("b.share.d"), () => St.Push(new SharePage())));
            Sel = Math.Min(Sel, Rows.Count - 1);
        }
        /// <summary>Only the tests that played by themselves: the older kind measured whatever one happened to play.</summary>
        void Look() { past = Result.History(Cfg.P.History).Where(r => r.Test > 0).ToList(); }
        public override void Enter() { Look(); Fill(); base.Enter(); }
        public void Finished(Result r) { Look(); Fill(); Sel = r == null ? 0 : Rows.Count - 1; Note = r == null ? L.S("b.short") : null; St.Refresh(); }
        public void Shared() { Fill(); Note = L.S("b.share.done"); St.Refresh(); }
        protected override void Extra(DrawingContext dc)
        {
            const double x = 560, w = 590; var c = L.Culture; GameFont.Block(dc, L.S("b.where"), 96, 396, 21, 400, 26, Ink.Grey);
            if (past.Count == 0) { GameFont.Center(dc, L.S("b.none"), x + w / 2, 300, 34, Ink.Black); Ink.Rule(dc, x + 130, x + w - 130, 316, Ink.Line); GameFont.Block(dc, L.S("b.start.d"), x + w / 2, 348, 22, 500, 27, Ink.Grey, 1); return; }
            var r = past[past.Count - 1]; GameFont.Draw(dc, L.S("b.last"), x, 136, 30, Ink.Black); GameFont.Right(dc, r.When.ToString("dd/MM/yyyy HH:mm", c), x + w, 136, 21, Ink.Grey); Ink.Rule(dc, x - 4, x + w, 148, Ink.Line);
            string[] big = { r.Avg.ToString("N1", c), r.Low.ToString("N1", c), r.P99.ToString("N1", c) }, unit = { "fps", "fps", "ms" }, name = { L.S("avg"), L.S("low"), L.S("p99") };
            for (int i = 0; i < 3; i++)
            {
                double at = x + i * 208; double nw = GameFont.Draw(dc, big[i], at, 212, i == 0 ? 66 : 50, i == 0 ? Ink.Blue : Ink.Black); GameFont.Draw(dc, unit[i], at + nw + 8, 212, 24, Ink.Grey); GameFont.Draw(dc, name[i], at, 242, 22, Ink.Grey);
            }
            GameFont.Draw(dc, r.Height + "p", x, 282, 23, Ink.Black); GameFont.Draw(dc, GameFont.Fit(r.Cpu, 23, 540), x + 90, 282, 23, Ink.Black); GameFont.Draw(dc, GameFont.Fit(r.Gpu, 23, 540), x + 90, 309, 23, Ink.Black);
            double y = 346, top = r.SceneAvg.Length == 0 ? 1 : r.SceneAvg.Max(); Ink.Rule(dc, x - 4, x + w, y - 22, Ink.Line, 1);
            for (int i = 0; i < r.SceneAvg.Length && i < 6; i++, y += 27)
            {
                GameFont.Draw(dc, Result.SceneName(i), x, y, 21, Ink.Black); dc.DrawRectangle(new SolidColorBrush(Color.FromArgb(150, Ink.Blue.R, Ink.Blue.G, Ink.Blue.B)), null, new Rect(x + 236, y - 12, Math.Max(2, 128 * r.SceneAvg[i] / top), 9));
                GameFont.Right(dc, r.SceneAvg[i].ToString("N1", c) + " fps", x + 462, y, 21, Ink.Blue); if (i < r.SceneLow.Length) GameFont.Right(dc, "1%: " + r.SceneLow[i].ToString("N1", c), x + w, y, 21, Ink.Grey);
            }
            GameFont.Draw(dc, L.S(r.GpuShare >= 60 ? "b.lim.gpu" : r.GpuShare >= 25 ? "b.lim.both" : "b.lim.cpu"), x, y + 4, 21, Ink.Grey); y += 44;
            var old = past.Take(past.Count - 1).Reverse().Take(3).ToList(); if (old.Count == 0) return;
            GameFont.Draw(dc, L.S("b.before"), x, y, 23, Ink.Black); Ink.Rule(dc, x - 4, x + w, y + 9, Ink.Line, 1); y += 34;
            foreach (var o in old)
            {
                GameFont.Draw(dc, o.When.ToString("dd/MM/yyyy HH:mm", c), x, y, 20, Ink.Grey); GameFont.Right(dc, o.Height + "p", x + 228, y, 20, Ink.Grey); GameFont.Right(dc, o.Avg.ToString("N1", c) + " fps", x + 340, y, 20, Ink.Blue);
                GameFont.Right(dc, "1%: " + o.Low.ToString("N1", c) + " fps", x + 480, y, 20, Ink.Grey); GameFont.Right(dc, o.P99.ToString("N1", c) + " ms", x + w, y, 20, Ink.Grey); y += 25;
            }
        }
    }

    // ================================================================ HD textures
    /// <summary>Making them on this PC (TexMaker.cs): choose, start, pause, go on.</summary>
    sealed class TexPage : ListPage
    {
        Action moved; int packs = -1; bool far = true; TexMaker M { get { return St.Tex; } }
        public override string Title { get { return L.S("tx.title"); } }
        public override bool Veil { get { return true; } }
        protected override void Build() { Size = 31; Step = 48; X = 240; VX = 640; Y0 = 412; Fill(); }
        MakeState was = (MakeState)(-1);
        void Fill()
        {
            Rows.Clear(); int left = 3 & ~M.Have; if (packs < 0 || (packs & ~left) != 0) packs = (left & 1) != 0 ? 1 : left;
            switch (M.State)
            {
                case MakeState.Working: Rows.Add(new Row(L.S("tx.pause"), () => L.S("tx.pause.d"), () => M.Pause())); break;
                case MakeState.Paused: Rows.Add(new Row(L.S("tx.go"), () => L.S("tx.go.d"), () => M.Go())); Rows.Add(new Row(L.S("tx.drop"), () => L.S("tx.drop.d"), GiveUp)); break;
                case MakeState.Failed: Rows.Add(new Row(L.S("i.retry"), () => L.S("tx.go.d"), () => M.Go())); Rows.Add(new Row(L.S("tx.drop"), () => L.S("tx.drop.d"), GiveUp)); break;
                default:
                    if (left != 0 && M.State == MakeState.Nothing)
                    {
                        int[] can = left == 3 ? new[] { 1, 2, 3 } : new[] { left };
                        Rows.Add(new Row(L.S("tx.col"), () => L.S("tx.col.d"), () => L.S("tx.col." + packs), d => { packs = can[(Array.IndexOf(can, packs) + (d < 0 ? can.Length - 1 : 1)) % can.Length]; }));
                        Rows.Add(new Row(L.S("tx.far"), () => L.S("tx.far.d"), () => L.S(far ? "yes" : "no"), d => { far = !far; })); Rows.Add(new Row(L.S("tx.start"), () => L.S("tx.start.d"), Start));
                    }
                    else
                    {
                        foreach (int k in new[] { 1, 2 }) if ((M.Have & k) != 0) { int v = k; Rows.Add(new Row(L.S("tx.use." + k), () => L.S("tx.use.d"), () => { Cfg.Set("TEX_HD", v.ToString(), "0"); Note = L.S("tx.used"); St.Refresh(); })); }
                        if (left != 0) Rows.Add(new Row(L.S("tx.other"), null, () => { M.Forget(); }));
                    }
                    break;
            }
            if (was != M.State) { was = M.State; Sel = M.State == MakeState.Nothing ? Rows.Count - 1 : 0; } Sel = Math.Max(0, Math.Min(Sel, Rows.Count - 1));
        }
        void Start()
        {
            if (M.FreeGb < M.NeedGb(packs, far)) { Note = L.F("tx.room", M.NeedGb(packs, far), M.FreeGb); St.Refresh(); return; }
            M.Start(packs, far);
        }
        void GiveUp() { var p = new AskPage(L.S("tx.drop.q"), L.S("tx.drop.qd"), L.S("tx.drop.yes"), () => { St.Pop(); try { M.Forget(); } catch (Exception e) { Note = e.Message; St.Refresh(); } }); St.Push(p); }
        public override void Enter()
        {
            if (moved == null) { var d = Dispatcher; bool waiting = false; moved = () => { if (waiting) return; waiting = true; d.BeginInvoke(DispatcherPriority.Background, new Action(() => { waiting = false; if (St.Page != this) return; bool other = was != M.State; if (other) { Fill(); PlaceStroke(false); } St.Refresh(); })); }; }
            M.Changed -= moved; M.Changed += moved; Fill(); base.Enter();
        }
        public override void Leave() { if (moved != null) M.Changed -= moved; }
        static string Time(double s) { int m = (int)Math.Ceiling(s / 60); return m < 60 ? L.F("min", m) : L.F("tx.h", m / 60, m % 60); }
        protected override void Extra(DrawingContext dc)
        {
            var s = M.State; Color dark = Color.FromRgb(40, 40, 40);
            string head = s == MakeState.Working ? M.Step : s == MakeState.Paused ? L.S("tx.s.paused") : s == MakeState.Failed ? L.S("tx.s.failed") : s == MakeState.Done || M.Have == 3 ? L.S("tx.s.done") : L.S("tx.head");
            GameFont.Center(dc, head, 640, 150, 38, Ink.Black); Ink.Rule(dc, 0, 1180, 168, Ink.Line, 1);
            if (s == MakeState.Nothing && M.Have != 3)
            {
                double y = GameFont.Block(dc, L.S("tx.text"), 640, 204, 22, 900, 28, dark, 1); var t = M.Tools; bool got = t != null && t.State == PartState.Fine;
                GameFont.Center(dc, L.F("tx.need", M.NeedGb(packs, far), M.FreeGb) + (got || t == null ? "" : "   " + L.F("tx.get", Math.Round(t.Size / 1e6))), 640, y + 22, 21, M.FreeGb < M.NeedGb(packs, far) ? Ink.Red : Ink.Grey); return;
            }
            if (s == MakeState.Nothing || s == MakeState.Done) { GameFont.Block(dc, L.S("tx.done.d"), 640, 210, 22, 860, 28, dark, 1); return; }
            PreparePage.Bar(dc, 300, 680, 250, M.Done); GameFont.Center(dc, (M.Done * 100).ToString("0.0", L.Culture) + "%", 640, 298, 27, Ink.Orange);
            if (M.All > 0) GameFont.Center(dc, L.F("tx.count", M.Count, M.All) + (s == MakeState.Working && M.SecondsLeft > 0 ? "   " + L.F("tx.left", Time(M.SecondsLeft)) : ""), 640, 330, 21, Ink.Grey);
            if (s == MakeState.Failed && M.Error != null) GameFont.Block(dc, M.Error, 640, 360, 20, 900, 25, Ink.Red, 1);
        }
    }

    // ================================================================ questions and messages
    class AskPage : ListPage
    {
        readonly string head, text; protected double TextEnd;
        public AskPage(string head, string text, string yes, Action go) { this.head = head; this.text = text; if (yes != null) { Rows.Add(new Row(yes, null, go)); Rows.Add(new Row(L.S("cancel"), null, () => St.Pop())); Sel = 1; } }
        /// <summary>One more choice, before the page is shown.</summary>
        public void Add(string label, Action go) { Rows.Add(new Row(label, null, go)); }
        public void First() { Sel = 0; }
        public override bool Veil { get { return true; } }
        protected override void Build() { Size = 36; Step = 54; X = 640 - Rows.Max(r => GameFont.Width(r.Label, Size)) / 2; Y0 = 420; }
        protected override void Extra(DrawingContext dc)
        {
            GameFont.Center(dc, head, 640, 206, 42, Ink.Black); Ink.Rule(dc, 0, 1180, 224, Ink.Line, 1); TextEnd = GameFont.Block(dc, text, 640, 266, 25, 820, 31, Color.FromRgb(40, 40, 40), 1);
        }
    }

    class MessagePage : AskPage
    {
        readonly List<string> lines; readonly string advice;
        public MessagePage(string head, string text, List<string> lines, string advice, string folder) : base(head, text, null, null)
        {
            this.lines = lines ?? new List<string>(); this.advice = advice; Rows.Add(new Row(L.S("ok"), null, () => St.Pop())); if (folder != null) Rows.Add(new Row(L.S("m.log"), null, () => St.OpenFolder(folder))); Sel = 0;
        }
        protected override void Build() { base.Build(); Y0 = Rows.Count > 1 ? 470 : 505; }
        protected override void Extra(DrawingContext dc)
        {
            base.Extra(dc); double y = TextEnd + 6;
            foreach (string s in lines.Take(4)) { double z = 22; while (z > 14 && GameFont.Width(s, z) > 1060) z -= 0.5; GameFont.Center(dc, GameFont.Fit(s, z, 1060), 640, y, z, Ink.Orange); y += 29; }
            if (advice != null) GameFont.Block(dc, advice, 640, y + 10, 22, 820, 28, Ink.Grey, 1);
        }
    }

    /// <summary>Something stops the engine files from being put in place: the reason, and another try.</summary>
    sealed class TroublePage : MessagePage
    {
        public TroublePage(string head, string text, string file, string advice, Action again) : base(head, text, file == null ? null : new List<string> { file }, advice, null)
        {
            Rows.Clear(); Rows.Add(new Row(L.S("i.retry"), null, again)); Rows.Add(new Row(L.S("quit"), null, () => St.Quit())); Sel = 0;
        }
        public override Hint[] Hints() { return new[] { new Hint(Btn.UpDown, L.S("h.move"), Nav.None), new Hint(Btn.Ok, L.S("h.ok"), Nav.Ok) }; }
    }

    /// <summary>The installer's only page (Setup.cs).</summary>
    sealed class InstallPage : ListPage
    {
        readonly List<string> places = Setup.Places(); int at; bool icon = true; readonly Dictionary<string, long> need = new Dictionary<string, long>();
        protected override void Build()
        {
            Size = 34; Step = 58; X = 250; VX = 640; Y0 = 262; if (places.Count == 0) places.Add(@"C:\Games\inFamous");
            Rows.Add(new Row(L.S("g.go"), Room, () => St.Install(places[at], icon)));
            Rows.Add(new Row(L.S("g.place"), Room, () => places[at], d => at = (at + d + places.Count) % places.Count));
            Rows.Add(new Row(L.S("g.icon"), () => L.S("g.icon.d"), () => L.S(icon ? "g.icon.y" : "g.icon.n"), d => icon = !icon));
            Rows.Add(new Row(L.S("quit"), null, () => St.Quit()));
        }
        string Room()
        {
            string p = places[at]; long n; if (!need.TryGetValue(p, out n)) need[p] = n = Setup.Need(Cfg.P.Root, p); const double G = 1 << 30;
            Func<double, string> gb = v => { string s = v.ToString("0.0", CultureInfo.InvariantCulture); return L.Lang == "pt" ? s.Replace('.', ',') : s; };
            return L.F("g.room", gb(n / G), gb(Setup.FreeAt(p) / G), Path.GetPathRoot(p).TrimEnd('\\'));
        }
        protected override void Extra(DrawingContext dc) { GameFont.Center(dc, L.S("g.head"), 640, 176, 42, Ink.Black); Ink.Rule(dc, 0, 1180, 196, Ink.Line, 1); }
        public override void On(Nav n) { if (n == Nav.Back) { if (Sel == Rows.Count - 1) St.Quit(); else Select(Rows.Count - 1); } else base.On(n); }
        public override Hint[] Hints() { return new[] { new Hint(Btn.UpDown, L.S("h.move"), Nav.None), Cur != null && Cur.Change != null ? new Hint(Btn.LeftRight, L.S("h.change"), Nav.Right) : new Hint(Btn.Ok, L.S("h.ok"), Nav.Ok) }; }
    }

    /// <summary>"A preparar o jogo...": a line of ink that grows with the work.</summary>
    sealed class PreparePage : Page
    {
        readonly string head, sub; double at; public PreparePage(string head, string sub) { this.head = head; this.sub = sub; }
        public void Set(double v) { at = Math.Max(at, Math.Min(1, v)); InvalidateVisual(); }
        public override void On(Nav n) { }
        public override Hint[] Hints() { return new Hint[0]; }
        protected override void OnRender(DrawingContext dc)
        {
            GameFont.Center(dc, head, 640, 262, 44, Ink.Black); Bar(dc, 300, 680, 338, at);
            GameFont.Center(dc, (int)(at * 100) + "%", 640, 392, 27, Ink.Orange); if (sub != null) GameFont.Center(dc, sub, 640, 440, 22, Ink.Grey);
        }
        public static void Bar(DrawingContext dc, double x, double w, double y, double at)
        {
            dc.DrawRectangle(GameFont.B(Color.FromRgb(200, 200, 200)), null, new Rect(x, y - 1, w, 2));
            // the bar's edges are uneven, always in the same places
            if (at > 0.002)
            {
                var g = new StreamGeometry(); double end = x + w * at; using (var c = g.Open())
                {
                    c.BeginFigure(new Point(x - 5, y), true, true); for (double q = x; q < end; q += 2) c.LineTo(new Point(q, y - 7.5 - 1.3 * Math.Sin(q * 0.043) - 0.7 * Math.Sin(q * 0.19) - 0.35 * Math.Sin(q * 0.71)), true, true);
                    c.LineTo(new Point(end, y - 6), true, true); c.LineTo(new Point(end + 7, y - 1), true, true); c.LineTo(new Point(end + 1, y + 6), true, true);
                    for (double q = x + Math.Floor((end - x) / 2) * 2; q >= x; q -= 2) c.LineTo(new Point(q, y + 7.5 + 1.2 * Math.Sin(q * 0.051 + 1) + 0.8 * Math.Sin(q * 0.23) + 0.35 * Math.Sin(q * 0.83)), true, true);
                }
                g.Freeze(); dc.DrawGeometry(GameFont.B(Color.FromRgb(12, 12, 12)), null, g);
            }
        }
    }
}
