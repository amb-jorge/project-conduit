// The parts that belong to others (DLSS, XeSS, FSR, MFG-Unlocker): this project ships none of them. They come from their makers' own
// addresses, listed in components.txt with size and SHA-256; a file that is not exactly the listed one is thrown away.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

namespace Launcher
{
    enum PartState { Unknown, Missing, Fine, Other, Broken, Busy }

    sealed class PartFile { public string To, Hash, Url, Inside; public long Size; }

    sealed class Part
    {
        public string Id, Name, Version, For, Page, Licence, ZipUrl, ZipHash; public string[] Needs = new string[0]; public long ZipSize;
        public readonly List<PartFile> Files = new List<PartFile>();      // what goes into the engine's folder
        public volatile PartState State; public Action Tick; public double Done; public string Error; public string OtherName;
        /// <summary>Bytes to download.</summary>
        public long Size { get { return ZipSize + Files.Where(f => f.Url != null).Sum(f => f.Size); } }
        public string Site { get { return Regex.Replace(Page, "^https://", ""); } }
    }

    sealed class Parts
    {
        readonly string dir; public readonly List<Part> All = new List<Part>(); readonly HashSet<string> packed = new HashSet<string>(StringComparer.OrdinalIgnoreCase), built;
        /// <summary>Something to draw again; called from any thread.</summary>
        public event Action Changed = () => { };
        public bool Busy { get { return All.Any(p => p.State == PartState.Busy); } }

        public Parts(string engineFolder)
        {
            dir = engineFolder;
            using (var r = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("components.txt"))) Read(r.ReadToEnd());
            try { string n = dir + @"\instalado.txt"; if (File.Exists(n)) foreach (string l in File.ReadAllLines(n, Encoding.UTF8)) { var v = l.Split(new[] { ' ' }, 4); if (v.Length == 4) packed.Add(v[3]); } } catch (Exception) { }
            try { string b = dir + @"\built-with.txt"; if (File.Exists(b)) built = new HashSet<string>(File.ReadAllText(b).Split(new[] { ' ', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)); } catch (Exception) { }
        }
        void Read(string text)
        {
            string test = Environment.GetEnvironmentVariable("LAUNCHER_PARTS_URL");      // "http://localhost:8000/": the same files from another server, to try the page
            Func<string, string> url = u => string.IsNullOrEmpty(test) ? u : test + Uri.EscapeDataString(u);
            foreach (string l in text.Split('\n'))
            {
                var v = l.TrimEnd('\r').Split('|'); if (v.Length < 5 || v[0].StartsWith("#")) continue; var p = All.Find(x => x.Id == v[1]);
                if (v[0] == "part") All.Add(new Part { Id = v[1], Name = v[2], Version = v[3], For = v[4], Page = v[5], Licence = v[6], Needs = v.Length > 7 ? v[7].Split(',') : new string[0] });
                else if (v[0] == "zip") { p.ZipSize = Num(v[2]); p.ZipHash = v[3]; p.ZipUrl = url(v[4]); }
                else if (v[2] != "-") p.Files.Add(new PartFile { To = v[2], Size = Num(v[4]), Hash = v[5], Url = v[0] == "file" ? url(v[6]) : null, Inside = v[0] == "item" ? v[6] : null });
            }
        }
        static long Num(string s) { return long.Parse(s, CultureInfo.InvariantCulture); }

        // ---- which ones this PC wants
        /// <summary>Can this graphics card use it? XeSS and FSR work on all of them.</summary>
        public static bool Fits(Part p) { return p.For != "textures" && (p.For == "all" || (Host.IsNvidia && Regex.IsMatch(Host.Gpu, "RTX", RegexOptions.IgnoreCase))); }
        /// <summary>The card maker's own upscaler; where there is none, FSR. The mod is never recommended, only offered.</summary>
        public static bool Recommended(Part p) { bool dlss = Host.IsNvidia && Regex.IsMatch(Host.Gpu, "RTX", RegexOptions.IgnoreCase); return p.Id == (dlss ? "dlss" : Host.IsArc ? "xess" : "fsr") || (dlss && p.Id == "xess"); }
        /// <summary>The engine was compiled with support for it (built-with.txt, written by make_update.ps1).</summary>
        public bool Built(Part p) { return built == null || (p.Needs.Length > 0 ? p.Needs.All(built.Contains) : built.Contains(p.Id)); }
        /// <summary>The parts it does not work without and that are not here yet (the mod stands in for one of XeSS' files).</summary>
        public List<Part> Lacking(Part p) { return p.Needs.Where(n => !Here(n)).Select(Find).ToList(); }
        /// <summary>It travels inside this exe, so it is always there and cannot be removed.</summary>
        public bool Packed(Part p) { return p.Files.Any(f => packed.Contains(f.To)); }
        public Part Find(string id) { return All.Find(p => p.Id == id); }

        // ---- looking
        /// <summary>Reads its files and compares them with the list.</summary>
        public void Look(Part p)
        {
            if (p.State == PartState.Busy) return; var s = PartState.Fine; string other = null; int there = 0;
            try
            {
                foreach (var f in p.Files)
                {
                    string q = dir + "\\" + f.To; bool text = q.EndsWith(".txt", StringComparison.OrdinalIgnoreCase) || q.EndsWith(".md", StringComparison.OrdinalIgnoreCase); if (!File.Exists(q)) { if (!text && s == PartState.Fine) s = PartState.Missing; continue; }
                    if (text) continue; there++;                                   // a licence text is no reason to call it damaged
                    if (new FileInfo(q).Length == f.Size && HashOf(q) == f.Hash) continue;
                    string who = Signature.Of(q); if (who != null) { if (s == PartState.Fine) s = PartState.Other; other = who; } else s = PartState.Broken;      // another version, still signed by its maker
                }
                if (s == PartState.Missing && there > 0) s = PartState.Broken;
            }
            catch (Exception) { s = PartState.Broken; }
            p.OtherName = other; if (p.State != PartState.Busy) p.State = s; Changed();
        }
        public void LookAll(Action done = null) { new Thread(() => { foreach (var p in All) Look(p); if (done != null) done(); }) { IsBackground = true, Name = "parts" }.Start(); }
        /// <summary>For the graphics page: is it there at all? No file is read.</summary>
        public bool Here(string id) { var p = Find(id); return p == null || p.Files.Where(f => f.To.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)).All(f => File.Exists(dir + "\\" + f.To)); }

        // ---- getting
        public void Get(Part p)
        {
            if (p.State == PartState.Busy) return; p.State = PartState.Busy; p.Done = 0; p.Error = null; Changed();
            new Thread(() =>
            {
                string tmp = Path.Combine(Path.GetDirectoryName(dir), "download-" + p.Id);      // the same disk, so the last step is only a rename
                try { Work(p, tmp); p.State = PartState.Unknown; Look(p); if (p.State != PartState.Fine) throw new IOException(L.S("k.wrong")); }
                catch (Exception e) { var t = e as Trouble ?? Trouble.From(e, dir); p.Error = t != null ? t.Head + ". " + t.Advice : e is WebException ? Net((WebException)e) : e.Message; p.State = PartState.Unknown; Look(p); }
                finally { try { if (Directory.Exists(tmp)) Directory.Delete(tmp, true); } catch (Exception) { } }
                Changed();
            }) { IsBackground = true, Name = "download" }.Start();
        }
        /// <summary>The same without a thread of its own, for the texture maker; tick is called now and then and may throw to stop it.</summary>
        public void GetNow(Part p, Action tick)
        {
            p.State = PartState.Busy; p.Done = 0; p.Error = null; p.Tick = tick; string tmp = Path.Combine(Path.GetDirectoryName(dir), "download-" + p.Id);
            try { Work(p, tmp); } catch (WebException e) { throw new IOException(Net(e)); } finally { p.Tick = null; p.State = PartState.Unknown; try { if (Directory.Exists(tmp)) Directory.Delete(tmp, true); } catch (Exception) { } }
            Look(p); if (p.State != PartState.Fine) throw new IOException(L.S("k.wrong"));
        }
        static string Net(WebException e) { var r = e.Response as HttpWebResponse; return r != null ? L.F("k.http", (int)r.StatusCode) : L.S("k.net"); }

        void Work(Part p, string tmp)
        {
            if (Directory.Exists(tmp)) Directory.Delete(tmp, true); Directory.CreateDirectory(tmp); Directory.CreateDirectory(dir);
            long total = p.Size, got = 0, shown = -1; if (Setup.FreeAt(dir) < 2 * total + (64 << 20)) throw new Trouble("i.space", dir, null, L.F("i.need", Math.Ceiling((2 * total + (64 << 20) - Setup.FreeAt(dir)) / 1048576.0)));
            Action<int> step = n => { got += n; long k = got * 200 / Math.Max(1, total); if (k != shown) { shown = k; p.Done = Math.Min(1, got / (double)total); Changed(); if (p.Tick != null) p.Tick(); } };
            var moves = new List<KeyValuePair<string, string>>(); int i = 0;
            foreach (var f in p.Files.Where(f => f.Url != null)) { string t = tmp + "\\" + i++; Fetch(f.Url, t, f.Size, f.Hash, step); moves.Add(new KeyValuePair<string, string>(t, f.To)); }
            if (p.ZipUrl != null)
            {
                string z = tmp + @"\zip"; Fetch(p.ZipUrl, z, p.ZipSize, p.ZipHash, step);
                using (var a = new ZipArchive(File.OpenRead(z), ZipArchiveMode.Read)) foreach (var f in p.Files.Where(f => f.Inside != null))
                {
                    var e = a.GetEntry(f.Inside); if (e == null) throw new IOException(L.S("k.wrong")); string t = tmp + "\\" + i++;
                    using (var s = e.Open()) using (var o = File.Create(t)) if (Copy(s, o, f.Size, null) != f.Hash) throw new IOException(L.S("k.wrong"));
                    moves.Add(new KeyValuePair<string, string>(t, f.To));
                }
            }
            // all of it is here and right: put it in place
            foreach (var m in moves)
            {
                string to = dir + "\\" + m.Value; Directory.CreateDirectory(Path.GetDirectoryName(to));
                if (File.Exists(to)) { File.SetAttributes(to, FileAttributes.Normal); File.Delete(to); } File.Move(m.Key, to);
            }
        }
        internal static void Fetch(string url, string to, long size, string hash, Action<int> step)
        {
            ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
            var q = (HttpWebRequest)WebRequest.Create(url); q.UserAgent = "curl/8"; q.Timeout = 30000; q.ReadWriteTimeout = 30000; q.AllowAutoRedirect = true; q.MaximumAutomaticRedirections = 5;
            using (var r = (HttpWebResponse)q.GetResponse()) using (var s = r.GetResponseStream()) using (var o = File.Create(to)) { string h = Copy(s, o, size, step); if (h == "" || (h != hash && hash != "-")) throw new IOException(L.S("k.wrong")); }      // "-": a zip whose files are checked one by one
        }
        /// <summary>Copies exactly size bytes and returns their SHA-256; anything longer or shorter is an error.</summary>
        static string Copy(Stream s, Stream o, long size, Action<int> step)
        {
            using (var h = new SHA256Cng())
            {
                var b = new byte[1 << 17]; long n = 0; int r;
                while ((r = s.Read(b, 0, b.Length)) > 0) { n += r; if (n > size) throw new IOException(L.S("k.wrong")); h.TransformBlock(b, 0, r, null, 0); o.Write(b, 0, r); if (step != null) step(r); }
                h.TransformFinalBlock(b, 0, 0); return n == size ? Hex(h.Hash) : "";
            }
        }
        static string Hex(byte[] b) { return BitConverter.ToString(b).Replace("-", "").ToLowerInvariant(); }
        internal static string HashOf(string p) { using (var h = new SHA256Cng()) using (var f = new FileStream(p, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete, 1 << 20, FileOptions.SequentialScan)) return Hex(h.ComputeHash(f)); }

        /// <summary>Takes its files away again; the settings that use it fall back by themselves (the engine looks for the file).</summary>
        public void Remove(Part p)
        {
            foreach (var f in p.Files) { string q = dir + "\\" + f.To; if (File.Exists(q)) { File.SetAttributes(q, FileAttributes.Normal); File.Delete(q); } }
            foreach (string d in p.Files.Select(f => Path.GetDirectoryName(dir + "\\" + f.To)).Distinct().OrderByDescending(d => d.Length)) if (d.Length > dir.Length && Directory.Exists(d) && !Directory.EnumerateFileSystemEntries(d).Any()) Directory.Delete(d);
            string m = p.Id == "mfg" ? dir + @"\mfg" : null; if (m != null && Directory.Exists(m) && !Directory.EnumerateFileSystemEntries(m).Any()) Directory.Delete(m);
            Look(p);
        }
    }

    /// <summary>Whose signature a file carries, when Windows says it is valid.</summary>
    static class Signature
    {
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct FileInfoW { public int Size; public string Path; public IntPtr File, Subject; }
        [StructLayout(LayoutKind.Sequential)] struct Data { public int Size; public IntPtr Policy, Sip; public int Ui, Revocation, Union; public IntPtr File; public int Action; public IntPtr State, Url; public int Flags, Context; public IntPtr Settings; }
        [DllImport("wintrust.dll", CharSet = CharSet.Unicode)] static extern int WinVerifyTrust(IntPtr w, ref Guid action, ref Data d);
        public static string Of(string path)
        {
            var f = new FileInfoW { Path = path }; f.Size = Marshal.SizeOf(typeof(FileInfoW)); IntPtr p = Marshal.AllocHGlobal(f.Size);
            try
            {
                Marshal.StructureToPtr(f, p, false); var d = new Data { Ui = 2, Revocation = 0, Union = 1, File = p, Action = 0, Flags = 0x1000 }; d.Size = Marshal.SizeOf(typeof(Data));      // no window; nothing is asked on the network
                var g = new Guid("00AAC56B-CD44-11d0-8CC2-00C04FC295EE"); if (WinVerifyTrust(new IntPtr(-1), ref g, ref d) != 0) return null;
                return new X509Certificate2(X509Certificate.CreateFromSignedFile(path)).GetNameInfo(X509NameType.SimpleName, false);
            }
            catch (Exception) { return null; }
            finally { Marshal.DestroyStructure(p, typeof(FileInfoW)); Marshal.FreeHGlobal(p); }
        }
    }
}
