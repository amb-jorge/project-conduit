# Makes Project-Conduit-Setup.exe: the launcher with this project's own files inside. It holds nothing of the game, so it can be published.
#   make_setup.ps1 [-Out <file.exe>]      (default: dist-setup\Project-Conduit-Setup.exe in the project's folder)
param([string]$Out = "")
$ErrorActionPreference = "Stop"
$R = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)); if (-not $Out) { $Out = "$R\dist-setup\Project-Conduit-Setup.exe" }
if (-not (Test-Path "$R\setup.ps1")) { throw "No setup.ps1 in $R" }
& "$PSScriptRoot\build.cmd"; if ($LASTEXITCODE) { throw "The launcher did not compile." }
$pay = Join-Path ([IO.Path]::GetTempPath()) "inFamous_setup_payload"; if (Test-Path $pay) { Remove-Item -Recurse -Force $pay }; New-Item -ItemType Directory $pay | Out-Null
foreach ($f in "setup.ps1", "requirements.txt", "README.md", "README.pt.md", "LICENSE", "THIRD-PARTY.md") { if (Test-Path "$R\$f") { Copy-Item "$R\$f" $pay } }
foreach ($d in "docs", "scripts") {
  Get-ChildItem "$R\$d" -Recurse -File | Where-Object { $_.FullName -notmatch '\\(out|__pycache__)\\' } | ForEach-Object {
    # only text and the launcher's own drawings: no program, no dump, nothing made from the game
    if ($_.Extension -notin ".gitignore", ".py", ".ps1", ".sh", ".cmd", ".cs", ".c", ".h", ".cpp", ".txt", ".md", ".patch", ".png", ".ico", ".dgl", ".manifest", ".json") { throw "What is this file doing here? $($_.FullName)" }
    $q = "$pay\" + $_.FullName.Substring($R.Length + 1); New-Item -ItemType Directory -Force (Split-Path $q) | Out-Null; Copy-Item $_.FullName $q }
}
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
& "$PSScriptRoot\pack.ps1" -Setup -Payload $pay -Out $Out; Remove-Item -Recurse -Force $pay
"{0}  {1}" -f (Get-FileHash $Out -Algorithm SHA256).Hash.ToLower(), (Split-Path $Out -Leaf) | Out-File -Encoding ascii "$Out.sha256.txt"; Get-Content "$Out.sha256.txt"
