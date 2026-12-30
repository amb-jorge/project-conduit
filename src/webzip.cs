// Takes chosen files out of a zip on a web server without downloading the rest of it, for tools.ps1 (Windows PowerShell compiles this file: C# 5).
// Microsoft's package with the Clang compiler has 2.2 GB, of which 70 MB are needed here. A zip has its list at the end and every file by itself, and the servers give any part
// of a file that is asked for. What arrives is checked as a set: the SHA-256 over the sorted "path|SHA-256" lines of all chosen files has to be the one in tools.txt.
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

public static class WebZip
{
    /// <summary>All bytes received so far, and how many are expected in all (for "@part").</summary>
    public static long Received, Expected; static int said;

    /// <summary>A file on a server, read in blocks where it is needed.</summary>
    sealed class Web : Stream
    {
        readonly string url; string at; long length, pos, start; byte[] block = new byte[0];
        public List<long[]> Runs = new List<long[]>();      // the stretches that will be read: a block goes on to the end of its stretch, 8 MB at most
        public Web(string url) { this.url = url; at = url; Block(0, 1); }
        void Block(long from, int count)
        {
            for (int go = 0; ; go++)
                try
                {
                    var r = (HttpWebRequest)WebRequest.Create(at); r.AddRange(from, from + count - 1); r.Timeout = r.ReadWriteTimeout = 60000; r.UserAgent = "setup"; r.KeepAlive = true;
                    using (var a = (HttpWebResponse)r.GetResponse())
                    {
                        if (a.ResponseUri.Scheme != "https") throw new IOException("not https: " + a.ResponseUri);
                        if (a.StatusCode != HttpStatusCode.PartialContent) throw new IOException("the server does not give parts of a file: " + url);
                        string range = a.Headers["Content-Range"]; length = long.Parse(range.Substring(range.LastIndexOf('/') + 1)); at = a.ResponseUri.AbsoluteUri;
                        var b = new byte[(int)a.ContentLength]; using (var s = a.GetResponseStream()) for (int n = 0; n < b.Length; ) { int k = s.Read(b, n, b.Length - n); if (k <= 0) throw new IOException("the connection ended"); n += k; Tell(k); }
                        block = b; start = from; return;
                    }
                }
                catch (Exception e) { if (go == 4 || !(e is WebException || e is IOException)) throw; at = url; Thread.Sleep(1500 << go); }      // an address that a server gave us (GitHub does) works for some minutes only: back to the first one
        }
        static void Tell(int n)
        {
            Received += n; if (Expected == 0 || unchecked(Environment.TickCount - said) < 900) return; said = Environment.TickCount;
            Console.WriteLine("@part " + Math.Min(0.99, (double)Received / Expected).ToString("0.000", System.Globalization.CultureInfo.InvariantCulture)); Console.WriteLine((Received >> 20) + " / " + (Expected >> 20) + " MB");
        }
        public override int Read(byte[] b, int o, int n)
        {
            if (pos >= length || n == 0) return 0;
            if (pos < start || pos >= start + block.Length) { long k = 1 << 16; foreach (var r in Runs) if (pos >= r[0] && pos < r[1]) k = Math.Max(k, Math.Min(8 << 20, r[1] - pos)); Block(pos, (int)Math.Min(length - pos, Math.Max(n, k))); }
            int c = (int)Math.Min(n, start + block.Length - pos); Buffer.BlockCopy(block, (int)(pos - start), b, o, c); pos += c; return c;
        }
        public override long Seek(long o, SeekOrigin w) { return pos = w == SeekOrigin.Begin ? o : w == SeekOrigin.Current ? pos + o : length + o; }
        public override long Position { get { return pos; } set { pos = value; } }
        public override long Length { get { return length; } }
        public override bool CanRead { get { return true; } }
        public override bool CanSeek { get { return true; } }
        public override bool CanWrite { get { return false; } }
        public override void Flush() { }
        public override void SetLength(long n) { throw new NotSupportedException(); }
        public override void Write(byte[] b, int o, int n) { throw new NotSupportedException(); }
    }

    static string Hex(byte[] b) { return BitConverter.ToString(b).Replace("-", "").ToLowerInvariant(); }

    /// <summary>The files whose path in the zip fits want go to the folder to, without the first characters strip of their path. Returns the check sum of the set.</summary>
    public static string Get(string url, string want, string strip, string to)
    {
        ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12; to = Path.GetFullPath(to).TrimEnd('\\') + "\\"; var lines = new List<string>(); var rx = new Regex(want);
        using (var web = new Web(url)) using (var zip = new ZipArchive(web, ZipArchiveMode.Read)) using (var sha = SHA256.Create())
        {
            var buf = new byte[1 << 16];
            // in the order they lie in the file, and neighbours in one go (.NET knows where they are, but does not say it openly; without it, it is only slower)
            var where = typeof(ZipArchiveEntry).GetField("_offsetOfLocalHeader", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            var all = new List<ZipArchiveEntry>(); foreach (var x in zip.Entries) if (!x.FullName.EndsWith("/") && x.FullName.StartsWith(strip, StringComparison.Ordinal) && rx.IsMatch(x.FullName)) all.Add(x);
            if (where != null)
            {
                all.Sort((x, y) => Convert.ToInt64(where.GetValue(x)).CompareTo(Convert.ToInt64(where.GetValue(y))));
                foreach (var x in all) { long a = Convert.ToInt64(where.GetValue(x)), e = a + x.CompressedLength + 2 * x.FullName.Length + 200; var last = web.Runs.Count == 0 ? null : web.Runs[web.Runs.Count - 1]; if (last != null && a - last[1] < 1 << 18) last[1] = e; else web.Runs.Add(new[] { a, e }); }
            }
            foreach (var x in all)
            {
                string name = x.FullName.Substring(strip.Length), p = Path.GetFullPath(to + name.Replace('/', '\\')); if (!p.StartsWith(to, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("a path outside the folder: " + name);
                Directory.CreateDirectory(Path.GetDirectoryName(p)); sha.Initialize();
                using (var i = x.Open()) using (var o = new FileStream(p, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16)) { int n; while ((n = i.Read(buf, 0, buf.Length)) > 0) { o.Write(buf, 0, n); sha.TransformBlock(buf, 0, n, null, 0); } sha.TransformFinalBlock(buf, 0, 0); }
                File.SetLastWriteTime(p, x.LastWriteTime.DateTime);      // the date it has there: tools that are fetched again do not look newer than what was built with them
                lines.Add(name + "|" + Hex(sha.Hash));
            }
        }
        lines.Sort(StringComparer.Ordinal); using (var sha = SHA256.Create()) return Hex(sha.ComputeHash(Encoding.UTF8.GetBytes(string.Join("\n", lines.ToArray()))));
    }
}
