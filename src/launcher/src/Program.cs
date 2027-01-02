// Project Conduit launcher: entry point and command line.
//   ProjectConduit.exe                      the menus
//   ProjectConduit.exe --play               starts the game with the saved settings, without a window unless something goes wrong
//   ProjectConduit.exe --dry-run            writes the command line and environment a start would use to logs\dry-run.txt
//   ProjectConduit.exe --updates [get]      looks for a new version without a window, and downloads it; the answer goes to logs\updates.txt
//   ProjectConduit.exe --get dlss,xess,fsr,mfg   downloads those components without a window; the result goes to logs\components.txt
//   Project-Conduit-Setup.exe                (this exe with the project's files inside, make_setup.ps1) the installer, Installer.cs; --install <game> <folder> [dlss,xess,fsr,mfg|none] [temp|keep]: without its window (the last one: missing tools)
//   Project-Conduit-Setup.exe --update <folder|-> <game> <components> <launcher's folder>   a new version over an old one, started by the launcher's Updates page (Updates.cs)
//   ... --dev                         the project's folders instead of the portable ones (work\, build\)
//   ... --resolucao 1440 --fps 60 --janela --sem-limite --extra "K=V;K=V"      with --play / --dry-run: the same choices by hand
//   Instalar ProjectConduit.exe             (this exe under that name, next to game\) the installer, Setup.cs; --para <folder>: without its window
//   ProjectConduit.exe --shot <page>[:row] <file.png> [w h] [--pad-demo ps4|ps5|switch|xbox|xbox360[-idle]] [--no-game-font] [--lang en]
//                                     draws a page to a picture: main ecra imagem qualidade escala jogo avancado comando gravacoes repor componentes componente descarregar extras trofeus
//                                     teste erro falta confirmar preparar problema
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Versioning;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows;

[assembly: AssemblyTitle("Project Conduit")]
[assembly: AssemblyDescription("Project Conduit: launcher and installer")]
[assembly: AssemblyProduct("Project Conduit")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]
[assembly: TargetFramework(".NETFramework,Version=v4.8", FrameworkDisplayName = ".NET Framework 4.8")]   // WPF's 4.8 behaviour (per-monitor DPI)

namespace Launcher
{
    sealed class Options
    {
        public bool Dev, DryRun, Play, Unlimited, Windowed, NoGameFont, Setup;
        public string Resolution;                 // 720 1080 1440 1800 2160, null = saved / automatic
        public int Fps = -1;                      // -1 = saved / automatic, 0 = the monitor's rate
        public bool Test;                         // the performance test that plays by itself (benchmark.cpp); goes with Unlimited
        public string Extra = "";                 // "K=V;K=V"
        public string ShotPage, ShotFile, PadDemo, Lang, To, Get, Textures, Updates, Keys; public string[] Install, Update;
        public int ShotW = 1920, ShotH = 1080;

        public static Options Parse(string[] a)
        {
            var o = new Options();
            for (int i = 0; i < a.Length; i++)
            {
                string k = a[i].TrimStart('-', '/').ToLowerInvariant();
                Func<string> next = () => i + 1 < a.Length ? a[++i] : "";
                switch (k)
                {
                    case "dev": o.Dev = true; break;
                    case "dry-run": o.DryRun = true; break;
                    case "play": o.Play = true; break;
                    case "semlimite": case "sem-limite": o.Unlimited = true; break;
                    case "janela": o.Windowed = true; break;
                    case "resolucao": { string v = next(); if (v != "auto" && Array.IndexOf(Config.Heights, v) >= 0) o.Resolution = v; break; }
                    case "fps": { int v; if (int.TryParse(next(), NumberStyles.Integer, CultureInfo.InvariantCulture, out v)) o.Fps = v; break; }
                    case "extra": o.Extra = next(); break;
                    case "para": o.To = next(); break;                  // the installer without its window: --para "D:\Games\inFamous"
                    case "install": { string g = next(), t = next(); o.Install = new[] { g, t, i + 1 < a.Length && !a[i + 1].StartsWith("-") ? next() : "", i + 1 < a.Length && (a[i + 1] == "temp" || a[i + 1] == "keep") ? next() : "" }; break; }      // Project-Conduit-Setup.exe without its window
                    case "update": o.Update = new[] { next(), next(), next(), next() }; break;      // the installer started by the launcher (Updates.cs): folder it was built in or -, game, components, folder of the old ProjectConduit.exe
                    case "updates": o.Updates = i + 1 < a.Length && !a[i + 1].StartsWith("-") ? next() : "look"; break;      // --updates [get]: looks for a new version (and downloads it) without a window; the answer goes to logs\updates.txt
                    case "textures": o.Textures = next(); break;        // --textures game|remaster|both[,nofar]: makes the HD textures without a window, or goes on with them; logs\textures.txt says how far it is
                    case "keys": o.Keys = next(); break;                // --keys down,down,ok,20: presses them by itself, a number = seconds of waiting (tests with the window behind others)
                    case "get": o.Get = next(); break;                  // --get dlss,xess,fsr,mfg: downloads those components without a window
                    case "shot":
                        o.ShotPage = next(); o.ShotFile = next();
                        if (i + 2 < a.Length && Regex.IsMatch(a[i + 1], @"^\d+$") && Regex.IsMatch(a[i + 2], @"^\d+$")) { o.ShotW = int.Parse(next()); o.ShotH = int.Parse(next()); }
                        break;
                    case "pad-demo": o.PadDemo = next(); break;         // with --shot: draw a made-up controller state
                    case "no-game-font": o.NoGameFont = true; break;    // with --shot: check the fallback font
                    case "lang": o.Lang = next(); break;
                }
            }
            return o;
        }
    }

    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            var o = Options.Parse(args);
            CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
            Thread.CurrentThread.CurrentCulture = CultureInfo.InvariantCulture;
            // does this exe carry the engine, and is its copy in motor\ up to date?
            string root = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location); Motor motor = null; bool prepare = false;
            Builder builder = null; if (!o.Dev) try { motor = Motor.Open(root); if (motor != null && motor.Has("setup.ps1")) { builder = new Builder(motor); motor = null; } prepare = motor != null && !motor.Ready(); } catch (Exception) { prepare = true; }     // damaged: the window says so
            var paths = Paths.Find(o.Dev, motor != null || prepare);
            if (motor != null && Launcher.Setup.Wanted(root) && !o.DryRun && !o.Play)
            {
                if (!string.IsNullOrEmpty(o.To)) try { Launcher.Setup.Run(root, Path.GetFullPath(o.To).TrimEnd('\\'), false, false, d => { }); return 0; } catch (Exception e) { Console.Error.WriteLine(e.Message); return 1; }
                o.Setup = true;      // the engine stays packed; only the controller library is taken out, to choose with the controller
                try { string t = Path.Combine(Path.GetTempPath(), "inFamous_instalar"); Directory.CreateDirectory(t); File.WriteAllBytes(t + @"\SDL3.dll", motor.Peek("SDL3.dll")); paths.SdlCopy = t + @"\SDL3.dll"; } catch (Exception) { }
            }
            if (!o.Setup && builder == null) paths.AdoptSaves();
            var cfg = new Config(paths);
            if (!string.IsNullOrEmpty(o.Lang)) L.Set(o.Lang);

            if (builder != null && o.Install != null) return builder.Quiet(o.Install[0], Path.GetFullPath(o.Install[1]).TrimEnd('\\'), o.Install[2], o.Install[3]);
            if (o.Get != null)
            {
                var said = new List<string>(); bool good = true;
                foreach (string id in o.Get.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries))
                {
                    var p = cfg.Parts.Find(id); if (p == null) { said.Add(id + ": unknown"); good = false; continue; }
                    cfg.Parts.Look(p); var clock = Stopwatch.StartNew(); bool had = p.State == PartState.Fine;
                    if (!had) { foreach (var x in cfg.Parts.Lacking(p)) if (!o.Get.Split(',').Contains(x.Id)) said.Add(id + " also needs " + x.Id); cfg.Parts.Get(p); while (p.State == PartState.Busy || p.State == PartState.Unknown) Thread.Sleep(50); }
                    said.Add(string.Format("{0}: {1}{2}{3}", id, p.State, had ? ", was there" : ", " + clock.ElapsedMilliseconds + " ms", p.Error == null ? "" : ", " + p.Error)); good &= p.State == PartState.Fine;
                }
                Directory.CreateDirectory(paths.Logs); File.WriteAllLines(Path.Combine(paths.Logs, "components.txt"), said); return good ? 0 : 1;
            }
            if (o.Textures != null)
            {
                Directory.CreateDirectory(paths.Logs); var m = new TexMaker(cfg); string log = Path.Combine(paths.Logs, "textures.txt"); var clock = Stopwatch.StartNew(); if (!m.Can) { File.WriteAllText(log, "motor\\texhd.exe is missing\r\n"); return 1; }
                if (m.State == MakeState.Paused) m.Go(); else m.Start(o.Textures.StartsWith("both") ? 3 : o.Textures.StartsWith("remaster") ? 2 : 1, !o.Textures.EndsWith(",nofar"));
                do { Thread.Sleep(m.Working ? 1000 : 0); try { File.WriteAllText(log, string.Format(System.Globalization.CultureInfo.InvariantCulture, "{0} {1:0.00} % {2}/{3} {4:0} s, {5:0} s left: {6} {7}\r\n", m.State, m.Done * 100, m.Count, m.All, clock.Elapsed.TotalSeconds, m.SecondsLeft, m.Step, m.Error)); } catch (IOException) { } } while (m.Working);
                return m.State == MakeState.Done ? 0 : 1;
            }
            if (o.Updates != null)
            {
                var u = new Updates(cfg); u.Look(); while (u.State == NewState.Looking) Thread.Sleep(50); string said = "version " + u.Here + ", newest " + u.New + ": " + u.State;
                if (o.Updates == "get" && u.State == NewState.Found) { u.Get(() => { }); while (u.State == NewState.Getting) Thread.Sleep(50); said += ", then " + u.State; }
                Directory.CreateDirectory(paths.Logs); File.WriteAllText(Path.Combine(paths.Logs, "updates.txt"), said + (u.Error == null ? "" : ": " + u.Error) + "\r\n"); return u.State == NewState.Offline || u.State == NewState.Failed ? 1 : 0;
            }
            if (o.DryRun)
            {
                string state = motor == null ? null : "ready"; var clock = Stopwatch.StartNew();
                if (prepare) try { state = Motor.Open(root).Install(null, false) + " files written in " + clock.ElapsedMilliseconds + " ms"; } catch (Exception e) { state = "FAILED: " + e.Message; }
                Directory.CreateDirectory(paths.Logs);
                File.WriteAllText(Path.Combine(paths.Logs, "dry-run.txt"), Game.Describe(cfg, o, state));
                return state != null && state.StartsWith("FAILED") ? 1 : 0;
            }
            if (o.NoGameFont) GameFont.Load(null); else if (prepare && motor != null) GameFont.Load(null, motor.Peek(@"assets\ui_font.bin")); else GameFont.Load(paths.UiFont);
            var app = new Application { ShutdownMode = ShutdownMode.OnExplicitShutdown };
            if (o.ShotPage != null) return Shot.Run(cfg, o, builder);

            bool first;
            using (var one = new Mutex(true, "inFamousLauncher_" + (uint)paths.Root.ToLowerInvariant().GetHashCode(), out first))
            {
                if (!first) { if (!Native.RaiseOther()) MessageBox.Show(L.S("m.running") + ". " + L.S("m.running.d"), "Project Conduit", MessageBoxButton.OK, MessageBoxImage.Information); return 0; }
                app.DispatcherUnhandledException += (s, e) =>
                {
                    try { Directory.CreateDirectory(paths.Logs); File.AppendAllText(Path.Combine(paths.Logs, "launcher.err.txt"), DateTime.Now.ToString("s") + " " + e.Exception + "\r\n"); } catch { }
                    e.Handled = true;
                    var t = Trouble.From(e.Exception, paths.Root);
                    MessageBox.Show(t != null ? t.Head + ".\n" + t.Advice : L.S("crash") + "\n\n" + e.Exception.Message, "Project Conduit", MessageBoxButton.OK, MessageBoxImage.Warning);
                };
                var w = new MainWindow(cfg, o, prepare, builder);
                app.MainWindow = w;
                w.Closed += (s, e) => app.Shutdown();
                if (o.Play) w.PlayAtOnce(); else w.Show();
                app.Run();
                return w.ExitCode;
            }
        }
    }
}
