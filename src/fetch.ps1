# Downloads for components.ps1 and dump.ps1: https only, and a file whose size or SHA-256 is not the expected one is thrown away.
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
