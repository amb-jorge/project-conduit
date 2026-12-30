// New versions. The project's releases on GitHub are asked (at most once a day, or when the player says so; "Look by itself" turns it off), nothing about this
// PC is sent. An update is the new installer: it is downloaded, checked against the SHA-256 GitHub gives, and started with this copy's folder, game and components. It
// translates and compiles the game again beside the one that is there; only at the end the new ProjectConduit.exe takes the place of the old one, which is kept.
//   motor\version.txt   this copy's version          motor\updates.txt   where to look: "owner/project", or a full address of a releases/latest answer
//   motor\source.txt    the folder it was built in   LAUNCHER_UPDATE_URL  another address, to try it
// While the project's page is private, GitHub's own program (gh), when it is installed and signed in, is asked instead; the launcher never sees its key.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Media;
using System.Windows.Threading;

namespace Launcher
{
    enum NewState { Idle, Looking, UpToDate, Found, Private, Offline, Getting, Ready, Failed }

    sealed class Updates
    {
        const string File_ = "Project-Conduit-Setup.exe"; readonly Config cfg; readonly string motor, where; string url, hash, tag, gh; long size; bool viaGh;
        public volatile NewState State; public readonly string Here; public string New = "", Notes = "", Page = "", Error; public double Done;
        public event Action Changed = () => { };

        public Updates(Config c)
        {
            cfg = c; motor = Path.GetDirectoryName(c.P.EnvFile); Here = Read("version.txt") ?? ""; string test = Environment.GetEnvironmentVariable("LAUNCHER_UPDATE_URL"), w = string.IsNullOrEmpty(test) ? Read("updates.txt") : test;
            where = w == null ? null : Regex.IsMatch(w, @"^[\w.-]+/[\w.-]+$") ? "https://api.github.com/repos/" + w + "/releases/latest" : w.StartsWith("https://") || w == test ? w : null;
        }
        string Read(string f) { try { string p = motor + "\\" + f; return File.Exists(p) ? File.ReadAllText(p).Trim() : null; } catch (Exception) { return null; } }
        /// <summary>Copies made before there were updates, or by hand, do not know where to look.</summary>
        public bool Can { get { return where != null && Here != ""; } }
        public bool Auto { get { return cfg.Note("UPDATE_AUTO") != "0"; } set { cfg.Note("UPDATE_AUTO", value ? "1" : "0"); } }

        /// <summary>For --shot atualizar:found|looking|new|private|getting.</summary>
        public void Demo(string s)
        {
            New = "0.3.0"; Page = "https://github.com"; Notes = "Faster\nSmaller jobs, larger steps.\nNew options\nOne more."; size = 2140000; Done = 0.43; State = s == "looking" ? NewState.Looking : s == "new" ? NewState.UpToDate : s == "private" ? NewState.Private : s == "getting" ? NewState.Getting : NewState.Found;
        }
        // ---- looking
        public void LookToday()
        {
            try { foreach (string f in Directory.GetFiles(cfg.P.Root, "ProjectConduit.exe*.old")) File.Delete(f); } catch (Exception) { }      // one that was open while it was replaced
            string day = DateTime.UtcNow.ToString("yyyyMMdd", CultureInfo.InvariantCulture); if (!Can || !Auto || cfg.Note("UPDATE_DAY") == day) { Known(); return; } cfg.Note("UPDATE_DAY", day); Look();
        }
        /// <summary>Found earlier today: say so again without asking.</summary>
        void Known() { string v = cfg.Note("UPDATE_NEW"); if (Can && Auto && !string.IsNullOrEmpty(v) && Newer(v, Here)) Look(); }
        public void Look()
        {
            if (!Can || State == NewState.Looking || State == NewState.Getting) return; State = NewState.Looking; Error = null; Changed();
            new Thread(() =>
            {
                try { Take(Ask()); State = Newer(New, Here) && url != null ? NewState.Found : NewState.UpToDate; cfg.Note("UPDATE_NEW", State == NewState.Found ? New : ""); }
                catch (WebException e) { var r = e.Response as HttpWebResponse; State = r != null && (int)r.StatusCode == 404 ? NewState.Private : NewState.Offline; }
                catch (Exception e) { State = NewState.Offline; Error = e.Message; }
                Changed();
            }) { IsBackground = true, Name = "updates" }.Start();
        }
        string Ask()
        {
            viaGh = false; ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12; var q = (HttpWebRequest)WebRequest.Create(where); q.UserAgent = "Project-Conduit"; q.Accept = "application/vnd.github+json"; q.Timeout = 15000; q.ReadWriteTimeout = 15000;
            try { using (var r = q.GetResponse()) using (var s = new StreamReader(r.GetResponseStream(), Encoding.UTF8)) return s.ReadToEnd(); }
            catch (WebException e)
            {
                var r = e.Response as HttpWebResponse; if (r == null || (int)r.StatusCode != 404 || !where.StartsWith("https://api.github.com/repos/")) throw;
                gh = Builder.NewPath().Split(';').Select(p => { try { return Path.Combine(p.Trim('"', ' '), "gh.exe"); } catch (Exception) { return ""; } }).FirstOrDefault(File.Exists); if (gh == null) throw; string o = Gh("api " + where.Substring(23), 20000); if (o == null) throw; viaGh = true; return o;
            }
        }
        /// <summary>Runs gh without a window; null when it fails.</summary>
        string Gh(string args, int wait)
        {
            var i = new ProcessStartInfo(gh, args) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true, StandardOutputEncoding = Encoding.UTF8 }; i.EnvironmentVariables["GH_PROMPT_DISABLED"] = "1";
            using (var p = Process.Start(i)) { Leash.Hold(p); p.StandardInput.Close(); p.ErrorDataReceived += (s, e) => { }; p.BeginErrorReadLine(); var o = p.StandardOutput.ReadToEndAsync(); if (!p.WaitForExit(wait)) { try { p.Kill(); } catch (Exception) { } return null; } return p.ExitCode == 0 ? o.Result : null; }
        }
        void Take(string json)
        {
            var d = (Dictionary<string, object>)new JavaScriptSerializer { MaxJsonLength = 1 << 22 }.DeserializeObject(json); Func<Dictionary<string, object>, string, string> s = (x, k) => { object v; return x.TryGetValue(k, out v) && v != null ? Convert.ToString(v, CultureInfo.InvariantCulture) : ""; };
            tag = s(d, "tag_name"); New = tag.TrimStart('v', 'V'); Notes = Plain(s(d, "body")); Page = s(d, "html_url"); url = null; hash = null; size = 0; if (!Regex.IsMatch(tag, @"^[\w.+-]{1,40}$")) return;
            object list; if (d.TryGetValue("assets", out list)) foreach (Dictionary<string, object> a in ((IEnumerable)list).OfType<Dictionary<string, object>>()) if (s(a, "name") == File_)
            {
                string h = s(a, "digest"); if (h.StartsWith("sha256:")) hash = h.Substring(7).ToLowerInvariant(); size = long.Parse(s(a, "size"), CultureInfo.InvariantCulture); url = s(a, "browser_download_url");
            }
            if (hash == null || hash.Length != 64 || size < 1000 || size > 500 << 20 || !(url.StartsWith("https://github.com/") || Environment.GetEnvironmentVariable("LAUNCHER_UPDATE_URL") == where)) url = null;      // without a checksum nothing is started
        }
        /// <summary>The release's text without its Markdown.</summary>
        static string Plain(string s)
        {
            s = Regex.Replace(s.Replace("\r", ""), @"\[([^\]]*)\]\([^)]*\)", "$1"); s = Regex.Replace(s, @"(?m)^\s*#+\s*", ""); return Regex.Replace(s, @"[*`]{1,2}", "").Trim();
        }
        public static bool Newer(string a, string b)
        {
            Version x, y; Func<string, string> n = s => { var m = Regex.Match(s ?? "", @"^\d+(\.\d+){1,3}"); return m.Success ? m.Value : "0.0"; }; return Version.TryParse(n(a), out x) && Version.TryParse(n(b), out y) && x > y;
        }

        // ---- getting
        public string Megabytes { get { return L.F("k.mb", Math.Max(1, Math.Round(size / 1e6))); } }
        string Folder { get { return cfg.P.Cwd + @"\update"; } }
        public void Get(Action ready)
        {
            if (State == NewState.Getting || url == null) return; State = NewState.Getting; Done = 0; Error = null; Changed();
            new Thread(() =>
            {
                try
                {
                    string to = Folder + "\\" + File_; Directory.CreateDirectory(Folder); if (File.Exists(to)) File.Delete(to);
                    if (viaGh) { if (Gh("release download \"" + tag + "\" --repo \"" + where.Substring(29, where.Length - 29 - 16) + "\" --pattern " + File_ + " --clobber --dir \"" + Folder + "\"", 900000) == null || !File.Exists(to)) throw new IOException(L.S("u.net")); }
                    else { long got = 0, shown = -1; Parts.Fetch(url, to, size, hash, n => { got += n; long k = got * 200 / size; if (k != shown) { shown = k; Done = got / (double)size; Changed(); } }); }
                    if (new FileInfo(to).Length != size || Parts.HashOf(to) != hash) { File.Delete(to); throw new IOException(L.S("u.wrong")); }
                    State = NewState.Ready; Changed(); ready();
                }
                catch (Exception e) { try { File.Delete(Folder + "\\" + File_); } catch (Exception) { } var t = Trouble.From(e, Folder); Error = t != null ? t.Head + ". " + t.Advice : e is WebException ? L.S("u.net") : e.Message; State = NewState.Failed; Changed(); }
            }) { IsBackground = true, Name = "update" }.Start();
        }

        // ---- this copy, for the installer
        /// <summary>The folder with setup.ps1 this copy was built in; null when it is not on this PC (then the installer makes one).</summary>
        public string Source { get { return new[] { Read("source.txt"), Path.GetDirectoryName(cfg.P.Root) }.FirstOrDefault(d => { try { return !string.IsNullOrEmpty(d) && File.Exists(d + @"\setup.ps1") && File.Exists(d + @"\THIRD-PARTY.md"); } catch (Exception) { return false; } }); } }
        public void Start()
        {
            string src = Source, game = null, parts = null; if (src != null) try { game = File.ReadAllText(src + @"\work\setup\game.txt", Encoding.UTF8).Trim(); parts = File.ReadAllText(src + @"\work\setup\components.txt").Trim(); } catch (Exception) { }
            if (string.IsNullOrEmpty(game) || !Directory.Exists(game)) game = cfg.P.GameDir; if (string.IsNullOrEmpty(parts)) { parts = string.Join(",", cfg.Parts.All.Where(p => p.For != "textures" && cfg.Parts.Here(p.Id)).Select(p => p.Id)); if (parts == "") parts = "none"; }
            Func<string, string> q = s => "\"" + s.TrimEnd('\\') + "\""; string to = Folder + "\\" + File_;
            Process.Start(new ProcessStartInfo(to, "--update " + q(src ?? "-") + " " + q(game) + " " + parts + " " + q(cfg.P.Root) + " --lang " + L.Lang) { UseShellExecute = false, WorkingDirectory = Folder });
        }
        /// <summary>The version before the last update, kept by the installer.</summary>
        public string Old { get { string f = cfg.P.Root + @"\ProjectConduit.before.exe"; return File.Exists(f) ? f : null; } }
        /// <summary>Puts it back: a running program can be renamed, so the two change places.</summary>
        public void GoBack()
        {
            string me = Setup.Self, t = me + ".swap"; if (File.Exists(t)) File.Delete(t); File.Move(me, t); try { File.Move(Old, me); } catch (Exception) { File.Move(t, me); throw; } File.Move(t, cfg.P.Root + @"\ProjectConduit.before.exe");
            Process.Start(new ProcessStartInfo(me) { UseShellExecute = false, WorkingDirectory = cfg.P.Root });
        }
    }

    sealed class UpdatePage : ListPage
    {
        Action moved; Updates U { get { return St.News; } }
        public override string Title { get { return L.S("u.title"); } }
        public override bool Veil { get { return true; } }
        protected override void Build() { Size = 30; Step = 50; X = 190; VX = 640; Y0 = 432; Fill(); }
        void Fill()
        {
            Rows.Clear();
            if (U.State == NewState.Found || U.State == NewState.Failed || U.State == NewState.Ready) { Rows.Add(new Row(L.F("u.now", U.New), () => U.Error ?? L.S("u.now.d"), Go)); if (U.Page != "") Rows.Add(new Row(L.S("u.page"), null, () => St.OpenLink(U.Page))); }
            else if (U.State != NewState.Getting) Rows.Add(new Row(L.S("u.look"), () => L.S("u.look.d"), () => U.Look()));
            if (U.State != NewState.Getting) Rows.Add(new Row(L.S("u.auto"), () => L.S("u.auto.d"), () => L.S(U.Auto ? "yes" : "no"), d => { U.Auto = !U.Auto; }));
            if (U.State != NewState.Getting && U.Old != null) Rows.Add(new Row(L.S("u.back"), () => L.S("u.back.d"), () => St.Push(new AskPage(L.S("u.back.q"), L.S("u.back.d"), L.S("u.back.yes"), () => { try { U.GoBack(); St.Quit(); } catch (Exception e) { St.Pop(); Note = e.Message; St.Refresh(); } }))));
            Sel = Math.Min(Sel, Math.Max(0, Rows.Count - 1));
        }
        void Go()
        {
            var p = new AskPage(L.F("u.ask", U.New), L.F("u.ask.d", U.Megabytes), null, null); var ui = Dispatcher;
            p.Add(L.S("u.yes"), () => { St.Pop(); U.Get(() => ui.BeginInvoke(new Action(() => { try { U.Start(); St.Quit(); } catch (Exception e) { U.Error = e.Message; U.State = NewState.Failed; Fill(); St.Refresh(); } }))); Fill(); St.Refresh(); }); p.Add(L.S("cancel"), () => St.Pop()); p.First(); St.Push(p);
        }
        public override void Enter()
        {
            if (moved == null) { var d = Dispatcher; moved = () => d.BeginInvoke(DispatcherPriority.Background, new Action(() => { if (St.Page == this) { Fill(); PlaceStroke(false); St.Refresh(); } })); }
            U.Changed -= moved; U.Changed += moved; Fill(); base.Enter(); if (!St.Still && U.State == NewState.Idle) U.Look();
        }
        public override void Leave() { if (moved != null) U.Changed -= moved; }
        public override void On(Nav n) { if (U.State == NewState.Getting && n != Nav.Back) return; base.On(n); }
        protected override void Extra(DrawingContext dc)
        {
            string head = U.State == NewState.Looking || U.State == NewState.Idle ? L.S("u.s.looking") : U.State == NewState.UpToDate ? L.S("u.s.new") : U.State == NewState.Private ? L.S("u.s.private") : U.State == NewState.Offline ? L.S("u.s.offline") : U.State == NewState.Getting ? L.S("u.s.getting") : U.State == NewState.Failed ? L.S("u.s.failed") : L.F("u.s.found", U.New);
            GameFont.Center(dc, head, 640, 158, 38, Ink.Black); Ink.Rule(dc, 0, 1180, 178, Ink.Line, 1); GameFont.Center(dc, L.F("u.here", U.Here), 640, 212, 21, Ink.Grey);
            if (U.State == NewState.Getting) { PreparePage.Bar(dc, 300, 680, 330, U.Done); GameFont.Center(dc, (int)(U.Done * 100) + "%", 640, 372, 25, Ink.Orange); return; }
            if (U.State == NewState.Private) { GameFont.Block(dc, L.S("u.private.d"), 640, 262, 22, 860, 28, Color.FromRgb(40, 40, 40), 1); return; }
            if (U.State != NewState.Found && U.State != NewState.Failed && U.State != NewState.Ready) return;
            double y = 252; foreach (string l in U.Notes.Split('\n').Select(x => x.Trim()).Where(x => x != "").Take(6)) { GameFont.Draw(dc, GameFont.Fit(l, 19, 900), 190, y, 19, Color.FromRgb(40, 40, 40)); y += 26; }
        }
    }
}
