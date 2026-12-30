// Project-Conduit-Setup.exe: this same program with the project's own files inside (make_setup.ps1) instead of the engine. It asks for the
// player's copy of the game, a folder and the components, looks for the tools that are needed, and then runs setup.ps1, which does all the
// work and says how it goes in lines that begin with "@".
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Threading;

namespace Launcher
{
    sealed class Builder
    {
        public static readonly string[] Steps = { "check", "tools", "game", "upstream", "components", "python", "code", "patches", "art", "build", "launcher" };
        static readonly double[] Weight = { 1, 5, 6, 3, 6, 5, 12, 2, 3, 64, 4 };
        readonly Motor motor; readonly string temp; public readonly Parts Parts;
        public string Game = "", To; public readonly HashSet<string> Chosen = new HashSet<string>(); public bool Desktop = true;

        // what the check found
        public volatile bool Checking; public string GameState = ""; public List<string> Missing = new List<string>(); bool again;
        /// <summary>What to do with tools that this PC lacks: "temp" = only for this time, "keep" = they stay in tools\, "" = as chosen the last time. NoChoice: setup.ps1 has stopped to ask for it.</summary>
        public string Tools = ""; public volatile bool NoChoice;
        // the work
        public volatile bool Running; public int Step = -1; public readonly HashSet<string> Finished = new HashSet<string>(); public string Line = ""; public double Inside; public DateTime Since;
        Process child; bool stopped; string buildLog; int marks;
        public event Action Changed = () => { };

        public Builder(Motor m)
        {
            motor = m; temp = Path.Combine(Path.GetTempPath(), "inFamous_setup"); Directory.CreateDirectory(temp); Parts = new Parts(temp);
            foreach (var p in Parts.All) if (Parts.Fits(p) && p.For != "nvidia-optional") Chosen.Add(p.Id);
            var places = Setup.Places().Select(x => Path.GetPathRoot(x) + @"Games\Project Conduit").ToList(); To = places.FirstOrDefault(x => File.Exists(x + @"\setup.ps1")) ?? places.FirstOrDefault(x => Setup.FreeAt(x) > 8L << 30) ?? places.FirstOrDefault() ?? @"C:\Games\Project Conduit";
            string here = Path.GetDirectoryName(Setup.Self); var seen = new List<string> { here }; seen.AddRange(Setup.Places().SelectMany(x => new[] { Path.GetPathRoot(x) + @"Games\inFamous PC", Path.GetPathRoot(x) + @"Games\inFamous", Path.GetPathRoot(x) + "inFamous" }));
            Game = seen.FirstOrDefault(HasGame) ?? "";
            string test = Environment.GetEnvironmentVariable("LAUNCHER_SETUP");      // "game|folder|dlss,xess": to try the window without choosing folders; it makes no shortcuts
            if (!string.IsNullOrEmpty(test)) { var t = test.Split('|'); Game = t[0]; To = t[1]; Chosen.Clear(); foreach (string p in t[2].Split(',')) if (Parts.Find(p) != null) Chosen.Add(p); quiet = true; }
        }
        /// <summary>The disc as an .iso: setup.ps1 takes the files out of it, into disc\ of the chosen folder.</summary>
        public bool Image { get { return Game.EndsWith(".iso", StringComparison.OrdinalIgnoreCase); } }
        /// <summary>Right as it is, or setup.ps1 can make it so (src\dump.ps1).</summary>
        public bool Usable { get { return GameState == "ok" || GameState == "iso" || GameState == "bin"; } }
        /// <summary>PS3_GAME in the folder itself or one below.</summary>
        static bool HasGame(string d)
        {
            try { return Directory.Exists(d) && (Directory.Exists(d + @"\PS3_GAME\USRDIR") || Directory.GetDirectories(d).Any(x => Directory.Exists(x + @"\PS3_GAME\USRDIR"))); } catch (Exception) { return false; }
        }
        /// <summary>No window: --install <game> <folder> [components] [temp|keep]. Everything goes to work\setup\setup.log there; no shortcuts.</summary>
        public int Quiet(string game, string to, string parts, string tools)
        {
            Game = game; To = to; Tools = tools; if (parts != "") { Chosen.Clear(); foreach (string p in parts.Split(',')) if (Parts.Find(p) != null) Chosen.Add(p); } quiet = true; string why = "?"; var e = new ManualResetEvent(false);
            Run(w => { why = w; e.Set(); }); e.WaitOne(); try { File.AppendAllText(To + @"\work\setup\setup.log", why == null ? "installer: ready\r\n" : "installer: " + why + "\r\n"); } catch (Exception) { } return why == null ? 0 : 1;
        }
        bool quiet;
        // ---- a new version over an old one (Updates.cs)
        public bool Updating; string home;
        /// <summary>The folder it was built in ("-": not known, the player chooses), the game, the components, the folder of the ProjectConduit.exe to replace.</summary>
        public bool Update(string[] a)
        {
            Updating = true; Desktop = false; bool known = a[0] != "-" && File.Exists(a[0] + @"\setup.ps1"); if (known) To = a[0]; if (HasGame(a[1])) Game = a[1]; home = Directory.Exists(a[3]) ? a[3].TrimEnd('\\') : null;
            Chosen.Clear(); foreach (string p in a[2].Split(',')) if (Parts.Find(p) != null) Chosen.Add(p); return known && Game != "";
        }
        public string Home { get { return home ?? To + @"\dist"; } }
        const string Exe = @"\ProjectConduit.exe", Before = @"\ProjectConduit.before.exe";
        /// <summary>The old program is kept beside the new one: the Updates page can put it back.</summary>
        void Keep() { if (File.Exists(Home + Exe)) File.Copy(Home + Exe, Home + Before + ".tmp", true); }
        void Replace()
        {
            string made = To + @"\dist" + Exe, at = Home + Exe, tmp = Home + Before + ".tmp";
            if (!string.Equals(made, at, StringComparison.OrdinalIgnoreCase))
            {
                File.Copy(made, at + ".new", true); if (File.Exists(at)) { string old = at + ".old"; try { File.Delete(old); } catch (Exception) { old = at + "." + DateTime.Now.Ticks + ".old"; } File.Move(at, old); try { File.Delete(old); } catch (Exception) { } } File.Move(at + ".new", at);      // one that runs can be renamed, not deleted
            }
            if (File.Exists(tmp)) { File.Delete(Home + Before); File.Move(tmp, Home + Before); }
        }
        /// <summary>A copy that is a git clone gets the new files by git, so that it stays a clean one; if that does not work they are written over it all the same.</summary>
        void Pull()
        {
            if (!Directory.Exists(To + @"\.git")) return;
            try { var i = new ProcessStartInfo("git", "-C " + Q(To) + " pull --ff-only --quiet") { UseShellExecute = false, CreateNoWindow = true }; i.EnvironmentVariables["Path"] = NewPath(); i.EnvironmentVariables["GIT_TERMINAL_PROMPT"] = "0"; using (var p = Process.Start(i)) { Leash.Hold(p); if (!p.WaitForExit(120000)) p.Kill(); } } catch (Exception) { }
        }
        public string Components { get { string s = string.Join(",", Parts.All.Where(p => Chosen.Contains(p.Id)).Select(p => p.Id)); return s == "" ? "none" : s; } }
        /// <summary>Why the chosen folder cannot be used, or null.</summary>
        public string Folder()
        {
            if (To.Any(c => c > 126)) return L.S("b.to.ascii"); if (To.Length > 90) return L.S("b.to.long");
            string win = Environment.GetFolderPath(Environment.SpecialFolder.Windows); foreach (string s in new[] { win, Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) }) if (To.StartsWith(s + "\\", StringComparison.OrdinalIgnoreCase)) return L.S("b.to.admin");
            long free = Setup.FreeAt(To), need = (Missing.Count > 0 ? 6L : 5L) << 30; if (Image && !File.Exists(To + @"\disc\made-by-setup.txt")) try { need += new FileInfo(Game).Length; } catch (Exception) { }      // that file: taken out already, or partly; then setup.ps1 looks
            return free < need ? L.F("b.to.room", (free / 1073741824.0).ToString("0.0", L.Culture), Path.GetPathRoot(To).TrimEnd('\\'), Math.Ceiling(need / 1073741824.0)) : null;
        }
        /// <summary>A folder the player picked: used as it is when empty or already ours, else a new one inside it.</summary>
        public void Pick(string d)
        {
            d = d.TrimEnd('\\'); bool ours = File.Exists(d + @"\setup.ps1") && File.Exists(d + @"\THIRD-PARTY.md"), empty = d.Length > 2 && (!Directory.Exists(d) || !Directory.EnumerateFileSystemEntries(d).Any());
            To = ours || empty ? d : d + @"\Project Conduit";
        }

        // ---- running setup.ps1
        static string Q(string s) { return "\"" + (s.EndsWith("\\") ? s + "\\" : s) + "\""; }
        /// <summary>The PATH as Windows has it now: tools installed a moment ago are not in ours.</summary>
        internal static string NewPath()
        {
            var l = new List<string>(); foreach (string p in new[] { Environment.GetEnvironmentVariable("Path", EnvironmentVariableTarget.Machine), Environment.GetEnvironmentVariable("Path", EnvironmentVariableTarget.User), Environment.GetEnvironmentVariable("Path") })
                if (p != null) foreach (string x in Environment.ExpandEnvironmentVariables(p).Split(';')) if (x.Trim() != "" && !l.Contains(x, StringComparer.OrdinalIgnoreCase)) l.Add(x);
            return string.Join(";", l);
        }
        Process Start(string script, string args, Action<string> line)
        {
            var i = new ProcessStartInfo(Environment.SystemDirectory + @"\WindowsPowerShell\v1.0\powershell.exe", "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File " + Q(script) + " " + args)
            { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true, StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8, WorkingDirectory = Path.GetDirectoryName(script) };
            i.EnvironmentVariables["INF_SETUP_UI"] = "1"; i.EnvironmentVariables["Path"] = NewPath(); i.EnvironmentVariables.Remove("PSModulePath");
            var p = new Process { StartInfo = i }; DataReceivedEventHandler h = (s, e) => { if (!string.IsNullOrWhiteSpace(e.Data)) lock (this) line(e.Data.TrimEnd()); };
            p.OutputDataReceived += h; p.ErrorDataReceived += h; p.Start(); Leash.Hold(p); p.StandardInput.Close(); p.BeginOutputReadLine(); p.BeginErrorReadLine(); return p;
        }

        /// <summary>Looks for the tools and at the game, in the background.</summary>
        public void Check()
        {
            if (Running) return; lock (this) { if (Checking) { again = true; return; } Checking = true; again = false; } Changed();
            new Thread(() =>
            {
                var miss = new List<string>(); string game = Game == "" ? "" : "none";
                try
                {
                    string s = temp + @"\setup.ps1"; Directory.CreateDirectory(temp + @"\src"); foreach (string f in new[] { "setup.ps1", @"src\tools.ps1", @"src\tools.txt", @"src\dump.ps1", @"src\disc.cs" }) File.WriteAllBytes(temp + "\\" + f, motor.Peek(f));
                    using (var p = Start(s, "-Check -At " + Q(To) + (Game == "" ? "" : " -Game " + Q(Game)), l => { if (l.StartsWith("@miss ")) miss.Add(l.Substring(6)); else if (l.StartsWith("@game ")) game = l.Substring(6);; })) p.WaitForExit();
                }
                catch (Exception e) { Line = e.Message; }
                Missing = miss; GameState = game; Checking = false; Changed(); if (again) Check();
            }) { IsBackground = true, Name = "check" }.Start();
        }

        /// <summary>Everything, from copying the project's files to the finished game. done(null) = it worked, else the reason.</summary>
        public void Run(Action<string> done)
        {
            Running = true; stopped = NoChoice = false; Step = 0; Inside = 0; Finished.Clear(); Since = DateTime.Now; buildLog = To + @"\work\setup\build.log"; Line = "";
            new Thread(() =>
            {
                string why = null; var fail = new List<string>(); SetThreadExecutionState(0x80000003); var tick = new Timer(_ => Peek(), null, 1000, 1000);
                try
                {
                    if (Updating) { Keep(); Pull(); } motor.Extract(To); Directory.CreateDirectory(To + @"\work\setup"); try { if (File.Exists(buildLog)) File.Delete(buildLog); } catch (Exception) { }
                    using (var log = new StreamWriter(To + @"\work\setup\setup.log", false, new UTF8Encoding(false)) { AutoFlush = true })
                        using (child = Start(To + @"\setup.ps1", "-Game " + Q(Game) + " -Components " + Components + (Tools == "" ? "" : " -Tools " + Tools), l => { log.WriteLine(l); Hear(l, fail); }))
                        { child.WaitForExit(); if (child.ExitCode != 0) why = fail.Count > 0 ? string.Join(" ", fail) : L.F("b.code", child.ExitCode); }
                    if (stopped) why = ""; else if (why == null && !File.Exists(To + @"\dist\ProjectConduit.exe")) why = L.F("b.code", 0);
                    if (why == null) { After(); if (Updating) Replace(); }
                }
                catch (Exception e) { var t = Trouble.From(e, To); why = t != null ? t.Head + ". " + t.Advice : e.Message; }
                finally { tick.Dispose(); SetThreadExecutionState(0x80000000); Running = false; child = null; }
                done(why);
            }) { IsBackground = true, Name = "setup" }.Start();
        }
        void After()
        {
            if (L.Lang != "en" && !File.Exists(To + @"\dist\cache\launcher.ini")) { Directory.CreateDirectory(To + @"\dist\cache"); File.WriteAllText(To + @"\dist\cache\launcher.ini", "LAUNCHER_LANG=" + L.Lang + "\r\n"); }
            if (quiet || Updating) return;
            Setup.Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.Programs), To + @"\dist"); if (Desktop) Setup.Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), To + @"\dist");
        }
        void Hear(string l, List<string> fail)
        {
            if (l.StartsWith("@step ")) { int i = Array.IndexOf(Steps, l.Substring(6)); if (i >= 0) { for (int k = Step; k >= 0 && k < i; k++) Finished.Add(Steps[k]); Step = i; Inside = 0; marks = 0; } }
            else if (l.StartsWith("@done ")) Finished.Add(l.Substring(6)); else if (l.StartsWith("@fail ")) fail.Add(l.Substring(6)); else if (l == "@choose tools") NoChoice = true; else if (l.StartsWith("@miss ")) { if (!Missing.Contains(l.Substring(6))) Missing.Add(l.Substring(6)); } else if (l.StartsWith("@part ")) { double v; if (double.TryParse(l.Substring(6), NumberStyles.Float, CultureInfo.InvariantCulture, out v)) Inside = Math.Min(0.98, v); }
            else if (l.StartsWith("@")) return;
            else { Line = l.Trim(); if (Step >= 0 && Steps[Step] == "code" && l.StartsWith("[")) Inside = Math.Min(0.98, ++marks / 19.0); }
            Changed();
        }
        /// <summary>The compiler writes to a log; its last "[120/900]" is the progress.</summary>
        void Peek()
        {
            if (Step >= 0 && Steps[Step] == "build") try
            {
                using (var f = new FileStream(buildLog, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                {
                    f.Position = Math.Max(0, f.Length - 4096); var b = new byte[4096]; int n = f.Read(b, 0, b.Length); var m = Regex.Matches(Encoding.UTF8.GetString(b, 0, n), @"\[(\d+)/(\d+)\]([^\r\n]*)");
                    if (m.Count > 0) { var x = m[m.Count - 1]; Inside = double.Parse(x.Groups[1].Value) / Math.Max(1, double.Parse(x.Groups[2].Value)); Line = L.F("b.file", x.Groups[1].Value, x.Groups[2].Value); }
                }
            }
            catch (Exception) { }
            Changed();
        }
        public double Total { get { double t = 0; for (int i = 0; i < Steps.Length; i++) t += Finished.Contains(Steps[i]) ? Weight[i] : i == Step ? Weight[i] * Inside : 0; return t / Weight.Sum(); } }
        public void Stop() { stopped = true; try { if (child != null) Process.Start(new ProcessStartInfo("taskkill.exe", "/pid " + child.Id + " /t /f") { UseShellExecute = false, CreateNoWindow = true }); } catch (Exception) { } }

        // ---- the tools that setup.ps1 can get (src\tools.txt)
        string[][] tools; string[][] ToolList { get { return tools ?? (tools = Encoding.ASCII.GetString(motor.Peek(@"src\tools.txt")).Split('\n').Where(l => l != "" && l[0] != '#').Select(l => l.Trim().Split(new[] { " | " }, StringSplitOptions.None)).ToArray()); } }
        public string ToolMegabytes { get { return L.F("k.mb", Math.Ceiling(ToolList.Where(r => r[0] == "from" && Missing.Contains(r[1])).Sum(r => double.Parse(r[2], CultureInfo.InvariantCulture)) / 1048576)); } }
        public IEnumerable<string> ToolLicences { get { return ToolList.Where(r => r[0] == "tool" && Missing.Contains(r[1])).Select(r => r[4]); } }
        public string ToolNames { get { var n = Missing.Select(m => L.S("n." + m)).ToList(); return n.Count < 2 ? string.Join("", n) : string.Join(", ", n.Take(n.Count - 1)) + L.S("n.and") + n.Last(); } }
        [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint f);
    }

    /// <summary>Children that end with this program, however it ends.</summary>
    static class Leash
    {
        [StructLayout(LayoutKind.Sequential)] struct Basic { public long A, B; public uint Flags; public UIntPtr C, D; public uint E; public UIntPtr F; public uint G, H; }
        [StructLayout(LayoutKind.Sequential)] struct Limits { public Basic Basic; public ulong I1, I2, I3, I4, I5, I6; public UIntPtr M1, M2, M3, M4; }
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr a, string n);
        [DllImport("kernel32.dll")] static extern bool SetInformationJobObject(IntPtr j, int c, ref Limits l, int n);
        [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr j, IntPtr p);
        static IntPtr job;
        public static void Hold(Process p)
        {
            try { if (job == IntPtr.Zero) { job = CreateJobObject(IntPtr.Zero, null); var l = new Limits(); l.Basic.Flags = 0x2000; SetInformationJobObject(job, 9, ref l, Marshal.SizeOf(typeof(Limits))); } AssignProcessToJobObject(job, p.Handle); } catch (Exception) { }
        }
    }

    /// <summary>Windows' folder window (the one with the address bar).</summary>
    static class FolderWindow
    {
        [ComImport, Guid("DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7")] class Dialog { }
        [ComImport, Guid("42F85136-DB7E-439C-85F1-E4075D135FC8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IFileDialog
        {
            [PreserveSig] int Show(IntPtr w); void A1(); void A2(); void A3(); void A4(); void A5(); void SetOptions(uint o); void GetOptions(out uint o); void A8(); void SetFolder(IShellItem i); void A10(); void A11(); void A12(); void A13();
            void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string t); void A15(); void A16(); void GetResult(out IShellItem i);
        }
        [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IShellItem { void B1(); void B2(); void GetDisplayName(uint k, [MarshalAs(UnmanagedType.LPWStr)] out string n); }
        [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)] static extern void SHCreateItemFromParsingName(string p, IntPtr c, [MarshalAs(UnmanagedType.LPStruct)] Guid g, out IShellItem i);
        public static string Ask(string title, string at)
        {
            try
            {
                var d = (IFileDialog)new Dialog(); uint o; d.GetOptions(out o); d.SetOptions(o | 0x20 | 0x40 | 0x8); d.SetTitle(title);      // folders, real ones; the current folder stays
                while (!string.IsNullOrEmpty(at) && !Directory.Exists(at)) at = Path.GetDirectoryName(at);
                if (!string.IsNullOrEmpty(at)) try { IShellItem i; SHCreateItemFromParsingName(at, IntPtr.Zero, typeof(IShellItem).GUID, out i); d.SetFolder(i); } catch (Exception) { }
                if (d.Show(Native.GetForegroundWindow()) != 0) return null; IShellItem r; d.GetResult(out r); string n; r.GetDisplayName(0x80058000, out n); return n;
            }
            catch (Exception) { return null; }
        }
    }

    // ================================================================ the installer's pages
    abstract class BuildPage : ListPage
    {
        protected readonly Builder B; Action moved; protected BuildPage(Builder b) { B = b; }
        public override string Title { get { return L.S("b.title"); } }
        public override void Enter() { if (moved == null) { var d = Dispatcher; moved = () => d.BeginInvoke(DispatcherPriority.Background, new Action(() => { if (St.Page == this) { Heard(); St.Refresh(); } })); } B.Changed -= moved; B.Changed += moved; base.Enter(); }
        public override void Leave() { if (moved != null) B.Changed -= moved; }
        protected virtual void Heard() { }
        protected static void Head(DrawingContext dc, string s) { GameFont.Center(dc, s, 640, 158, 40, Ink.Black); Ink.Rule(dc, 0, 1180, 178, Ink.Line, 1); }
    }

    sealed class SetupPage : BuildPage
    {
        public SetupPage(Builder b, int at = 0) : base(b) { Sel = at; }
        protected override void Build() { Size = 30; Step = 53; X = 190; VX = 470; Y0 = 232; RowRight = 1100; Fill(); }
        static string Fit(string s) { return GameFont.Fit(s, 30, 620); }
        void Fill()
        {
            Rows.Clear(); Rows.Add(new Row(L.S("g.go"), State, Go));
            Rows.Add(new Row(L.S("b.game") + ":", () => GameLine() ?? L.S("b.game.d"), () => St.Push(new GamePage(B))) { Value = () => B.Game == "" ? L.S("b.game.pick") : Fit(B.Game) });
            Rows.Add(new Row(L.S("g.place") + ":", () => B.Folder() ?? L.S("b.to.d"), () => { string d = FolderWindow.Ask(L.S("b.to.d"), B.To); if (d != null) B.Pick(d); }) { Value = () => Fit(B.To) });
            Rows.Add(new Row(L.S("parts") + ":", () => L.S("b.parts.d"), () => St.Push(new ChoosePage(B))) { Value = () => Fit(B.Chosen.Count == 0 ? L.S("b.parts.no") : string.Join(", ", B.Parts.All.Where(p => B.Chosen.Contains(p.Id)).Select(p => p.Name.Split(' ').Last()))) });
            Rows.Add(new Row(L.S("g.icon"), () => L.S("g.icon.d"), () => L.S(B.Desktop ? "g.icon.y" : "g.icon.n"), d => B.Desktop = !B.Desktop));
            Rows.Add(new Row(L.S("uilang"), () => L.S("uilang.d"), () => L.Lang == "pt" ? "Português" : "English", d => { L.Set(L.Lang == "pt" ? "en" : "pt"); Fill(); St.Refresh(); }));
            Rows.Add(new Row(L.S("quit"), null, () => St.Quit())); VX = Math.Max(470, X + 24 + Rows.Where(r => r.Value != null).Max(r => GameFont.Width(r.Label, Size)));
        }
        public override void Enter() { base.Enter(); if (!St.Still) B.Check(); }
        public override void Focused() { if (!B.Checking && (B.Missing.Count > 0 || !B.Usable)) B.Check(); }
        static readonly string[] States = { "ok", "iso", "bin", "none", "noelf", "other", "key", "badkey", "broken" };
        string GameLine() { return B.Game == "" ? null : States.Contains(B.GameState) ? L.S("b.game." + B.GameState) : L.S("b.checking"); }
        string State()
        {
            if (B.Game == "") return L.S("b.game.first"); if (B.Checking) return L.S("b.checking"); if (!B.Usable) return GameLine(); if (B.Folder() != null) return B.Folder();
            return B.Missing.Count > 0 ? L.F("b.miss", B.ToolNames, B.ToolMegabytes) : L.S("b.go.d");
        }
        void Go()
        {
            if (B.Checking) return; if (B.Game == "" || !B.Usable) { Select(1); return; } if (B.Folder() != null) { Select(2); return; }
            if (B.Missing.Count > 0) St.Push(new ToolsPage(B)); else TermsPage.Begin(St, B);
        }
        protected override void Extra(DrawingContext dc) { Head(dc, L.S("b.head")); }
        public override void On(Nav n) { if (n == Nav.Back) { if (Sel == Rows.Count - 1) St.Quit(); else Select(Rows.Count - 1); } else base.On(n); }
        public override Hint[] Hints() { return new[] { new Hint(Btn.UpDown, L.S("h.move"), Nav.None), Cur != null && Cur.Change != null ? new Hint(Btn.LeftRight, L.S("h.change"), Nav.Right) : new Hint(Btn.Ok, L.S("h.ok"), Nav.Ok) }; }
    }

    /// <summary>The game as an .iso or as a folder: Windows has no window that takes both.</summary>
    sealed class GamePage : AskPage
    {
        readonly Builder b; public GamePage(Builder b) : base(L.S("b.game.how"), L.S("b.game.how.d"), null, null)
        {
            this.b = b; Add(L.S("b.game.file"), () =>
            {
                var w = new Microsoft.Win32.OpenFileDialog { Title = L.S("b.game.file.d"), Filter = L.S("b.game.file") + "|*.iso", CheckFileExists = true };
                try { string at = b.Image ? Path.GetDirectoryName(b.Game) : b.Game; if (Directory.Exists(at)) w.InitialDirectory = at; } catch (Exception) { }
                if (w.ShowDialog() == true) Take(w.FileName);
            });
            Add(L.S("b.game.dir"), () => Take(FolderWindow.Ask(L.S("b.game.dir.d"), b.Game))); Add(L.S("cancel"), () => St.Pop()); Sel = 0;
        }
        public override string Title { get { return L.S("b.game"); } }
        void Take(string d) { if (d == null) return; b.Game = d; b.GameState = ""; St.Pop(); b.Check(); }
    }

    /// <summary>Which of DLSS, XeSS, FSR and the mod to download.</summary>
    sealed class ChoosePage : BuildPage
    {
        public ChoosePage(Builder b) : base(b) { }
        public override string Title { get { return L.S("parts"); } }
        public override bool Veil { get { return true; } }
        protected override void Build()
        {
            Size = 30; Step = 53; X = 190; VX = 560; Y0 = 232;
            foreach (var x in B.Parts.All.Where(Parts.Fits)) { var p = x; Rows.Add(new Row(p.Name, () => L.S("k." + p.Id + ".d"), () => B.Chosen.Contains(p.Id) ? L.F("k.get", L.F("k.mb", Math.Round(p.Size / 1e6))) : L.S("no"), d => Turn(p))); }
            Rows.Add(new Row(L.S("b.licences"), () => L.S("b.licences.d"), () => TermsPage.Read(St, B))); Rows.Add(new Row(L.S("ok"), null, () => St.Pop()));
        }
        void Turn(Part p)
        {
            if (B.Chosen.Remove(p.Id)) { foreach (var x in B.Parts.All) if (x.Needs.Contains(p.Id)) B.Chosen.Remove(x.Id); } else { B.Chosen.Add(p.Id); foreach (string n in p.Needs) B.Chosen.Add(n); } St.Refresh();
        }
        protected override void Extra(DrawingContext dc) { Head(dc, L.S("b.parts.head")); GameFont.Block(dc, L.S("b.parts.text"), 640, 532, 19, 860, 25, Ink.Grey, 1); }
    }

    /// <summary>The last question: the components are downloaded only after the player has accepted their makers' licences.</summary>
    sealed class TermsPage : AskPage
    {
        TermsPage(Builder b) : base(L.S("b.terms"), L.F("b.terms.d", string.Join(", ", Picked(b).Select(p => p.Name)), L.F("k.mb", Math.Round(Picked(b).Sum(p => p.Size) / 1e6))), null, null)
        {
            Add(L.S("b.terms.yes"), () => { var s = St; s.Pop(); s.Push(new WorkPage(b)); }); Add(L.S("b.licences"), () => Read(St, b)); Add(L.S("b.terms.change"), () => { var s = St; s.Pop(); s.Push(new ChoosePage(b)); }); Sel = 0;
        }
        public override string Title { get { return L.S("parts"); } }
        static IEnumerable<Part> Picked(Builder b) { return b.Parts.All.Where(p => b.Chosen.Contains(p.Id)); }
        public static void Read(Stage s, Builder b) { foreach (var p in Picked(b)) s.OpenLink(p.Licence); }
        public static void Begin(Stage s, Builder b) { if (b.Chosen.Count > 0) s.Push(new TermsPage(b)); else s.Push(new WorkPage(b)); }
        public static AskPage Demo(Builder b) { return new TermsPage(b); }
    }

    /// <summary>Tools that this PC lacks: setup.ps1 gets them; the player says whether they stay.</summary>
    sealed class ToolsPage : BuildPage
    {
        public ToolsPage(Builder b) : base(b) { }
        public override bool Veil { get { return true; } }
        protected override void Build()
        {
            Size = 32; Step = 54; X = 400; Y0 = 372;
            Rows.Add(new Row(L.S("n.temp"), () => L.F("n.temp.d", B.ToolMegabytes), () => Go("temp"))); Rows.Add(new Row(L.S("n.keep"), () => L.S("n.keep.d"), () => Go("keep")));
            Rows.Add(new Row(L.S("b.licences"), () => L.S("n.licences.d"), () => { foreach (string u in B.ToolLicences) St.OpenLink(u); })); Rows.Add(new Row(L.S("h.back"), null, () => St.Pop()));
        }
        void Go(string what) { B.Tools = what; var s = St; s.Pop(); if (B.Updating) s.Push(new WorkPage(B)); else TermsPage.Begin(s, B); }
        protected override void Extra(DrawingContext dc) { Head(dc, L.S("n.head")); GameFont.Block(dc, L.F("n.text", B.ToolNames, B.ToolMegabytes), 640, 216, 23, 900, 30, Color.FromRgb(40, 40, 40), 1); }
    }

    /// <summary>The steps of setup.ps1 as they are done.</summary>
    sealed class WorkPage : BuildPage
    {
        bool asked; public bool Demo; public WorkPage(Builder b) : base(b) { }
        public override bool Veil { get { return true; } }
        public override void Enter()
        {
            base.Enter(); if (St.Still || asked) return; asked = true;
            B.Run(why => Dispatcher.BeginInvoke(new Action(() =>
            {
                if (why == null) St.Start(new ReadyPage(B)); else if (B.NoChoice) { var s = St; s.Start(new SetupPage(B)); s.Push(new ToolsPage(B)); } else if (why == "") St.Start(new SetupPage(B)); else St.Start(new BrokenPage(B, why));
            })));
        }
        public override void On(Nav n) { if (n == Nav.Back) St.Push(new AskPage(L.S("b.stop"), L.S("b.stop.d"), L.S("b.stop.yes"), () => { St.Pop(); B.Stop(); })); }
        public override Hint[] Hints() { return new[] { new Hint(Btn.Back, L.S("b.stop.yes"), Nav.Back) }; }
        public override void DrawBand(DrawingContext dc) { BandText(dc, L.S("b.sub")); }
        protected override void Extra(DrawingContext dc)
        {
            Head(dc, L.S("g.title")); double y = 214; int i = 0;
            foreach (string s in Builder.Steps)
            {
                bool done = B.Finished.Contains(s), now = i == B.Step && !done; GameFont.Draw(dc, L.S("b.s." + s), 420, y, 23, done ? Color.FromRgb(46, 104, 38) : now ? Ink.Black : Color.FromRgb(140, 140, 140));
                if (done) PartsPage.Tick(dc, new Point(394, y - 8), Color.FromRgb(46, 104, 38)); else if (now) Icons.Arrow(dc, new Point(394, y - 8), 7, 0, Ink.Orange); y += 26.5; i++;
            }
            PreparePage.Bar(dc, 300, 680, 508, B.Total); var t = DateTime.Now - B.Since; string time = Demo ? "4:31" : string.Format(CultureInfo.InvariantCulture, "{0}:{1:00}", (int)t.TotalMinutes, t.Seconds);
            GameFont.Center(dc, (int)(B.Total * 100) + "%   " + time, 640, 548, 25, Ink.Orange); GameFont.Center(dc, GameFont.Fit(B.Line, 17, 860), 640, 578, 17, Ink.Grey);
        }
    }

    sealed class ReadyPage : AskPage
    {
        readonly Builder b; public ReadyPage(Builder b) : base(L.S("b.ready"), L.S("b.ready.d"), null, null)
        {
            this.b = b; Add(L.S("b.open"), Open); Add(L.S("quit"), () => St.Quit()); Sel = 0;
        }
        public override string Title { get { return L.S("b.title"); } }
        void Open() { string d = b.Updating ? b.Home : b.To + @"\dist"; try { Process.Start(new ProcessStartInfo(d + @"\ProjectConduit.exe") { WorkingDirectory = d, UseShellExecute = true }); St.Quit(); } catch (Exception) { St.OpenFolder(d); } }
        public override void On(Nav n) { if (n != Nav.Back) base.On(n); }
        public override Hint[] Hints() { return base.Hints().Where(h => h.Does != Nav.Back).ToArray(); }
    }

    sealed class BrokenPage : AskPage
    {
        readonly string why; public BrokenPage(Builder b, string why) : base(L.S("g.failed"), L.S("b.failed.d"), null, null)
        {
            this.why = why; Add(L.S("i.retry"), () => St.Start(new WorkPage(b))); Add(L.S("m.log"), () => St.OpenFolder(b.To + @"\work\setup")); Add(L.S("h.back"), () => St.Start(new SetupPage(b))); Sel = 0;
        }
        public override string Title { get { return L.S("b.title"); } }
        protected override void Build() { base.Build(); Y0 = 452; }
        protected override void Extra(DrawingContext dc) { base.Extra(dc); GameFont.Block(dc, why, 640, TextEnd + 12, 21, 940, 27, Ink.Orange, 1); }
        public override void On(Nav n) { if (n != Nav.Back) base.On(n); }
        public override Hint[] Hints() { return base.Hints().Where(h => h.Does != Nav.Back).ToArray(); }
    }
}
