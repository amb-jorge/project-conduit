// Folders, settings files and the environment the game gets. Environment variables: docs/SETTINGS.md.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Management;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Win32;

namespace Launcher
{
    sealed class Paths
    {
        public bool Dev;
        public string Root, Exe, GameDir, Hdd0, Flash, Saves, Cwd, Logs, EnvFile, Repo;

        public string Backups { get { return Installed ? Root + @"\saves-copias" : Saves + "-copias"; } }
        /// <summary>Playing the game of an inFAMOUSreborn install (its disc folder, its saves); everything of ours stays in our own folder.</summary>
        public bool Installed; public string TitleId;
        public string Eboot { get { return GameDir + @"\PS3_GAME\USRDIR\EBOOT.elf"; } }
        public string SettingsIni { get { return Cwd + @"\settings.ini"; } }
        public string LauncherIni { get { return Cwd + @"\launcher.ini"; } }
        public string History { get { return Logs + @"\desempenho.tsv"; } }
        public string UiFont { get { return Beside(@"assets\ui_font.bin", @"..\assets\ui_font.bin", @"..\..\assets\ui_font.bin"); } }   // where the game looks
        public string SdlCopy;     // the installer: SDL3.dll taken out of this exe
        public string SdlDll { get { return SdlCopy ?? Beside(@"SDL3.dll", @"..\..\sdl3\lib\x64\SDL3.dll"); } }

        /// <summary>The languages of this disc, by the engine's names, English first: movies\subtitles has a folder for each. A disc that cannot be read: all of them.</summary>
        public List<string> Languages()
        {
            var l = AllLanguages.ToList(); string d = GameDir + @"\PS3_GAME\USRDIR\movies\subtitles";
            try { if (Directory.Exists(d)) { var on = l.Where(x => Directory.Exists(d + "\\" + x.Split('_')[0])).ToList(); if (on.Count > 0) return on; } } catch (Exception) { }
            return l;
        }
        static readonly string[] AllLanguages = { "english", "british", "portuguese", "spanish", "french", "german", "italian", "dutch", "polish", "russian", "korean", "chinese_t" };
        /// <summary>Spoken too, or text only? (Both kinds of English share the voices.)</summary>
        public bool Spoken(string lang)
        {
            string d = GameDir + @"\PS3_GAME\USRDIR\dialog\archive\"; return lang == "british" || !Directory.Exists(d) || File.Exists(d + lang.Split('_')[0] + ".psarc");
        }

        /// <summary>MFG-Unlocker: in the package made with it, or downloaded on the Components page.</summary>
        public bool HasMfg { get { return Beside(@"mfg\MFGUnlocker.dll", @"..\..\mfg-unlocker\MFGUnlocker.dll") != null; } }

        /// <summary>The large textures made on this PC (src/texhd): beside the engine's folder, where rsx_texhd.c looks.</summary>
        public bool HasTexHd { get { return TexPacks != 0; } }
        /// <summary>Bit 0: texturas.pak (the game's colours), bit 1: remaster.pak (new colours and relief).</summary>
        public int TexPacks { get { return (Beside(@"..\texturas-hd\texturas.pak", @"texturas-hd\texturas.pak") != null ? 1 : 0) | (Beside(@"..\texturas-hd\remaster.pak", @"texturas-hd\remaster.pak") != null ? 2 : 0); } }

        string Beside(params string[] rel)
        {
            string d = Path.GetDirectoryName(Exe);
            foreach (string r in rel) { string p = Path.GetFullPath(Path.Combine(d, r)); if (File.Exists(p)) return p; }
            return null;
        }

        /// <summary>packed: the engine travels inside this exe and lives in motor\. Otherwise it is next to the exe, or in a motor\ left by a packed one.</summary>
        public static Paths Find(bool dev, bool packed)
        {
            string p = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
            var r = new Paths { Dev = dev, Root = p, Packed = packed && !dev };
            if (dev)
            {
                // the project folder: the one above us that has the PowerShell launcher
                string d = p;
                while (d != null && !File.Exists(d + @"\src\prepare_reborn.py")) d = Path.GetDirectoryName(d);
                r.Repo = d ?? p; d = r.Repo;
                r.Exe = d + @"\reborn\infamous-recomp\build-release\inFamousRecomp.exe";
                r.GameDir = d + @"\Infamous"; r.Hdd0 = d + @"\work\hdd0"; r.Flash = null;
                r.Saves = d + @"\work\savedata"; r.Cwd = d + @"\build\reborn_play"; r.Logs = r.Cwd + @"\logs";
                r.EnvFile = d + @"\src\portable\launch_env.txt";
            }
            else
            {
                string m = packed || (!File.Exists(p + @"\inFamousRecomp.exe") && Directory.Exists(p + @"\motor")) ? p + @"\motor" : p;
                r.Exe = m + @"\inFamousRecomp.exe"; r.GameDir = p + @"\game"; r.Hdd0 = p + @"\hdd0"; r.Flash = Directory.Exists(p + @"\flash") ? p + @"\flash" : null;     // the engine does without the console's own files
                r.Saves = p + @"\saves"; r.Cwd = p + @"\cache"; r.Logs = p + @"\logs"; r.EnvFile = m + @"\launch_env.txt";
                // game-folder.txt beside this exe: the folder of the game, either the one with PS3_GAME or an inFAMOUSreborn install
                string said = null; try { if (File.Exists(p + @"\game-folder.txt")) said = File.ReadAllText(p + @"\game-folder.txt").Trim().TrimEnd('\\'); } catch { }
                // (setup.ps1 writes the disc folder inside the install, hence the one above it), and only then an install found by itself.
                // With a disc folder the game installs its data in hdd0\ the first time.
                if (File.Exists(r.Eboot)) { }
                else if (!string.IsNullOrEmpty(said) && (r.UseInstall(said) || r.UseInstall(Above(said)))) { }
                else if (!string.IsNullOrEmpty(said) && File.Exists(said + @"\PS3_GAME\USRDIR\EBOOT.elf")) r.GameDir = said;
                else foreach (string b in new[] { Path.GetDirectoryName(p), @"C:\Games\inFamous PC" }) if (r.UseInstall(b)) break;
            }
            return r;
        }

        static string Above(string d) { try { return Path.GetDirectoryName(d); } catch (Exception) { return null; } }      // null at the root of a disk, or if what is written there is no path

        /// <summary>base: a folder made by the inFAMOUSreborn installer (infamous-recomp\ next to the disc folder "Infamous ...").</summary>
        bool UseInstall(string b)
        {
            try
            {
                if (b == null || !Directory.Exists(b + @"\infamous-recomp")) return false;
                string disc = Directory.GetDirectories(b).FirstOrDefault(d => File.Exists(d + @"\PS3_GAME\USRDIR\EBOOT.elf")); if (disc == null) return false;
                Installed = true; GameDir = disc; Saves = b + @"\infamous-recomp\gamedata\dev_hdd0\home\00000001\savedata"; Flash = null;
                // its saves and its installed game data carry the id that version used, not the disc's
                string save = Directory.Exists(Saves) ? Directory.GetDirectories(Saves, "*_INFAMOUS_*").OrderByDescending(Directory.GetLastWriteTime).FirstOrDefault() : null;
                TitleId = save != null ? Path.GetFileName(save).Split('_')[0] : "BLES00000";
                if (Directory.Exists(disc + @"\game\" + TitleId)) Hdd0 = disc;      // else hdd0\ of our own: the game installs its data there once
                return true;
            }
            catch { return false; }
        }

        /// <summary>The id the engine will go by, found the way it finds it (cellGame.c): PS3_TITLE_ID in launch_env.txt, else TITLE_ID in the disc's PARAM.SFO
        /// (BCES00220 for the European disc, BCUS98119 for the American one). Null if neither can be read.</summary>
        public string GameId()
        {
            try
            {
                string set = File.Exists(EnvFile) ? File.ReadAllLines(EnvFile).LastOrDefault(x => x.StartsWith("PS3_TITLE_ID=")) : null; if (set != null) return set.Substring(13).Trim();
                byte[] d = File.ReadAllBytes(GameDir + @"\PS3_GAME\PARAM.SFO"); if (BitConverter.ToUInt32(d, 0) != 0x46535000) return null;      // "\0PSF"
                int keys = BitConverter.ToInt32(d, 8), data = BitConverter.ToInt32(d, 12), n = BitConverter.ToInt32(d, 16);
                for (int e = 20; n-- > 0; e += 16)
                {
                    int k = keys + BitConverter.ToUInt16(d, e); if (Encoding.ASCII.GetString(d, k, 9) != "TITLE_ID\0") continue;
                    string id = Encoding.ASCII.GetString(d, data + BitConverter.ToInt32(d, e + 12), BitConverter.ToInt32(d, e + 4)).TrimEnd('\0'); return Regex.IsMatch(id, @"^[A-Z]{4}\d{5}$") ? id : null;
                }
            }
            catch (Exception) { }
            return null;
        }

        /// <summary>Saves brought from another PC or another disc carry that one's id (an inFAMOUSreborn install uses BLES00000): the game here only sees those with its own.
        /// A folder whose name is taken is left alone, and so is everything while the id is not known (before the engine is unpacked, too).</summary>
        public void AdoptSaves()
        {
            string id; if (Dev || Installed || !File.Exists(EnvFile) || !Directory.Exists(Saves) || (id = GameId()) == null) return;
            foreach (string d in Directory.GetDirectories(Saves).OrderByDescending(Directory.GetLastWriteTime)) try
            {
                var m = Regex.Match(Path.GetFileName(d), @"^([A-Z]{4}\d{5})(_INFAMOUS_\w+)$"); string to = Saves + @"\" + id + m.Groups[2].Value;
                if (m.Success && m.Groups[1].Value != id && !Directory.Exists(to)) Directory.Move(d, to);
            }
            catch (Exception) { }
        }

        public bool Packed;
        /// <summary>What the game cannot start without and is not there.</summary>
        public List<string> Missing()
        {
            var l = new List<string>();
            foreach (string f in new[] { Exe, Eboot, Dev ? null : EnvFile })
                if (f != null && !File.Exists(f) && !Directory.Exists(f)) l.Add(f);
            if (Dev && DevEnv() == null) l.Add(EnvFile);
            return l;
        }

        string[] devEnv;
        /// <summary>launch_env.txt; in the project it comes from launch_env.py, which reads the build's manifest.</summary>
        public string[] EnvLines()
        {
            if (Dev) return DevEnv() ?? new string[0];
            return File.Exists(EnvFile) ? File.ReadAllLines(EnvFile) : new string[0];
        }
        string[] DevEnv()
        {
            if (devEnv != null) return devEnv;
            try
            {
                string py = Environment.GetEnvironmentVariable("RB_PYTHON") ?? "python";
                var si = new ProcessStartInfo(py, "\"" + Repo + "\\src\\launch_env.py\"") { UseShellExecute = false, RedirectStandardOutput = true, CreateNoWindow = true };
                using (var p = Process.Start(si))
                {
                    string s = p.StandardOutput.ReadToEnd(); p.WaitForExit();
                    if (p.ExitCode == 0 && s.Contains("=")) return devEnv = s.Split(new[] { "\r\n", "\n" }, StringSplitOptions.RemoveEmptyEntries);
                }
            }
            catch { }
            return File.Exists(EnvFile) ? devEnv = File.ReadAllLines(EnvFile) : null;
        }
    }

    /// <summary>K=V lines in the order they were found; keys we do not know stay where they are.</summary>
    sealed class Ini
    {
        readonly string path, header; readonly Encoding enc;
        public readonly List<KeyValuePair<string, string>> Items = new List<KeyValuePair<string, string>>();
        public Ini(string path, string header, Encoding enc) { this.path = path; this.header = header; this.enc = enc; Load(); }

        public void Load()
        {
            Items.Clear();
            if (!File.Exists(path)) return;
            foreach (string l in File.ReadAllLines(path, enc)) { var m = Regex.Match(l, @"^(\w+)=(.*)$"); if (m.Success) Set(m.Groups[1].Value, m.Groups[2].Value); }
        }
        int Find(string k) { return Items.FindIndex(x => string.Equals(x.Key, k, StringComparison.OrdinalIgnoreCase)); }
        public string Get(string k) { int i = Find(k); return i < 0 ? null : Items[i].Value; }
        public void Set(string k, string v)
        {
            int i = Find(k);
            if (v == null) { if (i >= 0) Items.RemoveAt(i); }
            else if (i < 0) Items.Add(new KeyValuePair<string, string>(k, v));
            else Items[i] = new KeyValuePair<string, string>(Items[i].Key, v);
        }
        public void Save()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var sb = new StringBuilder(header).Append("\r\n");
            foreach (var kv in Items) sb.Append(kv.Key).Append('=').Append(kv.Value).Append("\r\n");
            string tmp = path + ".tmp";
            File.WriteAllText(tmp, sb.ToString(), enc);
            if (File.Exists(path)) File.Replace(tmp, path, null); else File.Move(tmp, path);
        }
    }

    /// <summary>An ordered, case-insensitive map: a later value takes the place of an earlier one.</summary>
    sealed class Env
    {
        public readonly List<KeyValuePair<string, string>> Items = new List<KeyValuePair<string, string>>();
        public string this[string k]
        {
            get { int i = Items.FindIndex(x => string.Equals(x.Key, k, StringComparison.OrdinalIgnoreCase)); return i < 0 ? null : Items[i].Value; }
            set
            {
                int i = Items.FindIndex(x => string.Equals(x.Key, k, StringComparison.OrdinalIgnoreCase)); var kv = new KeyValuePair<string, string>(k, value);
                if (i < 0) Items.Add(kv); else Items[i] = kv;
            }
        }
    }

    /// <summary>What this PC has. The graphics card question takes Windows a moment, so it is asked once, on first use.</summary>
    static class Host
    {
        static string gpu, driver = "";
        static readonly object gate = new object();
        const RegexOptions IC = RegexOptions.IgnoreCase;

        public static string Gpu
        {
            get
            {
                lock (gate)
                {
                    if (gpu != null) return gpu;
                    string test = Environment.GetEnvironmentVariable("LAUNCHER_GPU");      // "name|driver version": to see the pages of another PC
                    if (!string.IsNullOrEmpty(test)) { var t = test.Split('|'); driver = t.Length > 1 ? t[1] : ""; return gpu = t[0]; }
                    var all = new List<string>(); var ver = new Dictionary<string, string>();
                    try
                    {
                        using (var q = new ManagementObjectSearcher("SELECT Name, DriverVersion FROM Win32_VideoController"))
                            foreach (ManagementObject o in q.Get()) { string n = o["Name"] as string; if (n != null) { all.Add(n); ver[n] = o["DriverVersion"] as string ?? ""; } }
                    }
                    catch { }
                    gpu = all.Where(n => Regex.IsMatch(n, "NVIDIA|AMD Radeon|Intel", IC)).OrderBy(n => Regex.IsMatch(n, @"RTX|GTX|RX \d|Arc.*[AB]\d{3}", IC) ? 0 : 1).FirstOrDefault() ?? "";
                    if (!ver.TryGetValue(gpu, out driver)) driver = "";
                    return gpu;
                }
            }
        }
        public static string Driver { get { string g = Gpu; return IsNvidia && NvidiaDriver > 0 ? NvidiaDriver.ToString("0.00", CultureInfo.InvariantCulture) : driver ?? ""; } }
        /// <summary>NVIDIA's own number for the driver (32.0.16.2124 = 621.24); 0 = not known.</summary>
        public static double NvidiaDriver
        {
            get
            {
                if (!IsNvidia) return 0; string d = Regex.Replace(driver ?? "", @"\D", ""); if (d.Length < 5) return 0;
                double v; return double.TryParse(d.Substring(d.Length - 5, 3) + "." + d.Substring(d.Length - 2), NumberStyles.Float, CultureInfo.InvariantCulture, out v) ? v : 0;
            }
        }
        /// <summary>DLSS runs on NVIDIA's RTX cards only; a GTX or an MX is NVIDIA's too and has none.</summary>
        public static bool HasDlss { get { return IsNvidia && Regex.IsMatch(Gpu, @"RTX", IC); } }
        static int shaders = -1;
        /// <summary>The newest shader model of the card and its driver, asked of Direct3D 12: 0x64 = 6.4 (XeSS wants that), 0x62 = 6.2 (FSR); 0 = not known, then nothing is left out.</summary>
        public static int ShaderModel
        {
            get
            {
                if (shaders >= 0) return shaders; string test = Environment.GetEnvironmentVariable("LAUNCHER_GPU"); if (!string.IsNullOrEmpty(test)) { var t = test.Split('|'); int v; return shaders = t.Length > 2 && int.TryParse(t[2].Replace(".", ""), NumberStyles.HexNumber, CultureInfo.InvariantCulture, out v) ? v : 0; }
                shaders = 0; try { shaders = Native.ShaderModel(); } catch (Exception) { } return shaders;
            }
        }
        /// <summary>Cards from before the arithmetic the upscalers are made for (AMD before RX 5000, NVIDIA before GTX 10): XeSS and FSR run there and may cost more than they give.</summary>
        public static bool OldCard { get { return Regex.IsMatch(Gpu, @"Radeon.*\b(HD|R[579]|RX [45]\d\d)\b|Radeon.*\bR[579]\b|\bGTX? ?[4-9]\d\d\b|\bGTX? ?[4-9]\d\dM\b", IC); } }
        public static bool HasXess { get { return ShaderModel == 0 || ShaderModel >= 0x64; } }
        public static bool HasFsr { get { return ShaderModel == 0 || ShaderModel >= 0x62; } }
        public static bool IsNvidia { get { return Regex.IsMatch(Gpu, @"NVIDIA|RTX", IC); } }
        public static bool IsArc { get { return Regex.IsMatch(Gpu, @"\bArc\b", IC); } }
        /// <summary>Graphics inside an AMD processor (handhelds, laptops): "AMD Radeon(TM) Graphics", "Radeon 780M", "Radeon 890M".</summary>
        public static bool IsApu { get { return Regex.IsMatch(Gpu, @"Radeon", IC) && !Regex.IsMatch(Gpu, @"\b(RX|R[579]|VII|Pro|HD)\b", IC); } }
        public static bool GamingGpu { get { return Regex.IsMatch(Gpu, @"RTX|GTX 1[06]|RX [5-9]\d{3}|Arc.*[AB][357]\d0", IC); } }
        public static string GpuShort { get { return Clean(Gpu); } }
        public static string Cpu
        {
            get
            {
                string s = Registry.GetValue(@"HKEY_LOCAL_MACHINE\HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString", "") as string;
                return Clean(s ?? "");
            }
        }
        static string Clean(string s) { return Regex.Replace(Regex.Replace(s, @"\((R|TM|C)\)|\bCPU\b|@.*$|®|™", "", IC), @"\s+", " ").Trim(); }
    }

    sealed class Config
    {
        public static readonly string[] Heights = { "720", "1080", "1440", "1800", "2160" };
        static readonly string[] Scales = { "1", "1.5", "2", "2.5", "3" };
        const string IniHeader = "; Project Conduit: opcoes (menu de pausa > Settings)";

        public readonly Paths P; Parts parts;
        /// <summary>DLSS, XeSS, FSR and the mod: what is there and how to get it.</summary>
        public Parts Parts { get { return parts ?? (parts = new Parts(Path.GetDirectoryName(P.Exe))); } }
        readonly Ini game;      // settings.ini: shared with the game's own menu, which rewrites it with its rows only
        readonly Ini own;       // launcher.ini: the switches that menu does not have, and the launcher's own notes
        public bool FirstRun { get { return game.Items.Count == 0; } }

        public Config(Paths p)
        {
            P = p;
            game = new Ini(p.SettingsIni, IniHeader, new ASCIIEncoding());
            own = new Ini(p.LauncherIni, "; Project Conduit launcher: opcoes que o menu do jogo nao tem", new UTF8Encoding(false));
            L.Set(own.Get("LAUNCHER_LANG") ?? "en");
            // VSync used to be written as off at the first start, as a default nobody chose; on is smoother (one refresh in ten showed an
            // old picture without it). Once; after that whatever is chosen stays.
            if (!FirstRun && own.Get("LAUNCHER_VSYNC") == null && game.Get("PRESENT_VSYNC") == "0") { game.Set("PRESENT_VSYNC", "1"); game.Save(); }
            if (!FirstRun) VsyncChosen();
            // the Remaster look was made anew: who had it (or the light one) gets the new one, once (main.cpp does the same when the game is started by itself)
            if (!FirstRun && game.Get("LOOK_V") != "2")
            {
                Func<string, string, bool> has = (k, v) => game.Get(k) == v;
                if (has("LOOK", "6") && (has("LIGHTS", "2") && has("MODERN", "3") && has("MATERIALS", "2") || has("LIGHTS", "1") && has("MODERN", "1") && has("MATERIALS", "1")))
                { game.Set("LOOK", "0"); game.Set("LIGHTS", "0"); game.Set("MODERN", "4"); }
                game.Set("LOOK_V", "2"); game.Save();
            }
            // until 0.3.6 bloom, haze and the blur of the distance were one setting, and that blur had a second one of its own in launcher.ini
            string soft = game.Get("PS3_SOFT"), blur = own.Get("DEPTH_BLUR");
            if (soft != null && game.Get("BLOOM") == null) { game.Set("BLOOM", soft); game.Set("HAZE", soft == "0" ? "0" : "1"); game.Set("FAR_BLUR", soft); }
            if (!FirstRun && (blur == "0" || blur == "2" && (game.Get("FAR_BLUR") ?? "0") == "0")) game.Set("FAR_BLUR", blur == "0" ? "2" : "1");      // whichever of the two took more of it away
            if (soft != null || !FirstRun && blur != null) { game.Set("PS3_SOFT", null); game.Save(); }
            if (!FirstRun && blur != null) { own.Set("DEPTH_BLUR", null); own.Save(); }
        }
        void VsyncChosen() { if (own.Get("LAUNCHER_VSYNC") == null) { own.Set("LAUNCHER_VSYNC", "1"); own.Save(); } }
        /// <summary>After a session: the game's menu may have changed settings.ini.</summary>
        public void Reload() { game.Load(); own.Load(); }

        // ---- values
        /// <summary>Keys the in-game menu keeps in settings.ini (s_mi in rsx_ui_overlay.c, load_settings_ini in main.cpp). Any other
        /// key the game would only see as an environment variable, and its menu would drop it from the file.</summary>
        static readonly HashSet<string> MenuKeys = new HashSet<string>(StringComparer.OrdinalIgnoreCase) {
            "FULLSCREEN", "PRESENT_VSYNC", "UI_FPS_CAP", "SHOW_FPS", "KBM_GLYPHS", "PAD_MOUSE_SPEED", "RES_SCALE", "ASPECT", "SHADOWS", "TEX_ANISO", "TEX_MIPS", "UPSCALER", "DLSS_PRESET", "FSR_FG", "PS3_LANG", "LOOK", "LIGHTS", "MODERN", "BLOOM", "HAZE", "FAR_BLUR", "TEX_HD", "MATERIALS", "SHADOW_HD", "SHADOW_DIST", "LOD_LIGHT", "CITY_BLOCKS", "MAP_ICONS", "CROWD", "LOW_LATENCY", "PRESENT_BUFFERS", "PAD_DZ_LEFT", "PAD_DZ_RIGHT", "PAD_CAM_ACCEL", "JUMP_HZ", "SKIP_INTRO", "HUD_NATIVE" };

        List<KeyValuePair<string, string>> Defaults(Options o)
        {
            bool strong = Host.GamingGpu; int hz = Native.RefreshRate();
            string res = (o == null ? null : o.Resolution) ?? (strong ? "1440" : "1080"); if (Host.IsApu) hz = Math.Max(hz, 61);     // 60 is what such a chip is asked for, whatever the screen
            int fps = o == null || o.Fps < 0 ? (strong ? 0 : 60) : o.Fps;
            var l = new List<KeyValuePair<string, string>>();
            Action<string, string> add = (k, v) => l.Add(new KeyValuePair<string, string>(k, v));
            add("FULLSCREEN", "1"); add("PRESENT_VSYNC", "1"); add("KBM_GLYPHS", "1"); add("PAD_MOUSE_SPEED", "450");
            add("SHADOWS", "1"); add("TEX_ANISO", "16"); add("TEX_MIPS", "1"); add("PS3_LANG", "english");
            if (Host.IsApu) add("UPSCALER", "fsr_quality");      // it draws 1280x800 and AMD's own upscaler makes 1920x1200 of it (OUT_SCALE below)
            add("RES_SCALE", Scale(res)); add("UI_FPS_CAP", (fps >= hz ? 0 : fps).ToString(CultureInfo.InvariantCulture));
            return l;
        }
        public static string Scale(string height) { return Scales[Array.IndexOf(Heights, height)]; }

        /// <summary>First start: the values for this PC.</summary>
        void EnsureDefaults() { if (FirstRun) foreach (var kv in Defaults(null)) game.Set(kv.Key, kv.Value); }

        Env baseEnv;
        /// <summary>Value in force: settings.ini, then launcher.ini, then what the build and the launcher set, then the code's default.</summary>
        public string Get(string key, string fallback)
        {
            EnsureDefaults();
            string v = game.Get(key) ?? own.Get(key);
            if (v != null) return v;
            return Base(key) ?? fallback;
        }
        string Base(string key)
        {
            if (baseEnv == null) { baseEnv = new Env(); Fixed(baseEnv); }
            string v = baseEnv[key]; return string.IsNullOrEmpty(v) ? null : v;
        }
        public void Set(string key, string value, string fallback)
        {
            EnsureDefaults();
            if (MenuKeys.Contains(key)) { game.Set(key, value); game.Save(); VsyncChosen(); return; }
            if (game.Get(key) != null) { game.Set(key, value); game.Save(); }       // someone wrote it there by hand: it wins, so it follows
            own.Set(key, value == (Base(key) ?? fallback) ? null : value); own.Save();
        }
        public string Note(string key) { return own.Get(key); }
        public void Note(string key, string value) { own.Set(key, value); own.Save(); }
        public void Reset()
        {
            foreach (var k in own.Items.Select(x => x.Key).Where(k => !k.StartsWith("LAUNCHER_") && !k.StartsWith("PLAY_")).ToList()) own.Set(k, null);
            foreach (var kv in Defaults(null)) game.Set(kv.Key, kv.Value);
            game.Save(); own.Save();
        }

        // ---- the game's environment, last one wins
        void Fixed(Env v)
        {
            foreach (string l in P.EnvLines()) { int i = l.IndexOf('='); string k = i < 0 ? l : l.Substring(0, i); if (k != "") v[k] = i < 0 ? null : l.Substring(i + 1); }
            v["PS3_HDD0_ROOT"] = P.Hdd0.Replace('\\', '/'); v["PS3_DEV_FLASH"] = P.Flash == null ? null : P.Flash.Replace('\\', '/'); if (P.TitleId != null) v["PS3_TITLE_ID"] = P.TitleId;
            v["PS3_VFS_ROOT"] = P.GameDir; v["SAVEDATA_ROOT"] = P.Saves;
            v["PS3_TITLE"] = "Project Conduit";
            v["VBLANK_HZ"] = "auto";
            v["LOD_CLASS_SCALE"] = "1";
            v["OUT_SCALE"] = OutScale();
            v["ASPECT"] = "auto";
            v["PAD_LIGHTBAR"] = "karma";
        }

        /// <summary>What the picture is enlarged to when the game is drawn smaller, by our own upscaler or by DLSS, XeSS and FSR: the size of the screen and no more, at most 1440p (1200p on a handheld's chip).
        /// It used to be 1440p on every PC: on a 1080p screen the card made a picture of 1440p only for Windows to shrink it again (seen on an R7 360, 31 December 2026).</summary>
        static string OutScale()
        {
            int w, h, hz; Native.Screen(out w, out h, out hz); double most = Host.IsApu ? 1.5 : 2, s = w > 0 && h > 0 ? Math.Min(w / 1280.0, h / 720.0) : most;
            return (s >= most - 0.01 ? most : s < 1.2 ? 1 : Math.Round(s, 3)).ToString(CultureInfo.InvariantCulture);
        }

        /// <summary>Everything the game gets. save: also write settings.ini, as a normal start does.</summary>
        public Env Build(Options o, bool save)
        {
            var v = new Env(); Fixed(v);
            foreach (var kv in own.Items) if (!kv.Key.StartsWith("LAUNCHER_") && !kv.Key.StartsWith("PLAY_")) v[kv.Key] = kv.Value;

            var set = new Env(); foreach (var kv in game.Items) set[kv.Key] = kv.Value;
            bool fresh = set.Items.Count == 0; int hz = Native.RefreshRate();
            if (fresh) foreach (var kv in Defaults(o)) set[kv.Key] = kv.Value;
            if (o.Resolution != null) set["RES_SCALE"] = Scale(o.Resolution);
            if (o.Fps >= 0) set["UI_FPS_CAP"] = (o.Fps == hz ? 0 : o.Fps).ToString(CultureInfo.InvariantCulture);
            if (o.Windowed) set["FULLSCREEN"] = "0";
            foreach (var kv in set.Items) v[kv.Key] = kv.Value;

            if (o.Unlimited)
            {   // measuring: no limit, telemetry on, nothing read from or written to settings.ini
                v["SETTINGS_INI"] = "0"; v["FULLSCREEN"] = "0"; v["RES_SCALE"] = set["RES_SCALE"] ?? Scale(Host.GamingGpu ? "1440" : "1080"); v["UI_FPS_CAP"] = "0";
                v["VBLANK_HZ"] = "1000"; v["PRESENT_VSYNC"] = "0"; v["PRESENT_TEARING"] = "1"; v["PS3_TELEM"] = "1";      // VSync is on by default since 0.3: left on, the test measured the screen
                if (o.Test)
                {   // the city of the title page, which is the same for everyone as long as there is no saved game: a folder of the test's own, kept empty
                    string none = P.Cwd + @"\teste-sem-gravacoes"; if (Directory.Exists(none)) Directory.Delete(none, true); Directory.CreateDirectory(none); v["SAVEDATA_ROOT"] = none; v["BENCHMARK"] = "1";
                }
            }
            else if (save) { foreach (var kv in set.Items) game.Set(kv.Key, kv.Value); game.Save(); VsyncChosen(); }
            foreach (string kv in o.Extra.Split(';')) { var m = Regex.Match(kv, @"^(\w+)=(.*)$"); if (m.Success) v[m.Groups[1].Value] = m.Groups[2].Value; }
            return v;
        }

        public static int HeightOf(string resScale)
        {
            double d; return double.TryParse(resScale, NumberStyles.Float, CultureInfo.InvariantCulture, out d) ? (int)Math.Round(720 * d) : 720;
        }
    }
}
