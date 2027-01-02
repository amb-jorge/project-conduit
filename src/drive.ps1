# Interactive bench driver for the reborn build: start the game once, then send it input and memory commands and look at it.
#   drive.ps1 start [-Build build-p2] [-SaveSrc work\savedata] [-Extra "K=V;..."] [-Keys "14:0x4000"]   (blocks until the game ends)
#   drive.ps1 pad "0x4000 12"            button mask + polls; "0 0 lx ly rx ry" holds the sticks (128 = centre)
#   drive.ps1 mem "goto x y tol timeout" MEMCMD command (cellPad.c); prints what it answered
#   drive.ps1 pos                        Cole's position
#   drive.ps1 shot name                  screenshot to build\drive_<name>.png
#   drive.ps1 save name                  copy the save the game is writing to work\savedata_<name>
#   drive.ps1 stop
param([Parameter(Mandatory=$true)][string]$Cmd, [string]$Arg = "", [string]$Build = "build-p2", [string]$SaveSrc = "",
  [string]$Extra = "", [string]$Keys = "14:0x4000", [string]$Name = "drive", [double]$Wait = 0.4)
$root = Split-Path -Parent $PSScriptRoot
. "$PSScriptRoot\paths.ps1"
$mc = "$root\build\$Name.mem.txt"; $pad = "$root\build\$Name.pad.txt"; $save = "$root\work\savedata_drive"
function Mem([string]$c, [double]$w) {
  $n = 0; if (Test-Path "$mc.out") { $n = (Get-Item "$mc.out").Length }
  [IO.File]::WriteAllText($mc, "$c`n"); Start-Sleep -Milliseconds ([int]($w * 1000))
  $fs = [IO.File]::Open("$mc.out", "Open", "Read", "ReadWrite"); $null = $fs.Seek($n, "Begin")
  $r = (New-Object IO.StreamReader($fs)).ReadToEnd(); $fs.Close(); $r.Trim() }
switch ($Cmd) {
  "start" {
    if (-not $SaveSrc) { $SaveSrc = "$root\work\savedata" }
    if (Test-Path $save) { Remove-Item -Recurse -Force $save }; Copy-Item -Recurse $SaveSrc $save
    Remove-Item "$mc", "$mc.out" -ErrorAction SilentlyContinue; Set-Content -Path $pad -Value "0 0 128 128 128 128" -NoNewline
    $vars = [ordered]@{}
    foreach ($l in (& $Py "$PSScriptRoot\launch_env.py")) { $k, $v = $l -split "=", 2; $vars[$k] = $v }
    $vars["PS3_HDD0_ROOT"] = $Hdd0; $vars["PS3_DEV_FLASH"] = $Flash; $vars["PS3_VFS_ROOT"] = $Game
    $vars["SAVEDATA_ROOT"] = $save; $vars["PS3_LANG"] = "english"; $vars["LOG_ASYNC"] = "1"; $vars["PS3_TELEM"] = "1"; $vars["PAD_KBM"] = "0"
    $vars["SETTINGS_INI"] = "0"; $vars["SAVE_PICK"] = "0"; $vars["PAD_FILE"] = $pad; $vars["MEMCMD"] = $mc; $vars["VBLANK_HZ"] = "240"; $vars["LOD_CLASS_SCALE"] = "1"; $vars["RES_SCALE"] = "1"
    if ($Keys) { $vars["PAD_SCRIPT"] = $Keys }
    foreach ($kv in ($Extra -split ";")) { if ($kv -match "^(\w+)=(.*)$") { $vars[$Matches[1]] = $Matches[2] } }
    foreach ($k in $vars.Keys) { $v = $vars[$k]; if ($v -eq "-") { $v = $null }; [Environment]::SetEnvironmentVariable($k, $v) }
    Get-Process inFamousRecomp -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$root\*" } | Stop-Process -Force   # one bench game at a time; never a game started from somewhere else
    $cwd = "$root\build\reborn_run"
    # BENCH_AFF=0xFFF: a machine with fewer cores. The game inherits it from this process and so sees it from its first line; set on a running game it wipes the
    # core reservations of the main and graphics threads for good (Ronda 23: 7.7 ms became 9.8 with all the cores back)
    if ($env:BENCH_AFF) { (Get-Process -Id $PID).ProcessorAffinity = [IntPtr][int64]$env:BENCH_AFF }
    $p = Start-Process -FilePath "$root\reborn\infamous-recomp\$Build\inFamousRecomp.exe" -ArgumentList "`"$Game\PS3_GAME\USRDIR\EBOOT.elf`"" -WorkingDirectory $cwd `
      -RedirectStandardOutput "$root\build\$Name.out.txt" -RedirectStandardError "$root\build\$Name.err.txt" -PassThru -NoNewWindow
    Set-Content "$root\build\$Name.pid" $p.Id; $p.WaitForExit(); "game ended, code $($p.ExitCode)" }
  "pad" { [IO.File]::WriteAllText($pad, $Arg); Start-Sleep -Milliseconds ([int]($Wait * 1000)) }
  "mem" { Mem $Arg $Wait }
  "pos" { Mem "nbr 0x00915430 4" $Wait }
  "shot" { . "$PSScriptRoot\winshot.ps1"; $p = Get-Process -Id (Get-Content "$root\build\$Name.pid"); Shot $p.MainWindowHandle "$root\build\drive_$Arg.png" }
  "save" { $d = "$root\work\savedata_$Arg"; if (Test-Path $d) { "exists: $d" } else { Copy-Item -Recurse $save $d; "saved $d" } }
  "stop" { Stop-Process -Id (Get-Content "$root\build\$Name.pid") -Force }
}
