// Win32 calls used by the launcher.
using System;
using System.Collections;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

namespace Launcher
{
    static class Native
    {
        [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
        [StructLayout(LayoutKind.Sequential)] public struct MONITORINFO { public int cb; public RECT Monitor, Work; public uint Flags; }

        [DllImport("user32.dll")] static extern IntPtr GetDC(IntPtr h);
        [DllImport("user32.dll")] static extern int ReleaseDC(IntPtr h, IntPtr dc);
        [DllImport("gdi32.dll")] static extern int GetDeviceCaps(IntPtr dc, int i);
        [DllImport("user32.dll")] public static extern IntPtr MonitorFromWindow(IntPtr h, uint flags);
        [DllImport("user32.dll")] public static extern IntPtr MonitorFromPoint(long pt, uint flags);
        [DllImport("user32.dll")] public static extern bool GetMonitorInfo(IntPtr m, ref MONITORINFO mi);
        [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hh, uint flags);
        [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
        [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int cmd);
        [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
        [DllImport("user32.dll")] public static extern bool AllowSetForegroundWindow(int pid);
        [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool EnumDisplaySettings(string dev, int mode, ref DEVMODE dm);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern IntPtr LoadLibraryEx(string path, IntPtr f, uint flags);

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct DEVMODE
        {
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmDeviceName;
            public short dmSpecVersion, dmDriverVersion, dmSize, dmDriverExtra; public int dmFields, dmPositionX, dmPositionY, dmDisplayOrientation, dmDisplayFixedOutput;
            public short dmColor, dmDuplex, dmYResolution, dmTTOption, dmCollate;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmFormName;
            public short dmLogPixels; public int dmBitsPerPel, dmPelsWidth, dmPelsHeight, dmDisplayFlags, dmDisplayFrequency;
            public int r1, r2, r3, r4, r5, r6, r7, r8;
        }

        /// <summary>The main screen's refresh rate, at least 60.</summary>
        public static int RefreshRate()
        {
            IntPtr dc = GetDC(IntPtr.Zero); int hz = GetDeviceCaps(dc, 116); ReleaseDC(IntPtr.Zero, dc);
            return hz < 60 ? 60 : hz;
        }
        public static void Screen(out int w, out int h, out int hz)
        {
            string test = Environment.GetEnvironmentVariable("LAUNCHER_SCREEN"); if (!string.IsNullOrEmpty(test)) { var t = test.Split('x'); w = int.Parse(t[0]); h = int.Parse(t[1]); hz = int.Parse(t[2]); return; }      // "1920x1080x60": to see another PC's
            var d = new DEVMODE(); d.dmSize = (short)Marshal.SizeOf(typeof(DEVMODE)); w = h = 0; hz = 60;
            if (EnumDisplaySettings(null, -1, ref d)) { w = d.dmPelsWidth; h = d.dmPelsHeight; hz = d.dmDisplayFrequency; }
        }

        [DllImport("d3d12.dll")] static extern int D3D12CreateDevice(IntPtr adapter, int level, ref Guid iid, out IntPtr device);
        [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Support(IntPtr me, int feature, ref int data, uint size);
        /// <summary>Direct3D 12's answer to "which shaders": 0x66 = 6.6; 0x51 on a card without 6.0; 0 without Direct3D 12.</summary>
        public static int ShaderModel()
        {
            var g = new Guid("189819f1-1db6-4b57-be54-1821339b85f7"); IntPtr d; if (D3D12CreateDevice(IntPtr.Zero, 0xB000, ref g, out d) < 0) return 0;      // ID3D12Device, feature level 11_0
            try
            {
                var ask = (Support)Marshal.GetDelegateForFunctionPointer(Marshal.ReadIntPtr(Marshal.ReadIntPtr(d), 13 * IntPtr.Size), typeof(Support));      // CheckFeatureSupport
                for (int v = 0x67; v >= 0x60; v--) { int m = v; if (ask(d, 7, ref m, 4) >= 0) return m; }       // D3D12_FEATURE_SHADER_MODEL; Windows refuses a number it does not know yet
                return 0x51;
            }
            finally { Marshal.Release(d); }
        }

        /// <summary>The highest rate of the main screen at the size it has now.</summary>
        public static int MaxRefresh()
        {
            var d = new DEVMODE(); d.dmSize = (short)Marshal.SizeOf(typeof(DEVMODE)); if (!EnumDisplaySettings(null, -1, ref d)) return 60;
            int best = d.dmDisplayFrequency; var m = new DEVMODE(); m.dmSize = d.dmSize;
            for (int i = 0; EnumDisplaySettings(null, i, ref m); i++)
                if (m.dmPelsWidth == d.dmPelsWidth && m.dmPelsHeight == d.dmPelsHeight && m.dmBitsPerPel == d.dmBitsPerPel && (m.dmDisplayFlags & 2) == 0 && m.dmDisplayFrequency > best) best = m.dmDisplayFrequency;
            return best;
        }

        /// <summary>Brings the launcher that is already open to the front; false when it has no window (the game is running).</summary>
        public static bool RaiseOther()
        {
            var me = Process.GetCurrentProcess();
            foreach (var p in Process.GetProcessesByName(me.ProcessName))
                if (p.Id != me.Id && p.MainWindowHandle != IntPtr.Zero)
                { if (IsIconic(p.MainWindowHandle)) ShowWindow(p.MainWindowHandle, 9); SetForegroundWindow(p.MainWindowHandle); return true; }
            return false;
        }

        // ---- starting the game with its output in files: no pipes, so nothing of ours runs while it plays
        [StructLayout(LayoutKind.Sequential)] struct SECURITY_ATTRIBUTES { public int nLength; public IntPtr sd; public int inherit; }
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct STARTUPINFO
        {
            public int cb; public string r, desktop, title; public int x, y, xs, ys, xc, yc, fill, flags; public short show, cbr2; public IntPtr r2, hIn, hOut, hErr;
        }
        [StructLayout(LayoutKind.Sequential)] struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public int pid, tid; }
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        static extern IntPtr CreateFile(string n, uint access, uint share, ref SECURITY_ATTRIBUTES sa, uint disp, uint fl, IntPtr t);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        static extern bool CreateProcess(string app, StringBuilder cmd, IntPtr pa, IntPtr ta, bool inherit, uint flags, IntPtr env, string cwd, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
        [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
        [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
        [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr h, out uint code);

        public sealed class Child
        {
            internal IntPtr H; public int Pid;
            /// <summary>Blocks until the process ends; its exit code.</summary>
            public uint Wait() { WaitForSingleObject(H, 0xFFFFFFFF); uint c; GetExitCodeProcess(H, out c); CloseHandle(H); return c; }
        }

        public static Child Start(string exe, string args, string cwd, string outFile, string errFile, IEnumerable<KeyValuePair<string, string>> env)
        {
            var sa = new SECURITY_ATTRIBUTES { nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES)), inherit = 1 };
            IntPtr bad = new IntPtr(-1), hIn = CreateFile("NUL", 0x80000000, 3, ref sa, 3, 0, IntPtr.Zero);
            IntPtr hOut = CreateFile(outFile, 0x40000000, 7, ref sa, 2, 0x80, IntPtr.Zero), hErr = CreateFile(errFile, 0x40000000, 7, ref sa, 2, 0x80, IntPtr.Zero);
            IntPtr block = IntPtr.Zero;
            try
            {
                if (hOut == bad || hErr == bad) throw new Win32Exception();
                // this process's environment with ours on top; an empty value removes the variable
                var all = new SortedDictionary<string, string>(StringComparer.OrdinalIgnoreCase);
                foreach (DictionaryEntry e in Environment.GetEnvironmentVariables()) all[(string)e.Key] = (string)e.Value;
                foreach (var kv in env) if (string.IsNullOrEmpty(kv.Value)) all.Remove(kv.Key); else all[kv.Key] = kv.Value;
                var sb = new StringBuilder(); foreach (var kv in all) sb.Append(kv.Key).Append('=').Append(kv.Value).Append('\0');
                sb.Append('\0'); block = Marshal.StringToHGlobalUni(sb.ToString());

                var si = new STARTUPINFO { flags = 0x100, hIn = hIn, hOut = hOut, hErr = hErr }; si.cb = Marshal.SizeOf(typeof(STARTUPINFO));
                PROCESS_INFORMATION pi;
                const uint UNICODE_ENV = 0x400, NO_WINDOW = 0x08000000;
                if (!CreateProcess(exe, new StringBuilder("\"" + exe + "\" " + args), IntPtr.Zero, IntPtr.Zero, true, UNICODE_ENV | NO_WINDOW, block, cwd, ref si, out pi))
                    throw new Win32Exception();
                CloseHandle(pi.hThread);
                AllowSetForegroundWindow(pi.pid);
                return new Child { H = pi.hProcess, Pid = pi.pid };
            }
            finally
            {
                if (block != IntPtr.Zero) Marshal.FreeHGlobal(block);
                foreach (var h in new[] { hIn, hOut, hErr }) if (h != bad) CloseHandle(h);
            }
        }
    }
}
