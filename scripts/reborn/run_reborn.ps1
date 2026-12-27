# Bench run of the inFAMOUSreborn build with the switches its launcher uses, on a COPY of a save.
#   run_reborn.ps1 -Name x -Seconds 200 [-Build build-pgo] [-Extra "PERF=1;RES_SCALE=1"] [-SaveSrc <dir>] [-Every 60]
# Logs: build\<Name>.out.txt / .err.txt; screenshots build\<Name>_<sec>.png. -Extra "K=-" removes a variable.
param([string]$Name = "rb", [int]$Seconds = 200, [string]$Build = "build-pgo", [string]$Extra = "",
  [string]$SaveSrc = "", [int]$Every = 0, [string]$Exe = "",
  # PAD_SCRIPT presses, "<sec>:<mask>,...": START 0x0008, CROSS 0x4000 (default: get past the title screens)
  # -WalkAt <sec>: from then on play a fixed input loop (run, turn, jump, aim, shoot) through PAD_FILE
  [int]$WalkAt = 0,
  [string]$Keys = "14:0x4000,34:0x0008,42:0x4000,50:0x4000,58:0x4000")
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
. "$PSScriptRoot\paths.ps1"
. "$PSScriptRoot\winshot.ps1"
if (-not $SaveSrc) { $SaveSrc = "$root\work\savedata_bench" }
if (-not $Every) { $Every = $Seconds }
$save = "$root\work\savedata_reborn"
if (Test-Path $save) { Remove-Item -Recurse -Force $save }
Copy-Item -Recurse $SaveSrc $save
$cwd = "$root\build\reborn_run"; New-Item -ItemType Directory -Force $cwd | Out-Null
if (-not $Exe) { $Exe = "$root\reborn\infamous-recomp\$Build\inFamousRecomp.exe" }

$vars = [ordered]@{}
foreach ($l in (& $Py "$PSScriptRoot\launch_env.py")) { $k, $v = $l -split "=", 2; $vars[$k] = $v }
$vars["PS3_HDD0_ROOT"] = $Hdd0; $vars["PS3_DEV_FLASH"] = $Flash
$vars["PS3_VFS_ROOT"] = $Game; $vars["SAVEDATA_ROOT"] = $save
$vars["SETTINGS_INI"] = "0"; $vars["PS3_LANG"] = "english"; $vars["LOG_ASYNC"] = "0"; $vars["PS3_TELEM"] = "1"; $vars["PAD_KBM"] = "0"
$vars["PAD_FILE"] = "$root\build\$Name.pad.txt"; Set-Content -Path $vars["PAD_FILE"] -Value "0 0 128 128 128 128" -NoNewline   # sticks centred
if ($Keys) { $vars["PAD_SCRIPT"] = $Keys }
foreach ($kv in ($Extra -split ";")) { if ($kv -match "^(\w+)=(.*)$") { $vars[$Matches[1]] = $Matches[2] } }

$old = @{}
foreach ($k in $vars.Keys) { $old[$k] = [Environment]::GetEnvironmentVariable($k)
  $v = $vars[$k]; if ($v -eq "-") { $v = $null }; [Environment]::SetEnvironmentVariable($k, $v) }
$p = Start-Process -FilePath $Exe -ArgumentList "`"$Game\PS3_GAME\USRDIR\EBOOT.elf`"" -WorkingDirectory $cwd `
  -RedirectStandardOutput "$root\build\$Name.out.txt" -RedirectStandardError "$root\build\$Name.err.txt" -PassThru -NoNewWindow
foreach ($k in $old.Keys) { [Environment]::SetEnvironmentVariable($k, $old[$k]) }
$t0 = Get-Date
# "<button mask> <polls> <lx> <ly> <rx> <ry>": CROSS 0x4000, SQUARE 0x8000, L1 0x0400, R1 0x0800
$walk = "0 1 128 0 128 128", "0 1 128 0 190 128", "0x4000 12 128 0 128 128", "0 1 128 0 70 128", "0 1 200 20 128 128", "0x0C00 30 128 128 150 128",
  "0 1 128 0 128 110", "0x4000 12 128 0 200 128", "0x0400 60 128 60 128 128", "0x0C00 20 90 40 110 128", "0 1 60 20 128 140", "0x8000 10 128 0 128 128"
$step = 0; $nextWalk = $WalkAt; $clk = @(); $nextClk = 30; $mhz = (Get-CimInstance Win32_Processor | Select-Object -First 1).MaxClockSpeed
# CPU clock while playing (MHz of the busiest logical CPUs): a laptop that throttles makes a run slow whatever the build is.
function Clock { $e = ((Get-Date) - $t0).TotalSeconds; if ($e -lt $script:nextClk) { return }; $script:nextClk = $e + 12
  $c = Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation | Where-Object { $_.Name -match '^\d+,\d+$' -and $_.PercentProcessorTime -ge 90 }
  if ($c) { $script:clk += [int](($c | Measure-Object { $_.PercentProcessorPerformance * $mhz / 100 } -Average).Average) } }
function Tick { if ($WalkAt -gt 0) { $e = ((Get-Date) - $t0).TotalSeconds; if ($e -ge $script:nextWalk) {
  try { [IO.File]::WriteAllText($vars["PAD_FILE"], $walk[$script:step % $walk.Count]) } catch {}
  $script:step++; $script:nextWalk = $e + 1.5 } } }
for ($t = $Every; $t -le $Seconds; $t += $Every) {
  while (((Get-Date) - $t0).TotalSeconds -lt $t -and -not $p.HasExited) { Start-Sleep -Milliseconds 200; Tick; Clock }
  if ($p.HasExited) { "exited early code=$($p.ExitCode) at $([int]((Get-Date) - $t0).TotalSeconds) s"; break }
  $p.Refresh(); Shot $p.MainWindowHandle "$root\build\${Name}_$('{0:D3}' -f $t).png"
}
if (-not $p.HasExited) { $cpu = $p.TotalProcessorTime.TotalSeconds; Stop-Process -Id $p.Id -Force; "$Name killed at $Seconds s, cpu $([int]$cpu) s, busy-core MHz: $($clk -join ' ')" }
