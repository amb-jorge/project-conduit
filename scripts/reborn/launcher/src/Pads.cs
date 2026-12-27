// Controllers. PlayStation (and other HID) pads through SDL3.dll, the one the game itself uses, with the same drivers switched
// on as in pad_sdl3.c; Xbox pads through XInput. All of it runs on one thread that also closes everything while the game plays.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

namespace Launcher
{
    enum PadKind { Other, PS3, PS4, PS5, Edge, Xbox, Xbox360, Steam, Switch, JoyCon }

    [Flags]
    enum PB
    {
        Cross = 1, Circle = 2, Square = 4, Triangle = 8, L1 = 0x10, R1 = 0x20, L2 = 0x40, R2 = 0x80, L3 = 0x100, R3 = 0x200, Select = 0x400, Start = 0x800,
        Home = 0x1000, Up = 0x2000, Down = 0x4000, Left = 0x8000, Right = 0x10000, Touch = 0x20000
    }

    sealed class PadState
    {
        public int Id; public PadKind Kind; public string Name = ""; public bool Wired, Wireless, Charging, Full;
        public int Battery = -1;                 // percent, -1 = not known
        public int Level = -1;                   // XInput: 0 empty .. 3 full
        public PB Buttons; public float LX, LY, RX, RY, L2, R2;
        public bool TouchDown; public float TouchX, TouchY;           // a finger on the touchpad, 0..1
        public bool HasMotion, HasLed; public float AX, AY, AZ;     // g; x to the right, y up, z towards the player
        /// <summary>Whose symbols are printed on the buttons. An unknown controller most likely has an Xbox's A B X Y.</summary>
        public Family Family { get { return Kind == PadKind.PS3 || Kind == PadKind.PS4 || Kind == PadKind.PS5 || Kind == PadKind.Edge ? Family.PlayStation : Kind == PadKind.Switch || Kind == PadKind.JoyCon ? Family.Nintendo : Family.Xbox; } }

        public string Title
        {
            get
            {
                switch (Kind)
                {
                    case PadKind.PS3: return "DualShock 3"; case PadKind.PS4: return "DualShock 4"; case PadKind.PS5: return "DualSense"; case PadKind.Edge: return "DualSense Edge";
                    case PadKind.Xbox: return L.S("p.xbox"); case PadKind.Xbox360: return L.S("p.xbox360"); case PadKind.Steam: return "Steam Controller"; case PadKind.Switch: return "Switch Pro Controller"; case PadKind.JoyCon: return "Joy-Con";
                    default: return Name != "" ? Name : L.S("p.other");
                }
            }
        }
        public string Link
        {
            get
            {
                var l = new List<string>();
                if (Wired) l.Add(L.S("p.usb")); else if (Wireless) l.Add(L.S(Id < 4 ? "p.wireless" : "p.bt"));
                if (Level >= 0) l.Add(L.S("p.bat" + Level)); else if (Full) l.Add(L.S("p.full")); else if (Battery >= 0) l.Add(L.F(Charging ? "p.charging" : "p.bat", Battery));
                return string.Join(", ", l);
            }
        }
    }

    sealed class PadService
    {
        // ---- SDL3 (sdl3\include\SDL3)
        const string D = "SDL3.dll"; const CallingConvention C = CallingConvention.Cdecl;
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_Init(uint f);
        [DllImport(D, CallingConvention = C)] static extern void SDL_Quit();
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_SetHint(string n, string v);
        [DllImport(D, CallingConvention = C)] static extern void SDL_free(IntPtr p);
        [DllImport(D, CallingConvention = C)] static extern IntPtr SDL_GetGamepads(out int n);
        [DllImport(D, CallingConvention = C)] static extern int SDL_GetGamepadTypeForID(uint id);
        [DllImport(D, CallingConvention = C)] static extern IntPtr SDL_OpenGamepad(uint id);
        [DllImport(D, CallingConvention = C)] static extern void SDL_CloseGamepad(IntPtr g);
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_GamepadConnected(IntPtr g);
        [DllImport(D, CallingConvention = C)] static extern int SDL_GetGamepadType(IntPtr g);
        [DllImport(D, CallingConvention = C)] static extern IntPtr SDL_GetGamepadName(IntPtr g);
        [DllImport(D, CallingConvention = C)] static extern ushort SDL_GetGamepadProduct(IntPtr g);
        [DllImport(D, CallingConvention = C)] static extern int SDL_GetGamepadConnectionState(IntPtr g);
        [DllImport(D, CallingConvention = C)] static extern int SDL_GetGamepadPowerInfo(IntPtr g, out int percent);
        [DllImport(D, CallingConvention = C)] static extern void SDL_UpdateGamepads();
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_GetGamepadButton(IntPtr g, int b);
        [DllImport(D, CallingConvention = C)] static extern short SDL_GetGamepadAxis(IntPtr g, int a);
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_GamepadHasSensor(IntPtr g, int t);
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_SetGamepadSensorEnabled(IntPtr g, int t, [MarshalAs(UnmanagedType.I1)] bool on);
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_GetGamepadSensorData(IntPtr g, int t, float[] d, int n);
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_GetGamepadTouchpadFinger(IntPtr g, int pad, int finger, [MarshalAs(UnmanagedType.I1)] out bool down, out float x, out float y, out float pressure);
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_RumbleGamepad(IntPtr g, ushort low, ushort high, uint ms);
        [DllImport(D, CallingConvention = C)] [return: MarshalAs(UnmanagedType.I1)] static extern bool SDL_SetGamepadLED(IntPtr g, byte r, byte gr, byte b);

        // ---- XInput (part of Windows)
        [StructLayout(LayoutKind.Sequential)] struct XState { public uint Packet; public ushort Buttons; public byte LT, RT; public short LX, LY, RX, RY; }
        [StructLayout(LayoutKind.Sequential)] struct XVib { public ushort Low, High; }
        [StructLayout(LayoutKind.Sequential)] struct XBat { public byte Type, Level; }
        [DllImport("xinput1_4.dll")] static extern uint XInputGetState(uint i, out XState s);
        [DllImport("xinput1_4.dll")] static extern uint XInputSetState(uint i, ref XVib v);
        [DllImport("xinput1_4.dll")] static extern uint XInputGetBatteryInformation(uint i, byte dev, out XBat b);

        // not documented, but every XInput program that tells controllers apart uses it (SDL too): the capabilities with the USB ids
        [StructLayout(LayoutKind.Sequential)] struct XCapsEx { public byte Type, SubType; public ushort Flags; public XPad Pad; public XVib Vib; public ushort Vid, Pid, Rev; public uint Xid; }
        [StructLayout(LayoutKind.Sequential)] struct XPad { public ushort Buttons; public byte LT, RT; public short LX, LY, RX, RY; }
        [DllImport("xinput1_4.dll", EntryPoint = "#108")] static extern uint XInputGetCapabilitiesEx(uint one, uint i, uint flags, out XCapsEx c);
        static PadKind XKind(uint i)
        {
            try { XCapsEx c; if (XInputGetCapabilitiesEx(1, i, 0, out c) == 0 && c.Vid == 0x045E && Array.IndexOf(new ushort[] { 0x028E, 0x028F, 0x0291, 0x02A1, 0x02A9, 0x0719 }, c.Pid) >= 0) return PadKind.Xbox360; } catch (Exception) { }
            return PadKind.Xbox;
        }

        sealed class Open { public IntPtr G; public uint Id; public PadKind Kind; public string Name; public bool Accel; public long BatAt; public int Bat = -1, Pow; public Calm Tilt; public long CalmAt; }
        /// <summary>The sensor without its noise and without a hand's tremor, but quick when the controller really turns: a low-pass that opens
        /// with the speed ("one euro" filter) and a little play at the end.</summary>
        sealed class Calm
        {
            readonly double[] x = new double[3], d = new double[3]; public readonly double[] Out = new double[3]; bool any;
            static double Part(double hz, double dt) { return 1 / (1 + 1 / (2 * Math.PI * hz * dt)); }
            public void Add(float[] v, double dt)
            {
                for (int i = 0; i < 3; i++)
                {
                    if (!any) { x[i] = Out[i] = v[i]; continue; }
                    d[i] += Part(0.6, dt) * ((v[i] - x[i]) / dt - d[i]); x[i] += Part(0.7 + 1.5 * Math.Abs(d[i]), dt) * (v[i] - x[i]);
                    double e = x[i] - Out[i]; if (Math.Abs(e) > 0.010) Out[i] += e - Math.Sign(e) * 0.010;
                }
                any = true;
            }
        }

        readonly Func<string> where; string dll; readonly List<Open> open = new List<Open>();
        readonly bool[] xOn = new bool[4]; readonly PadKind[] xKind = new PadKind[4]; readonly XBat[] xBat = new XBat[4]; readonly long[] xBatAt = new long[4], xStop = new long[4]; int xProbe, xRounds; long xProbeAt, scanAt, tiltAt;
        readonly Queue<Action> todo = new Queue<Action>();
        volatile bool quit, paused; volatile int period = 16; bool sdl; readonly AutoResetEvent wake = new AutoResetEvent(false); readonly ManualResetEvent released = new ManualResetEvent(false);

        public volatile IList<PadState> Pads = new PadState[0];
        /// <summary>SDL3.dll is there and works.</summary>
        public volatile bool SdlOk = true;
        /// <summary>Raised on the service's thread after each round in which something changed.</summary>
        public event Action Changed;

        /// <summary>sdlDll is asked when the service starts: the file may only exist once motor\ is ready.</summary>
        public PadService(Func<string> sdlDll) { where = sdlDll; }
        bool started;
        public void Start() { if (started) return; started = true; new Thread(Run) { IsBackground = true, Name = "pads" }.Start(); }
        public void Stop() { quit = true; if (started) { released.Reset(); wake.Set(); released.WaitOne(1500); } }
        /// <summary>Lets go of every controller, so the game finds them free. Returns when it is done.</summary>
        public void Pause() { released.Reset(); paused = true; if (started) { wake.Set(); released.WaitOne(1500); } }
        public void Resume() { paused = false; wake.Set(); }
        /// <summary>Milliseconds between readings: short while a page draws them, long while the window is in the background.</summary>
        public void Pace(int ms) { period = ms; }

        public void Rumble(int id, float low, float high, int ms) { Do(() => {
            ushort l = (ushort)(low * 65535), h = (ushort)(high * 65535);
            if (id < 4) { var v = new XVib { Low = l, High = h }; XInputSetState((uint)id, ref v); xStop[id] = Now + ms; }
            else foreach (var o in open) if (o.Id + 4 == id) { SDL_RumbleGamepad(o.G, l, h, (uint)ms); o.CalmAt = Now + ms + 250; } }); }
        public void Led(uint rgb) { Do(() => { foreach (var o in open) SDL_SetGamepadLED(o.G, (byte)(rgb >> 16), (byte)(rgb >> 8), (byte)rgb); }); }
        void Do(Action a) { lock (todo) todo.Enqueue(a); }
        static long Now { get { return Environment.TickCount & 0x7FFFFFFF; } }

        void Run()
        {
            Begin(); string last = null;
            while (!quit)
            {
                if (paused)
                {
                    End(); Pads = new PadState[0]; released.Set();
                    while (paused && !quit) wake.WaitOne();
                    if (quit) break;
                    Begin(); last = null;
                }
                var l = new List<PadState>();
                try { ReadX(l); if (sdl) ReadSdl(l); } catch (Exception) { if (sdl) { sdl = false; SdlOk = false; } }
                while (true) { Action a; lock (todo) { if (todo.Count == 0) break; a = todo.Dequeue(); } try { a(); } catch { } }
                string sig = Signature(l);
                if (sig != last) { last = sig; Pads = l; var h = Changed; if (h != null) h(); }
                wake.WaitOne(period);
            }
            End(); released.Set();
        }

        static string Signature(List<PadState> l)
        {
            var s = new StringBuilder();
            foreach (var p in l) s.Append(p.Id).Append(p.Link).Append((int)p.Buttons).Append(' ').Append((int)(p.LX * 50)).Append(' ').Append((int)(p.LY * 50)).Append(' ').Append((int)(p.RX * 50)).Append(' ').Append((int)(p.RY * 50))
                .Append(' ').Append((int)(p.L2 * 40)).Append(' ').Append((int)(p.R2 * 40)).Append(' ').Append((int)(p.AX * 500)).Append(' ').Append((int)(p.AY * 500)).Append(' ').Append((int)(p.AZ * 500)).Append(p.TouchDown ? (int)(p.TouchX * 200) * 1000 + (int)(p.TouchY * 100) : -1).Append('|');
            return s.ToString();
        }

        void Begin()
        {
            sdl = false; scanAt = 0; xRounds = 0; xProbeAt = 0; dll = where();
            if (dll == null) { SdlOk = false; return; }
            try
            {
                if (Native.LoadLibraryEx(dll, IntPtr.Zero, 8) == IntPtr.Zero) { SdlOk = false; return; }     // the full path, never one found by name
                foreach (var h in new[] { "SDL_XINPUT_ENABLED=0", "SDL_JOYSTICK_RAWINPUT=0", "SDL_JOYSTICK_WGI=0", "SDL_JOYSTICK_GAMEINPUT=0", "SDL_JOYSTICK_HIDAPI_XBOX=0",
                                          "SDL_JOYSTICK_HIDAPI_PS4=1", "SDL_JOYSTICK_HIDAPI_PS5=1", "SDL_JOYSTICK_HIDAPI_STEAM=1", "SDL_JOYSTICK_HIDAPI_SWITCH=1", "SDL_JOYSTICK_HIDAPI_JOY_CONS=1",
                                          "SDL_JOYSTICK_ENHANCED_REPORTS=1" /* gyro and rumble on Switch pads, rumble and light on Bluetooth PlayStation ones */, "SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1" })
                    SDL_SetHint(h.Split('=')[0], h.Split('=')[1]);
                sdl = SDL_Init(0x2000); SdlOk = sdl;
            }
            catch (Exception) { SdlOk = false; }
        }
        void End()
        {
            for (uint i = 0; i < 4; i++) if (xStop[i] != 0) { var v = new XVib(); try { XInputSetState(i, ref v); } catch { } xStop[i] = 0; }
            if (!sdl) return;
            try { foreach (var o in open) SDL_CloseGamepad(o.G); open.Clear(); SDL_Quit(); } catch { }
            sdl = false;
        }

        // ---- reading
        void ReadX(List<PadState> l)
        {
            long now = Now;
            bool probe = now >= xProbeAt;                                       // asking an empty slot is slow: one every 0.7 s
            if (probe) { xProbe = xRounds % 4; xProbeAt = ++xRounds < 4 ? now : now + 700; }
            for (uint i = 0; i < 4; i++)
            {
                if (!xOn[i] && !(probe && xProbe == i)) continue;
                XState s; bool on; try { on = XInputGetState(i, out s) == 0; } catch (DllNotFoundException) { return; }
                if (on && !xOn[i]) { xKind[i] = XKind(i); xBatAt[i] = 0; } xOn[i] = on; if (!on) continue;
                if (xStop[i] != 0 && now > xStop[i]) { var v = new XVib(); XInputSetState(i, ref v); xStop[i] = 0; }
                if (now >= xBatAt[i]) { xBatAt[i] = now + 10000; XBat b; if (XInputGetBatteryInformation(i, 0, out b) == 0) xBat[i] = b; }
                var p = new PadState { Id = (int)i, Kind = xKind[i], Wired = xBat[i].Type == 1, Wireless = xBat[i].Type == 2 || xBat[i].Type == 3 };
                if (p.Wireless) p.Level = Math.Min((int)xBat[i].Level, 3);
                PB bt = 0; Action<int, PB> m = (x, y) => { if ((s.Buttons & x) != 0) bt |= y; };
                m(0x1000, PB.Cross); m(0x2000, PB.Circle); m(0x4000, PB.Square); m(0x8000, PB.Triangle); m(0x100, PB.L1); m(0x200, PB.R1); m(0x20, PB.Select); m(0x10, PB.Start);
                m(0x40, PB.L3); m(0x80, PB.R3); m(1, PB.Up); m(2, PB.Down); m(4, PB.Left); m(8, PB.Right);
                p.L2 = s.LT / 255f; p.R2 = s.RT / 255f; if (s.LT > 30) bt |= PB.L2; if (s.RT > 30) bt |= PB.R2; p.Buttons = bt;
                p.LX = s.LX / 32767f; p.LY = -s.LY / 32767f; p.RX = s.RX / 32767f; p.RY = -s.RY / 32767f;
                l.Add(p);
            }
        }

        void ReadSdl(List<PadState> l)
        {
            long now = Now; SDL_UpdateGamepads();
            for (int i = open.Count - 1; i >= 0; i--) if (!SDL_GamepadConnected(open[i].G)) { SDL_CloseGamepad(open[i].G); open.RemoveAt(i); }
            if (now >= scanAt)
            {
                scanAt = now + 700; int n; IntPtr ids = SDL_GetGamepads(out n);
                if (ids != IntPtr.Zero)
                {
                    for (int k = 0; k < n && open.Count < 4; k++)
                    {
                        uint id = (uint)Marshal.ReadInt32(ids, 4 * k); if (open.Exists(o => o.Id == id)) continue;
                        int t = SDL_GetGamepadTypeForID(id); if (t == 2 || t == 3) continue;                // Xbox: XInput has those
                        IntPtr g = SDL_OpenGamepad(id); if (g == IntPtr.Zero) continue;
                        t = SDL_GetGamepadType(g);
                        var o2 = new Open { G = g, Id = id, Name = Utf8(SDL_GetGamepadName(g)) };
                        o2.Kind = t == 4 ? PadKind.PS3 : t == 5 ? PadKind.PS4 : t == 6 ? (SDL_GetGamepadProduct(g) == 0x0DF2 ? PadKind.Edge : PadKind.PS5) : t == 7 ? PadKind.Switch : t >= 8 && t <= 10 ? PadKind.JoyCon : t == 12 ? PadKind.Steam : PadKind.Other;
                        o2.Accel = SDL_GamepadHasSensor(g, 1) && SDL_SetGamepadSensorEnabled(g, 1, true);
                        open.Add(o2);
                    }
                    SDL_free(ids);
                }
            }
            foreach (var o in open)
            {
                if (now >= o.BatAt) { o.BatAt = now + 5000; int pc; o.Pow = SDL_GetGamepadPowerInfo(o.G, out pc); o.Bat = o.Pow > 0 ? pc : -1; }
                int c = SDL_GetGamepadConnectionState(o.G);
                var p = new PadState { Id = (int)o.Id + 4, Kind = o.Kind, Name = o.Name, Wired = c == 1, Wireless = c == 2, Battery = o.Bat, Charging = o.Pow == 3, Full = o.Pow == 4, HasLed = o.Kind == PadKind.PS4 || o.Kind == PadKind.PS5 || o.Kind == PadKind.Edge };
                PB bt = 0; Action<int, PB> m = (x, y) => { if (SDL_GetGamepadButton(o.G, x)) bt |= y; };
                m(0, PB.Cross); m(1, PB.Circle); m(2, PB.Square); m(3, PB.Triangle); m(4, PB.Select); m(5, PB.Home); m(6, PB.Start); m(7, PB.L3); m(8, PB.R3); m(9, PB.L1); m(10, PB.R1);
                m(11, PB.Up); m(12, PB.Down); m(13, PB.Left); m(14, PB.Right); m(20, PB.Touch); m(16, PB.R3); m(17, PB.L3);
                Func<int, float> ax = i => Math.Max(-1f, SDL_GetGamepadAxis(o.G, i) / 32767f);
                p.LX = ax(0); p.LY = ax(1); p.RX = ax(2); p.RY = ax(3); p.L2 = Math.Max(0, ax(4)); p.R2 = Math.Max(0, ax(5));
                if (p.L2 > 30 / 255f) bt |= PB.L2; if (p.R2 > 30 / 255f) bt |= PB.R2; p.Buttons = bt;
                if (p.HasLed) { bool dn; float tx, ty, pr; if (SDL_GetGamepadTouchpadFinger(o.G, 0, 0, out dn, out tx, out ty, out pr) && dn) { p.TouchDown = true; p.TouchX = Math.Min(1, Math.Max(0, tx)); p.TouchY = Math.Min(1, Math.Max(0, ty)); } }
                if (o.Accel)
                {
                    var a = new float[3];
                    if (SDL_GetGamepadSensorData(o.G, 1, a, 3) && (a[0] != 0 || a[1] != 0 || a[2] != 0) && (o.Tilt == null || now >= o.CalmAt))      // its own motors shake it: hold still until they stop
                    { for (int i = 0; i < 3; i++) a[i] /= 9.80665f; if (o.Tilt == null) o.Tilt = new Calm(); o.Tilt.Add(a, Math.Max(0.004, Math.Min(0.25, (now - tiltAt) / 1000.0))); }
                    if (o.Tilt != null) { p.HasMotion = true; p.AX = (float)o.Tilt.Out[0]; p.AY = (float)o.Tilt.Out[1]; p.AZ = (float)o.Tilt.Out[2]; }
                }
                l.Add(p);
            }
            tiltAt = now;
        }
        static string Utf8(IntPtr p)
        {
            if (p == IntPtr.Zero) return ""; int n = 0; while (Marshal.ReadByte(p, n) != 0) n++;
            var b = new byte[n]; Marshal.Copy(p, b, 0, n); return Encoding.UTF8.GetString(b);
        }
    }
}
