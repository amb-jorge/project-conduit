# Builds inFamous for PC, with this project's optimisations and visuals, from YOUR copy of the game.
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -Game "D:\Dumps\inFamous"
#     -Game        the .iso of the disc, the folder with PS3_GAME, or an inFAMOUSreborn install. What is still encrypted gets decrypted (src\dump.ps1)
#     -Components  what to download from NVIDIA, Intel and AMD: dlss,xess,fsr,mfg (any of them) or none; asked when not given
#     -Tools       if Git, Python or the C++ tools are missing: temp = download them into tools\ and delete them at the end, keep = leave them there; asked when not given
#     -Python      a Python 3.11 or newer to make the project's own .venv with (default: the one in the PATH)
#     -Jobs        how many programs at once (default: the number of processor threads)
#     -Check       only look at what is missing on this PC (-At <folder>: for a project in that folder)
#     -NoBuild     stop before compiling
#     -Again       a step name (upstream, components, python, code, patches, art, build, launcher): do it again, and what depends on it
# Finished steps are skipped until something they were made from changes, so it can be stopped, started again and updated.
# The game's folder is only read; if it has no EBOOT.elf yet, that one file is added. The installer (Project-Conduit-Setup.exe) runs this same script.
param([string]$Game, [string]$Components, [ValidateSet('', 'temp', 'keep')][string]$Tools = '', [string]$Python, [int]$Jobs = [Environment]::ProcessorCount, [switch]$Check, [string]$At, [switch]$NoBuild,
      [ValidateSet('', 'upstream', 'components', 'python', 'code', 'patches', 'art', 'build', 'launcher')][string]$Again = '')
$ErrorActionPreference = 'Stop'
$R = $PSScriptRoot; $S = "$R\src"; $state = "$R\work\setup"
$Upstream = 'https://github.com/whompay/inFAMOUSreborn.git'; $Commit = '06a6555aa225bb9d25fa64ef4f40391a2bd70c51'
$EbootSha = '095d851432f3b55179cd725b46838ffedb3e5eb9f73889e52b6f11f3d3f494fd'
$Ui = [bool]$env:INF_SETUP_UI      # the installer reads the lines that begin with @
if ($Ui) { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false }
function Tell($t) { if ($Ui) { Write-Host "@$t" } }
function Say($key, $t) { Tell "step $key"; Write-Host "`n== $t" -ForegroundColor Cyan }
function Fail($t) { if ($Ui) { ($t -split "`n") | ForEach-Object { Tell "fail $($_.Trim())" } } else { Write-Host "`n$t" -ForegroundColor Red }; exit 1 }
function Run([string]$what, [scriptblock]$do) { $e = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; & $do; $c = $LASTEXITCODE; $ErrorActionPreference = $e; if ($c) { Fail "$what failed (exit code $c)." } }

# ---------------------------------------------------------------- what this PC has, and what it lacks
Say 'check' 'Checking this PC'
. "$S\tools.ps1"; if (-not $At) { $At = $R }; $T = "$At\tools"; $lack = @()
function PyVersion($p) { try { & $p -c "import sys;print('%d.%d.%d' % sys.version_info[:3] if sys.maxsize > 2**32 else '0.0')" 2>$null } catch { '0.0' } }
function FindTools {      # what is in tools\ comes first: a Python that changes from one time to the next would have its packages made again
  $script:lack = @()
  if (ToolReady 'git' $T) { $env:Path = "$T\git\cmd;$env:Path" } elseif ($env:INF_NO_TOOLS -or -not (Get-Command git -ErrorAction SilentlyContinue)) { $script:lack += 'git' }
  if (-not $Python -and (ToolReady 'python' $T)) { $script:Python = "$T\python\python.exe" }
  if (-not $Python -and -not $env:INF_NO_TOOLS) {      # the one in the PATH, else one installed for this user or for everyone
    $all = @(Get-Command python -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | ForEach-Object { $_.Source })
    $all += @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object { [int]($_.Directory.Name -replace '\D') } -Descending | ForEach-Object { $_.FullName })
    $script:Python = $all | Where-Object { [version](PyVersion $_) -ge [version]'3.11' } | Select-Object -First 1
  }
  $script:v = if ($Python) { PyVersion $Python } else { '0.0' }; if ([version]$v -lt [version]'3.11') { $script:lack += 'python' }
  $script:vs = $null; $env:RB_TOOLS = $null
  if (ToolReady 'cpp' $T) { $script:vs = "$T\cpp"; $env:RB_TOOLS = $vs }
  elseif (-not $env:INF_NO_TOOLS) {      # Visual Studio 2022 with C++, Clang and CMake
    $w = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    $script:vs = @(if (Test-Path $w) { & $w -products * -version '[17.0,18.0)' -property installationPath }) | Where-Object { (Get-ChildItem "$_\VC\Tools\MSVC\*\bin\Hostx64\x64\link.exe" -ErrorAction SilentlyContinue) -and (Test-Path "$_\VC\Tools\Llvm\x64\bin\clang-cl.exe") -and (Test-Path "$_\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe") } | Select-Object -First 1
  }
  if (-not $vs) { $script:lack += 'cpp' }; $env:RB_VS = $vs
}      # (INF_NO_TOOLS=1: as if this PC had none of them, for tests)
FindTools; $lack | ForEach-Object { Tell "miss $_" }
if (-not $lack) { "Git, Python $v and the C++ tools are here." }
else {
  $names = ($lack | ForEach-Object { $i = $_; ToolRows | Where-Object { $_[0] -eq 'tool' -and $_[1] -eq $i } | ForEach-Object { $_[2] } }) -join ', '; $mb = [Math]::Ceiling((ToolRows | Where-Object { $_[0] -eq 'from' -and $_[1] -in $lack } | ForEach-Object { [long]$_[2] } | Measure-Object -Sum).Sum / 1MB)
  "Not on this PC: $names"
}

# ---------------------------------------------------------------- the game
. "$S\dump.ps1"
if (-not $Game -and (Test-Path "$state\game.txt")) { $Game = Get-Content "$state\game.txt" -Encoding UTF8 -TotalCount 1 }
if ($Game) { $look = LookAtGame $Game; Tell "game $($look.State)"; if ($look.State -notin 'ok', 'iso', 'bin') { Fail $look.Why }; $look.Why }
elseif (-not $Check) { Fail 'Say where your game is: setup.ps1 -Game "<the .iso, or the folder with PS3_GAME>"' }
if ($Check) { exit 0 }
New-Item -ItemType Directory -Force $state | Out-Null
if ($lack) {
  if (-not $Tools -and (Test-Path "$state\tools.txt")) { $Tools = Get-Content "$state\tools.txt" -TotalCount 1 }
  if (-not $Tools) {
    Tell 'choose tools'; if ($Ui -or [Console]::IsInputRedirected) { Fail "Missing on this PC: $names. Say -Tools temp or -Tools keep to have them downloaded ($mb MB)." }
    Write-Host "`nThey can be downloaded from their makers' pages ($mb MB), under their licences (addresses: src\tools.txt). Nothing is installed in Windows: they go to $T"
    Write-Host "  t = temporary: deleted at the end, and downloaded again by the next update`n  k = keep them there (800 MB)`n  other = stop"
    $Tools = switch ("$(Read-Host 'Your choice')".Trim().ToLower()) { 't' { 'temp' } 'k' { 'keep' } default { exit 1 } }
  }
  Say 'tools' 'Getting the tools'; GetTools $lack $T; Set-Content "$state\tools.txt" $Tools; FindTools; if ($lack) { Fail "The tools in $T do not work on this PC: $($lack -join ', ')" }
}
elseif ($Tools -and (Test-Path $T)) { Set-Content "$state\tools.txt" $Tools }
Tell 'done tools'
if ($look.State -eq 'ok') { $g = $look.Folder } else { Say 'game' 'Getting your copy of the game ready'; $g = MakeReady $look; Tell 'game ok'; 'The game is the right one.' }
Tell 'done game'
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
  Say 'upstream' 'Getting the base code and applying our changes'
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
    Run 'git clean' { git -C "$R\reborn" clean -fdq -e '/Infamous (*' @($theirs | ForEach-Object { '-e'; "/$_/" }) }      # Infamous (...): a link to the game itself, never to be looked into; with the bracket, for infamous-recomp has to be cleaned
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
if (-not (Test-Path $hops[0])) { $hops = "$S\pgo\spu_hops.json", $hops[1] }      # none: the counts of our games that come with the project
$k = Key (@("$S\prepare_reborn.py", "$S\patch_*.py", "$S\spu_deadregs.py", "$S\spu_region.py", "$S\spu_vregs.py", "$S\plug_entries.py", "$S\spu_fuse.py", "$S\spu_lsk.py", "$S\spu_ins.py", "$S\spu_codelines.py", "$S\spu_div.py", "$S\pgo\spu_hot.json") + $hops)
if (Todo 'code' $k) {
  Say 'code' 'Translating the game''s code (1 to 10 minutes)'
  Run 'prepare_reborn.py' { & $Py "$S\prepare_reborn.py" --elf $elf --python $Py --jobs $Jobs --regen }
  Done 'code' $k
}
if (Todo 'patches' $k) {
  Say 'patches' 'Optimising the translated code'
  $spu = "$R\reborn\infamous-recomp\spu"; $vis = "$spu\jobmod_50f371dc382d_e3D90\spu_recomp_rc.c"
  Run 'patch_draw.py' { & $Py "$S\patch_draw.py" --undo | Select-Object -Last 1 }; Run 'patch_sea.py' { & $Py "$S\patch_sea.py" --undo | Select-Object -Last 1 }      # if this step was stopped half-way: spu_fuse.py wants the code without all these
  Run 'patch_jobs.py' { & $Py "$S\patch_jobs.py" $spu --undo | Select-Object -Last 1 }; Run 'patch_vissort.py' { & $Py "$S\patch_vissort.py" $vis --undo | Select-Object -Last 1 }
  foreach ($p in 'spu_ins.py', 'spu_lsk.py') { Run $p { & $Py "$S\$p" --undo | Select-Object -Last 1 } }
  foreach ($p in @('patch_mainloop.py'), @('patch_ctr64.py'), @('patch_aspect.py'), @('patch_stvx.py'), @('patch_anim.py'), @('patch_main.py'), @('spu_deadregs.py', "$R\reborn\infamous-recomp\spu")) { $a = @("$S\$($p[0])") + @($p | Select-Object -Skip 1); Run $p[0] { & $Py @a | Select-Object -Last 1 } }
  if (Test-Path $hops[0]) {
    $a = @("$S\spu_region.py", $hops[0], '--mod', 'jobmod_2e6aac'); if (Test-Path $hops[1]) { $a += '--const', $hops[1] }
    Run 'spu_region.py' { & $Py @a | Select-Object -Last 1 }
  }
  Run 'spu_vregs.py' { & $Py "$S\spu_vregs.py" | Select-Object -Last 1 }
  Run 'plug_entries.py' { & $Py "$S\plug_entries.py" $elf | Select-Object -Last 1 }
  Run 'patch_ice.py' { & $Py "$S\patch_ice.py" | Select-Object -Last 1 }
  Run 'patch_vis.py' { & $Py "$S\patch_vis.py" | Select-Object -Last 1 }
  Run 'spu_fuse.py' { & $Py "$S\spu_fuse.py" --all | Select-Object -Last 1 }      # after the others: it takes their blocks as they are
  Run 'spu_lsk.py' { & $Py "$S\spu_lsk.py" | Select-Object -Last 1 }
  Run 'spu_ins.py' { & $Py "$S\spu_ins.py" | Select-Object -Last 1 }
  foreach ($p in 'spu_div.py', 'patch_draw.py', 'patch_sea.py', 'patch_part.py') { Run $p { & $Py "$S\$p" | Select-Object -Last 1 } }
  Run 'patch_vissort.py' { & $Py "$S\patch_vissort.py" $vis | Select-Object -Last 1 }; Run 'patch_jobs.py' { & $Py "$S\patch_jobs.py" $spu | Select-Object -Last 1 }
  Run 'spu_codelines.py' { & $Py "$S\spu_codelines.py" $elf | Select-Object -Last 1 }
  Done 'patches' $k
}
$k = Key "$S\ui"
if (Todo 'art' $k) {
  Say 'art' 'Drawing the menu and the buttons'
  New-Item -ItemType Directory -Force "$R\reborn\infamous-recomp\assets" | Out-Null
  Run 'make_menu_art.py' { & $Py "$S\ui\make_menu_art.py" "$R\reborn\infamous-recomp\assets\menu_art.bin" }
  Run 'make_pad_prompts.py' { & $Py "$S\ui\make_pad_prompts.py" --game "$R\Infamous" }
  Run 'make_map_icons.py' { & $Py "$S\ui\make_map_icons.py" --game "$R\Infamous" }
  Done 'art' $k
}
if ($NoBuild) { 'Ready to compile.'; exit 0 }

# ---------------------------------------------------------------- compile
# what the compiler learns from: your own recording, else the one that comes with this project (unpacked for this folder), else that of inFAMOUSreborn
$mine = "$R\work\pgo\merged.profdata"; $ours = "$R\work\pgo\conduit.profdata"; $tool = "$vs\VC\Tools\Llvm\x64\bin\llvm-profdata.exe"; $env:RB_PGO = 'USE'
if (-not (Test-Path $mine) -and (Test-Path $tool)) {
  $k = Key "$S\pgo\conduit.proftext.xz", "$S\pgo_pack.py" $R
  if (-not (Test-Path $ours) -or -not (Test-Path "$ours.key") -or (Get-Content "$ours.key" -TotalCount 1) -ne $k) { Run 'pgo_pack.py' { & $Py "$S\pgo_pack.py" use $tool $R $ours | Select-Object -Last 1 }; Set-Content "$ours.key" $k }
}
$env:RB_PROFILE = @($mine, $ours, "$R\reborn\installer\pgo\infamous.profdata") | Where-Object { Test-Path $_ } | Select-Object -First 1
# a processor without AVX2 gets a build of its own (SSE4.1): CMake asks it by itself; the small program for the HD textures is told here. INF_NO_AVX2=1: as if this one had none, for tests
Add-Type -Namespace Inf -Name Cpu -MemberDefinition '[DllImport("kernel32.dll")] public static extern bool IsProcessorFeaturePresent(uint f);'
$old = $env:INF_NO_AVX2 -or -not [Inf.Cpu]::IsProcessorFeaturePresent(40); $env:TEXHD_ARCH = if ($old) { ' ' } else { '/arch:AVX2' }
$k = Key @("$S\build_reborn.cmd", $env:RB_PROFILE) "$env:INF_NO_AVX2"
if (Todo 'build' $k) {
  Say 'build' 'Compiling (3 to 40 minutes)'
  $env:RB_EXTRA = '-DPORT_PPU_VR=ALL -DPORT_PPU_ABI=ON' + $(if ($env:INF_NO_AVX2) { ' -DPORT_CPU_AUTO_SIMULATE=ON' }); $env:BUILD_ARGS = "-j $Jobs"; $log = "$state\build.log"
  "profile: $env:RB_PROFILE"; "log:     $log"
  $e = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; $env:RB_LOG = $log; & "$S\build_reborn.cmd" build-release; $c = $LASTEXITCODE; $ErrorActionPreference = $e
  if ($c -or -not (Test-Path "$R\reborn\infamous-recomp\build-release\inFamousRecomp.exe")) { if (-not $Ui) { Get-Content $log -Tail 25 }; Fail "The build failed; everything it said is in`n$log" }
  Done 'build' $k
}
$k = Key "$S\launcher", "$S\portable", "$S\texhd", "$R\VERSION"
if (Todo 'launcher' $k) {
  Say 'launcher' 'Launcher'
  Run 'launcher' { & "$S\launcher\build.cmd" }
  try { & "$S\portable\make_update.ps1" -Build build-release -Out "$R\dist" -NoZip } catch { Fail $_.Exception.Message }
  if (-not (Test-Path "$R\dist\ProjectConduit.exe")) { Fail 'No dist\ProjectConduit.exe was made.' }
  [IO.File]::WriteAllText("$R\dist\game-folder.txt", (Get-Content "$state\game.txt" -Encoding UTF8 -TotalCount 1)); Done 'launcher' $k
}
if (-not (Test-Path "$R\dist\game-folder.txt") -or [IO.File]::ReadAllText("$R\dist\game-folder.txt") -ne $g) { [IO.File]::WriteAllText("$R\dist\game-folder.txt", $g) }
if ((Test-Path "$state\tools.txt") -and (Get-Content "$state\tools.txt" -TotalCount 1) -eq 'temp' -and (Test-Path $T)) { 'Deleting the downloaded tools'; $env:Path = $env:Path.Replace("$T\git\cmd;", ''); DropTools $T }
Say 'ready' 'Ready'
"Open $R\dist\ProjectConduit.exe"
"It holds code made from your copy of the game: for you only, do not share it."
