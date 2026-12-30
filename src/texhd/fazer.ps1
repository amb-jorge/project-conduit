# HD texture packs from the player's own game: fazer.ps1 -Usrdir <...\PS3_GAME\USRDIR> [-Out <folder>] [-Python python]
# texturas.pak = the game's own colours ("HD (IA)"), remaster.pak = grain, relief and colours per material ("Remaster"). Both go to texturas-hd\ beside ProjectConduit.exe.
# About 9 hours on an RTX 3070 (nearly all of it is aumentar.py, which can be stopped with a file called "parar" and started again).
# Needs ffmpeg in the PATH and, in build\ia (check the sha256 before use):
#   modelos\sd\                          github.com/leejet/stable-diffusion.cpp master-1307-0a45f1e, bin-win-vulkan-x64   zip c5243240d92027d2b59e835e8e863d83bfad5494b2ba551707189767ef56b8f8
#   modelos\gd\kandinsky.safetensors     huggingface.co/kandinskylab/Kandinsky-ImageSR-2.0-INT8-ConvRot                       0235bdb16fa3c6c1169975b247f70f52127ceecae76b58399955a2172ddaf084
#   modelos\gd\ae.safetensors            huggingface.co/Comfy-Org/Z-Image  split_files/vae                                    afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38
#   realesrgan\                          github.com/xinntao/Real-ESRGAN v0.2.5.0 (realesrgan-ncnn-vulkan): relief, shine and alpha
#   models-extra\4xNomos8kSC.{bin,param} github.com/upscayl/custom-models (git blob ce5cfda16b37a9808d956b748e52564f6e978fd5)
# The packs, the pictures and the lists are the game's art: never for git or the internet.
param([Parameter(Mandatory)][string]$Usrdir, [string]$Out, [string]$Python = 'python', [string]$Work, [switch]$SoPreparar)
$ErrorActionPreference = 'Stop'; $root = (Resolve-Path "$PSScriptRoot\..\..").Path; $w = if ($Work) { $Work } else { "$root\build\ia" }; if (-not $Out) { $Out = "$w\texturas-hd" }
$exe = "$root\build\ia\bin\texhd.exe"; if (-not (Test-Path -LiteralPath $exe)) { New-Item -ItemType Directory -Force "$root\build\ia\bin" | Out-Null; & "$PSScriptRoot\compilar.cmd" }
foreach ($d in 'raw', 'p1', 'x2', 'k') { New-Item -ItemType Directory -Force "$w\$d" | Out-Null }; New-Item -ItemType Directory -Force $Out | Out-Null
& $Python "$PSScriptRoot\extrair.py" $Usrdir "$w\raw"; if ($LASTEXITCODE) { throw 'extrair' }
& $Python "$PSScriptRoot\escolher.py" "$w\raw" "$w\todas.txt"; if ($LASTEXITCODE) { throw 'escolher' }
$far = foreach ($l in [IO.File]::ReadAllLines("$w\raw\lista.tsv")) { $x = $l.Split("`t"); if ($x[1] -like 'imposter*') { $x[0] } }   # far-away pictures of whole blocks (97, in 18 lights each): by Real-ESRGAN alone, 45 minutes more
[IO.File]::WriteAllText("$w\longe.txt", ($far -join "`n") + "`n"); [IO.File]::WriteAllText("$w\tudo.txt", [IO.File]::ReadAllText("$w\todas.txt") + [IO.File]::ReadAllText("$w\longe.txt"))
& $exe preparar "$w\raw" "$w\todas.txt" "$w\p1"; if ($LASTEXITCODE) { throw 'preparar' }
& $Python "$PSScriptRoot\juntar.py" $w; if ($LASTEXITCODE) { throw 'juntar' }
New-Item -ItemType Directory -Force "$w\p3" | Out-Null; & $exe preparar "$w\raw" "$w\longe.txt" "$w\p3"; if ($LASTEXITCODE) { throw 'preparar (longe)' }
if ($SoPreparar) { return }
Push-Location $w; & "$w\realesrgan\realesrgan-ncnn-vulkan.exe" -i p2 -o x2 -m models-extra -n 4xNomos8kSC -s 4 -f png -j 2:2:8 | Out-Null; & "$w\realesrgan\realesrgan-ncnn-vulkan.exe" -i p3 -o x2 -m models-extra -n 4xNomos8kSC -s 4 -f png -j 2:2:4 | Out-Null; Pop-Location
& $Python "$PSScriptRoot\aumentar.py" $w; if ($LASTEXITCODE -or (Test-Path "$w\parar")) { throw 'aumentar: por acabar' }
Remove-Item Env:COR, Env:GRAO -ErrorAction SilentlyContinue; & $exe remaster "$w\raw" "$w\tudo.txt" "$w\k;$w\x2" "$Out\remaster.pak"; if ($LASTEXITCODE) { throw 'remaster.pak' }
$env:COR = '0'; & $exe remaster "$w\raw" "$w\tudo.txt" "$w\k;$w\x2" "$Out\texturas.pak"; Remove-Item Env:COR; if ($LASTEXITCODE) { throw 'texturas.pak' }
"$Out  ->  texturas-hd\ beside ProjectConduit.exe"
