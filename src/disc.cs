// Takes the game's folder out of a PS3 disc image (.iso), for dump.ps1 (Windows PowerShell compiles this file: C# 5, no other files needed).
// The image is only read. An image that is still encrypted needs the key of that disc, which its owner keeps beside it as <same name>.dkey.
//
// What is known about the format:
//   sector = 2048 bytes. Sector 0 says which sectors are never encrypted: how many ranges (32 bits, big-endian), then from byte 8 first and last sector of each.
//   All others are AES-128-CBC, each sector by itself, with the sector's number as the start value (big-endian, in the last bytes).
//   The files are listed as on any data disc: ISO 9660, with the real names in the Joliet list if there is one. Files over 4 GB come in several pieces.
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

public sealed class Ps3Disc : IDisposable
{
    public sealed class Item { public string Path; public long Size; public List<long> First = new List<long>(), Bytes = new List<long>(); }

    const int Sector = 2048;
    readonly FileStream file; readonly long sectors; readonly List<long[]> plain = new List<long[]>(); ICryptoTransform aes; Aes made;
    public readonly List<Item> Items = new List<Item>();
    /// <summary>TITLE_ID and TITLE of PARAM.SFO; "" if they cannot be read.</summary>
    public string Id = "", Title = "";
    /// <summary>"" = can be read; "key" = encrypted, and there is no key file; "badkey" = the key file is not this disc's; "short" = the end of the image is missing.</summary>
    public string Trouble = "";
    public bool Encrypted;

    public Ps3Disc(string iso)
    {
        file = new FileStream(iso, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16); sectors = file.Length / Sector;
        try
        {
            byte[] b = new byte[Sector]; Raw(0, 1, b); long n = Be(b, 0);
            if (n >= 1 && n <= 64) for (int i = 0; i < n; i++) { long a = Be(b, 8 + i * 8), z = Be(b, 12 + i * 8); if (z < a) { plain.Clear(); break; } plain.Add(new long[] { a, z }); }
            List();
            Item boot = Find("PS3_GAME/USRDIR/EBOOT.BIN"); if (boot == null) throw new InvalidDataException("no PS3_GAME/USRDIR/EBOOT.BIN");
            foreach (Item x in Items) if (Wanted(x)) for (int i = 0; i < x.First.Count; i++) if (x.First[i] + (x.Bytes[i] + Sector - 1) / Sector > sectors) { Trouble = "short"; return; }
            if (!Known(boot))
            {
                Encrypted = true; byte[] key = KeyBeside(iso);
                if (key == null) { Trouble = "key"; return; }
                made = Aes.Create(); made.Mode = CipherMode.ECB; made.Padding = PaddingMode.None; made.KeySize = 128; made.Key = key; aes = made.CreateDecryptor();
                if (!Known(boot)) { Trouble = "badkey"; return; }
            }
            Item sfo = Find("PS3_GAME/PARAM.SFO"); if (sfo != null && sfo.Size < 1 << 20) Sfo(All(sfo));
        }
        catch { Dispose(); throw; }
    }
    public void Dispose() { file.Dispose(); if (aes != null) aes.Dispose(); if (made != null) made.Dispose(); }

    /// <summary>The program starts as a signed PS3 program ("SCE") or as a plain one ("ELF"): then what was read is not encrypted by the disc.</summary>
    bool Known(Item boot) { byte[] b = Head(boot); return (b[0] == 'S' && b[1] == 'C' && b[2] == 'E' && b[3] == 0) || (b[0] == 0x7F && b[1] == 'E' && b[2] == 'L' && b[3] == 'F'); }
    byte[] Head(Item x) { byte[] b = new byte[Sector]; Read(x.First[0], 1, b); return b; }

    static byte[] KeyBeside(string iso)
    {
        string stem = Path.Combine(Path.GetDirectoryName(Path.GetFullPath(iso)), Path.GetFileNameWithoutExtension(iso));
        foreach (string e in new[] { ".dkey", ".key" })
        {
            if (!File.Exists(stem + e) || new FileInfo(stem + e).Length > 4096) continue; byte[] d = File.ReadAllBytes(stem + e); if (d.Length == 16) return d;
            string t = Encoding.ASCII.GetString(d).Trim(); if (t.Length != 32) continue; byte[] k = new byte[16]; bool good = true;
            for (int i = 0; i < 16 && good; i++) good = byte.TryParse(t.Substring(i * 2, 2), System.Globalization.NumberStyles.AllowHexSpecifier, null, out k[i]);
            if (good) return k;
        }
        return null;
    }

    // ---- sectors
    static long Be(byte[] b, int i) { return (long)b[i] << 24 | (long)b[i + 1] << 16 | (long)b[i + 2] << 8 | b[i + 3]; }
    static long Le(byte[] b, int i) { return (long)b[i + 3] << 24 | (long)b[i + 2] << 16 | (long)b[i + 1] << 8 | b[i]; }
    void Raw(long first, int count, byte[] b)
    {
        if (first < 0 || first + count > sectors) throw new EndOfStreamException("the image ends too early");
        file.Position = first * Sector; for (int n = 0; n < count * Sector; ) { int k = file.Read(b, n, count * Sector - n); if (k <= 0) throw new EndOfStreamException("the image ends too early"); n += k; }
    }
    bool Plain(long s) { foreach (long[] r in plain) if (s >= r[0] && s <= r[1]) return true; return false; }
    byte[] raw = new byte[0];
    void Read(long first, int count, byte[] b)
    {
        Raw(first, count, b); if (aes == null) return;
        // CBC by hand: the whole stretch through the plain cipher at once, then every block with the encrypted one before it. One call for each sector would take minutes
        if (raw.Length < count * Sector) raw = new byte[count * Sector]; Buffer.BlockCopy(b, 0, raw, 0, count * Sector);
        for (int i = 0; i < count; )
        {
            if (Plain(first + i)) { i++; continue; }
            int j = i + 1; while (j < count && !Plain(first + j)) j++;
            aes.TransformBlock(raw, i * Sector, (j - i) * Sector, b, i * Sector);
            for (int s = i; s < j; s++)
            {
                int o = s * Sector; long no = first + s; b[o + 12] ^= (byte)(no >> 24); b[o + 13] ^= (byte)(no >> 16); b[o + 14] ^= (byte)(no >> 8); b[o + 15] ^= (byte)no;
                for (int k = o + 16; k < o + Sector; k++) b[k] ^= raw[k - 16];
            }
            i = j;
        }
    }

    // ---- the list of files
    void List()
    {
        byte[] b = new byte[Sector]; long root = -1, size = 0; bool real = false;
        for (long s = 16; s < 64; s++)
        {
            Raw(s, 1, b); if (Encoding.ASCII.GetString(b, 1, 5) != "CD001" || b[0] == 255) break;
            bool joliet = b[0] == 2 && b[88] == 0x25 && b[89] == 0x2F && (b[90] == 0x40 || b[90] == 0x43 || b[90] == 0x45);
            if (b[0] == 1 && root < 0 || joliet && !real) { root = Le(b, 158); size = Le(b, 166); real = joliet; }
        }
        if (root < 0) throw new InvalidDataException("not a disc image");
        Folder(root, size, "", real, 0, new HashSet<long>());
    }
    void Folder(long first, long size, string at, bool real, int depth, HashSet<long> seen)
    {
        if (depth > 24 || size > 1 << 26 || !seen.Add(first)) throw new InvalidDataException("the list of files is damaged");
        int n = (int)((size + Sector - 1) / Sector); byte[] b = new byte[Math.Max(1, n) * Sector]; Raw(first, n, b); Item open = null;
        for (int s = 0; s < n; s++) for (int o = s * Sector; o + 33 < (s + 1) * Sector && b[o] != 0; o += b[o])
        {
            int len = b[o], k = b[o + 32]; if (len < 34 || o + len > (s + 1) * Sector || 33 + k > len) throw new InvalidDataException("the list of files is damaged");
            if (k == 1 && b[o + 33] < 2) continue;      // the folder itself, the one above
            string name = (real ? Encoding.BigEndianUnicode : Encoding.ASCII).GetString(b, o + 33, k); int cut = name.LastIndexOf(';'); if (cut > 0) name = name.Substring(0, cut); name = name.TrimEnd('.');
            if (name.Trim() == "" || name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0) throw new InvalidDataException("the list of files is damaged");      // also "..", "a\b", "c:": nothing may land outside the folder
            long lba = Le(b, o + 2) + b[o + 1], bytes = Le(b, o + 10); string path = at + name;
            if ((b[o + 25] & 2) != 0) { Folder(lba, bytes, path + "/", real, depth + 1, seen); continue; }
            if (open == null || open.Path != path) { open = new Item(); open.Path = path; Items.Add(open); }
            open.First.Add(lba); open.Bytes.Add(bytes); open.Size += bytes; if ((b[o + 25] & 0x80) == 0) open = null;      // 0x80: another piece follows
        }
    }
    public Item Find(string path) { foreach (Item x in Items) if (string.Equals(x.Path, path, StringComparison.OrdinalIgnoreCase)) return x; return null; }

    void Sfo(byte[] d)
    {
        try
        {
            if (Be(d, 0) != 0x00505346) return; int keys = (int)Le(d, 8), data = (int)Le(d, 12), n = (int)Le(d, 16);
            for (int e = 20; n-- > 0; e += 16)
            {
                int k = keys + (d[e] | d[e + 1] << 8), z = k; while (d[z] != 0) z++; string key = Encoding.ASCII.GetString(d, k, z - k); if (key != "TITLE_ID" && key != "TITLE") continue;
                string v = Encoding.UTF8.GetString(d, data + (int)Le(d, e + 12), (int)Le(d, e + 4)).TrimEnd('\0'); if (key == "TITLE") Title = v; else Id = v;
            }
        }
        catch (Exception) { }
    }

    // ---- files out
    byte[] All(Item x) { using (MemoryStream m = new MemoryStream()) { Copy(x, m, null); return m.ToArray(); } }
    readonly byte[] part = new byte[1024 * Sector];
    void Copy(Item x, Stream to, Action<int> did)
    {
        for (int i = 0; i < x.First.Count; i++)
        {
            long left = x.Bytes[i], at = x.First[i];
            while (left > 0) { int n = (int)Math.Min(left, part.Length); int s = (n + Sector - 1) / Sector; Read(at, s, part); to.Write(part, 0, n); at += s; left -= n; if (did != null) did(n); }
        }
    }
    /// <summary>One file, written beside its place first: a name without .part is always a whole file.</summary>
    void Write(Item x, string to, Action<int> did)
    {
        string p = Path.Combine(to, x.Path.Replace('/', '\\')); Directory.CreateDirectory(Path.GetDirectoryName(p));
        if (File.Exists(p) && new FileInfo(p).Length == x.Size) { if (did != null) for (long n = x.Size; n > 0; n -= 1 << 30) did((int)Math.Min(n, 1 << 30)); return; }
        using (FileStream f = new FileStream(p + ".part", FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16)) { f.SetLength(x.Size); Copy(x, f, did); }
        if (File.Exists(p)) File.Delete(p); File.Move(p + ".part", p);
    }
    /// <summary>What the game needs: PS3_GAME and the disc's own mark. The console's system update on the disc stays out.</summary>
    static bool Wanted(Item x) { return x.Path.StartsWith("PS3_GAME/", StringComparison.OrdinalIgnoreCase) || string.Equals(x.Path, "PS3_DISC.SFB", StringComparison.OrdinalIgnoreCase); }
    public long Bytes { get { long n = 0; foreach (Item x in Items) if (Wanted(x)) n += x.Size; return n; } }
    public int Count { get { int n = 0; foreach (Item x in Items) if (Wanted(x)) n++; return n; } }
    public void One(string path, string to) { Item x = Find(path); if (x == null) throw new FileNotFoundException(path); Write(x, to, null); }
    /// <summary>Everything; it goes on where it was stopped. Says how far it is, for the installer (ui) also as "@part 0.42".</summary>
    public void Extract(string to, bool ui)
    {
        long all = Bytes, done = 0; int last = Environment.TickCount;
        foreach (Item x in Items)
            if (Wanted(x)) Write(x, to, delegate(int n)
            {
                done += n; if (unchecked(Environment.TickCount - last) < (ui ? 900 : 5000)) return; last = Environment.TickCount;
                if (ui) Console.WriteLine("@part " + ((double)done / all).ToString("0.000", System.Globalization.CultureInfo.InvariantCulture)); Console.WriteLine((done >> 20) + " / " + (all >> 20) + " MB");
            });
    }
}
