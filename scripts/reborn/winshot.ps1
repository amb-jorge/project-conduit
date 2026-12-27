Add-Type @"
using System; using System.Runtime.InteropServices;
public class W2 { [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
 public struct RECT { public int L, T, R, B; } }
"@
Add-Type -AssemblyName System.Drawing
function Shot($h, $path) { $r = New-Object W2+RECT; [W2]::GetWindowRect($h, [ref]$r) | Out-Null; $w = $r.R - $r.L; $hh = $r.B - $r.T; if ($w -le 0) { return }
  $bmp = New-Object System.Drawing.Bitmap $w, $hh; $g = [System.Drawing.Graphics]::FromImage($bmp); $hdc = $g.GetHdc(); [W2]::PrintWindow($h, $hdc, 2) | Out-Null; $g.ReleaseHdc($hdc)
  $s = New-Object System.Drawing.Bitmap $bmp, ([int]($w/2)), ([int]($hh/2)); $s.Save($path); $s.Dispose(); $g.Dispose(); $bmp.Dispose() }
