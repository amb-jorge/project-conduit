# Your copy of the game, made ready by setup.ps1: from a disc image (.iso) or from a folder whose program is still encrypted. Read by setup.ps1, which has $R, $S, $Ui, $EbootSha, Tell, Fail.
#   .iso      disc.cs takes the files out, into disc\ of this project's folder; the image is only read
#   EBOOT.BIN RPCS3 decrypts it (rpcs3.exe --decrypt). RPCS3 comes from its makers' page, does this one thing and is deleted again
# The disc key of an encrypted image has to be beside it (<same name>.dkey); it comes from whoever made the image of the disc. There are no keys in here.
$Rpcs3 = 'https://github.com/RPCS3/rpcs3-binaries-win/releases/download/build-05a9d96058229ebb82b3e1d2be762dc6ab6e4a50/rpcs3-v0.0.43-20604-05a9d960_win64_msvc.7z', 37224177, '8a0e32dc419b9697631d86fd674ce4570f439cc9ae2cbea75c89a70d87726ef8'
$SevenZip = 'https://github.com/ip7z/7zip/releases/download/26.07/7zr.exe', 601600, '62eaefc9b69b9e9946438f552ba465521988c10611ed5e703e6bbb15747f2beb'      # 7-Zip's own small program: Windows 10 cannot open .7z

$VcRuntime = 'https://download.visualstudio.microsoft.com/download/pr/c0766656-b09f-4879-a744-aa308d9daf5e/9C02C9ED120F671B900E6B9471D890E3B2414117A7E53F4AE2E855466FA2B7C9/VC_redist.x64.exe', 18863624, '9c02c9ed120f671b900e6b9471d890e3b2414117a7e53f4ae2e855466fa2b7c9'
function LacksRuntime { [bool]('msvcp140.dll', 'msvcp140_1.dll', 'vcruntime140.dll', 'vcruntime140_1.dll' | Where-Object { -not (Test-Path "$env:WINDIR\System32\$_") }) }

function EbootOk($p) { (Test-Path -LiteralPath $p) -and (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -eq $EbootSha }
function OpenDisc($iso) {
  if (-not ('Ps3Disc' -as [type])) { Add-Type -TypeDefinition ([IO.File]::ReadAllText("$S\disc.cs")) }
  New-Object Ps3Disc $iso
}
$wrong = 'It has to be the first inFamous, from the disc BCES00220 or BCUS98119, without a game update.'

# What was chosen, in a word for the installer: ok, iso, bin (these work) or none, noelf, other, key, badkey, broken. Quick: nothing is written.
function LookAtGame([string]$game) {
  $r = @{ State = ''; Folder = $null; Iso = $null; Why = '' }
  function Say1($state, $why) { $r.State = $state; $r.Why = $why; $r }
  if (-not (Test-Path -LiteralPath $game)) { return Say1 'none' "There is no $game" }
  $p = (Resolve-Path -LiteralPath $game).ProviderPath
  if (Test-Path -LiteralPath $p -PathType Leaf) {
    if ([IO.Path]::GetExtension($p) -ne '.iso') { return Say1 'none' "$p is neither a folder nor an .iso" }
    try { $d = OpenDisc $p } catch { return Say1 'broken' "This is not the image of a PS3 game disc, or it is damaged: $($_.Exception.GetBaseException().Message)" }
    $t = $d.Trouble; $r.Id = $d.Id; $r.Title = $d.Title; $r.Bytes = $d.Bytes; $d.Dispose(); $r.Iso = $p
    if ($t -eq 'short') { return Say1 'broken' 'The end of this .iso is missing: copy it again.' }
    if ($t -eq 'key') { return Say1 'key' "This .iso is encrypted. Put the key of your disc beside it, as $([IO.Path]::GetFileNameWithoutExtension($p)).dkey" }
    if ($t -eq 'badkey') { return Say1 'badkey' 'The .dkey beside this .iso is not the key of this disc.' }
    if ($r.Title -notmatch 'infamous' -or $r.Title -match 'infamous\W*2') { return Say1 'other' "This is `"$($r.Title)`" ($($r.Id)). $wrong" }
    return Say1 'iso' "The disc image of $($r.Title) ($($r.Id))."
  }
  $g = $p.TrimEnd('\')
  if (-not (Test-Path -LiteralPath "$g\PS3_GAME")) { $i = Get-ChildItem -LiteralPath $g -Directory | Where-Object { Test-Path -LiteralPath "$($_.FullName)\PS3_GAME\USRDIR" } | Select-Object -First 1; if ($i) { $g = $i.FullName } }
  $u = "$g\PS3_GAME\USRDIR"; $r.Folder = $g
  if (-not (Test-Path -LiteralPath $u)) { return Say1 'none' "No PS3_GAME\USRDIR in $game`nIt has to be the disc: an .iso or the folder with its files, not RPCS3's dev_hdd0 (docs\BUILDING.md, 'Your copy of the game')." }
  if (Test-Path -LiteralPath "$u\EBOOT.elf") { if (EbootOk "$u\EBOOT.elf") { return Say1 'ok' 'The game is the right one.' } else { return Say1 'other' "This EBOOT.elf is not the one the port was made from. $wrong" } }
  if (Test-Path -LiteralPath "$u\EBOOT.BIN") { return Say1 'bin' 'The game is here; its program (EBOOT.BIN) will be decrypted.' }
  Say1 'noelf' "Neither EBOOT.elf nor EBOOT.BIN is in $u`: this copy is not complete."
}

# EBOOT.BIN -> a decrypted copy in work\eboot, checked. Returns its path.
function Decrypt([string]$bin) {
  $w = "$R\work\eboot"; $x = "$R\work\rpcs3"; New-Item -ItemType Directory -Force $w | Out-Null; Remove-Item "$w\EBOOT.*" -Force
  $f = [IO.File]::OpenRead($bin); $h = New-Object byte[] 4; $null = $f.Read($h, 0, 4); $f.Dispose()
  if ($h[0] -eq 0x7F -and $h[1] -eq 0x45) { Copy-Item -LiteralPath $bin "$w\EBOOT.elf" }      # somebody has decrypted it already and kept the name
  else {
    . "$S\fetch.ps1"; $z = "$R\work\download\rpcs3.7z"; $seven = "$R\work\download\7zr.exe"
    try {
      if (-not (Right $z $Rpcs3[1] $Rpcs3[2])) { Write-Host 'Getting RPCS3 from github.com/RPCS3 (36 MB, GPL-2.0)'; Fetch $Rpcs3[0] $z $Rpcs3[1] $Rpcs3[2] }
      if (-not (Right $seven $SevenZip[1] $SevenZip[2])) { Fetch $SevenZip[0] $seven $SevenZip[1] $SevenZip[2] }
    } catch { Fail $_.Exception.Message }
    if (Test-Path $x) { Remove-Item -Recurse -Force $x }
    & $seven x -y -bd "-o$x" $z | Out-Null; if ($LASTEXITCODE -or -not (Test-Path "$x\rpcs3.exe")) { Fail 'RPCS3 could not be unpacked.' }
    if (LacksRuntime) {      # RPCS3 takes it from Windows only, not from beside itself. PCs with other games have it
      $vc = "$R\work\download\VC_redist.x64.exe"; Write-Host "Microsoft's C++ runtime is missing: Windows asks you to allow its installation (18 MB)"
      try { Fetch $VcRuntime[0] $vc $VcRuntime[1] $VcRuntime[2]; $p = Start-Process $vc -ArgumentList '/install', '/passive', '/norestart' -Verb RunAs -PassThru -Wait } catch { Fail "RPCS3 needs Microsoft's C++ runtime (https://aka.ms/vs/17/release/vc_redist.x64.exe), and it was not installed: $($_.Exception.Message)" }
      Remove-Item $vc -ErrorAction SilentlyContinue; if (LacksRuntime) { Fail "Microsoft's C++ runtime could not be installed (code $($p.ExitCode)). Install it from https://aka.ms/vs/17/release/vc_redist.x64.exe and start again." }
    }
    Write-Host 'RPCS3 decrypts EBOOT.BIN'; Copy-Item -LiteralPath $bin "$w\EBOOT.BIN"; [IO.File]::WriteAllText("$w\nothing.txt", '')      # it asks for a key when a file is damaged: nobody answers
    $p = Start-Process "$x\rpcs3.exe" -ArgumentList '--decrypt', "`"$w\EBOOT.BIN`"" -WorkingDirectory $x -WindowStyle Hidden -PassThru -RedirectStandardInput "$w\nothing.txt" -RedirectStandardOutput "$w\rpcs3.out.txt" -RedirectStandardError "$w\rpcs3.err.txt"
    if (-not $p.WaitForExit(90000)) { $p.Kill(); Fail 'RPCS3 did not finish decrypting EBOOT.BIN.' }
    Start-Sleep -Milliseconds 300; Remove-Item -Recurse -Force $x -ErrorAction SilentlyContinue; Remove-Item $z, $seven -ErrorAction SilentlyContinue
    if (-not (Test-Path "$w\EBOOT.elf")) { Fail 'RPCS3 could not decrypt EBOOT.BIN: the file is damaged, or not from the disc.' }
  }
  if (-not (EbootOk "$w\EBOOT.elf")) { Tell 'game other'; Fail "The program of this copy is another one than the port was made from. $wrong" }
  "$w\EBOOT.elf"
}

# Makes a folder that has everything out of what LookAtGame found. Returns that folder.
function MakeReady($look) {
  if ($look.Iso) {
    $to = "$R\disc"; $mark = "$to\made-by-setup.txt"; $i = Get-Item -LiteralPath $look.Iso; $from = "$($i.FullName)|$($i.Length)|$($i.LastWriteTimeUtc.Ticks)"
    if (Test-Path $to) {
      if ((Get-Item $to).Attributes -band [IO.FileAttributes]::ReparsePoint) { Fail "$to is a link: move it away first." }
      if (Test-Path $mark) { if ((Get-Content $mark -TotalCount 1 -Encoding UTF8) -ne $from) { Remove-Item -Recurse -Force $to } }      # files of another image, taken out by us
      elseif (Get-ChildItem $to -Force | Select-Object -First 1) { Fail "$to has files that this setup did not put there: move them away first." }
    }
    New-Item -ItemType Directory -Force $to | Out-Null; if (-not (Test-Path $mark)) { Set-Content $mark $from, 'The files of your disc, taken out of that .iso. The game reads them here; the .iso itself is not needed any more.' -Encoding UTF8 }
    $have = (Get-ChildItem $to -Recurse -File -Force | Measure-Object Length -Sum).Sum; $need = $look.Bytes - $have + 4GB; $free = (New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($to))).AvailableFreeSpace
    if ($free -lt $need) { Fail ("The disk of this folder has {0:N1} GB free; {1:N1} GB are needed, {2:N1} of them for the files of the disc." -f ($free / 1GB), ($need / 1GB), ([Math]::Max(0, $look.Bytes - $have) / 1GB)) }
    $elf = "$to\PS3_GAME\USRDIR\EBOOT.elf"
    try {
      $d = OpenDisc $look.Iso
      try {
        $d.One('PS3_GAME/USRDIR/EBOOT.BIN', $to); if (-not (EbootOk $elf)) { Copy-Item (Decrypt "$to\PS3_GAME\USRDIR\EBOOT.BIN") $elf -Force }      # first: another game is noticed before 7 GB are copied
        Write-Host "Taking the files out of $($i.Name)"; $d.Extract($to, $Ui)
      } finally { $d.Dispose() }
    } catch { Fail "The files could not be taken out of the .iso: $($_.Exception.GetBaseException().Message)" }
    $g = $to
  }
  else {
    $g = $look.Folder; $made = Decrypt "$g\PS3_GAME\USRDIR\EBOOT.BIN"
    try { Copy-Item -LiteralPath $made "$g\PS3_GAME\USRDIR\EBOOT.elf" -ErrorAction Stop } catch { Fail "EBOOT.elf cannot be written to $g\PS3_GAME\USRDIR: copy the game to a folder where that is allowed." }
  }
  Remove-Item -Recurse -Force "$R\work\eboot" -ErrorAction SilentlyContinue; $g
}
