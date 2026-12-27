# one bridge run with in-run toggles: ab.ps1 -Tag x -Spec "name|var=A:B;..." [-Build build-vr] [-X "K=V;..."] [-Cyc 12] [-Sec 4]
param([string]$Tag, [string]$Spec = '', [string]$Do = 'abmem.py', [string]$Build = 'build-vr', [string]$X = '', [int]$Cyc = 12, [string]$Sec = '4')
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path; $py = if ($env:RB_PYTHON) { $env:RB_PYTHON } else { "python" }
$o = @(Get-Process | Where-Object { $_.ProcessName -match 'infamous|recomp|^clang|^lld-link|^ninja$' }); if ($o.Count) { "STOPPED: open: $(($o | ForEach-Object ProcessName | Sort-Object -Unique) -join ', ')"; exit 2 }
Set-Location "$root"; $env:PROF_BUILD = $Build; $env:ABSPEC = $Spec; $env:ABCYC = "$Cyc"; $env:ABSECS = $Sec
$e = 'RES_SCALE=2;VBLANK_HZ=1000;UI_FPS_CAP=0;RFBOUND=1'; if ($X) { $e += ";$X" }
& $py "$root\scripts\reborn\bench\praca.py" $Tag '-b' $Build '-s' '8' '-save' 'work\savedata_bridge' '-x' $e '-do' "$root\scripts\reborn\bench\$Do" 2>&1 | Select-Object -Last 1
Get-Content "$root\build\$Tag.*.txt" -Exclude *.err.txt,*.out.txt
