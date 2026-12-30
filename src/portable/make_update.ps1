# Puts the engine, the launcher, the art and the compiled shaders into one ProjectConduit.exe.
#   make_update.ps1 [-Build build-release] [-Out dist] [-NoZip] [-NoMfg] [-TitleId BCUS98119] [-Shaders <folder>]
# FOR YOUR OWN PCs ONLY: the exe holds code generated from the game. Never share or upload it.
param([string]$Build = "build-release", [string]$Out = "", [switch]$NoZip, [switch]$NoMfg, [string]$TitleId = "", [string]$Shaders = "", [string]$Extra = "")
$ErrorActionPreference = "Stop"
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot); if (-not $Out) { $Out = "$R\dist" }
$src = "$R\reborn\infamous-recomp"; $L = "$R\src\launcher"; $pay = "$R\build\inFamous_motor"
if (Test-Path $pay) { Remove-Item -Recurse -Force $pay }   # $Out is kept: game, saves and textures may be in it
New-Item -ItemType Directory -Force $Out, "$pay\assets", "$pay\cache\shadercache" | Out-Null

# ---- the engine: what travels inside the exe
Copy-Item "$src\$Build\inFamousRecomp.exe", "$R\reborn\sdl3\lib\x64\SDL3.dll" $pay
Copy-Item "$R\reborn\sdl3\LICENSE.txt" "$pay\SDL3-LICENSE.txt"
# which of them the engine was compiled with, by its own messages: the launcher's Components page only offers what can work
$exe = [Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes("$pay\inFamousRecomp.exe"))
$with = foreach ($m in @('dlss', '[DLSS] NGX ready'), @('xess', '[XeSS] %ls not found'), @('fsr', '[FSR] amd_fidelityfx_loader_dx12.dll not found')) { if ($exe.Contains($m[1])) { $m[0] } }; $exe = $null
[IO.File]::WriteAllText("$pay\built-with.txt", ($with -join ' ') + "`r`n")
foreach ($d in "$R\reborn\dlss-sdk\lib\Windows_x86_64\rel\nvngx_dlss.dll", "$R\reborn\xess-sdk\bin\libxess.dll", "$R\reborn\xess-sdk\bin\libxess_fg.dll", "$R\reborn\xess-sdk\bin\libxell.dll",
  "$R\reborn\fsr-sdk\Kits\FidelityFX\signedbin\amd_fidelityfx_loader_dx12.dll", "$R\reborn\fsr-sdk\Kits\FidelityFX\signedbin\amd_fidelityfx_upscaler_dx12.dll", "$R\reborn\fsr-sdk\Kits\FidelityFX\signedbin\amd_fidelityfx_framegeneration_dx12.dll") {
  if (Test-Path $d) { Copy-Item $d "$pay" } else { "not found: $d (that upscaler stays out)" } }   # DLSS, XeSS and FSR load theirs from the exe's folder
Copy-Item "$R\reborn\dlss-sdk\LICENSE.txt" "$pay\DLSS-LICENSE.txt" -ErrorAction SilentlyContinue; Copy-Item "$R\reborn\xess-sdk\LICENSE.txt" "$pay\XeSS-LICENSE.txt" -ErrorAction SilentlyContinue; Copy-Item "$R\reborn\xess-sdk\third-party-programs.txt" "$pay\XeSS-third-party-programs.txt" -ErrorAction SilentlyContinue; Copy-Item "$R\reborn\fsr-sdk\license.md" "$pay\FSR-LICENSE.txt" -ErrorAction SilentlyContinue
# MFG-Unlocker (dashdogy, MIT): NVIDIA's frame generation on older RTX cards, loaded only when chosen (FSR_FG=5..7, rsx_dlss.cpp)
if ($NoMfg) { "without MFG-Unlocker" } elseif (Test-Path "$R\reborn\mfg-unlocker\MFGUnlocker.dll") { Copy-Item -Recurse "$R\reborn\mfg-unlocker" "$pay\mfg" } else { "not found: reborn\mfg-unlocker (the DLSS (mod) choices stay out)" }
Get-ChildItem "$src\assets" -File -Filter *.bin | Copy-Item -Destination "$pay\assets"
# texhd.exe makes the HD textures out of the player's game (launcher\src\TexMaker.cs); without it the launcher has no such page
$tx = "$R\build\texhd\texhd.exe"; $ts = "$R\src\texhd"; $new = (Get-ChildItem "$ts\*.cpp", "$ts\*.h", "$ts\compilar.cmd" | Sort-Object LastWriteTime | Select-Object -Last 1).LastWriteTime
if (-not (Test-Path $tx) -or (Get-Item $tx).LastWriteTime -lt $new) { $e = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; if (Test-Path $tx) { Remove-Item $tx }; & "$ts\compilar.cmd" $tx | Select-Object -First 12; $ErrorActionPreference = $e }
if (Test-Path $tx) { Copy-Item $tx $pay } else { "not made: $tx (no page for the HD textures)" }
$root = $R; . "$R\src\paths.ps1"; $envl = @(& $Py "$R\src\launch_env.py"); if ($LASTEXITCODE -or $envl.Count -lt 20) { throw "launch_env.py failed" }
if ($TitleId) { $envl += "PS3_TITLE_ID=$TitleId" }; $envl += @($Extra -split ";" | Where-Object { $_ -match "^\w+=" }); $envl | Out-File -Encoding ascii "$pay\launch_env.txt"
$crt = @(if ($env:RB_TOOLS) { Get-ChildItem "$env:RB_TOOLS\VC\Redist\MSVC\*\x64\Microsoft.VC143.CRT" -Directory | ForEach-Object { $_.FullName } }) + "$env:WINDIR\System32" | Where-Object { Test-Path "$_\msvcp140.dll" } | Select-Object -First 1
foreach ($d in "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll") { Copy-Item "$crt\$d" $pay }   # a clean PC may not have them
$note = [IO.File]::ReadAllText("$PSScriptRoot\LEIA-ME.txt"); $third = [IO.File]::ReadAllText("$L\THIRD-PARTY.txt")
if ($NoMfg) { $note = $note -replace '(?s)  "DLSS 2x/3x/4x \(mod\)".*?sem ela\.\r?\n', ''; $third = $third -replace '(?s)\s*MFG-Unlocker [\d.]+ by dashdogy.*$', "`n"
  if ("$note$third" -match "MFG") { throw "the notes still mention the mod" } }
[IO.File]::WriteAllText("$pay\LEIA-ME.txt", $note); [IO.File]::WriteAllText("$pay\THIRD-PARTY.txt", $third)
# for the launcher's Updates page (src\Updates.cs): which version this is, where new ones are, and the folder to build them in
if (Test-Path "$R\VERSION") {
  Copy-Item "$R\VERSION" "$pay\version.txt"
  $from = if (Test-Path "$R\updates.txt") { "$(Get-Content "$R\updates.txt" -TotalCount 1)".Trim() } elseif ((Test-Path "$R\.git") -and (Get-Command git -ErrorAction SilentlyContinue)) { "$(git -C $R config --get remote.origin.url)" -replace '^(https://github\.com/|git@github\.com:)', '' -replace '\.git$', '' }
  if ($from -match '^[\w.-]+/[\w.-]+$') { [IO.File]::WriteAllText("$pay\updates.txt", $from) }
  if (Test-Path "$R\setup.ps1") { [IO.File]::WriteAllText("$pay\source.txt", $R) } elseif (Test-Path "$R\source.txt") { Copy-Item "$R\source.txt" $pay }      # source.txt: another folder that setup.ps1 has built in
}
# compiled shaders (DXBC, the same on every GPU): the first minutes on the other PC do not stutter while they compile
if (-not $Shaders) { $Shaders = "$R\build\reborn_run\shadercache" }
Get-ChildItem $Shaders -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq ".cso" -or $_.Name -eq "shcpack.bin" } | Copy-Item -Destination "$pay\cache\shadercache"

& "$L\pack.ps1" -Payload $pay -Out "$Out\ProjectConduit.exe"
if (-not (Test-Path "$Out\ProjectConduit.exe")) { throw "pack.ps1 made no exe" }
Copy-Item "$pay\LEIA-ME.txt", "$PSScriptRoot\README.txt" $Out
if (Test-Path "$pay\mfg") { Get-ChildItem "$pay\mfg" -Recurse -File -Filter *.dll | ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.FullName.Substring($pay.Length + 1) } | Out-File -Encoding ascii "$Out\MOD-SHA256.txt" }   # what motor\mfg must hold
"{0:N0} MB  {1}" -f ((Get-Item "$Out\ProjectConduit.exe").Length / 1MB), "$Out\ProjectConduit.exe"
if (-not $NoZip) { $z = "$Out.zip"; if (Test-Path $z) { Remove-Item $z }; Compress-Archive -Path "$Out\*" -DestinationPath $z -CompressionLevel Fastest; "{0:N0} MB  {1}" -f ((Get-Item $z).Length / 1MB), $z }
