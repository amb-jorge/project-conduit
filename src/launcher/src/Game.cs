// Starting the game, its logs, the saves' copies and the numbers of a measuring run.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace Launcher
{
    sealed class Session
    {
        public Native.Child Child; public string Err, Out; public bool Unlimited; public int Height; public DateTime Start = DateTime.Now;
        public uint Code; public TimeSpan Length;
    }

    static class Game
    {
        static string Args(Paths p) { return "\"" + p.Eboot + "\""; }

        /// <summary>--dry-run: what a start would use.</summary>
        public static string Describe(Config cfg, Options o, string motor)
        {
            var p = cfg.P; var env = cfg.Build(o, false); string ts = DateTime.Now.ToString("yyyyMMdd_HHmmss");
            var sb = new StringBuilder();
            sb.AppendLine("exe=" + p.Exe).AppendLine("args=" + Args(p)).AppendLine("cwd=" + p.Cwd);
            sb.AppendLine("stderr=" + p.Logs + "\\jogo_" + ts + ".err.txt").AppendLine("stdout=" + p.Logs + "\\jogo_" + ts + ".out.txt");
            if (motor != null) sb.AppendLine("motor=" + motor);
            foreach (string m in p.Missing()) sb.AppendLine("missing=" + m);
            sb.AppendLine("[env]");
            foreach (var kv in env.Items) if (!string.IsNullOrEmpty(kv.Value)) sb.AppendLine(kv.Key + "=" + kv.Value);
            sb.AppendLine("[removed]");
            foreach (var kv in env.Items) if (string.IsNullOrEmpty(kv.Value)) sb.AppendLine(kv.Key);
            return sb.ToString();
        }

        public static bool AlreadyRunning(Paths p)
        {
            foreach (var q in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(p.Exe)))
                try { if (string.Equals(q.MainModule.FileName, p.Exe, StringComparison.OrdinalIgnoreCase)) return true; } catch { }
            return false;
        }

        public static Session Start(Config cfg, Options o)
        {
            var p = cfg.P;
            foreach (string d in new[] { p.Cwd, p.Logs, p.Saves }) Directory.CreateDirectory(d);
            p.AdoptSaves();      // again: the first start unpacks the engine after the launcher has looked
            try { SaveStore.Backup(p, null); } catch { }                       // a copy that fails must not stop the game
            var env = cfg.Build(o, true); string ts = DateTime.Now.ToString("yyyyMMdd_HHmmss");
            var s = new Session { Err = p.Logs + "\\jogo_" + ts + ".err.txt", Out = p.Logs + "\\jogo_" + ts + ".out.txt", Unlimited = o.Unlimited, Height = Config.HeightOf(env["RES_SCALE"]) };
            s.Child = Native.Start(p.Exe, Args(p), p.Cwd, s.Out, s.Err, env.Items);
            return s;
        }
    }

    // ---------------------------------------------------------------- measuring runs
    sealed class Result
    {
        public DateTime When; public int Height; public double Avg, Low, P99; public string Cpu, Gpu;
        /// <summary>Of the test that plays by itself (benchmark.cpp): its number (0 = the old kind, where one played), average and 1% low of every scene, how many pictures in a hundred waited for the graphics card, and its length.</summary>
        public int Test; public double[] SceneAvg = new double[0], SceneLow = new double[0]; public double GpuShare, Seconds;
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;

        /// <summary>The second half of the 300-frame windows of the log; null = too little play.</summary>
        public static Result Read(string err)
        {
            var auto = Auto(err); if (auto != null) return auto;
            var w = new List<double[]>();
            var re = new Regex(@"\[FRAMEPCT\] t=[\d.]+ 300 frames: avg ([\d.]+) fps, p50 ([\d.]+) ms, p99 ([\d.]+) ms, 1% low ([\d.]+) fps");
            if (!File.Exists(err)) return null;
            foreach (string l in File.ReadLines(err))
            {
                var m = re.Match(l);
                if (m.Success) w.Add(new[] { double.Parse(m.Groups[1].Value, IC), double.Parse(m.Groups[3].Value, IC), double.Parse(m.Groups[4].Value, IC) });
            }
            if (w.Count <= 3) return null;
            var h = w.Skip((int)Math.Round(w.Count / 2.0, MidpointRounding.ToEven)).ToList();
            return new Result { Avg = h.Count / h.Sum(x => 1 / x[0]), P99 = h.Average(x => x[1]), Low = h.Average(x => x[2]) };
        }

        static Result Auto(string err)
        {
            if (!File.Exists(err)) return null; var r = new Result(); var a = new List<double>(); var lo = new List<double>();
            var re = new Regex(@"^\[BENCHMARK\] (\d+) (scene\d+|total) frames (\d+) avg ([\d.]+) low ([\d.]+) low01 [\d.]+ p99 ([\d.]+) gpu ([\d.]+)");
            foreach (string l in File.ReadLines(err))
            {
                var m = re.Match(l); if (!m.Success) continue; Func<int, double> n = i => double.Parse(m.Groups[i].Value, IC);
                if (m.Groups[2].Value != "total") { a.Add(n(4)); lo.Add(n(5)); continue; }
                if (n(3) < 100 || n(4) <= 0) return null; r.Test = (int)n(1); r.Avg = n(4); r.Low = n(5); r.P99 = n(6); r.GpuShare = n(7); r.Seconds = n(3) / n(4); r.SceneAvg = a.ToArray(); r.SceneLow = lo.ToArray(); return r;
            }
            return null;
        }

        static string Join(double[] v) { return string.Join(";", v.Select(x => x.ToString("0.0", IC))); }
        static double[] Split(string s) { return s.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries).Select(x => double.Parse(x, IC)).ToArray(); }
        public static List<Result> History(string file)
        {
            var l = new List<Result>();
            if (File.Exists(file))
                foreach (string s in File.ReadAllLines(file))
                {
                    string[] f = s.Split('\t'); DateTime t;
                    if (f.Length >= 7 && DateTime.TryParseExact(f[0], "yyyy-MM-dd HH:mm", IC, DateTimeStyles.None, out t))
                        try { var r = new Result { When = t, Height = int.Parse(f[1], IC), Avg = double.Parse(f[2], IC), Low = double.Parse(f[3], IC), P99 = double.Parse(f[4], IC), Cpu = f[5], Gpu = f[6] }; if (f.Length >= 11) { r.Test = int.Parse(f[7], IC); r.GpuShare = double.Parse(f[8], IC); r.SceneAvg = Split(f[9]); r.SceneLow = Split(f[10]); } l.Add(r); } catch { }
                }
            return l;
        }
        public static void Add(string file, Result r)
        {
            var l = History(file); l.Add(r); Directory.CreateDirectory(Path.GetDirectoryName(file));
            File.WriteAllLines(file, l.Skip(Math.Max(0, l.Count - 30)).Select(x => string.Join("\t", x.When.ToString("yyyy-MM-dd HH:mm", IC), x.Height.ToString(IC), x.Avg.ToString("0.00", IC), x.Low.ToString("0.00", IC), x.P99.ToString("0.00", IC), x.Cpu, x.Gpu, x.Test.ToString(IC), x.GpuShare.ToString("0", IC), Join(x.SceneAvg), Join(x.SceneLow))));
        }
        public static string SceneName(int i) { return i < 5 ? L.S("b.s" + (i + 1)) : (i + 1).ToString(IC); }
        public string Text()
        {
            return string.Format(L.Culture, "Project Conduit - {0:dd/MM/yyyy HH:mm}\r\n{1}: {2}\r\n{3}: {4}\r\n{5}: {6}p\r\n{7}: {8:N1} fps\r\n{9}: {10:N1} fps\r\np99: {11:N1} ms",
                When, L.S("cpu"), Cpu, L.S("gpu"), Gpu, L.S("res"), Height, L.S("avg"), Avg, L.S("low"), Low, P99)
                + string.Concat(SceneAvg.Select((x, i) => string.Format(L.Culture, "\r\n{0}: {1:N1} fps ({2}: {3:N1})", SceneName(i), x, L.S("low"), i < SceneLow.Length ? SceneLow[i] : 0)));
        }
    }

    // ---------------------------------------------------------------- saves
    sealed class Slot
    {
        public string Dir, Title, Mission, Karma; public List<string> Details = new List<string>(); public DateTime When; public byte[] Icon; public bool Auto;
        /// <summary>1 good, -1 evil, 0 neither. By the ranks' names in the languages the launcher speaks.</summary>
        public int Side;
    }

    static class SaveStore
    {
        public static List<Slot> Read(string root)
        {
            var l = new List<Slot>();
            if (!Directory.Exists(root)) return l;
            foreach (string d in Directory.GetDirectories(root))
            {
                string sfo = d + @"\PARAM.SFO"; if (!File.Exists(sfo)) continue;
                var s = new Slot { Dir = d, When = Directory.GetFiles(d).Select(File.GetLastWriteTime).DefaultIfEmpty(Directory.GetLastWriteTime(d)).Max() };
                try
                {
                    var kv = Sfo(File.ReadAllBytes(sfo)); string v;
                    s.Title = kv.TryGetValue("TITLE", out v) ? v : "inFamous";
                    s.Mission = kv.TryGetValue("SUB_TITLE", out v) ? v : ""; s.Details = (kv.TryGetValue("DETAIL", out v) ? v : "").Split('\n').Select(x => x.Trim()).Where(x => x != "").ToList();
                }
                catch { s.Title = "inFamous"; s.Mission = ""; }
                var m = Regex.Match(s.Mission, @"^\(([^)]*)\)\s*(.*)$");
                if (m.Success) { s.Auto = true; s.Mission = m.Groups[2].Value; }
                if (s.Mission == "") s.Mission = Path.GetFileName(d);
                if (s.Details.Count > 0) { s.Karma = s.Details[0]; s.Details.RemoveAt(0); }
                if (Regex.IsMatch(s.Karma ?? "", "Guardi|Campe|Champion|Her[óo]i|Hero", RegexOptions.IgnoreCase)) s.Side = 1;
                else if (Regex.IsMatch(s.Karma ?? "", "Criminoso|Fora-da-lei|Infame|Thug|Outlaw|Infamous", RegexOptions.IgnoreCase)) s.Side = -1;
                try { if (File.Exists(d + @"\ICON0.PNG")) s.Icon = File.ReadAllBytes(d + @"\ICON0.PNG"); } catch { }
                l.Add(s);
            }
            return l.OrderByDescending(x => x.When).ToList();
        }

        /// <summary>PARAM.SFO as the port writes it (KEY=value lines; a value may go on for several) or as a PS3 does (binary).</summary>
        static Dictionary<string, string> Sfo(byte[] b)
        {
            var r = new Dictionary<string, string>();
            if (b.Length > 20 && b[0] == 0 && b[1] == 'P' && b[2] == 'S' && b[3] == 'F')
            {
                int keys = BitConverter.ToInt32(b, 8), data = BitConverter.ToInt32(b, 12), n = BitConverter.ToInt32(b, 16);
                for (int i = 0; i < n; i++)
                {
                    int e = 20 + 16 * i, k = keys + BitConverter.ToUInt16(b, e), len = BitConverter.ToInt32(b, e + 4), at = data + BitConverter.ToInt32(b, e + 12);
                    if (BitConverter.ToUInt16(b, e + 2) == 0x0404) continue;
                    int z = k; while (b[z] != 0) z++;
                    r[Encoding.ASCII.GetString(b, k, z - k)] = Encoding.UTF8.GetString(b, at, len).TrimEnd('\0').Replace("\r", "");
                }
                return r;
            }
            string cur = null;
            foreach (string l in Encoding.UTF8.GetString(b).Replace("\r", "").Split('\n'))
            {
                var m = Regex.Match(l, @"^([A-Z_]+)=(.*)$");
                if (m.Success) { cur = m.Groups[1].Value; r[cur] = m.Groups[2].Value; } else if (cur != null) r[cur] += "\n" + l;
            }
            return r;
        }

        public static List<string> Copies(Paths p)
        {
            return Directory.Exists(p.Backups) ? Directory.GetDirectories(p.Backups).OrderByDescending(Path.GetFileName, StringComparer.OrdinalIgnoreCase).ToList() : new List<string>();
        }
        public static DateTime? CopyTime(string dir)
        {
            DateTime t; string n = Path.GetFileName(dir);
            return n.Length >= 15 && DateTime.TryParseExact(n.Substring(0, 15), "yyyyMMdd_HHmmss", CultureInfo.InvariantCulture, DateTimeStyles.None, out t) ? t : (DateTime?)null;
        }

        /// <summary>saves -> saves-copias\date_time, keeping the ten newest. Returns the copy, null when there is nothing to copy.</summary>
        public static string Backup(Paths p, string keep)
        {
            Directory.CreateDirectory(p.Backups);
            if (!Directory.Exists(p.Saves) || Directory.GetDirectories(p.Saves).Length == 0) return null;
            string to = p.Backups + "\\" + DateTime.Now.ToString("yyyyMMdd_HHmmss");
            CopyDir(p.Saves, to);
            foreach (string old in Copies(p).Skip(10)) if (!string.Equals(old, keep, StringComparison.OrdinalIgnoreCase)) try { Directory.Delete(old, true); } catch { }
            return to;
        }

        /// <summary>Puts a copy back. The present saves are copied first; the swap is by renaming, so a failure leaves them as they were.</summary>
        public static void Restore(Paths p, string copy)
        {
            string next = p.Saves + ".novo", prev = p.Saves + ".anterior";
            if (!Directory.Exists(p.Saves) && Directory.Exists(prev)) Directory.Move(prev, p.Saves);     // an earlier restore was cut short
            foreach (string d in new[] { next, prev }) if (Directory.Exists(d)) Directory.Delete(d, true);
            CopyDir(copy, next);
            Backup(p, copy);
            if (Directory.Exists(p.Saves)) Directory.Move(p.Saves, prev);
            try { Directory.Move(next, p.Saves); }
            catch { if (Directory.Exists(prev) && !Directory.Exists(p.Saves)) Directory.Move(prev, p.Saves); throw; }
            if (Directory.Exists(prev)) try { Directory.Delete(prev, true); } catch { }
        }

        static void CopyDir(string a, string b)
        {
            Directory.CreateDirectory(b);
            foreach (string f in Directory.GetFiles(a)) File.Copy(f, b + "\\" + Path.GetFileName(f), true);
            foreach (string d in Directory.GetDirectories(a)) CopyDir(d, b + "\\" + Path.GetFileName(d));
        }
    }
}
