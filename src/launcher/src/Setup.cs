// The installer: this same exe, named "Instalar...", next to the game's files (for a PC of your own; never share such a folder).
//   Instalar ProjectConduit.exe + game\ + hdd0\ (what the game would add when it installs itself) + hdd0-iguais.txt
// It copies the game to a folder of this PC, itself as ProjectConduit.exe, and leaves shortcuts. Files that are there already are kept, so it
// also carries on after an interruption. The game's own installed data (1.4 GB) are files of the disc once more: hard links to them.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;

namespace Launcher
{
    static class Setup
    {
        public static readonly string Self = Assembly.GetExecutingAssembly().Location;
        public static bool Wanted(string root)
        {
            string n = Path.GetFileNameWithoutExtension(Self);
            return (n.StartsWith("Instalar", StringComparison.OrdinalIgnoreCase) || n.StartsWith("Install", StringComparison.OrdinalIgnoreCase)) && File.Exists(root + @"\game\PS3_GAME\USRDIR\EBOOT.elf");
        }

        sealed class Job { public string From, To; public long Size; }
        static List<Job> Jobs(string root, string to)
        {
            var l = new List<Job>(); foreach (string d in new[] { "game", "hdd0", "saves", "texturas-hd" }) if (Directory.Exists(root + "\\" + d))
                foreach (var f in new DirectoryInfo(root + "\\" + d).EnumerateFiles("*", SearchOption.AllDirectories)) l.Add(new Job { From = f.FullName, To = to + f.FullName.Substring(root.Length), Size = f.Length });
            l.Add(new Job { From = Self, To = to + @"\ProjectConduit.exe", Size = new FileInfo(Self).Length }); return l;
        }
        static bool Same(Job j) { var a = new FileInfo(j.From); var b = new FileInfo(j.To); return b.Exists && a.Length == b.Length && Math.Abs((a.LastWriteTimeUtc - b.LastWriteTimeUtc).TotalSeconds) < 3; }
        // a save made on this PC is never replaced
        static bool Keep(Job j, string to) { return Same(j) || j.To.StartsWith(to + @"\saves\", StringComparison.OrdinalIgnoreCase) && File.Exists(j.To); }

        /// <summary>Bytes still to copy; what the engine unpacks at its first start is added.</summary>
        public static long Need(string root, string to) { return Jobs(root, to).Where(j => !Keep(j, to)).Sum(j => CanLink(j, to) ? 0 : j.Size) + (700L << 20); }
        /// <summary>The disc's files, which nothing ever writes, when the pack lies on the same NTFS disk (a zip opened there): the same file under a second
        /// name. At once, and no second 7 GB; the pack can be deleted afterwards all the same.</summary>
        static bool CanLink(Job j, string to)
        {
            if (!(j.To.StartsWith(to + @"\game\", StringComparison.OrdinalIgnoreCase) || j.To.StartsWith(to + @"\texturas-hd\", StringComparison.OrdinalIgnoreCase)) || !string.Equals(Path.GetPathRoot(j.From), Path.GetPathRoot(j.To), StringComparison.OrdinalIgnoreCase)) return false;
            try { return new DriveInfo(Path.GetPathRoot(j.To)).DriveFormat == "NTFS"; } catch { return false; }
        }
        public static long FreeAt(string to) { try { return new DriveInfo(Path.GetPathRoot(to)).AvailableFreeSpace; } catch { return 0; } }
        /// <summary>One folder per disk of this PC, the system's first; the disk the installer is on only if it is a fixed one.</summary>
        public static List<string> Places()
        {
            string test = Environment.GetEnvironmentVariable("LAUNCHER_PLACE"); if (!string.IsNullOrEmpty(test)) return new List<string> { test };      // to try the page without touching the real folders
            string sys = Path.GetPathRoot(Environment.SystemDirectory); var l = new List<string>();
            foreach (var d in DriveInfo.GetDrives()) try { if (d.DriveType == DriveType.Fixed && d.IsReady && d.DriveFormat == "NTFS") l.Add(d.Name); } catch { }
            return l.OrderBy(x => string.Equals(x, sys, StringComparison.OrdinalIgnoreCase) ? 0 : 1).ThenBy(x => x).Select(x => x + @"Games\inFamous").ToList();
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool CreateHardLink(string made, string existing, IntPtr none);
        [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint f);
        [DllImport("shell32.dll")] static extern void SHChangeNotify(int what, uint f, IntPtr a, IntPtr b);

        public static void Run(string root, string to, bool desktop, bool menu, Action<double> step)
        {
            SetThreadExecutionState(0x80000003);      // a handheld would go to sleep half-way
            try
            {
                var all = Jobs(root, to); var todo = all.Where(j => !Keep(j, to)).ToList(); long need = Need(root, to), free = FreeAt(to);
                if (free < need) throw new Trouble("i.space", to, null, L.F("i.need", Math.Ceiling((need - free) / 1048576.0)));
                double total = Math.Max(1, todo.Sum(j => j.Size)), done = 0; var b = new byte[4 << 20]; Directory.CreateDirectory(to);
                foreach (var j in todo)
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(j.To)); string tmp = j.To + ".tmp"; long n = 0;
                    if (CanLink(j, to))
                    {
                        if (File.Exists(j.To)) { File.SetAttributes(j.To, FileAttributes.Normal); File.Delete(j.To); }
                        if (CreateHardLink(j.To, j.From, IntPtr.Zero)) { done += j.Size; step(Math.Min(0.995, done / total)); continue; }
                    }
                    try
                    {
                        using (var a = new FileStream(j.From, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 1 << 16, FileOptions.SequentialScan)) using (var o = new FileStream(tmp, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16))
                        { int r; while ((r = a.Read(b, 0, b.Length)) > 0) { o.Write(b, 0, r); n += r; done += r; step(Math.Min(0.995, done / total)); } }
                        if (n != j.Size) throw new IOException("short copy: " + j.From);
                        File.SetLastWriteTimeUtc(tmp, File.GetLastWriteTimeUtc(j.From)); if (File.Exists(j.To)) { File.SetAttributes(j.To, FileAttributes.Normal); File.Delete(j.To); } File.Move(tmp, j.To);
                    }
                    catch (Exception e) { try { File.Delete(tmp); } catch { } throw Trouble.From(e, j.To) ?? e; }
                }
                Links(root, to); if (menu) Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.Programs), to); if (desktop) Shortcut(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), to); step(1);
            }
            finally { SetThreadExecutionState(0x80000000); }
        }

        /// <summary>hdd0-iguais.txt: "file under hdd0\" TAB "the same file under game\".</summary>
        static void Links(string root, string to)
        {
            string list = root + @"\hdd0-iguais.txt"; if (!File.Exists(list)) return;
            foreach (string s in File.ReadAllLines(list, Encoding.UTF8))
            {
                var v = s.Split('\t'); if (v.Length != 2 || v[0].Contains("..") || v[1].Contains("..")) continue; string a = to + @"\hdd0\" + v[0], b = to + @"\game\" + v[1];
                if (File.Exists(a) && new FileInfo(a).Length == new FileInfo(b).Length) continue;
                Directory.CreateDirectory(Path.GetDirectoryName(a)); if (File.Exists(a)) File.Delete(a); if (!CreateHardLink(a, b, IntPtr.Zero)) File.Copy(b, a);
            }
        }

        public static void Shortcut(string where, string to)
        {
            try
            {
                object sh = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell")); const BindingFlags call = BindingFlags.InvokeMethod, set = BindingFlags.SetProperty;
                object k = sh.GetType().InvokeMember("CreateShortcut", call, null, sh, new object[] { where + @"\Project Conduit.lnk" });
                foreach (var kv in new[] { new[] { "TargetPath", to + @"\ProjectConduit.exe" }, new[] { "WorkingDirectory", to }, new[] { "Description", "Project Conduit" } }) k.GetType().InvokeMember(kv[0], set, null, k, new object[] { kv[1] });
                k.GetType().InvokeMember("Save", call, null, k, null);
                SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);      // Windows keeps the old picture of a program that was updated: ask it to look again
            }
            catch (Exception) { }      // no shortcut is no reason to stop: the game is there
        }
    }
}
