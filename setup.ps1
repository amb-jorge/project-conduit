# Builds inFamous for PC, with this project's optimisations and visuals, from YOUR copy of the game.
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous"
#     -Game        the folder with PS3_GAME, or an inFAMOUSreborn install (its Setup also takes the game out of an .iso and decrypts the EBOOT)
#     -Components  what to download from NVIDIA, Intel and AMD: dlss,xess,fsr,mfg (any of them) or none; asked when not given
#     -Python      a Python 3.11 or newer to make the project's own .venv with (default: the one in the PATH)
#     -Jobs        how many programs at once (default: the number of processor threads)
#     -Check       only look at what is missing on this PC
#     -NoBuild     stop before compiling
#     -Again       a step name (upstream, components, python, code, patches, art, build, launcher): do it again, and what depends on it
# Finished steps are skipped until something they were made from changes, so it can be stopped, started again and updated.
# Nothing is written to the game's folder. The installer (Project-Conduit-Setup.exe) runs this same script.
param([string]$Game, [string]$Components, [string]$Python, [int]$Jobs = [Environment]::ProcessorCount, [switch]$Check, [switch]$NoBuild,
      [ValidateSet('', 'upstream', 'components', 'python', 'code', 'patches', 'art', 'build', 'launcher')][string]$Again = '')
$ErrorActionPreference = 'Stop'
$R = $PSScriptRoot; $S = "$R\scripts\reborn"; $state = "$R\work\setup"
$Upstream = 'https://github.com/whompay/inFAMOUSreborn.git'; $Commit = '06a6555aa225bb9d25fa64ef4f40391a2bd70c51'
$EbootSha = '095d851432f3b55179cd725b46838ffedb3e5eb9f73889e52b6f11f3d3f494fd'
$Ui = [bool]$env:INF_SETUP_UI      # the installer reads the lines that begin with @
if ($Ui) { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false }
function Tell($t) { if ($Ui) { Write-Host "@$t" } }
function Say($key, $t) { Tell "step $key"; Write-Host "`n== $t" -ForegroundColor Cyan }
function Fail($t) { if ($Ui) { ($t -split "`n") | ForEach-Object { Tell "fail $($_.Trim())" } } else { Write-Host "`n$t" -ForegroundColor Red }; exit 1 }
function Run([string]$what, [scriptblock]$do) { $e = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; & $do; $c = $LASTEXITCODE; $ErrorActionPreference = $e; if ($c) { Fail "$what failed (exit code $c)." } }

# ---------------------------------------------------------------- what this PC has
Say 'check' 'Checking this PC'
$bad = @(); function Lack($id, $t) { $script:bad += $t; Tell "miss $id" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Lack 'git' 'Git: https://git-scm.com/download/win' }
function PyVersion($p) { try { & $p -c "import sys;print('%d.%d.%d' % sys.version_info[:3] if sys.maxsize > 2**32 else '0.0')" 2>$null } catch { '0.0' } }
if (-not $Python) {      # the one in the PATH, else one installed for this user or for everyone
  $all = @(Get-Command python -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | ForEach-Object { $_.Source })
  $all += @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object { [int]($_.Directory.Name -replace '\D') } -Descending | ForEach-Object { $_.FullName })
  $Python = $all | Where-Object { [version](PyVersion $_) -ge [version]'3.11' } | Select-Object -First 1
}
$v = if ($Python) { PyVersion $Python } else { '0.0' }
if ([version]$v -lt [version]'3.11') { Lack 'python' 'Python 3.11 or newer, 64-bit: https://www.python.org/downloads/' }
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = if (Test-Path $vswhere) { & $vswhere -products * -version '[17.0,18.0)' -latest -property installationPath }
if (-not $vs) { Lack 'vs' 'Visual Studio 2022 Build Tools with "Desktop development with C++" and "C++ Clang Compiler for Windows": https://visualstudio.microsoft.com/downloads/' }
else {
  Tell "vs $vs"
  if (-not (Get-ChildItem "$vs\VC\Tools\MSVC\*\bin\Hostx64\x64\link.exe" -ErrorAction SilentlyContinue)) { Lack 'vsparts' 'Visual Studio Installer > Modify > "Desktop development with C++"' }
  elseif (-not (Test-Path "$vs\VC\Tools\Llvm\x64\bin\clang-cl.exe")) { Lack 'vsparts' 'Visual Studio Installer > Modify > Individual components > "C++ Clang Compiler for Windows"' }
  elseif (-not (Test-Path "$vs\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe")) { Lack 'vsparts' 'Visual Studio Installer > Modify > Individual components > "C++ CMake tools for Windows"' }
}
if ($bad -and -not $Ui) { Fail ("Missing on this PC:`n  - " + ($bad -join "`n  - ")) }
if (-not $bad) { "Git, Python $v and the C++ tools are here." } elseif (-not $Check) { exit 1 }

# ---------------------------------------------------------------- the game
$g = $null; if (-not $Game -and (Test-Path "$state\game.txt")) { $Game = Get-Content "$state\game.txt" -Encoding UTF8 -TotalCount 1 }
if ($Game) {
  if (-not (Test-Path -LiteralPath $Game)) { Tell 'game none'; Fail "There is no folder $Game" }
  $g = (Resolve-Path -LiteralPath $Game).ProviderPath.TrimEnd('\')
  if (-not (Test-Path -LiteralPath "$g\PS3_GAME")) { $i = Get-ChildItem -LiteralPath $g -Directory | Where-Object { Test-Path -LiteralPath "$($_.FullName)\PS3_GAME\USRDIR" } | Select-Object -First 1; if ($i) { $g = $i.FullName } }
  if (-not (Test-Path -LiteralPath "$g\PS3_GAME\USRDIR")) { Tell 'game none'; Fail "No PS3_GAME\USRDIR in $Game" }
  if (-not (Test-Path -LiteralPath "$g\PS3_GAME\USRDIR\EBOOT.elf")) { Tell 'game noelf'; Fail "The game is there but EBOOT.elf (the decrypted EBOOT.BIN) is not. Install inFAMOUSreborn with its Setup first and give its folder here,`nor decrypt EBOOT.BIN with RPCS3 (Utilities > Decrypt PS3 Binaries)." }
  if ((Get-FileHash -LiteralPath "$g\PS3_GAME\USRDIR\EBOOT.elf" -Algorithm SHA256).Hash -ne $EbootSha) { Tell 'game other'; Fail 'This EBOOT.elf is not the one the port was made from (BCES00220 or BCUS98119, without a game update).' }
  Tell 'game ok'; 'The game is the right one.'
}
elseif (-not $Check) { Fail 'Say where your game is: setup.ps1 -Game "<folder with PS3_GAME>"' }
if ($Check) { exit 0 }
New-Item -ItemType Directory -Force $state | Out-Null
$link = Get-Item "$R\Infamous" -ErrorAction SilentlyContinue
if ($link -and -not ($link.Attributes -band [IO.FileAttributes]::ReparsePoint)) { Fail "$R\Infamous is a real folder: move it away first." }
if ($link) { [IO.Directory]::Delete("$R\Infamous") }     # the link only, never what it points to
New-Item -ItemType Junction -Path "$R\Infamous" -Target $g | Out-Null
Set-Content "$state\game.txt" $g -Encoding UTF8; $elf = "$R\Infamous\PS3_GAME\USRDIR\EBOOT.elf"
$free = (New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($R))).AvailableFreeSpace; if ($free -lt 4GB) { Fail ("The disk of this folder has {0:N1} GB free; 4 GB are needed." -f ($free / 1GB)) }

# ---------------------------------------------------------------- steps: each keeps what it was made from in <step>.done
$after = @{ upstream = 'code', 'patches', 'art', 'build', 'launcher'; components = 'build', 'launcher'; python = @(); code = 'patches', 'build', 'launcher'; patches = 'build', 'launcher'; art = , 'launcher'; build = , 'launcher'; launcher = @() }
$sha = [Security.Cryptography.SHA256]::Create()
function Key([string[]]$paths, [string]$more = '') {
  $t = foreach ($p in $paths) { Get-ChildItem $p -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '\\(out|__pycache__)\\' } | Sort-Object FullName | ForEach-Object { (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash } }
  -join ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes("$($t -join ' ')|$more")) | ForEach-Object { $_.ToString('x2') })
}
function Undo($n) { @($n) + $after[$n] | ForEach-Object { Remove-Item "$state\$_.done" -ErrorAction SilentlyContinue } }
function Todo($n, $key) { if ((Test-Path "$state\$n.done") -and (Get-Content "$state\$n.done" -TotalCount 1) -eq $key) { Write-Host "$n`: already done"; Tell "done $n"; return $false }; Undo $n; $true }
function Done($n, $key) { Set-Content "$state\$n.done" $key; Tell "done $n" }
if ($Again) { Undo $Again }

# ---------------------------------------------------------------- the port this one is built on, plus our changes
$k = Key "$S\reborn-local.patch" $Commit
if (Todo 'upstream' $k) {
  Say 'upstream' 'Getting inFAMOUSreborn and applying our changes'
  $theirs = 'dlss-sdk', 'xess-sdk', 'fsr-sdk', 'mfg-unlocker'
  if (-not (Test-Path "$R\reborn\.git")) {
    New-Item -ItemType Directory -Force "$R\work\sdk" | Out-Null
    foreach ($x in $theirs) { if (Test-Path "$R\reborn\$x") { Move-Item "$R\reborn\$x" "$R\work\sdk" -Force } }
    if (Test-Path "$R\reborn") { Remove-Item "$R\reborn" }      # only if nothing else is in it
    Run 'git clone' { git -c core.autocrlf=false clone --quiet $Upstream "$R\reborn" }
    Get-ChildItem "$R\work\sdk" -Directory | Move-Item -Destination "$R\reborn"
    Run 'git config' { git -C "$R\reborn" config core.autocrlf false }
  }
  else {      # an update: back to the original first; what was there stays in work\ as a patch
    git -C "$R\reborn" diff HEAD --output="$R\work\reborn-before-update.patch"
    Run 'git reset' { git -C "$R\reborn" reset --hard --quiet }
    Run 'git clean' { git -C "$R\reborn" clean -fdq -e '/Infamous*' @($theirs | ForEach-Object { '-e'; "/$_/" }) }      # Infamous*: a link to the game itself, never to be looked into
    $e = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; $has = git -C "$R\reborn" cat-file -t $Commit 2>$null; $ErrorActionPreference = $e      # (no braces for git here, and what it says on the error stream must not stop the script)
    if ($has -ne 'commit') { Run 'git fetch' { git -C "$R\reborn" fetch --quiet origin } }
  }
  Run 'git checkout' { git -C "$R\reborn" checkout --quiet $Commit }
  Run 'git apply' { git -C "$R\reborn" apply --whitespace=nowarn "$S\reborn-local.patch" }
  Done 'upstream' $k
}

# ---------------------------------------------------------------- DLSS, XeSS, FSR, MFG-Unlocker: not part of this project
if (-not $Components) {
  if (Test-Path "$state\components.txt") { $Components = Get-Content "$state\components.txt" -TotalCount 1 }
  elseif ($Ui -or [Console]::IsInputRedirected) { $Components = 'none' }
  else {
    Write-Host "`nDLSS, XeSS and FSR draw fewer pixels and rebuild the picture: much higher frame rates. They belong to NVIDIA, Intel and AMD and are"
    Write-Host 'downloaded from their own pages (220 MB), under their licences:'
    Get-Content "$S\launcher\components.txt" | Where-Object { $_ -like 'part|*' } | ForEach-Object { $p = $_.Split('|'); Write-Host ("  {0,-5} {1} {2}  {3}" -f $p[1], $p[2], $p[3], $p[6]) }
    $a = Read-Host 'Which ones? Enter = dlss,xess,fsr; or some of the names; or none'
    $Components = if ($a.Trim()) { $a } else { 'dlss,xess,fsr' }
  }
}
$Components = ($Components.ToLower() -replace '[^a-z,]').Trim(','); $k = Key "$S\launcher\components.txt" $Components
if (Todo 'components' $k) {
  Say 'components' "Components: $Components"
  if ($Components -ne 'none') { try { & "$S\components.ps1" $Components } catch { Fail $_.Exception.Message } }
  Set-Content "$state\components.txt" $Components; Done 'components' $k
}

$k = Key "$R\requirements.txt" $Python
if (Todo 'python' $k) {
  Say 'python' 'Python packages (in .venv, nothing is installed in Windows)'
  if (-not (Test-Path "$R\.venv\Scripts\python.exe")) { Run 'venv' { & $Python -m venv "$R\.venv" } }
  Run 'pip' { & "$R\.venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r "$R\reborn\ps3recomp\requirements.txt" -r "$R\requirements.txt" }
  Done 'python' $k
}
$Py = "$R\.venv\Scripts\python.exe"; $env:RB_PYTHON = $Py; $env:PYTHONUTF8 = '1'

# ---------------------------------------------------------------- the game's code, made from your EBOOT
$hops = "$R\work\hops.json", "$R\work\consts.json"      # recorded from your own game: docs\BUILDING.md
$k = Key (@("$S\prepare_reborn.py", "$S\patch_*.py", "$S\spu_deadregs.py", "$S\spu_region.py", "$S\spu_vregs.py", "$S\plug_entries.py", "$S\spu_fuse.py") + $hops)
if (Todo 'code' $k) {
  Say 'code' 'Translating the game''s code (1 to 10 minutes)'
  Run 'prepare_reborn.py' { & $Py "$S\prepare_reborn.py" --elf $elf --python $Py --jobs $Jobs --regen }
  Done 'code' $k
}
if (Todo 'patches' $k) {
  Say 'patches' 'Optimising the translated code'
  foreach ($p in @('patch_mainloop.py'), @('patch_ctr64.py'), @('patch_aspect.py'), @('patch_stvx.py'), @('patch_anim.py'), @('spu_deadregs.py', "$R\reborn\infamous-recomp\spu")) { $a = @("$S\$($p[0])") + @($p | Select-Object -Skip 1); Run $p[0] { & $Py @a | Select-Object -Last 1 } }
  if (Test-Path $hops[0]) {
    $a = @("$S\spu_region.py", $hops[0], '--mod', 'jobmod_2e6aac'); if (Test-Path $hops[1]) { $a += '--const', $hops[1] }
    Run 'spu_region.py' { & $Py @a | Select-Object -Last 1 }
  }
  Run 'spu_vregs.py' { & $Py "$S\spu_vregs.py" | Select-Object -Last 1 }
  Run 'plug_entries.py' { & $Py "$S\plug_entries.py" $elf | Select-Object -Last 1 }
  Run 'patch_ice.py' { & $Py "$S\patch_ice.py" | Select-Object -Last 1 }
  Run 'patch_vis.py' { & $Py "$S\patch_vis.py" | Select-Object -Last 1 }
  Run 'spu_fuse.py' { & $Py "$S\spu_fuse.py" --all | Select-Object -Last 1 }      # last: it takes the others' blocks as they are
  Done 'patches' $k
}
$k = Key "$S\ui"
if (Todo 'art' $k) {
  Say 'art' 'Drawing the menu and the buttons'
  New-Item -ItemType Directory -Force "$R\reborn\infamous-recomp\assets" | Out-Null
  Run 'make_menu_art.py' { & $Py "$S\ui\make_menu_art.py" "$R\reborn\infamous-recomp\assets\menu_art.bin" }
  Run 'make_pad_prompts.py' { & $Py "$S\ui\make_pad_prompts.py" --game "$R\Infamous" }
  Done 'art' $k
}
if ($NoBuild) { 'Ready to compile.'; exit 0 }

# ---------------------------------------------------------------- compile
$mine = "$R\work\pgo\merged.profdata"; $env:RB_PGO = 'USE'; $env:RB_PROFILE = if (Test-Path $mine) { $mine } else { "$R\reborn\installer\pgo\infamous.profdata" }
$k = Key "$S\build_reborn.cmd", $env:RB_PROFILE
if (Todo 'build' $k) {
  Say 'build' 'Compiling (3 to 40 minutes)'
  $env:RB_EXTRA = '-DPORT_PPU_VR=ALL -DPORT_PPU_ABI=ON'; $env:BUILD_ARGS = "-j $Jobs"; $log = "$state\build.log"
  "profile: $env:RB_PROFILE"; "log:     $log"
  $e = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; $env:RB_LOG = $log; & "$S\build_reborn.cmd" build-release; $c = $LASTEXITCODE; $ErrorActionPreference = $e
  if ($c -or -not (Test-Path "$R\reborn\infamous-recomp\build-release\inFamousRecomp.exe")) { if (-not $Ui) { Get-Content $log -Tail 25 }; Fail "The build failed; everything it said is in`n$log" }
  Done 'build' $k
}
$k = Key "$S\launcher", "$S\portable", "$R\VERSION"
if (Todo 'launcher' $k) {
  Say 'launcher' 'Launcher'
  Run 'launcher' { & "$S\launcher\build.cmd" }
  try { & "$S\portable\make_update.ps1" -Build build-release -Out "$R\dist" -NoZip } catch { Fail $_.Exception.Message }
  if (-not (Test-Path "$R\dist\ProjectConduit.exe")) { Fail 'No dist\ProjectConduit.exe was made.' }
  [IO.File]::WriteAllText("$R\dist\game-folder.txt", (Get-Content "$state\game.txt" -Encoding UTF8 -TotalCount 1)); Done 'launcher' $k
}
if (-not (Test-Path "$R\dist\game-folder.txt") -or [IO.File]::ReadAllText("$R\dist\game-folder.txt") -ne $g) { [IO.File]::WriteAllText("$R\dist\game-folder.txt", $g) }
Say 'ready' 'Ready'
"Open $R\dist\ProjectConduit.exe"
"It holds code made from your copy of the game: for you only, do not share it."
