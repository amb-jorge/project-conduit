// The HD textures, made on this PC out of the player's own game, a little at a time: it can be stopped at any moment and goes on where it was, also after the PC was off.
//   texturas-hd\a-fazer\       everything in between (deleted at the end)
//     pedido.txt               which packs (1 the game's colours, 2 Remaster) and whether the far buildings too
//     raw\                     the game's textures as they are, and lista.tsv; raw\pronto when all are there
//     lotes.txt, feitos.txt    the work, cut in lots of about half a minute; the numbers of those done
//     in\, out\, lote.txt      the lot being made
//     hd.pak, hd.idx, rm.pak, rm.idx     the packs in the making (texhd.cpp: "acrescenta")
// (the tools' folder has "models" in its name because Real-ESRGAN looks for that word)
//   texturas-hd\texturas.pak, remaster.pak     the packs, put here when they are whole. One that is there already is never touched.
// The pictures are enlarged by Real-ESRGAN with the 4xNomos8kSC model, both downloaded from their makers (components.txt, "texhd"); motor\texhd.exe, ours, does the rest.
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

namespace Launcher
{
    enum MakeState { Nothing, Working, Paused, Done, Failed }

    sealed class TexMaker
    {
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        readonly Config cfg; readonly string home, work, tools, texhd; volatile bool stop; Thread thread; bool held; Process child;
        public MakeState State { get; private set; } public string Step = "", Error; public double Done, SecondsLeft = -1; public int Count, All;
        /// <summary>Something to draw again; called from any thread.</summary>
        public event Action Changed = () => { };

        public TexMaker(Config c)
        {
            cfg = c; string dir = Path.GetDirectoryName(c.P.Exe); home = Path.GetFullPath(dir + @"\..\texturas-hd"); work = home + @"\a-fazer"; tools = dir + @"\texhd-models"; texhd = dir + @"\texhd.exe";
            if (File.Exists(work + @"\pedido.txt")) { State = MakeState.Paused; Read(); try { Measure(); } catch (Exception) { } }
        }
        public bool Working { get { return State == MakeState.Working; } }
        /// <summary>This copy has the program that makes them (a launcher that was made without it has no such page).</summary>
        public bool Can { get { return File.Exists(texhd); } }
        /// <summary>Which packs are here already: bit 0 the game's colours, bit 1 Remaster.</summary>
        public int Have { get { return (File.Exists(home + @"\texturas.pak") ? 1 : 0) | (File.Exists(home + @"\remaster.pak") ? 2 : 0); } }
        public Part Tools { get { return cfg.Parts.Find("texhd"); } }
        public int Packs = 1; public bool Far = true;

        // ---- room: a pack is 4.4 GB, 4.6 more with the far buildings; the rest is what lies about meanwhile
        public static double PackGb(bool far) { return far ? 9.0 : 4.4; }
        public double NeedGb(int packs, bool far) { return PackGb(far) * ((packs & 1) + (packs >> 1)) + 1.5; }
        public double FreeGb { get { return Setup.FreeAt(home) / 1e9; } }
        double MadeGb { get { return new[] { "hd.pak", "rm.pak" }.Select(f => new FileInfo(work + "\\" + f)).Where(f => f.Exists).Sum(f => f.Length) / 1e9; } }

        // ---- the buttons
        public void Start(int packs, bool far)
        {
            if (Working) return; packs &= ~Have; if (packs == 0) return; Packs = packs; Far = far;
            Directory.CreateDirectory(work); File.WriteAllText(work + @"\pedido.txt", "1 " + packs + " " + (far ? 1 : 0)); Go();
        }
        public void Go()
        {
            if (Working) return; stop = false; State = MakeState.Working; Error = null; SecondsLeft = -1; Changed();
            thread = new Thread(Run) { IsBackground = true, Name = "textures", Priority = ThreadPriority.BelowNormal }; thread.Start();
        }
        /// <summary>For the pictures of the page (--shot).</summary>
        public void Pose(MakeState s, double done, int count, int all, double left, string step, string error = null) { State = s; Done = done; Count = count; All = all; SecondsLeft = left; Step = step; Error = error; }
        public void Pause() { stop = true; Kill(); }
        /// <summary>The game wants the graphics card for itself: stops, and Resume() goes on if it was at work.</summary>
        public void Hold() { held = Working; if (held) { Pause(); var t = thread; if (t != null) t.Join(5000); } }
        public void Resume() { if (held) { held = false; if (State == MakeState.Paused) Go(); } }
        /// <summary>Gives up: what was made so far is deleted, the packs that are whole stay.</summary>
        public void Forget() { if (Working) return; if (Directory.Exists(work)) Directory.Delete(work, true); State = MakeState.Nothing; Done = 0; Count = All = 0; Changed(); }

        void Read() { try { var v = File.ReadAllText(work + @"\pedido.txt").Trim().Split(' '); Packs = int.Parse(v[1], IC) & 3; Far = v[2] == "1"; } catch (Exception) { Packs = 1; Far = true; } }
        void Say(string step) { Step = step; Changed(); }
        sealed class Stopped : Exception { }
        void Check() { if (stop) throw new Stopped(); }

        void Run()
        {
            SetThreadExecutionState(0x80000001);       // the PC does not go to sleep meanwhile
            try { using (new FileStream(work + @"\em-uso", FileMode.Create, FileAccess.Write, FileShare.None, 1, FileOptions.DeleteOnClose)) { Read(); Packs &= ~Have; if (Packs == 0) throw new IOException(L.S("tx.have")); Work(); }      // one launcher at a time
                  try { Directory.Delete(work, true); } catch (Exception) { } State = MakeState.Done; }
            catch (Stopped) { State = MakeState.Paused; }
            catch (Exception e) { if (stop) State = MakeState.Paused; else { var t = Trouble.From(e, home); Error = t != null ? t.Head + ". " + t.Advice : e.Message; State = MakeState.Failed; } }
            finally { SetThreadExecutionState(0x80000000); thread = null; Changed(); }
        }
        [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint f);

        void Work()
        {
            if (FreeGb + MadeGb < NeedGb(Packs, Far)) throw new Trouble("i.space", home, null, L.F("i.need", Math.Ceiling((NeedGb(Packs, Far) - FreeGb - MadeGb) * 1000)));
            // what enlarges the pictures
            var p = Tools; if (p == null) throw new IOException(L.S("tx.old")); Say(L.S("tx.s.tools")); cfg.Parts.Look(p);
            if (p.State != PartState.Fine) { cfg.Parts.GetNow(p, () => { Step = L.F("tx.s.get", (int)(p.Done * 100)); Changed(); Check(); }); } Check();
            // the game's textures
            string raw = work + @"\raw"; if (!File.Exists(raw + @"\pronto")) { Say(L.S("tx.s.raw")); if (Directory.Exists(raw)) Directory.Delete(raw, true); Directory.CreateDirectory(raw); Extract(cfg.P.GameDir + @"\PS3_GAME\USRDIR", raw); File.WriteAllText(raw + @"\pronto", ""); } Check();
            if (!File.Exists(work + @"\lotes.txt")) { Say(L.S("tx.s.raw")); Plan(raw); }
            Lots(raw);
            // whole: the table at the head, a look at every entry, and into place
            Say(L.S("tx.s.end"));
            foreach (int k in new[] { 1, 2 }) if ((Packs & k) != 0)
            {
                string n = k == 1 ? "hd" : "rm", to = home + (k == 1 ? @"\texturas.pak" : @"\remaster.pak"); if (File.Exists(to)) continue;
                Tool("fecha " + n + ".pak " + n + ".idx", null, null); string bad = Wrong(work + "\\" + n + ".pak"); if (bad != null) throw new IOException(L.F("tx.bad", bad)); File.Move(work + "\\" + n + ".pak", to);
            }
            Done = 1;
        }

        // ---- taking them out of the game: every compressed 2D texture of cache\psarc\install1 and 2, with all its sizes
        /// <summary>A PSARC archive, read only.</summary>
        sealed class Archive
        {
            readonly string path; readonly int block; readonly long[] size, at; readonly int[] first; readonly int[] packed; public int Entries { get { return size.Length; } } public long SizeOf(int i) { return size[i]; }
            static uint U(byte[] b, int o) { return (uint)(b[o] << 24 | b[o + 1] << 16 | b[o + 2] << 8 | b[o + 3]); }
            static long Five(byte[] b, int o) { long v = 0; for (int i = 0; i < 5; i++) v = v << 8 | b[o + i]; return v; }
            public Archive(string p)
            {
                path = p; using (var f = File.OpenRead(p))
                {
                    var h = Bytes(f, 32); if (U(h, 0) != 0x50534152) throw new InvalidDataException(p); int toc = (int)U(h, 12), es = (int)U(h, 16), n = (int)U(h, 20); block = (int)U(h, 24); var t = Bytes(f, toc - 32);
                    size = new long[n]; at = new long[n]; first = new int[n]; for (int i = 0; i < n; i++) { int o = i * es; first[i] = (int)U(t, o + 16); size[i] = Five(t, o + 20); at[i] = Five(t, o + 25); }
                    int w = block <= 65536 ? 2 : block <= 1 << 24 ? 3 : 4, s = n * es; packed = new int[(t.Length - s) / w]; for (int i = 0; i < packed.Length; i++) { int v = 0; for (int k = 0; k < w; k++) v = v << 8 | t[s + i * w + k]; packed[i] = v; }
                }
            }
            static byte[] Bytes(Stream f, int n) { var b = new byte[n]; int g = 0, r; while (g < n && (r = f.Read(b, g, n - g)) > 0) g += r; if (g < n) throw new EndOfStreamException(); return b; }
            public byte[] Get(int i)
            {
                var o = new byte[size[i]]; int got = 0, k = first[i];
                using (var f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16))
                {
                    f.Position = at[i]; while (got < o.Length)
                    {
                        int z = packed[k] == 0 ? block : packed[k], want = Math.Min(block, o.Length - got); k++; var b = Bytes(f, z);
                        if (z != want || b[0] == 0x78) try { using (var d = new DeflateStream(new MemoryStream(b, 2, z - 2), CompressionMode.Decompress)) { int g = 0, r; var u = new byte[want]; while (g < want && (r = d.Read(u, g, want - g)) > 0) g += r; if (g == want) { Buffer.BlockCopy(u, 0, o, got, want); got += want; continue; } } } catch (InvalidDataException) { }
                        if (z < want) throw new InvalidDataException(path); Buffer.BlockCopy(b, 0, o, got, want); got += want;
                    }
                }
                return o;
            }
        }
        sealed class Tex { public string Sha, Name; public int W, H, Fmt, Levels, Id, Order; }
        static int Bytes4(int w, int h, int bytes) { return Math.Max(1, (w + 3) / 4) * Math.Max(1, (h + 3) / 4) * bytes; }

        void Extract(string usr, string raw)
        {
            var jobs = new List<KeyValuePair<Archive, int>>(); foreach (int k in new[] { 1, 2 }) { var a = new Archive(usr + @"\cache\psarc\install" + k + @"\infamous" + k + ".psarc_s"); jobs.AddRange(Enumerable.Range(1, a.Entries - 1).OrderByDescending(a.SizeOf).Select(i => new KeyValuePair<Archive, int>(a, i))); }
            var all = new ConcurrentDictionary<string, Tex>(); int next = -1; Exception wrong = null;
            var t = Enumerable.Range(0, Math.Max(1, Math.Min(4, Environment.ProcessorCount / 2))).Select(_ => new Thread(() =>
            {
                try
                {
                    using (var sha = new SHA1Cng()) for (int j; wrong == null && !stop && (j = Interlocked.Increment(ref next)) < jobs.Count;)
                    {
                        var d = jobs[j].Key.Get(jobs[j].Value); Func<int, uint> u = o => (uint)(d[o] << 24 | d[o + 1] << 16 | d[o + 2] << 8 | d[o + 3]); if (d.Length < 100 || u(0) != 0x5041434B) continue; uint head = u(40);
                        for (int o = 0; o + 100 <= d.Length; o += 4)
                        {
                            if (d[o + 3] != 0x5B || d[o + 2] != 1 || d[o] != 0 || d[o + 1] != 0 || u(o + 4) != 0 || u(o + 8) != 0) continue;       // the head of a texture; its words are listed in texhd\extrair.py
                            long w = u(o + 20), h = u(o + 24), lv = u(o + 28); uint fw = u(o + 52); int f = (int)(fw >> 8) & 0xFF, kind = f & 0x9F;
                            if ((kind != 0x86 && kind != 0x87 && kind != 0x88) || w == 0 || w > 4096 || h == 0 || h > 4096 || lv == 0 || lv >= 14 || (fw & 4) != 0) continue;
                            int n = 0; for (int l = 0; l < lv; l++) n += Bytes4(Math.Max(1, (int)w >> l), Math.Max(1, (int)h >> l), kind == 0x86 ? 8 : 16); long q = (long)u(o + 48) + head; if (q + n > d.Length) continue;
                            string s = BitConverter.ToString(sha.ComputeHash(d, (int)q, n)).Replace("-", "").ToLowerInvariant().Substring(0, 20); var x = new Tex { Sha = s, Id = (int)u(o + 16), W = (int)w, H = (int)h, Fmt = f, Levels = (int)lv, Order = j }; bool first = false;
                            all.AddOrUpdate(s, k => { first = true; return x; }, (k, old) => { first = false; return x.Order < old.Order ? x : old; });       // the same texture in many places: the name of the first one
                            if (first) using (var g = File.Create(raw + "\\" + s + ".tex")) g.Write(d, (int)q, n);
                        }
                    }
                }
                catch (Exception e) { wrong = e; }
            }) { IsBackground = true, Priority = ThreadPriority.BelowNormal }).ToList();
            t.ForEach(x => x.Start()); t.ForEach(x => x.Join()); Check(); if (wrong != null) throw wrong; if (all.Count == 0) throw new IOException(L.S("tx.none"));
            var names = File.ReadAllText(usr + @"\cache\oid_manifest.txt", Encoding.GetEncoding(28591)).Split('\n');
            File.WriteAllText(raw + @"\lista.tsv", string.Concat(all.Values.OrderBy(x => x.Sha, StringComparer.Ordinal).Select(x => string.Join("\t", x.Sha, x.Id < names.Length ? names[x.Id].Trim() : "?", x.W.ToString(IC), x.H.ToString(IC), x.Fmt.ToString("x2"), x.Levels.ToString(IC)) + "\n")), new UTF8Encoding(false));
        }

        // ---- which ones, and in which lots
        static readonly Regex No = new Regex(@"^imposter|^x_|noise|gradient|ramp|falloff|lookup|(^|_)lut|dither|caustic|font|glyph|cloud|(^|[_ ])sky|smoke_|flame_|explos|(^|_)glow|flare|shockwave|offset_map|_mask\.|mask_\d|gleam|vignette|(^|_)ao[_.]|_exp\.|blur", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant),
            Ui = new Regex(@"^(ui|map|pause|power|control|karma|radar|button|menu|icon|hud|weapon|prompt|loading|credits|legal|title|comic)[_ ]", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        static bool IsFar(Tex x) { return x.Name.StartsWith("imposter", StringComparison.OrdinalIgnoreCase); }
        /// <summary>The same rules as texhd\escolher.py: no masks, ramps, noise and other data, nothing tiny, no menus.</summary>
        static bool Wanted(Tex x) { return Math.Min(x.W, x.H) >= 32 && x.W * x.H >= 64 * 64 && x.Levels != 1 && !Ui.IsMatch(x.Name) && !No.IsMatch(x.Name) && Math.Max(x.W, x.H) <= 1024; }
        static double Cost(Tex x) { return (x.W + 32) * (double)(x.H + 32) / 1e6; }
        List<Tex> List(string raw) { return File.ReadAllLines(raw + @"\lista.tsv", Encoding.UTF8).Select(l => l.Split('\t')).Where(v => v.Length > 5).Select(v => new Tex { Sha = v[0], Name = v[1], W = int.Parse(v[2], IC), H = int.Parse(v[3], IC), Levels = int.Parse(v[5], IC) }).ToList(); }

        void Plan(string raw)
        {
            var all = List(raw); var near = all.Where(Wanted).OrderByDescending(x => x.W * x.H).ThenBy(x => x.Sha, StringComparer.Ordinal).ToList(); int most; if (int.TryParse(Environment.GetEnvironmentVariable("TEXMAKER_ONLY"), out most)) near = near.Skip(near.Count / 2).Take(most).ToList();      // for tests: a few
            var far = Far ? all.Where(IsFar).OrderBy(x => x.Name, StringComparer.Ordinal).ThenBy(x => x.Sha, StringComparer.Ordinal).ToList() : new List<Tex>(); if (most > 0) far = far.Take(most / 4).ToList();
            // the colour, the relief and the shine of a material are made from each other: they stay together (texhd.exe says who belongs to whom)
            File.WriteAllText(work + @"\todas.txt", string.Join("\n", near.Select(x => x.Sha)) + "\n"); var group = Tool(@"grupos raw todas.txt .", null, null).Split('\n').Select(l => l.Trim().Split(' ')).Where(v => v.Length == 2).ToDictionary(v => v[0], v => v[1]);
            var lots = new List<List<Tex>>(); var now = new List<Tex>(); double sum = 0; const double lot = 6;
            Action<IEnumerable<Tex>> add = g => { double c = g.Sum(x => Cost(x)); if (now.Count > 0 && sum + c > lot) { lots.Add(now); now = new List<Tex>(); sum = 0; } now.AddRange(g); sum += c; };
            foreach (var g in near.GroupBy(x => { string k; return group.TryGetValue(x.Sha, out k) && k != "0" ? k : x.Sha; })) add(g); foreach (var x in far) add(new[] { x }); if (now.Count > 0) lots.Add(now);
            if (lots.Count == 0) throw new IOException(L.S("tx.none"));
            File.WriteAllText(work + @"\lotes.tmp", string.Join("\n", lots.Select(l => l.Sum(x => Cost(x)).ToString("0.000", IC) + " " + string.Join(" ", l.Select(x => x.Sha)))) + "\n"); File.Move(work + @"\lotes.tmp", work + @"\lotes.txt");
        }

        // ---- the work
        List<string[]> lotList; HashSet<int> done; double[] cost; double total;
        void Measure()
        {
            lotList = File.Exists(work + @"\lotes.txt") ? File.ReadAllLines(work + @"\lotes.txt").Where(l => l != "").Select(l => l.Split(' ')).ToList() : new List<string[]>(); done = new HashSet<int>(); int k;
            if (File.Exists(work + @"\feitos.txt")) foreach (string l in File.ReadAllLines(work + @"\feitos.txt")) if (int.TryParse(l, out k) && k >= 0 && k < lotList.Count) done.Add(k);
            cost = lotList.Select(l => double.Parse(l[0], IC)).ToArray(); total = Math.Max(1e-9, cost.Sum()); All = lotList.Sum(l => l.Length - 1); Count = done.Sum(i => lotList[i].Length - 1); Done = done.Sum(i => cost[i]) / total;
        }
        void Lots(string raw)
        {
            Measure(); var clock = Stopwatch.StartNew(); double made = 0; int empty = 0;
            for (int i = 0; i < lotList.Count; i++)
            {
                if (done.Contains(i)) continue; Check(); Say(L.S("tx.s.work")); double before = Done; int count = Count, size = lotList[i].Length - 1; string id = i.ToString(IC);
                // the lot's pictures; if it was begun already, those that were finished stay
                string note = work + @"\lote.txt"; if (!File.Exists(note) || File.ReadAllText(note) != id) { if (File.Exists(note)) File.Delete(note); Empty("in"); Empty("out"); File.WriteAllText(work + @"\lote.lst", string.Join("\n", lotList[i].Skip(1)) + "\n"); Tool("preparar raw lote.lst in", null, null); File.WriteAllText(note, id); }
                for (int tries = 0; ; tries++)
                {
                    foreach (string f in Directory.GetFiles(work + @"\in", "*.png")) { string o = work + @"\out\" + Path.GetFileName(f); if (Whole(o)) File.Delete(f); else if (File.Exists(o)) File.Delete(o); }
                    int todo = Directory.GetFiles(work + @"\in", "*.png").Length; if (todo == 0) break; if (tries == 2) { if (Directory.GetFiles(work + @"\out", "*.png").Length == 0 || ++empty >= 3) throw new IOException(L.F("tx.card", last)); break; }      // one odd picture is no reason to stop; nothing at all is
                    int there = Directory.GetFiles(work + @"\out").Length, whole = there + todo;
                    Run(tools + @"\realesrgan-ncnn-vulkan.exe", "-i in -o out -m \"" + tools + "\" -n 4xNomos8kSC -s 4 -f png -j 2:2:4", null, () =>
                    {
                        double part = Math.Min(1, Math.Max(0, Directory.GetFiles(work + @"\out").Length - 1) / (double)whole) * 0.95; double d = before + part * cost[i] / total; if (d < Done) return; Done = d; Count = count + (int)(size * part);
                        double m = made + (part - there / (double)whole) * cost[i]; if (clock.Elapsed.TotalSeconds > 40 && m > 0) SecondsLeft = (1 - Done) * total * clock.Elapsed.TotalSeconds / m; Changed();
                    });
                }
                Check(); foreach (int k in new[] { 1, 2 }) if ((Packs & k) != 0) Tool("acrescenta raw lote.lst out " + (k == 1 ? "hd.pak hd.idx " : "rm.pak rm.idx ") + All.ToString(IC), k == 1 ? "0" : null, null);
                using (var f = new FileStream(work + @"\feitos.txt", FileMode.Append)) { var b = Encoding.ASCII.GetBytes(id + "\n"); f.Write(b, 0, b.Length); f.Flush(true); } done.Add(i); made += cost[i];
                Done = done.Sum(x => cost[x]) / total; Count = done.Sum(x => lotList[x].Length - 1); if (clock.Elapsed.TotalSeconds > 40) SecondsLeft = (1 - Done) * total * clock.Elapsed.TotalSeconds / made; Changed();
            }
            SecondsLeft = 0;
        }
        void Empty(string d) { d = work + "\\" + d; if (Directory.Exists(d)) Directory.Delete(d, true); Directory.CreateDirectory(d); }
        /// <summary>A PNG that was written to its end (one that was being written when the program was stopped is not).</summary>
        static bool Whole(string f)
        {
            try { using (var s = File.OpenRead(f)) { if (s.Length < 60) return false; s.Position = s.Length - 8; var b = new byte[8]; return s.Read(b, 0, 8) == 8 && b[0] == 'I' && b[1] == 'E' && b[2] == 'N' && b[3] == 'D'; } } catch (IOException) { return false; }
        }

        // ---- the helpers
        string last = "";
        /// <summary>motor\texhd.exe. cor = "0": the game's own colours.</summary>
        string Tool(string args, string cor, Action tick) { return Run(texhd, args, cor, tick, true); }
        string Run(string exe, string args, string cor, Action tick, bool must = false)
        {
            Check(); var i = new ProcessStartInfo(exe, args) { WorkingDirectory = work, UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true }; if (cor != null) i.EnvironmentVariables["COR"] = cor; else i.EnvironmentVariables.Remove("COR");
            var o = new StringBuilder(); var e = new Queue<string>();
            using (var p = new Process { StartInfo = i })
            {
                p.OutputDataReceived += (s, a) => { if (a.Data != null) lock (o) o.Append(a.Data).Append('\n'); }; p.ErrorDataReceived += (s, a) => { if (!string.IsNullOrWhiteSpace(a.Data) && !a.Data.TrimEnd().EndsWith("%")) lock (e) { e.Enqueue(a.Data.Trim()); if (e.Count > 4) e.Dequeue(); } };
                p.Start(); Leash.Hold(p); child = p; try { p.PriorityClass = ProcessPriorityClass.Idle; } catch (Exception) { } p.BeginOutputReadLine(); p.BeginErrorReadLine();
                try { while (!p.WaitForExit(700)) { if (stop) { Kill(); p.WaitForExit(5000); break; } if (tick != null) tick(); } p.WaitForExit(); } finally { child = null; }
                Check(); lock (e) last = string.Join(" | ", e); string said; lock (o) said = o.ToString();
                if (must && p.ExitCode != 0) { if (said.Contains("disk full")) throw new Trouble("i.space", home, null, ""); throw new IOException(L.F("tx.tool", Path.GetFileName(exe) + " " + p.ExitCode, said.Trim() + " " + last)); }
                return said;
            }
        }
        void Kill() { var p = child; try { if (p != null && !p.HasExited) p.Kill(); } catch (Exception) { } }

        /// <summary>Reads a pack's table as the engine does; null = right, else what is wrong.</summary>
        public static string Wrong(string file)
        {
            using (var f = new BinaryReader(File.OpenRead(file)))
            {
                if (Encoding.ASCII.GetString(f.ReadBytes(8)) != "IFTEXHD1") return "head"; uint n = f.ReadUInt32(); f.ReadUInt32(); ulong was = 0; long len = f.BaseStream.Length, data = 16 + n * 36L; if (n == 0 || data > len) return "table";
                for (uint i = 0; i < n; i++)
                {
                    ulong key = f.ReadUInt64(), at = f.ReadUInt64(); uint bytes = f.ReadUInt32(); int w = f.ReadUInt16(), h = f.ReadUInt16(); f.ReadUInt32(); int fmt = f.ReadByte(), lv = f.ReadByte(); f.ReadUInt16(); f.ReadUInt32();
                    if (i > 0 && key <= was) return "order"; was = key; if (at < (ulong)data || at + bytes > (ulong)len) return "place"; long b = 0; for (int l = 0; l < lv; l++) b += Bytes4(Math.Max(1, w >> l), Math.Max(1, h >> l), fmt == 0x86 ? 8 : 16); if (b != bytes) return "size";
                }
            }
            return null;
        }
    }
}
