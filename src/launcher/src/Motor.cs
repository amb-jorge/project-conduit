// The engine files that travel inside ProjectConduit.exe (put there by pack.ps1) and their copy in motor\, next to the exe.
//
//   exe ... | deflated files ... | list (UTF-8) | list's offset, length (8 bytes each) | "INFPACK1"
//   list: "id <hash>", then "<offset> <packed> <size> <sha256> <path>" per file
//
// motor\instalado.txt says what is there: written last, so without it (or if a file is not as it says) the files are checked by
// hash and only the wrong ones are written again. New files are first written and checked in motor.novo\ and then renamed into
// place. Nothing outside motor\ is touched, except cache\shadercache\, filled once if there is none.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;

namespace Launcher
{
    /// <summary>A problem already put into words for the player: a title and what to do.</summary>
    sealed class Trouble : Exception
    {
        public readonly string Head, Advice, File;
        public Trouble(string head, string file, Exception inner, params object[] a) : base(L.F(head + ".d", a), inner) { Head = L.S(head); Advice = L.S(head + ".e"); File = file; }

        /// <summary>The errors that happen on other people's disks, in plain words; null for anything else.</summary>
        public static Trouble From(Exception e, string file)
        {
            if (e is Trouble) return (Trouble)e;
            int win = Marshal.GetHRForException(e) & 0xFFFF;
            if (win == 0x70 || win == 0x27) return new Trouble("i.space", file, e, "");
            if (e is IOException && (win == 32 || win == 33)) return new Trouble("i.busy", file, e);
            if (e is UnauthorizedAccessException || win == 19 || win == 5) return new Trouble("i.write", file, e);
            return null;
        }
    }

    sealed class Motor
    {
        sealed class Item { public long At, Packed, Size, Stamp; public string Hash, Path; }
        const string Magic = "INFPACK1", SeedPrefix = @"cache\";
        readonly string self, root, dir, fresh, note; readonly long end; readonly string id; readonly List<Item> files = new List<Item>(), seed = new List<Item>();

        /// <summary>The payload of this exe, or null when it has none.</summary>
        public static Motor Open(string root)
        {
            string self = Assembly.GetExecutingAssembly().Location; byte[] tail = new byte[24];
            using (var f = Read(self))
            {
                if (f.Length < 100) return null; f.Position = f.Length - 24; Fill(f, tail, 24);
                if (Encoding.ASCII.GetString(tail, 16, 8) != Magic) { if (f.Length > ProgramEnd(f) + 512) throw new Trouble("i.damaged", self, null); return null; }      // something after the program, but not a whole payload: cut short
                long at = BitConverter.ToInt64(tail, 0), n = BitConverter.ToInt64(tail, 8);
                if (at <= 0 || n <= 0 || n > 64 << 20 || at + n + 24 != f.Length) throw new Trouble("i.damaged", self, null);
                var b = new byte[n]; f.Position = at; Fill(f, b, (int)n);
                return new Motor(self, root, at, Encoding.UTF8.GetString(b));
            }
        }
        /// <summary>Where the program itself ends in the file, by its section table.</summary>
        static long ProgramEnd(FileStream f)
        {
            var b = new byte[4096]; f.Position = 0; Fill(f, b, (int)Math.Min(b.Length, f.Length)); int pe = BitConverter.ToInt32(b, 60), n = BitConverter.ToUInt16(b, pe + 6), at = pe + 24 + BitConverter.ToUInt16(b, pe + 20); long end = 0;
            for (int i = 0; i < n; i++) end = Math.Max(end, (long)BitConverter.ToUInt32(b, at + 40 * i + 16) + BitConverter.ToUInt32(b, at + 40 * i + 20)); return end;
        }
        Motor(string self, string root, long end, string list)
        {
            this.self = self; this.root = root; this.end = end; dir = root + @"\motor"; fresh = root + @"\motor.novo"; note = dir + @"\instalado.txt";
            foreach (string l in list.Split('\n'))
            {
                if (l.StartsWith("id ")) { id = l.Substring(3); continue; }
                string[] v = l.Split(new[] { ' ' }, 5); if (v.Length < 5) continue;
                var x = new Item { At = Num(v[0]), Packed = Num(v[1]), Size = Num(v[2]), Hash = v[3], Path = v[4] };
                if (Path.IsPathRooted(x.Path) || x.Path.Split('\\', '/').Contains("..") || x.At + x.Packed > end) throw new Trouble("i.damaged", self, null);
                if (x.Path.StartsWith(SeedPrefix, StringComparison.OrdinalIgnoreCase)) seed.Add(x); else files.Add(x);
            }
        }
        static long Num(string s) { return long.Parse(s, CultureInfo.InvariantCulture); }
        static FileStream Read(string p) { return new FileStream(p, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete, 1 << 16); }
        static void Fill(Stream s, byte[] b, int n) { int got = 0; while (got < n) { int r = s.Read(b, got, n - got); if (r <= 0) throw new EndOfStreamException(); got += r; } }

        // ---- is it there?
        Dictionary<string, Item> Noted(out string was)
        {
            var d = new Dictionary<string, Item>(StringComparer.OrdinalIgnoreCase); was = null;
            try
            {
                if (File.Exists(note)) foreach (string l in File.ReadAllLines(note, Encoding.UTF8))
                {
                    if (l.StartsWith("id ")) { was = l.Substring(3); continue; }
                    string[] v = l.Split(new[] { ' ' }, 4); if (v.Length == 4) d[v[3]] = new Item { Size = Num(v[0]), Stamp = Num(v[1]), Hash = v[2], Path = v[3] };
                }
            }
            catch (Exception) { d.Clear(); was = null; }                 // unreadable: as if it were not there
            return d;
        }
        /// <summary>True when motor\ is this payload, by the note, sizes and dates: no file is read.</summary>
        public bool Ready()
        {
            string was; var d = Noted(out was); if (was != id || SeedWanted()) return false;
            foreach (var x in files) { Item n; var i = new FileInfo(dir + "\\" + x.Path); if (!d.TryGetValue(x.Path, out n) || !i.Exists || i.Length != x.Size || n.Hash != x.Hash || i.LastWriteTimeUtc.Ticks != n.Stamp) return false; }
            return true;
        }
        bool SeedWanted() { string c = root + @"\cache\shadercache"; return seed.Count > 0 && !(Directory.Exists(c) && Directory.EnumerateFileSystemEntries(c).Any()); }

        /// <summary>A file straight from the payload: the font, before motor\ exists.</summary>
        public byte[] Peek(string path)
        {
            var x = files.Find(f => string.Equals(f.Path, path, StringComparison.OrdinalIgnoreCase)); if (x == null) return null;
            try { using (var o = new MemoryStream((int)x.Size)) { using (var f = Read(self)) Unpack(f, x, o, null); return o.ToArray(); } } catch (Exception) { return null; }
        }

        /// <summary>The installer (Installer.cs) carries the project's own files instead of an engine.</summary>
        public bool Has(string path) { return files.Any(f => string.Equals(f.Path, path, StringComparison.OrdinalIgnoreCase)); }
        /// <summary>Writes every file under to; those that are right already stay as they are.</summary>
        public void Extract(string to)
        {
            using (var f = Read(self)) foreach (var x in files)
            {
                string p = to + "\\" + x.Path; try
                {
                    if (File.Exists(p) && new FileInfo(p).Length == x.Size) using (var o = Read(p)) if (Hash(o, null) == x.Hash) continue;
                    Directory.CreateDirectory(Path.GetDirectoryName(p)); string h; using (var o = new FileStream(p + ".tmp", FileMode.Create, FileAccess.Write, FileShare.None)) h = Unpack(f, x, o, null);
                    if (h != x.Hash) { File.Delete(p + ".tmp"); throw new Trouble("i.damaged", self, null); }
                    if (File.Exists(p)) { File.SetAttributes(p, FileAttributes.Normal); File.Delete(p); } File.Move(p + ".tmp", p);
                }
                catch (Exception e) { throw Trouble.From(e, p) ?? e; }
            }
        }

        // ---- putting it there
        /// <summary>Makes motor\ this payload. step: 0..1 of the work. deep: check every file by hash even if it looks right. Returns how many files were written.</summary>
        public int Install(Action<double> step, bool deep)
        {
            FileStream gate = null; string lockFile = root + @"\motor.lock";
            try
            {
                try { gate = new FileStream(lockFile, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose); }
                catch (Exception e) { throw Trouble.From(e, root) ?? new Trouble("i.write", root, e); }
                return Work(step ?? (d => { }), deep);
            }
            catch (Exception e) { var t = Trouble.From(e, dir); if (t != null) throw t; throw; }
            finally { if (gate != null) gate.Dispose(); }
        }

        int Work(Action<double> step, bool deep)
        {
            string was; var noted = Noted(out was); long check = 0, write = 0; var good = new Dictionary<Item, long>(); var bad = new List<Item>(); var look = new List<Item>();
            foreach (var x in files)
            {
                var i = new FileInfo(dir + "\\" + x.Path); Item n;
                if (!i.Exists || i.Length != x.Size) bad.Add(x);
                else if (!deep && noted.TryGetValue(x.Path, out n) && n.Hash == x.Hash && n.Stamp == i.LastWriteTimeUtc.Ticks) good[x] = n.Stamp;
                else { look.Add(x); check += x.Size; }
            }
            write = bad.Sum(x => x.Size); double total = Math.Max(1, check * 0.5 + write), done = 0;       // reading is about twice as fast as writing
            foreach (var x in look)
            {
                bool same; using (var f = Read(dir + "\\" + x.Path)) same = Hash(f, n => { done += n * 0.5; step(done / total); }) == x.Hash;
                if (same) good[x] = new FileInfo(dir + "\\" + x.Path).LastWriteTimeUtc.Ticks; else { bad.Add(x); write += x.Size; total += x.Size; }
            }
            bool seedNow = SeedWanted(); if (seedNow) { long s = seed.Sum(x => x.Size); write += s; total += s; }
            var gone = noted.Keys.Where(k => !files.Any(x => string.Equals(x.Path, k, StringComparison.OrdinalIgnoreCase)) && !k.Split('\\', '/').Contains("..") && !Path.IsPathRooted(k)).ToList();

            // everything that can fail is tried before motor\ is touched
            foreach (var x in bad) Free(dir + "\\" + x.Path); foreach (string g in gone) Free(dir + "\\" + g);
            ulong left; if (write > 0 && Room(root, out left) && left < (ulong)write + (16 << 20)) throw new Trouble("i.space", root, null, L.F("i.need", Math.Ceiling((write + (16 << 20) - (double)left) / 1048576)));
            Drop(fresh);
            if (bad.Count > 0 || seedNow)
            {
                Directory.CreateDirectory(fresh);
                using (var f = Read(self)) foreach (var x in bad.Concat(seedNow ? seed : new List<Item>()))
                {
                    string to = fresh + "\\" + x.Path; Directory.CreateDirectory(Path.GetDirectoryName(to)); string h;
                    using (var o = new FileStream(to, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16)) { o.SetLength(x.Size); h = Unpack(f, x, o, n => { done += n; step(done / total); }); o.Flush(true); }
                    if (h != x.Hash) { Drop(fresh); throw new Trouble("i.damaged", self, null); }
                }
            }

            if (seedNow)
            {
                string c = root + @"\cache\shadercache"; Directory.CreateDirectory(root + @"\cache"); if (Directory.Exists(c)) Directory.Delete(c);
                Again(() => Directory.Move(fresh + @"\cache\shadercache", c)); Drop(fresh + @"\cache");
            }
            if (bad.Count > 0 || gone.Count > 0 || was != id)
            {
                if (!Directory.Exists(dir)) { Directory.CreateDirectory(fresh); Again(() => Directory.Move(fresh, dir)); }        // the first time: all at once
                else
                {
                    if (File.Exists(note)) File.Delete(note);              // from here to the end a start would check everything again
                    foreach (var x in bad)
                    {
                        string a = fresh + "\\" + x.Path, b = dir + "\\" + x.Path; Directory.CreateDirectory(Path.GetDirectoryName(b));
                        Again(() => { if (File.Exists(b)) { File.SetAttributes(b, FileAttributes.Normal); File.Replace(a, b, null, true); } else File.Move(a, b); });
                    }
                    foreach (string g in gone) { string p = dir + "\\" + g; if (File.Exists(p)) File.Delete(p); for (string q = Path.GetDirectoryName(p); q.Length > dir.Length && Directory.Exists(q) && !Directory.EnumerateFileSystemEntries(q).Any(); q = Path.GetDirectoryName(q)) Directory.Delete(q); }
                }
                foreach (var x in bad) good[x] = new FileInfo(dir + "\\" + x.Path).LastWriteTimeUtc.Ticks;
            }
            Drop(fresh);
            var sb = new StringBuilder("id " + id + "\r\n"); foreach (var x in files) sb.Append(x.Size.ToString(CultureInfo.InvariantCulture)).Append(' ').Append(good[x].ToString(CultureInfo.InvariantCulture)).Append(' ').Append(x.Hash).Append(' ').Append(x.Path).Append("\r\n");
            File.WriteAllText(note + ".tmp", sb.ToString(), new UTF8Encoding(false)); if (File.Exists(note)) File.Replace(note + ".tmp", note, null); else File.Move(note + ".tmp", note);
            step(1); return bad.Count + (seedNow ? seed.Count : 0);
        }

        /// <summary>Fails now if a file could not be replaced later (the game is open).</summary>
        static void Free(string p) { if (File.Exists(p)) using (new FileStream(p, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { } }
        static void Drop(string d) { if (Directory.Exists(d)) Again(() => Directory.Delete(d, true)); }
        /// <summary>An antivirus opens new programs for a moment: wait for it instead of giving up.</summary>
        static void Again(Action a)
        {
            for (int i = 0; ; i++) try { a(); return; } catch (Exception e) { if (i >= 40 || !(e is IOException || e is UnauthorizedAccessException) || e is DirectoryNotFoundException || e is FileNotFoundException) throw; Thread.Sleep(150); }
        }
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool GetDiskFreeSpaceEx(string d, out ulong free, out ulong total, out ulong all);
        static bool Room(string d, out ulong free) { ulong a, b; return GetDiskFreeSpaceEx(d, out free, out a, out b); }

        static string Hash(Stream s, Action<int> n) { return Copy(s, null, n); }
        static string Unpack(FileStream f, Item x, Stream o, Action<int> n)
        {
            f.Position = x.At; try { using (var z = new DeflateStream(new Part(f, x.Packed), CompressionMode.Decompress)) return Copy(z, o, n); } catch (InvalidDataException) { return ""; }
        }
        static string Copy(Stream s, Stream o, Action<int> n)
        {
            using (var h = SHA256.Create())
            {
                var b = new byte[1 << 18]; int r; while ((r = s.Read(b, 0, b.Length)) > 0) { h.TransformBlock(b, 0, r, null, 0); if (o != null) o.Write(b, 0, r); if (n != null) n(r); }
                h.TransformFinalBlock(b, 0, 0); return BitConverter.ToString(h.Hash).Replace("-", "").ToLowerInvariant();
            }
        }
        /// <summary>The next n bytes of a file as a stream of their own.</summary>
        sealed class Part : Stream
        {
            readonly Stream s; long left; public Part(Stream s, long n) { this.s = s; left = n; }
            public override int Read(byte[] b, int o, int c) { int r = left <= 0 ? 0 : s.Read(b, o, (int)Math.Min(c, left)); left -= r; return r; }
            public override bool CanRead { get { return true; } } public override bool CanSeek { get { return false; } } public override bool CanWrite { get { return false; } }
            public override long Length { get { throw new NotSupportedException(); } } public override long Position { get { throw new NotSupportedException(); } set { throw new NotSupportedException(); } }
            public override void Flush() { } public override long Seek(long a, SeekOrigin b) { throw new NotSupportedException(); } public override void SetLength(long v) { throw new NotSupportedException(); } public override void Write(byte[] b, int o, int c) { throw new NotSupportedException(); }
        }
    }
}
