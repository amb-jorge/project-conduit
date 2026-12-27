# Builds engine variants one after the other at below-normal priority, on 14 of the 24 threads.
#   compilar.ps1 "build-base=" "build-z3=-DPORT_TUNE=znver3"
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Variants)
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path; $py = if ($env:RB_PYTHON) { $env:RB_PYTHON } else { "python" }
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'   # the compiler processes inherit it
$proj = "$root"   # always build from the same folder: the PGO profile names static functions by it
Set-Location -LiteralPath $proj
$env:CL = "/w"   # no warnings: half a gigabyte of them per full build, and the compilers stood waiting for ninja to take them
$env:RB_PGO = $(if ($env:PGO_MODE) { $env:PGO_MODE } else { 'USE' }); $env:RB_PROFILE = "$proj\work\pgo\$(if ($env:PGO_FILE) { $env:PGO_FILE } else { 'merged2.profdata' })"; $env:RB_PYTHON = $py; $env:BUILD_ARGS = '-j 20'
foreach ($v in $Variants) {
  $name, $opt = $v -split '=', 2
  $env:RB_EXTRA = ("-DPORT_PPU_VR=ALL $opt").Trim(); $log = "$proj\build\compilar_$name.log"; $t = Get-Date
  & cmd.exe /c "scripts\reborn\build_reborn.cmd $name > `"$log`" 2>&1"; $code = $LASTEXITCODE
  $exe = "$proj\reborn\infamous-recomp\$name\inFamousRecomp.exe"
  "{0}: exit {1}, {2:N1} min, exe {3}" -f $name, $code, ((Get-Date) - $t).TotalMinutes, $(if (Test-Path -LiteralPath $exe) { (Get-Item -LiteralPath $exe).Length } else { 'missing' })
  if ($code -ne 0) { Get-Content -LiteralPath $log -Tail 30; exit $code }
}
