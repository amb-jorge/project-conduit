// The window: a 1280 x 720 stage with the paper, the ink frame, the page on top of them and the black bands' texts, scaled
// as one to any size. Pages draw themselves (Pages.cs); this file has the stage, the input and the start of the game.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using System.Windows.Threading;

namespace Launcher
{
    enum Nav { None, Up, Down, Left, Right, Ok, Back, Prev, Next }

    static class Art
    {
        static readonly Dictionary<string, BitmapSource> cache = new Dictionary<string, BitmapSource>();
        public static BitmapSource Get(string name)
        {
            BitmapSource b; if (cache.TryGetValue(name, out b)) return b;
            using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(name)) b = Load(s);
            return cache[name] = b;
        }
        public static BitmapSource Load(Stream s)
        {
            var i = new BitmapImage(); i.BeginInit(); i.CacheOption = BitmapCacheOption.OnLoad; i.StreamSource = s; i.EndInit(); i.Freeze(); return i;
        }
        public static BitmapSource Load(byte[] b) { try { return b == null ? null : Load(new MemoryStream(b)); } catch { return null; } }
        public static Image Image(string name, double x, double y, double w, double h)
        {
            var i = new Image { Source = Get(name), Width = w, Height = h, Stretch = Stretch.Fill, IsHitTestVisible = false };
            RenderOptions.SetBitmapScalingMode(i, BitmapScalingMode.HighQuality); Canvas.SetLeft(i, x); Canvas.SetTop(i, y); return i;
        }
    }

    static class Ease
    {
        public static readonly IEasingFunction Out = new CubicEase { EasingMode = EasingMode.EaseOut };
        public static DoubleAnimation To(double v, int ms, double? from = null) { return new DoubleAnimation { To = v, From = from, Duration = TimeSpan.FromMilliseconds(ms), EasingFunction = Out }; }
    }

    sealed class Hint { public Btn Icon; public string Text; public Nav Does; public Hint(Btn i, string t, Nav d) { Icon = i; Text = t; Does = d; } }

    /// <summary>Everything the launcher shows, without a window, so that --shot can draw it to a file.</summary>
    sealed class Stage : FrameworkElement
    {
        public const double W = 1280, H = 720;
        TexMaker tex; public TexMaker Tex { get { return tex ?? (tex = new TexMaker(Cfg)); } } public TexMaker TexNow { get { return tex; } }      // TexNow: null if nobody asked yet
        Updates news; public Updates News { get { return news ?? (news = new Updates(Cfg)); } }      // made when first asked for: before that the engine's files may still be packed
        public readonly Config Cfg; public readonly bool Still;       // Still: no motion (--shot)
        public Family Input = Family.Keyboard; public IList<PadState> Pads = new PadState[0]; public PadService Service;
        public Action Quit = () => { }, Play = () => { }, Bench = () => { }, Verify = () => { };
        public Action<string> OpenFolder = d => { }, OpenLink = u => { }; public Action<string, bool> Install = (d, i) => { };

        readonly Canvas root = new Canvas { Width = W, Height = H, ClipToBounds = true };
        readonly Image splat, hero, strokeImg; readonly Image[] bolts = new Image[3]; readonly Rectangle dim, black;
        readonly RectangleGeometry strokeClip = new RectangleGeometry(new Rect(0, 0, 300, 90)); readonly ScaleTransform strokeScale = new ScaleTransform();
        readonly Canvas host = new Canvas { Width = W, Height = H }; readonly Band band;
        readonly List<Page> stack = new List<Page>(); readonly DispatcherTimer flicker; readonly Random rnd = new Random(); int flick;
        double scale = 1;

        public Page Page { get { return stack.Count == 0 ? null : stack[stack.Count - 1]; } }
        int active = -1;
        /// <summary>The controller in use: the last one that had a button pressed.</summary>
        public PadState Pad { get { return Pads.FirstOrDefault(p => p.Id == active) ?? Pads.FirstOrDefault(); } }

        public Stage(Config cfg, bool still)
        {
            Cfg = cfg; Still = still;
            UseLayoutRounding = false; SnapsToDevicePixels = false;
            root.Background = Brushes.Black;
            root.Children.Add(Art.Image("paper.png", 0, 68, 1280, 550));
            root.Children.Add(splat = Art.Image("splat.png", 900, 280, 380, 340));
            root.Children.Add(hero = Art.Image("hero.png", 900, 230, 380, 390));
            for (int i = 0; i < 3; i++) root.Children.Add(bolts[i] = Art.Image("bolt" + i + ".png", 930, 180, 200, 380));
            // the grey veil the game lays over the paper on pages with a lot to read
            root.Children.Add(dim = new Rectangle { Width = W, Height = 540, Fill = GameFont.B(Color.FromRgb(203, 203, 203)), IsHitTestVisible = false }); Canvas.SetTop(dim, 73);
            root.Children.Add(Art.Image("frame.png", 0, 0, 1280, 720));
            strokeImg = Art.Image("stroke.png", 0, 0, 300, 90); strokeImg.Clip = strokeClip; strokeImg.RenderTransform = strokeScale; root.Children.Add(strokeImg);
            root.Children.Add(host);
            root.Children.Add(band = new Band(this));
            root.Children.Add(black = new Rectangle { Width = W, Height = H, Fill = Brushes.Black, Opacity = 0, IsHitTestVisible = false });
            AddVisualChild(root);
            Background(null, 0);
            if (!still) { flicker = new DispatcherTimer(DispatcherPriority.Background) { Interval = TimeSpan.FromSeconds(4) }; flicker.Tick += (s, e) => Flicker(); }
        }

        // ---- layout: the stage is centred and scaled as one; around it there is only black, like the bands
        protected override int VisualChildrenCount { get { return 1; } }
        protected override Visual GetVisualChild(int i) { return root; }
        protected override Size MeasureOverride(Size a) { root.Measure(new Size(W, H)); return new Size(double.IsInfinity(a.Width) ? W : a.Width, double.IsInfinity(a.Height) ? H : a.Height); }
        protected override Size ArrangeOverride(Size f)
        {
            scale = Math.Min(f.Width / W, f.Height / H); if (scale <= 0) scale = 1;
            root.RenderTransform = new ScaleTransform(scale, scale); root.Arrange(new Rect((f.Width - W * scale) / 2, (f.Height - H * scale) / 2, W, H));
            SetDpi(VisualTreeHelper.GetDpi(this).DpiScaleX); return f;
        }
        public void SetDpi(double dpi) { double s = scale * dpi; if (Math.Abs(s - Icons.DeviceScale) > 0.001) { Icons.DeviceScale = s; if (Page != null) Page.InvalidateVisual(); band.InvalidateVisual(); } }
        protected override HitTestResult HitTestCore(PointHitTestParameters p) { return new PointHitTestResult(this, p.HitPoint); }

        // ---- pages
        public void Push(Page p) { if (Page != null) Page.Leave(); stack.Add(p); Shown(1); }
        public void Pop()
        {
            if (stack.Count < 2) { Quit(); return; }
            Page.Leave(); stack.RemoveAt(stack.Count - 1); Shown(-1);
        }
        /// <summary>Forgets every page and starts from this one.</summary>
        public void Start(Page p) { if (Page != null) Page.Leave(); stack.Clear(); stack.Add(p); Shown(1); }
        public void Home() { if (Page != null) Page.Leave(); while (stack.Count > 1) stack.RemoveAt(stack.Count - 1); Shown(-1); }
        void Shown(int dir)
        {
            var p = Page; host.Children.Clear(); p.Attach(this); host.Children.Add(p); p.Enter();
            Background(p, Still ? 0 : 220);
            if (!Still) { p.BeginAnimation(OpacityProperty, Ease.To(1, 180, 0)); var t = new TranslateTransform(); p.RenderTransform = t; t.BeginAnimation(TranslateTransform.XProperty, Ease.To(0, 220, 14 * dir)); }
            Refresh();
        }
        void Background(Page p, int ms)
        {
            Action<UIElement, double> to = (e, v) => { if (ms == 0) e.Opacity = v; else e.BeginAnimation(OpacityProperty, Ease.To(v, ms)); };
            bool h = p != null && p.Hero, d = p != null && p.Veil;
            to(hero, h ? 1 : 0); to(splat, h ? 0 : 1); to(dim, d ? 0.6 : 0); to(bolts[0], h ? 1 : 0); to(bolts[1], 0); to(bolts[2], 0);
            if (flicker != null) { if (h) flicker.Start(); else flicker.Stop(); }
        }
        /// <summary>Redraws the page and the bands (something they show has changed).</summary>
        public void Refresh() { if (Page == null) return; Page.InvalidateVisual(); band.InvalidateVisual(); Page.PlaceStroke(false); }

        // the bolt jumps for a fifth of a second every few seconds; between jumps nothing is redrawn
        void Flicker()
        {
            if (Page == null || !Page.Hero) { flicker.Stop(); return; }
            int[] order = { 1, 0, 2, 0 };
            int on = flick < order.Length ? order[flick] : 0;
            for (int i = 0; i < 3; i++) { bolts[i].BeginAnimation(OpacityProperty, null); bolts[i].Opacity = i == on ? 1 : 0; }
            flick = (flick + 1) % (order.Length + 1);
            flicker.Interval = flick == 0 ? TimeSpan.FromSeconds(3 + 6 * rnd.NextDouble()) : TimeSpan.FromMilliseconds(45 + rnd.Next(50));
        }
        public void MotionOn(bool on) { if (flicker == null) return; if (on && Page != null && Page.Hero) flicker.Start(); else flicker.Stop(); }

        /// <summary>The ink around the selected row. row = null hides it; wipe = draw it in from the left.</summary>
        public void Stroke(Rect? row, double kx, double ky, bool wipe)
        {
            if (row == null) { strokeImg.Visibility = Visibility.Collapsed; return; }
            strokeImg.Visibility = Visibility.Visible; strokeScale.ScaleX = kx; strokeScale.ScaleY = ky;
            Canvas.SetLeft(strokeImg, row.Value.X); Canvas.SetTop(strokeImg, row.Value.Y);
            if (wipe && !Still) strokeClip.BeginAnimation(RectangleGeometry.RectProperty, new RectAnimation(new Rect(0, 0, 40, 90), new Rect(0, 0, 300, 90), TimeSpan.FromMilliseconds(170)) { EasingFunction = Ease.Out });
        }
        public void FadeOut(Action done)
        {
            if (Still) { done(); return; }
            var a = Ease.To(1, 320); a.Completed += (s, e) => done(); black.BeginAnimation(OpacityProperty, a);
        }
        public void FadeIn() { black.BeginAnimation(OpacityProperty, Ease.To(0, 260)); }

        // ---- input
        public void Do(Nav n, Family from) { if (Input != from) { Input = from; band.InvalidateVisual(); if (Page != null) Page.InvalidateVisual(); } if (n != Nav.None && Page != null) Page.On(n); band.InvalidateVisual(); }
        public Point ToStage(Point p) { return new Point((p.X - (ActualWidth - W * scale) / 2) / scale, (p.Y - (ActualHeight - H * scale) / 2) / scale); }
        public bool MouseOver(Point p) { bool b = band.Over(p); return (Page != null && Page.Over(p)) || b; }
        public bool Click(Point p, bool right)
        {
            Nav n = band.At(p); if (n != Nav.None) { if (!right) Do(n, Input); return true; }
            bool r = Page != null && Page.Click(p, right); band.InvalidateVisual(); return r;
        }
        public void PadsChanged(IList<PadState> p)
        {
            var was = Pad; Pads = p; var hit = p.FirstOrDefault(x => x.Buttons != 0); if (hit != null && (Pad == null || Pad.Buttons == 0)) active = hit.Id;
            var now = Pad; bool other = (was == null) != (now == null) || (now != null && (was.Id != now.Id || was.Link != now.Link));
            if (Page != null) Page.PadsMoved(other); if (other) band.InvalidateVisual();
        }
    }

    /// <summary>The texts in the black bands: title, what the selected row means, the buttons.</summary>
    sealed class Band : FrameworkElement
    {
        readonly Stage st; readonly List<KeyValuePair<Rect, Nav>> hot = new List<KeyValuePair<Rect, Nav>>(); int over = -1;
        public Band(Stage s) { st = s; Width = Stage.W; Height = Stage.H; IsHitTestVisible = false; }
        protected override void OnRender(DrawingContext dc)
        {
            var p = st.Page; if (p == null) return;
            GameFont.Center(dc, p.Title, 640, 48.5, 34, Color.FromRgb(72, 72, 72));
            p.DrawBand(dc);
            // buttons, centred on the last line
            const double y = 690, icon = 27, size = 21; hot.Clear(); var h = p.Hints(); double w = 0; const double gap = 34;
            foreach (var x in h) w += Icons.Width(x.Icon, st.Input, icon) + 9 + GameFont.Width(x.Text, size) + gap;
            double at = 640 - (w - gap) / 2; int i = 0;
            foreach (var x in h)
            {
                double iw = Icons.Width(x.Icon, st.Input, icon), tw = GameFont.Width(x.Text, size);
                Icons.Draw(dc, x.Icon, st.Input, at, y, icon);
                GameFont.Draw(dc, x.Text, at + iw + 9, y + size * GameFont.Cap / 200, size, i == over ? Color.FromRgb(230, 230, 230) : Color.FromRgb(128, 128, 128));
                hot.Add(new KeyValuePair<Rect, Nav>(new Rect(at - 8, y - 20, iw + tw + 26, 40), x.Does)); at += iw + 9 + tw + gap; i++;
            }
        }
        public Nav At(Point p) { foreach (var h in hot) if (h.Key.Contains(p)) return h.Value; return Nav.None; }
        public bool Over(Point p)
        {
            int o = hot.FindIndex(h => h.Value != Nav.None && h.Key.Contains(p)); if (o != over) { over = o; InvalidateVisual(); } return o >= 0;
        }
    }

    sealed class MainWindow : Window
    {
        readonly Config cfg; readonly Options opt; readonly Stage st; readonly PadService pads; readonly CaptionButtons cap;
        public int ExitCode; bool full, launching, playOnly; Int32Rect? normal; IntPtr hwnd;

        public MainWindow(Config cfg, Options o, bool prepare, Builder builder)
        {
            this.cfg = cfg; opt = o; Title = "Project Conduit"; Background = Brushes.Black; WindowStyle = WindowStyle.None; ResizeMode = ResizeMode.CanResize; AllowsTransparency = false;
            WindowStartupLocation = WindowStartupLocation.CenterScreen; UseLayoutRounding = false; Focusable = true;
            Icon = BitmapFrame.Create(Imaging.CreateBitmapSourceFromHIcon(System_Icon(), Int32Rect.Empty, BitmapSizeOptions.FromEmptyOptions()));
            System.Windows.Shell.WindowChrome.SetWindowChrome(this, new System.Windows.Shell.WindowChrome { CaptionHeight = 0, ResizeBorderThickness = new Thickness(6), GlassFrameThickness = new Thickness(0), CornerRadius = new CornerRadius(0), UseAeroCaptionButtons = false });
            var area = SystemParameters.WorkArea; double h = Math.Floor(Math.Min(area.Height * 0.88, area.Width * 0.88 * 9 / 16)); Height = h; Width = Math.Floor(h * 16 / 9); MinWidth = 800; MinHeight = 450;

            st = new Stage(cfg, false) { Quit = Close, Play = () => Launch(false), Bench = () => Launch(true), Verify = Verify, OpenFolder = Open, OpenLink = Link, Install = Install };
            cap = new CaptionButtons { HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Top };
            cap.Pressed += i => { if (i == 0) WindowState = WindowState.Minimized; else if (i == 1) ToggleFull(); else Close(); };
            var g = new Grid(); g.Children.Add(st); g.Children.Add(cap); Content = g;

            pads = new PadService(() => cfg.P.SdlDll); st.Service = pads;
            pads.Changed += () => Dispatcher.BeginInvoke(DispatcherPriority.Input, new Action(PadInput));
            if (builder != null)
            {
                Title = "Project Conduit Setup"; if (o.Update != null && builder.Update(o.Update)) st.Push(new WorkPage(builder)); else st.Push(new SetupPage(builder));
                Closing += (s, e) => { if (!builder.Running) return; e.Cancel = true; if (!(st.Page is AskPage)) st.Do(Nav.Back, st.Input); };      // asks first
            }
            else if (o.Setup) st.Push(new InstallPage()); else if (prepare) Prepare(); else st.Push(new MainPage());

            PreviewKeyDown += Key; MouseMove += (s, e) => { var p = st.ToStage(e.GetPosition(st)); if (moved(e.GetPosition(this))) Cursor = st.MouseOver(p) ? Cursors.Hand : Cursors.Arrow; };
            MouseLeftButtonDown += (s, e) =>
            {
                var p = st.ToStage(e.GetPosition(st));
                if (st.Click(p, false)) return;
                if (p.Y < 74 || p.Y > 611) { if (e.ClickCount == 2) ToggleFull(); else if (!full && e.ButtonState == MouseButtonState.Pressed) DragMove(); }
            };
            MouseRightButtonDown += (s, e) => st.Click(st.ToStage(e.GetPosition(st)), true);
            MouseWheel += (s, e) => st.Do(e.Delta > 0 ? Nav.Up : Nav.Down, st.Input);
            DpiChanged += (s, e) => st.SetDpi(e.NewDpi.DpiScaleX);
            Activated += (s, e) => { pads.Pace(16); st.MotionOn(true); if (st.Page != null) st.Page.Focused(); };
            Deactivated += (s, e) => { pads.Pace(250); st.MotionOn(false); held = Nav.None; };
            Loaded += (s, e) => { if (!preparing) pads.Start(); ThreadPool.QueueUserWorkItem(_ => { string x = Host.Gpu; Dispatcher.BeginInvoke(new Action(st.Refresh)); }); };
            string keys = Environment.GetEnvironmentVariable("LAUNCHER_KEYS");      // "Down,Down,Ok": to try the pages with nobody there
            if (!string.IsNullOrEmpty(keys))
            {
                var q = new Queue<string>(keys.Split(',')); var tick = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(500) };
                tick.Tick += (s, e) => { Nav n; if (q.Count == 0) tick.Stop(); else if (Enum.TryParse(q.Dequeue(), true, out n)) st.Do(n, Family.Keyboard); }; Loaded += (s, e) => tick.Start();
            }
            if (o.Keys != null)
            {
                var k = new Queue<string>(o.Keys.Split(',')); var t = new DispatcherTimer { Interval = TimeSpan.FromSeconds(4) };
                t.Tick += (s, e) => { if (k.Count == 0) { t.Stop(); return; } string x = k.Dequeue(); double w; if (double.TryParse(x, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out w)) { t.Interval = TimeSpan.FromSeconds(w); return; } t.Interval = TimeSpan.FromSeconds(0.5); Nav n; if (Enum.TryParse(x, true, out n)) st.Do(n, st.Input); }; Loaded += (s, e) => t.Start();
            }
            Closed += (s, e) => { pads.Stop(); if (st.TexNow != null) st.TexNow.Pause(); };
            SourceInitialized += (s, e) => { hwnd = new WindowInteropHelper(this).Handle; HwndSource.FromHwnd(hwnd).AddHook(Hook); };
        }

        // ---- the engine files inside this exe -> motor\
        bool preparing; int shown = -1;
        void Prepare()
        {
            preparing = true; var page = new PreparePage(L.S("i.title"), L.S("i.sub")); st.Start(page);
            Engine(page, false, n => { preparing = false; if (opt.Play) Launch(opt.Unlimited); else { pads.Start(); st.Start(new MainPage()); } }, (head, text, file, advice) => { ExitCode = 1; st.Start(new TroublePage(head, text, file, advice, Prepare)); });
        }
        /// <summary>The installer: copies everything to a folder of this PC and opens the game's launcher there.</summary>
        void Install(string to, bool icon)
        {
            preparing = true; shown = -1; string root = cfg.P.Root; var page = new PreparePage(L.S("g.title"), L.S("g.sub")); st.Start(page);
            Action<string, string, string, string> failed = (head, text, file, advice) => { preparing = false; st.Start(new TroublePage(head, text, file, advice, () => Install(to, icon))); };
            new Thread(() =>
            {
                try
                {
                    Setup.Run(root, to, icon, true, d => { int p = (int)(d * 200); if (p != shown) { shown = p; Dispatcher.BeginInvoke(new Action(() => page.Set(d))); } });
                    Dispatcher.BeginInvoke(new Action(() => { try { System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(to + @"\ProjectConduit.exe") { WorkingDirectory = to, UseShellExecute = true }); Close(); } catch (Exception e) { failed(L.S("m.start"), e.Message, to, null); } }));
                }
                catch (Exception e) { var t = Trouble.From(e, to); Dispatcher.BeginInvoke(new Action(() => { if (t != null) failed(t.Head, t.Message, t.File, t.Advice); else failed(L.S("g.failed"), e.Message, to, null); })); }
            }) { IsBackground = true, Name = "install" }.Start();
        }
        /// <summary>Extras: reads every file of motor\ and repairs what is not as it should be.</summary>
        void Verify()
        {
            var page = new PreparePage(L.S("i.verify"), null); st.Push(page); preparing = true;
            Engine(page, true, n => { preparing = false; st.Pop(); var x = st.Page as ExtrasPage; if (x != null) x.Tell(n == 0 ? L.S("i.fine") : L.F("i.fixed", n)); }, (head, text, file, advice) => { preparing = false; st.Pop(); st.Push(new MessagePage(head, text, new List<string> { file }, advice, null)); });
        }
        void Engine(PreparePage page, bool deep, Action<int> done, Action<string, string, string, string> failed)
        {
            shown = -1; string root = cfg.P.Root;
            new Thread(() =>
            {
                try
                {
                    var m = Motor.Open(root); if (m == null) throw new Trouble("i.damaged", root, null);
                    int n = m.Install(d => { int p = (int)(d * 200); if (p != shown) { shown = p; Dispatcher.BeginInvoke(new Action(() => page.Set(d))); } }, deep); Dispatcher.BeginInvoke(new Action(() => done(n)));
                }
                catch (Exception e) { var t = Trouble.From(e, root); Dispatcher.BeginInvoke(new Action(() => { if (t != null) failed(t.Head, t.Message, t.File, t.Advice); else failed(L.S("m.start"), e.Message, root, null); })); }
            }) { IsBackground = true, Name = "motor" }.Start();
        }

        Point? lastMouse; bool moved(Point p) { bool m = lastMouse != null && (p - lastMouse.Value).Length > 1; lastMouse = p; return m; }      // a page change, or the window opening, under a resting mouse is not a move

        [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern IntPtr ExtractIcon(IntPtr h, string f, int i);
        static IntPtr System_Icon() { return ExtractIcon(IntPtr.Zero, Assembly.GetExecutingAssembly().Location, 0); }

        // keeps 16:9 while a border is dragged
        IntPtr Hook(IntPtr h, int msg, IntPtr w, IntPtr l, ref bool handled)
        {
            if (msg == 0x214 && !full)
            {
                var r = (Native.RECT)Marshal.PtrToStructure(l, typeof(Native.RECT)); int side = w.ToInt32(), ww = r.R - r.L, hh = r.B - r.T;
                if (side == 3 || side == 6) { ww = hh * 16 / 9; r.R = r.L + ww; }
                else { hh = ww * 9 / 16; if (side == 4 || side == 5) r.T = r.B - hh; else r.B = r.T + hh; }
                Marshal.StructureToPtr(r, l, false); handled = true; return new IntPtr(1);
            }
            return IntPtr.Zero;
        }
        void ToggleFull()
        {
            var mi = new Native.MONITORINFO(); mi.cb = Marshal.SizeOf(typeof(Native.MONITORINFO)); Native.GetMonitorInfo(Native.MonitorFromWindow(hwnd, 2), ref mi);
            full = !full; var m = mi.Monitor;
            if (full) { double k = VisualTreeHelper.GetDpi(this).DpiScaleX; var tl = PointToScreen(new Point(0, 0)); normal = new Int32Rect((int)tl.X, (int)tl.Y, (int)(ActualWidth * k), (int)(ActualHeight * k)); ResizeMode = ResizeMode.NoResize; Native.SetWindowPos(hwnd, IntPtr.Zero, m.L, m.T, m.R - m.L, m.B - m.T, 0x20); }
            else if (normal != null) { ResizeMode = ResizeMode.CanResize; var n = normal.Value; Native.SetWindowPos(hwnd, IntPtr.Zero, n.X, n.Y, n.Width, n.Height, 0x20); }
        }

        void Key(object s, KeyEventArgs e)
        {
            if (launching) return;
            var k = e.Key == System.Windows.Input.Key.System ? e.SystemKey : e.Key; Nav n = Nav.None;
            switch (k)
            {
                case System.Windows.Input.Key.Up: case System.Windows.Input.Key.W: n = Nav.Up; break;
                case System.Windows.Input.Key.Down: case System.Windows.Input.Key.S: n = Nav.Down; break;
                case System.Windows.Input.Key.Left: case System.Windows.Input.Key.A: n = Nav.Left; break;
                case System.Windows.Input.Key.Right: case System.Windows.Input.Key.D: n = Nav.Right; break;
                case System.Windows.Input.Key.Enter: case System.Windows.Input.Key.Space: n = Nav.Ok; break;
                case System.Windows.Input.Key.Escape: case System.Windows.Input.Key.Back: n = Nav.Back; break;
                case System.Windows.Input.Key.Q: case System.Windows.Input.Key.PageUp: n = Nav.Prev; break;
                case System.Windows.Input.Key.E: case System.Windows.Input.Key.PageDown: case System.Windows.Input.Key.Tab: n = Nav.Next; break;
                case System.Windows.Input.Key.F11: if (!e.IsRepeat) ToggleFull(); e.Handled = true; return;
                default: return;
            }
            e.Handled = true;
            if (e.IsRepeat && (n == Nav.Ok || n == Nav.Back)) return;
            st.Do(n, Family.Keyboard);
        }

        // ---- controller: buttons act when pressed; directions repeat while held
        PB before; int beforeId = -1; Nav held; long heldAt; DispatcherTimer rep;
        void PadInput()
        {
            var l = pads.Pads; st.PadsChanged(l);
            if (l.Count == 0) { held = Nav.None; beforeId = -1; return; }
            var p = st.Pad;                                                                                       // any controller works the menus
            PB b = p.Buttons; float T = held != Nav.None ? 0.42f : 0.55f; bool sx = Math.Abs(p.LX) > Math.Abs(p.LY);
            if (p.LY < -T && !sx) b |= PB.Up; if (p.LY > T && !sx) b |= PB.Down; if (p.LX < -T && sx) b |= PB.Left; if (p.LX > T && sx) b |= PB.Right;
            if (p.Id != beforeId) { beforeId = p.Id; before = b; }                                                 // held while it was plugged in: not a press
            PB down = b & ~before; before = b;
            if (launching || !IsActive) { held = Nav.None; return; }
            if (st.Page != null && st.Page.TakesPad(p)) { held = Nav.None; if (down != 0) st.Do(Nav.None, p.Family); return; }
            Action<PB, Nav> press = (x, n) => { if ((down & x) != 0) st.Do(n, p.Family); };
            press(PB.Cross, Nav.Ok); if (launching) return; press(PB.Circle, Nav.Back); press(PB.L1, Nav.Prev); press(PB.R1, Nav.Next);
            if ((down & (PB.Start)) != 0) st.Do(Nav.Ok, p.Family);
            Nav d = (b & PB.Up) != 0 ? Nav.Up : (b & PB.Down) != 0 ? Nav.Down : (b & PB.Left) != 0 ? Nav.Left : (b & PB.Right) != 0 ? Nav.Right : Nav.None;
            if (d != held)
            {
                held = d; if (d == Nav.None) return;
                heldAt = Environment.TickCount + 380; st.Do(d, p.Family);
                if (rep == null) { rep = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(30) }; rep.Tick += Repeat; }
                rep.Start();
            }
        }
        void Repeat(object s, EventArgs e)
        {
            if (held == Nav.None || !IsActive) { rep.Stop(); return; }
            if (Environment.TickCount - heldAt >= 0) { heldAt = Environment.TickCount + 105; st.Do(held, st.Input); }
        }

        /// <summary>A page of the lists inside this exe, in the player's own browser.</summary>
        static void Link(string url) { if (url != null && url.StartsWith("https://")) try { System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(url) { UseShellExecute = true }); } catch { } }
        void Open(string dir) { try { Directory.CreateDirectory(dir); System.Diagnostics.Process.Start("explorer.exe", "\"" + dir + "\""); } catch { } }

        // ---- the game
        public void PlayAtOnce() { playOnly = true; new WindowInteropHelper(this).EnsureHandle(); if (preparing) Show(); else Launch(opt.Unlimited); }

        void Launch(bool bench)
        {
            if (launching) return;
            var missing = cfg.P.Missing();
            if (missing.Count > 0) { Fail(new MessagePage(L.S("m.missing"), L.S("m.missing.d"), missing, L.S("m.missing.e"), null)); return; }
            if (Game.AlreadyRunning(cfg.P)) { Fail(new MessagePage(L.S("m.running"), L.S("m.running.d"), null, null, null)); return; }
            launching = true;
            Action go = () => Start(bench); if (playOnly) go(); else st.FadeOut(go);
        }
        void Fail(Page p) { launching = false; ExitCode = opt.Play ? 1 : 0; if (!IsVisible) { Show(); Activate(); } st.FadeIn(); st.Home(); st.Push(p); }

        void Start(bool bench)
        {
            pads.Pause(); Session s; if (st.TexNow != null) st.TexNow.Hold();      // the game has the graphics card for itself
            try
            {
                var o = new Options { Unlimited = bench, Test = bench, Extra = opt.Extra };
                if (playOnly) { o.Resolution = opt.Resolution; o.Fps = opt.Fps; o.Windowed = opt.Windowed; }
                s = Game.Start(cfg, o);
            }
            catch (Exception e)
            {
                pads.Resume(); var t = Trouble.From(e, cfg.P.Root); Fail(t != null ? new MessagePage(t.Head, t.Message, new List<string> { t.File }, t.Advice, null) : new MessagePage(L.S("m.start"), e.Message, new List<string> { cfg.P.Exe }, null, null)); return;
            }
            Hide();
            ThreadPool.QueueUserWorkItem(_ => { s.Code = s.Child.Wait(); s.Length = DateTime.Now - s.Start; Dispatcher.BeginInvoke(new Action(() => Ended(s))); });
        }

        void Ended(Session s)
        {
            launching = false; cfg.Reload(); if (st.TexNow != null) st.TexNow.Resume();
            double t; double.TryParse(cfg.Note("PLAY_SECONDS"), out t); cfg.Note("PLAY_SECONDS", ((long)(t + s.Length.TotalSeconds)).ToString());
            Result r = null;
            if (s.Unlimited && (r = Result.Read(s.Err)) != null) { r.When = s.Start; r.Height = s.Height; r.Cpu = Host.Cpu; r.Gpu = Host.GpuShort; Result.Add(cfg.P.History, r); if (r.Test > 0) Share.Keep(cfg, r); }
            if (s.Code != 0)
            {
                string code = s.Code < 1000 ? s.Code.ToString() : "0x" + s.Code.ToString("X8"), len = s.Length.TotalSeconds < 90 ? L.F("sec", (int)s.Length.TotalSeconds) : L.F("min", (int)Math.Round(s.Length.TotalMinutes));
                pads.Resume(); playOnly = false;
                Fail(new MessagePage(L.S("m.crash"), L.F("m.crash.d", code, len), new List<string> { s.Err }, L.S("m.crash.e"), cfg.P.Logs)); return;
            }
            if (playOnly) { Close(); return; }
            pads.Resume(); Show(); Activate(); st.FadeIn();
            var b = st.Page as BenchPage; if (b != null) b.Finished(r); else st.Refresh();
        }
    }

    /// <summary>Minimise, full screen and close, drawn thin in the corner of the top band.</summary>
    sealed class CaptionButtons : FrameworkElement
    {
        public event Action<int> Pressed; int over = -1; const double B = 44;
        public CaptionButtons() { Width = B * 3; Height = 34; }
        protected override void OnRender(DrawingContext dc)
        {
            dc.DrawRectangle(Brushes.Transparent, null, new Rect(0, 0, Width, Height));
            for (int i = 0; i < 3; i++)
            {
                if (i == over) dc.DrawRectangle(GameFont.B(i == 2 ? Color.FromRgb(150, 0, 0) : Color.FromRgb(40, 40, 40)), null, new Rect(i * B, 0, B, Height));
                var p = new Pen(GameFont.B(i == over ? Colors.White : Color.FromRgb(92, 92, 92)), 1.3); double x = i * B + B / 2, y = Height / 2;
                if (i == 0) dc.DrawLine(p, new Point(x - 5.5, y + 4), new Point(x + 5.5, y + 4));
                else if (i == 1) dc.DrawRectangle(null, p, new Rect(x - 5.5, y - 5, 11, 10));
                else { dc.DrawLine(p, new Point(x - 5, y - 5), new Point(x + 5, y + 5)); dc.DrawLine(p, new Point(x - 5, y + 5), new Point(x + 5, y - 5)); }
            }
        }
        protected override void OnMouseMove(MouseEventArgs e) { int o = (int)(e.GetPosition(this).X / B); if (o != over) { over = o; InvalidateVisual(); } Cursor = Cursors.Arrow; e.Handled = true; }
        protected override void OnMouseLeave(MouseEventArgs e) { over = -1; InvalidateVisual(); }
        protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e) { e.Handled = true; if (Pressed != null) Pressed(Math.Max(0, Math.Min(2, (int)(e.GetPosition(this).X / B)))); }
    }

    static class Shot
    {
        /// <summary>--shot page file.png [w h]: draws a page to a picture, without a window.</summary>
        public static int Run(Config cfg, Options o, Builder b0)
        {
            var st = new Stage(cfg, true);
            var demo = Demo(o.PadDemo); if (demo != null) { st.Pads = new[] { demo }; st.Input = demo.Family; }
            st.Push(new MainPage());
            Page p = Installing(o.ShotPage, b0) ?? Named(o.ShotPage, st); if (p == null) { File.WriteAllText(o.ShotFile + ".txt", "unknown page " + o.ShotPage); return 2; }
            if (!(p is MainPage)) st.Push(p);
            int sel; string[] f = o.ShotPage.Split(':'); if (f.Length > 1 && int.TryParse(f[1], out sel)) for (int i = 0; i < sel; i++) st.Page.On(Nav.Down);
            st.Measure(new Size(o.ShotW, o.ShotH)); st.Arrange(new Rect(0, 0, o.ShotW, o.ShotH)); st.UpdateLayout(); st.Refresh(); st.UpdateLayout();
            var b = new RenderTargetBitmap(o.ShotW, o.ShotH, 96, 96, PixelFormats.Pbgra32); b.Render(st);
            var e = new PngBitmapEncoder(); e.Frames.Add(BitmapFrame.Create(new FormatConvertedBitmap(b, PixelFormats.Bgr24, null, 0)));
            using (var s = File.Create(o.ShotFile)) e.Save(s);
            return 0;
        }
        /// <summary>The installer's pages in made-up states.</summary>
        static Page Installing(string n, Builder b)
        {
            if (b == null) return null; b.Game = @"D:\Dumps\inFamous.iso"; b.To = @"D:\Games\Project Conduit"; b.GameState = "iso";
            switch (n.Split(':')[0])
            {
                case "setup": return new SetupPage(b);
                case "setup-game": b.GameState = n.Contains(":") ? n.Split(':')[1] : "iso"; return new SetupPage(b, 1);
                case "setup-how": return new GamePage(b);
                case "setup-parts": return new ChoosePage(b);
                case "setup-terms": return TermsPage.Demo(b);
                case "setup-tools": b.Missing = new List<string> { "git", "python", "cpp" }; return new ToolsPage(b);
                case "setup-work": foreach (string s in new[] { "check", "tools", "game", "upstream", "components", "python", "code", "patches", "art" }) b.Finished.Add(s); b.Step = 9; b.Inside = 0.41; b.Line = L.F("b.file", 393, 958); return new WorkPage(b) { Demo = true };
                case "setup-ready": return new ReadyPage(b);
                case "setup-broken": return new BrokenPage(b, L.F("b.code", 1));
                default: return null;
            }
        }
        static Page Named(string n, Stage st)
        {
            var c = st.Cfg;
            switch (n.Split(':')[0])
            {
                case "main": return st.Page;
                case "definicoes": return new SettingsPage();
                case "ecra": return new OptionsPage(OptionsPage.Display);
                case "imagem": return new OptionsPage(OptionsPage.Picture);
                case "escala": return new OptionsPage(OptionsPage.Upscaling);
                case "qualidade": return new OptionsPage(OptionsPage.Detail);
                case "teclas": return new OptionsPage(OptionsPage.Keys);
                case "jogo": return new OptionsPage(OptionsPage.Game);
                case "avancado": return new OptionsPage(OptionsPage.Advanced);
                case "comando": return new PadPage();
                case "gravacoes": return new SavesPage();
                case "repor": return new CopiesPage();
                case "componentes": return new PartsPage();
                case "descarregar": foreach (var x in c.Parts.All) c.Parts.Look(x); { var p = c.Parts.Find("xess"); p.State = PartState.Busy; p.Done = 0.43; p = c.Parts.Find("mfg"); p.State = PartState.Missing; p.Error = L.S("k.net"); return new PartsPage(); }
                case "componente": { var p = c.Parts.Find(n.Split(':').Length > 2 ? n.Split(':')[2] : "dlss"); c.Parts.Look(p); return new PartPage(p, c.Parts.Lacking(p), x => { }, p.State == PartState.Fine ? () => { } : (Action)null); }
                case "extras": return new ExtrasPage();
                case "atualizar": st.News.Demo(n.Contains(":") ? n.Split(':')[1] : "found"); return new UpdatePage();
                case "trofeus": return new TrophyPage();
                case "teste": return new BenchPage();
                case "texturas": return new TexPage();
                case "texturas-a-fazer": st.Tex.Pose(MakeState.Working, 0.342, 1240, 5021, 3420, L.S("tx.s.work")); return new TexPage();
                case "texturas-pausa": st.Tex.Pose(MakeState.Paused, 0.342, 1240, 5021, -1, ""); return new TexPage();
                case "texturas-erro": st.Tex.Pose(MakeState.Failed, 0.342, 1240, 5021, -1, "", L.F("tx.card", "vkQueueSubmit failed -4")); return new TexPage();
                case "texturas-prontas": st.Tex.Pose(MakeState.Done, 1, 5021, 5021, 0, ""); return new TexPage();
                case "enviar": Share.Keep(c, new Result { Height = 1440, Avg = 151.3, Low = 104.8, Test = 1, GpuShare = 12, Seconds = 80, SceneAvg = new[] { 189.6, 222.6, 184.1, 178.5, 176.5 }, SceneLow = new[] { 93.0, 101.7, 81.6, 86.8, 72.3 } }); return new SharePage();
                case "erro": return new MessagePage(L.S("m.crash"), L.F("m.crash.d", "0xC0000005", L.F("min", 12)), new List<string> { c.P.Logs + "\\jogo_20261224_101500.err.txt" }, L.S("m.crash.e"), c.P.Logs);
                case "falta": return new MessagePage(L.S("m.missing"), L.S("m.missing.d"), new List<string> { c.P.Exe, c.P.Eboot }, L.S("m.missing.e"), null);
                case "preparar": { var w = new PreparePage(L.S("i.title"), L.S("i.sub")); w.Set(0.42); return w; }
                case "instalar": return new InstallPage();
                case "problema": { var t = Trouble.From(new UnauthorizedAccessException(), @"C:\Program Files\inFamous"); return new TroublePage(t.Head, t.Message, t.File, t.Advice, () => { }); }
                case "confirmar": return new AskPage(L.S("s.ask"), L.F("s.ask.d", "24/12/2026 11:03"), L.S("s.yes"), () => { });
                default: return null;
            }
        }
        static PadState Demo(string kind)
        {
            if (string.IsNullOrEmpty(kind)) return null;
            var k = kind.StartsWith("xbox360") ? PadKind.Xbox360 : kind.StartsWith("xbox") ? PadKind.Xbox : kind.StartsWith("ps5") ? PadKind.PS5 : kind.StartsWith("switch") ? PadKind.Switch : PadKind.PS4; bool xb = k == PadKind.Xbox || k == PadKind.Xbox360;
            var p = new PadState { Id = xb ? 0 : 9, Kind = k, Wireless = true, HasLed = k == PadKind.PS4 || k == PadKind.PS5 };
            if (xb) p.Level = 2; else { p.Battery = 80; p.HasMotion = true; p.AX = 0; p.AY = 0.93f; p.AZ = 0.3f; }
            if (kind.EndsWith("-idle")) return p;
            p.LX = 0.6f; p.LY = -0.5f; p.RX = -0.2f; p.RY = 0.7f; p.L2 = 0.6f; p.R2 = 0.25f; p.Buttons = PB.L2 | PB.R2 | PB.Cross | PB.Triangle | PB.Left | PB.R1 | PB.Start | PB.R3; if (!xb) p.AX = -0.17f; if (p.HasLed) { p.Buttons |= PB.Touch; p.TouchDown = true; p.TouchX = 0.7f; p.TouchY = 0.4f; }
            return p;
        }
    }
}
