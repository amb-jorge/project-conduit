// The result of the performance test, sent without any name if the player wants it: the page shows every value first, nothing goes by itself, and nothing is asked twice.
// It goes to a form of the project at Google Forms (one line for each test). Not in it: names, folders, saves, serial numbers. Google sees the internet address, as any page does.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Management;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Threading;
using Microsoft.Win32;

namespace Launcher
{
    static class Share
    {
        const string Form = "https://docs.google.com/forms/d/e/1FAIpQLSeFdWzixVimyiSZ_b6Al1TroUbB1VK0b_nYUQ2HSb5Sd1hKGw/formResponse";
        /// <summary>The questions of the form and their numbers there. A value that is not in this list cannot be sent.</summary>
        static readonly string[] Fields = {
            "version|1702948005", "cpu|2049439553", "cpu_threads|2007066316", "gpu|1556099879", "gpu_driver|1809901723", "gpu_memory_gb|1980101962", "ram_gb|1091610754", "windows|1177872242", "screen|249013859",
            "internal_resolution|763294250", "look|1324153684", "upscaler|251026556", "frame_generation|140551553", "other_settings|316745487", "fps_average|838371319", "fps_low_1_percent|2140817712", "test_seconds|1184293450" };
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        static string Waiting(Paths p) { return p.Logs + @"\desempenho-por-enviar.txt"; }

        /// <summary>After a test: what it would send, kept in a file of the launcher until the player sends it or makes another test.</summary>
        public static void Keep(Config c, Result r)
        {
            try
            {
                var v = new Dictionary<string, string>(); int w, h, hz; Native.Screen(out w, out h, out hz); string f = Path.Combine(Path.GetDirectoryName(c.P.Exe), "version.txt");
                v["version"] = File.Exists(f) ? File.ReadAllText(f).Trim() : ""; v["cpu"] = Regex.Replace(Host.Cpu, @"\s+\d+-Core Processor$", ""); v["cpu_threads"] = Environment.ProcessorCount.ToString(IC); v["gpu"] = Host.GpuShort; v["gpu_driver"] = Host.Driver; v["gpu_memory_gb"] = CardMemory(); v["ram_gb"] = Memory(); v["windows"] = Windows();
                v["screen"] = w + "x" + h + " " + hz + " Hz"; v["internal_resolution"] = r.Height + "p"; v["look"] = OptionsPage.LookName(c); v["upscaler"] = c.Get("UPSCALER", "off"); v["frame_generation"] = Name(new[] { "off", "FSR 2x", "XeSS 2x", "XeSS 3x", "XeSS 4x", "DLSS 2x", "DLSS 3x", "DLSS 4x" }, c.Get("FSR_FG", "0"));
                v["other_settings"] = string.Join(" ", new[] { "ASPECT", "SHADOWS", "TEX_ANISO", "LOOK", "LIGHTS", "MODERN", "SHADOW_HD", "SHADOW_DIST", "MATERIALS", "TEX_HD", "BLOOM", "HAZE", "FAR_BLUR", "LOD_CLASS_SCALE", "LOD_LIGHT", "CITY_BLOCKS", "CROWD", "DLSS_PRESET" }.Select(k => new { k, x = c.Get(k, "") }).Where(o => Regex.IsMatch(o.x, @"^[\w.:-]{1,12}$")).Select(o => o.k + "=" + o.x)) + " | TEST=" + r.Test.ToString(IC) + " FPS=" + string.Join(",", r.SceneAvg.Select(x => x.ToString("0", IC))) + " LOW=" + string.Join(",", r.SceneLow.Select(x => x.ToString("0", IC))) + " GPU_LIMITED=" + r.GpuShare.ToString("0", IC) + "%";
                v["fps_average"] = r.Avg.ToString("0.0", IC); v["fps_low_1_percent"] = r.Low.ToString("0.0", IC); v["test_seconds"] = r.Seconds.ToString("0", IC);
                Directory.CreateDirectory(c.P.Logs); File.WriteAllLines(Waiting(c.P), Fields.Select(x => x.Split('|')[0]).Select(k => k + "=" + Clean(v[k])));
            }
            catch (Exception) { }      // a result that cannot be sent is no reason to stop anything
        }
        static string Name(string[] names, string i) { int n; return int.TryParse(i, out n) && n >= 0 && n < names.Length ? names[n] : i; }
        static string Clean(string s) { s = Regex.Replace(s ?? "", @"[^\x20-\x7E]", " ").Trim(); return s.Length > 400 ? s.Substring(0, 400) : s; }

        /// <summary>The kept result, only the fields of the form; null if there is none.</summary>
        public static List<KeyValuePair<string, string>> Read(Paths p)
        {
            try
            {
                if (!File.Exists(Waiting(p))) return null; var l = File.ReadAllLines(Waiting(p)).Select(x => x.Split(new[] { '=' }, 2)).Where(x => x.Length == 2).ToDictionary(x => x[0], x => Clean(x[1]));
                return Fields.Select(x => x.Split('|')[0]).Where(l.ContainsKey).Select(k => new KeyValuePair<string, string>(k, l[k])).ToList();
            }
            catch (Exception) { return null; }
        }
        public static void Forget(Paths p) { try { File.Delete(Waiting(p)); } catch (Exception) { } }

        /// <summary>Throws if it does not arrive.</summary>
        public static void Send(List<KeyValuePair<string, string>> what)
        {
            string to = Environment.GetEnvironmentVariable("LAUNCHER_SHARE_URL"); if (string.IsNullOrEmpty(to)) to = Form;      // another address: for tests
            var no = Fields.Select(x => x.Split('|')).ToDictionary(x => x[0], x => x[1]); byte[] b = Encoding.ASCII.GetBytes(string.Join("&", what.Where(x => no.ContainsKey(x.Key)).Select(x => "entry." + no[x.Key] + "=" + Uri.EscapeDataString(x.Value))));
            ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12; var q = (HttpWebRequest)WebRequest.Create(to); q.Method = "POST"; q.ContentType = "application/x-www-form-urlencoded"; q.UserAgent = "Project-Conduit"; q.Timeout = q.ReadWriteTimeout = 20000; q.ContentLength = b.Length;
            using (var s = q.GetRequestStream()) s.Write(b, 0, b.Length);
            using (var a = (HttpWebResponse)q.GetResponse()) if (a.StatusCode != HttpStatusCode.OK || !a.ResponseUri.AbsolutePath.EndsWith("/formResponse")) throw new IOException(L.S("b.share.closed"));      // a form that takes no answers sends the caller to another page
        }

        // ---- this PC
        static string Memory()
        {
            try { using (var q = new ManagementObjectSearcher("SELECT TotalPhysicalMemory FROM Win32_ComputerSystem")) foreach (ManagementObject o in q.Get()) return Math.Round(Convert.ToDouble(o["TotalPhysicalMemory"]) / 1073741824.0).ToString("0", IC); } catch (Exception) { }
            return "";
        }
        /// <summary>From the driver's own note: Windows' list (AdapterRAM) ends at 4 GB.</summary>
        static string CardMemory()
        {
            try
            {
                using (var k = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"))
                    foreach (string n in k.GetSubKeyNames().Where(x => Regex.IsMatch(x, @"^\d{4}$"))) try
                    {
                        using (var c = k.OpenSubKey(n)) { if (!string.Equals(c.GetValue("DriverDesc") as string, Host.Gpu, StringComparison.OrdinalIgnoreCase)) continue; object m = c.GetValue("HardwareInformation.qwMemorySize") ?? c.GetValue("HardwareInformation.MemorySize"); var b = m as byte[]; long v = m is long ? (long)m : m is int ? (uint)(int)m : b != null && b.Length >= 8 ? BitConverter.ToInt64(b, 0) : b != null && b.Length >= 4 ? BitConverter.ToUInt32(b, 0) : 0;      // older drivers write it in other ways
                            if (v > 0) return Math.Round(v / 1073741824.0, 1).ToString("0.#", IC); }
                    }
                    catch (Exception) { }
            }
            catch (Exception) { }
            return "";
        }
        static string Windows()
        {
            const string k = @"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion"; string b = Registry.GetValue(k, "CurrentBuild", "") as string ?? ""; int n; int.TryParse(b, out n); return (n >= 22000 ? "11" : n >= 10240 ? "10" : "") + " (" + b + ")";
        }
    }

    /// <summary>Everything that would be sent, and the question.</summary>
    sealed class SharePage : ListPage
    {
        List<KeyValuePair<string, string>> what; bool busy;
        public override string Title { get { return L.S("bench"); } }
        public override bool Veil { get { return true; } }
        protected override void Build()
        {
            what = Share.Read(Cfg.P) ?? new List<KeyValuePair<string, string>>(); Size = 31; Step = 42; Y0 = 536; X = 640 - Math.Max(GameFont.Width(L.S("b.share.yes"), Size), GameFont.Width(L.S("b.share.no"), Size)) / 2;
            Rows.Add(new Row(L.S("b.share.yes"), null, Send)); Rows.Add(new Row(L.S("b.share.no"), null, () => St.Pop())); Sel = 1;
        }
        void Send()
        {
            if (busy || what.Count == 0) return; busy = true; Note = L.S("b.share.sending"); St.Refresh(); var d = Dispatcher;
            new Thread(() =>
            {
                string why = null; try { Share.Send(what); } catch (Exception e) { why = e.Message; }
                d.BeginInvoke(new Action(() => { busy = false; var s = St; if (why == null) Share.Forget(Cfg.P); if (s.Page != this) return; if (why != null) { Note = L.F("b.share.fail", why); s.Refresh(); return; } s.Pop(); var b = s.Page as BenchPage; if (b != null) b.Shared(); }));
            }) { IsBackground = true, Name = "share" }.Start();
        }
        protected override void Extra(DrawingContext dc)
        {
            GameFont.Center(dc, L.S("b.share.head"), 640, 146, 38, Ink.Black); Ink.Rule(dc, 0, 1180, 162, Ink.Line, 1); double y = GameFont.Block(dc, L.S("b.share.text"), 640, 192, 21, 940, 26, Color.FromRgb(40, 40, 40), 1) + 14; var all = what.OrderBy(k => k.Key == "other_settings").ToList(); int n = all.Count - 1, half = (n + 1) / 2;      // the long one last, over the whole width: nothing is cut off here
            for (int i = 0; i < n; i++) { double x = i < half ? 150 : 665, at = y + 26 * (i % half), z = 19; string v = all[i].Value == "" ? "-" : all[i].Value; while (z > 9 && GameFont.Width(v, z) > (i < half ? 325 : 380)) z -= 0.5; GameFont.Draw(dc, all[i].Key, x, at, 19, Ink.Grey); GameFont.Draw(dc, v, x + 178, at, z, Ink.Black); }
            if (n < 0) return; double low = y + 26 * half; GameFont.Draw(dc, all[n].Key, 150, low, 19, Ink.Grey); GameFont.Block(dc, all[n].Value == "" ? "-" : all[n].Value, 328, low, 17, 720, 21, Ink.Black);
        }
    }
}
