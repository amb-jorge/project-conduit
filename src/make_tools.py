"""Writes tools.txt: where tools.ps1 gets Git, Python and the C++ tools, which files of each package, and the check sum that they have to have.
  python make_tools.py      (for new versions change the names below)
Reads Microsoft's list of today and every chosen file once (200 MB). The check sum is the SHA-256 of the sorted "path|SHA-256 of the file" lines, as in webzip.cs."""
import hashlib, io, json, os, re, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
NUGET = "https://api.nuget.org/v3-flatcontainer/%s/%s/%s.%s.nupkg"; nuget = lambda n, v: NUGET % (n, v, n, v)
SDK = "10.0.26100.9457"; W = "10.0.26100.0"
# tool, package (an address, or the id in Microsoft's list and the kind of PC), files, what is cut off their path, folder in tools\
ROWS = [
    ("git", "https://github.com/git-for-windows/git/releases/download/v2.56.1.windows.2/MinGit-2.56.1.2-64-bit.zip", r".", "", "git"),
    ("python", nuget("python", "3.13.17"), r"^tools/(?!include/|libs/)", "tools/", "python"),
    ("cpp", ("Microsoft.VisualStudio.VC.Llvm.Clang", None), r"^Contents/VC/Tools/Llvm/x64/(bin/((clang-cl|lld-link|llvm-(lib|mt|rc|profdata))\.exe|(msvcp140|vcruntime140)\w*\.dll)$|lib/clang/19/(include/|lib/windows/clang_rt\.builtins))", "Contents/", "cpp"),
    ("cpp", ("Microsoft.VisualStudio.VC.Llvm.Base", None), r"^Contents/VC/Tools/Llvm/x64/bin/(msvcp140|vcruntime140)\w*\.dll$", "Contents/", "cpp"),
    ("cpp", ("Microsoft.VC.14.44.17.14.CRT.Headers.base", None), r"^Contents/VC/Tools/MSVC/[\d.]+/include/", "Contents/", "cpp"),
    ("cpp", ("Microsoft.VC.14.44.17.14.CRT.x64.Store.base", None), r"/lib/x64/(msvcrtd?|msvcprtd?|vcruntimed?|oldnames|delayimp|comsuppw?d?|iso_stdio_\w+|legacy_stdio_\w+)\.lib$", "Contents/", "cpp"),
    ("cpp", ("Microsoft.VC.14.44.17.14.CRT.Redist.X64.base", None), r"/x64/Microsoft\.VC143\.CRT/", "Contents/", "cpp"),
    ("cpp", ("Microsoft.VisualStudio.VC.CMake", "x64"), r"/CMake/(CMake/(bin/cmake\.exe$|share/cmake-[\d.]+/)|Ninja/ninja\.exe$)", "Contents/", "cpp"),
    ("cpp", ("Microsoft.CodeAnalysis.Compilers", "x64"), r"/Roslyn/[^/]+$", "Contents/", "cpp"),
    ("cpp", nuget("microsoft.windows.sdk.cpp", SDK), r"^c/(Include/%s/(ucrt|um|shared|winrt)/|bin/%s/x64/(rc\.exe|rcdll\.dll)$)" % (re.escape(W), re.escape(W)), "c/", "cpp/sdk"),
    ("cpp", nuget("microsoft.windows.sdk.cpp.x64", SDK), r"^c/(um/x64/(?!ntstc|netlib|mspbase|strmbase)[^/]+\.[Ll]ib|ucrt/x64/ucrtd?\.lib)$", "c/", "cpp/sdk"),
]
HEAD = """# The tools that setup.ps1 gets by itself if this PC lacks them. Made by make_tools.py; read by tools.ps1 and by the installer.
# tool | id | name | page | licence
# from | id | bytes to download | bytes on the disk | check sum of the files | address | which files of the package | cut off their path | folder in tools\\
tool | git | Git 2.56.1 | https://gitforwindows.org | https://github.com/git-for-windows/git/blob/main/COPYING
tool | python | Python 3.13.17 | https://www.python.org | https://docs.python.org/3/license.html
tool | cpp | Microsoft C++ tools and Clang 19.1.5 | https://visualstudio.microsoft.com/downloads/ | https://go.microsoft.com/fwlink/?LinkId=2179911
"""


class Web(io.RawIOBase):
    """A file on a server, read in blocks where it is needed."""
    def __init__(self, url): self.url, self.at, self.block, self.start = url, 0, b"", 0; self.get(0, 1)
    def get(self, a, n):
        for go in range(5):
            try:
                r = urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": "bytes=%d-%d" % (a, a + n - 1), "User-Agent": "setup"}), timeout=60)
                self.size = int(r.headers["Content-Range"].split("/")[1]); self.block, self.start = r.read(), a; return
            except OSError:
                if go == 4: raise
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.at
    def seek(self, o, w=0): self.at = (0, self.at, self.size)[w] + o; return self.at
    def read(self, n=-1):
        n = max(0, min(self.size - self.at, n if n >= 0 else self.size)); i = self.at - self.start
        if n and not (0 <= i and i + n <= len(self.block)): self.get(self.at, min(self.size - self.at, max(n, 4 << 20))); i = 0
        self.at += n; return self.block[i:i + n]
    def readinto(self, b): d = self.read(len(b)); b[:len(d)] = d; return len(d)


def microsoft():
    c = json.load(urllib.request.urlopen("https://aka.ms/vs/17/release/channel", timeout=60))
    u = next(x for x in c["channelItems"] if x["id"] == "Microsoft.VisualStudio.Manifests.VisualStudio")["payloads"][0]["url"]
    return json.load(urllib.request.urlopen(u, timeout=120))["packages"]


def main():
    P = None; out = HEAD
    for tool, pack, want, strip, to in ROWS:
        url = pack
        if isinstance(pack, tuple):
            P = P or microsoft()
            url = next(p for p in P if p["id"] == pack[0] and p.get("language") in ("en-US", "neutral", None) and (pack[1] is None or p.get("productArch") == pack[1]))["payloads"][0]["url"]
        z = zipfile.ZipFile(Web(url)); lines, get, disk = [], 0, 0
        for e in z.infolist():
            if e.is_dir() or not e.filename.startswith(strip) or not re.search(want, e.filename): continue
            lines.append(e.filename[len(strip):] + "|" + hashlib.sha256(z.read(e)).hexdigest()); get += e.compress_size; disk += e.file_size
        lines.sort(); s = hashlib.sha256("\n".join(lines).encode()).hexdigest()
        print("%-7s %5d files %7.1f MB, %7.1f on the disk  %s" % (tool, len(lines), get / 1e6, disk / 1e6, pack if isinstance(pack, str) else pack[0])); assert lines
        out += " | ".join(("from", tool, str(get), str(disk), s, url, want, strip or "-", to.replace("/", "\\"))) + "\n"
    open(os.path.join(HERE, "tools.txt"), "w", encoding="ascii", newline="\n").write(out)


if __name__ == "__main__": main()
