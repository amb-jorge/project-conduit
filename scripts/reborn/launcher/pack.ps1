# Puts the engine files inside a copy of the launcher: one exe to hand over, next to game\, hdd0\, flash\ and saves\.
#   pack.ps1 -Payload <folder> -Out <file.exe> [-Launcher out\ProjectConduit.exe]
# <folder> has inFamousRecomp.exe, launch_env.txt, SDL3.dll, assets\*.bin, licences...; they are unpacked to motor\ at the first
# start (src\Motor.cs, which also describes the format). cache\shadercache\ in it is only used on a PC that has none.
# The result holds code made from the game: for your own PCs, never for git (*.exe is ignored).
param(
    [Parameter(Mandatory)][string]$Payload,
    [Parameter(Mandatory)][string]$Out,
    [string]$Launcher = "",     # empty = out\ProjectConduit.exe beside this script
    [switch]$Setup              # the payload is the project itself, for the installer (make_setup.ps1): nothing of the game in it
)
$ErrorActionPreference = "Stop"
if (-not $Launcher) { $Launcher = "$PSScriptRoot\out\ProjectConduit.exe" }      # (PowerShell 5.1 has no $PSScriptRoot yet inside param)
$here = (Get-Location -PSProvider FileSystem).ProviderPath
$Payload = [IO.Path]::GetFullPath([IO.Path]::Combine($here, $Payload)).TrimEnd('\'); $Out = [IO.Path]::GetFullPath([IO.Path]::Combine($here, $Out)); $Launcher = [IO.Path]::GetFullPath([IO.Path]::Combine($here, $Launcher))
if (-not (Test-Path -LiteralPath $Launcher -PathType Leaf)) { throw "No launcher at '$Launcher': run build.cmd first." }
if (-not (Test-Path -LiteralPath $Payload -PathType Container)) { throw "No folder '$Payload'." }
if ($Out -eq $Launcher) { throw "-Out is the launcher itself: choose another file." }
foreach ($f in $(if ($Setup) { "setup.ps1" } else { "inFamousRecomp.exe", "launch_env.txt" })) { if (-not (Test-Path -LiteralPath "$Payload\$f" -PathType Leaf)) { throw "The payload has no $f." } }
foreach ($f in $(if (-not $Setup) { "SDL3.dll", "assets\ui_font.bin", "THIRD-PARTY.txt" })) { if (-not (Test-Path -LiteralPath "$Payload\$f")) { Write-Warning "The payload has no $f." } }

$files = Get-ChildItem -LiteralPath $Payload -Recurse -File -Force | Sort-Object FullName
foreach ($f in $files) {
    $r = $f.FullName.Substring($Payload.Length + 1)
    if ($r -match '^(game|hdd0|flash|saves|saves-copias|logs|motor)\\' -or ($r -match '^cache\\' -and $r -notmatch '^cache\\shadercache\\')) { throw "'$r' belongs to the player's folders and must not be packed." }
}

$clock = [Diagnostics.Stopwatch]::StartNew(); $tmp = "$Out.tmp"; [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Out))
$sha = [Security.Cryptography.SHA256]::Create(); $hex = { param($b) -join ($b | ForEach-Object { $_.ToString("x2") }) }
$o = [IO.File]::Create($tmp)
try {
    # the launcher, without the payload it may already carry
    $b = [IO.File]::ReadAllBytes($Launcher); $n = $b.Length
    if ([Text.Encoding]::ASCII.GetString($b, $n - 8, 8) -eq "INFPACK1") {
        $list0 = [Text.Encoding]::UTF8.GetString($b, [int][BitConverter]::ToInt64($b, $n - 24), [int][BitConverter]::ToInt64($b, $n - 16))
        $n = [int](($list0 -split "`n" | Where-Object { $_ -match '^(\d+) ' } | ForEach-Object { [long]($_ -split ' ')[0] } | Measure-Object -Minimum).Minimum)
    }
    $o.Write($b, 0, $n)
    $rows = New-Object Collections.Generic.List[string]; $ids = New-Object Text.StringBuilder; $raw = 0L
    foreach ($f in $files) {
        $r = $f.FullName.Substring($Payload.Length + 1); $at = $o.Position
        $in = [IO.File]::OpenRead($f.FullName)
        try {
            $h = & $hex $sha.ComputeHash($in); $in.Position = 0
            $z = New-Object IO.Compression.DeflateStream($o, [IO.Compression.CompressionLevel]::Optimal, $true); $in.CopyTo($z, 1MB); $z.Dispose()
        } finally { $in.Dispose() }
        $rows.Add("$at $($o.Position - $at) $($f.Length) $h $r"); [void]$ids.Append("$r $($f.Length) $h`n"); $raw += $f.Length
    }
    $id = (& $hex $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($ids.ToString()))).Substring(0, 32)
    $list = [Text.Encoding]::UTF8.GetBytes("id $id`n" + ($rows -join "`n") + "`n"); $at = $o.Position
    $o.Write($list, 0, $list.Length); $o.Write([BitConverter]::GetBytes([long]$at), 0, 8); $o.Write([BitConverter]::GetBytes([long]$list.Length), 0, 8); $o.Write([Text.Encoding]::ASCII.GetBytes("INFPACK1"), 0, 8)
} catch { $o.Dispose(); Remove-Item -LiteralPath $tmp -ErrorAction SilentlyContinue; throw }
$o.Dispose()

# read it back: every file must come out as it went in
$i = [IO.File]::OpenRead($tmp)
try {
    foreach ($row in $rows) {
        $v = $row -split ' ', 5; $i.Position = [long]$v[0]; $z = New-Object IO.Compression.DeflateStream($i, [IO.Compression.CompressionMode]::Decompress, $true)
        $h = & $hex $sha.ComputeHash($z); $z.Dispose(); if ($h -ne $v[3]) { throw "'$($v[4])' did not read back." }
    }
} finally { $i.Dispose() }
try { Move-Item -LiteralPath $tmp -Destination $Out -Force -ErrorAction Stop }
catch {      # the old one is open: a running program can be renamed, not replaced
    $was = "$Out.old"; Remove-Item -LiteralPath $was -Force -ErrorAction SilentlyContinue; if (Test-Path -LiteralPath $was) { $was = "$Out.$([DateTime]::Now.Ticks).old" }
    Move-Item -LiteralPath $Out -Destination $was -Force; Move-Item -LiteralPath $tmp -Destination $Out -Force
}
"{0}: {1} files, {2:N1} MB -> {3:N1} MB in {4:N0} s, id {5}" -f $Out, $files.Count, ($raw / 1MB), ((Get-Item -LiteralPath $Out).Length / 1MB), $clock.Elapsed.TotalSeconds, $id
