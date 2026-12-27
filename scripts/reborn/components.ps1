# Gets DLSS, XeSS, FSR and MFG-Unlocker from their makers' own addresses and puts them in reborn\, where the build and make_update.ps1 look.
#   components.ps1 dlss,xess,fsr[,mfg]         (setup.ps1 -Components calls it)
# Address, size and SHA-256 of every file are in launcher\components.txt; a file that differs is thrown away. The launcher's Components
# page uses the same list. Using these files means accepting their makers' licences (the addresses are in the list too).
param([Parameter(Mandatory)][string]$Want)
$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName System.IO.Compression.FileSystem
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot); $to = "$R\reborn"; $tmp = "$R\work\download"
$rows = @(Get-Content "$PSScriptRoot\launcher\components.txt" | Where-Object { $_ -and $_[0] -ne '#' } | ForEach-Object { , $_.Split('|') })
$ids = New-Object Collections.Generic.List[string]
function Add($id) { $p = $rows | Where-Object { $_[0] -eq 'part' -and $_[1] -eq $id }; if (-not $p) { throw "Unknown component '$id'." }; if ($p.Count -gt 7) { $p[7].Split(',') | ForEach-Object { Add $_ } }; if (-not $ids.Contains($id)) { $ids.Add($id) } }
$Want.ToLower().Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ } | ForEach-Object { Add $_ }
function Right($path, $size, $sha) { (Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).Length -eq [long]$size -and (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -eq $sha }
function Fetch($url, $path, $size, $sha) {
  New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
  $e = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
  & "$env:WINDIR\System32\curl.exe" --fail --location --silent --show-error --proto '=https' --proto-redir '=https' --retry 3 --connect-timeout 30 --speed-limit 1000 --speed-time 60 -o "$path.part" $url
  $c = $LASTEXITCODE; $ErrorActionPreference = $e
  if ($c) { throw "The download failed (curl error $c): $url" }
  if (-not (Right "$path.part" $size $sha)) { Remove-Item -LiteralPath "$path.part"; throw "Not the expected file, thrown away: $url" }
  Move-Item -LiteralPath "$path.part" $path -Force
}
foreach ($id in $ids) {
  $part = $rows | Where-Object { $_[0] -eq 'part' -and $_[1] -eq $id }; $files = @($rows | Where-Object { $_[0] -eq 'file' -and $_[1] -eq $id -and -not (Right "$to\$($_[3])" $_[4] $_[5]) }); $items = @($rows | Where-Object { $_[0] -eq 'item' -and $_[1] -eq $id -and -not (Right "$to\$($_[3])" $_[4] $_[5]) })
  if (-not $files -and -not $items) { "$($part[2]) $($part[3]): already here"; continue }
  $zip = $rows | Where-Object { $_[0] -eq 'zip' -and $_[1] -eq $id }; $n = ($files | ForEach-Object { [long]$_[4] } | Measure-Object -Sum).Sum; if ($items) { $n += [long]$zip[2] }
  "$($part[2]) $($part[3]): $([Math]::Ceiling($n / 1MB)) MB from $($part[5]) (licence: $($part[6]))"
  foreach ($f in $files) { Fetch $f[6] "$to\$($f[3])" $f[4] $f[5] }
  if ($items) {
    Fetch $zip[4] "$tmp\$id.zip" $zip[2] $zip[3]; $z = [IO.Compression.ZipFile]::OpenRead("$tmp\$id.zip")
    try {
      foreach ($f in $items) {
        $e = $z.GetEntry($f[6]); if (-not $e) { throw "$($f[6]) is not in the zip of $($part[2])." }
        $q = "$to\$($f[3])"; New-Item -ItemType Directory -Force (Split-Path $q) | Out-Null; [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $q, $true)
        if (-not (Right $q $f[4] $f[5])) { Remove-Item -LiteralPath $q; throw "Not the expected file, thrown away: $($f[6])" }
      }
    } finally { $z.Dispose() }
    Remove-Item "$tmp\$id.zip"
  }
}
