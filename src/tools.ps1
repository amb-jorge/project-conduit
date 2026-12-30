# Git, Python and the C++ tools for setup.ps1, for a PC that lacks them. Nothing is installed in Windows: they are plain files in tools\ of the project's folder, from their
# makers' own pages (tools.txt), and only the parts that are needed (200 MB instead of the 3 GB of Visual Studio). Read by setup.ps1, which has $S, Tell, Fail.
#   temp  they are deleted when the game is ready; the next update gets them again
#   keep  they stay (800 MB)
function ToolRows { Get-Content "$S\tools.txt" | Where-Object { $_ -and $_[0] -ne '#' } | ForEach-Object { , @($_ -split ' \| ') } }
function ToolReady($id, $at) { (Test-Path "$at\$id.txt") -and (Get-Content "$at\$id.txt" -TotalCount 1) -eq (ToolMark $id) }
function ToolMark($id) { (ToolRows | Where-Object { $_[0] -eq 'from' -and $_[1] -eq $id } | ForEach-Object { $_[4].Substring(0, 8) }) -join ' ' }      # changes with the versions in the list

# Gets the tools $ids into $at.
function GetTools([string[]]$ids, [string]$at) {
  $rows = @(ToolRows); $from = @($rows | Where-Object { $_[0] -eq 'from' -and $_[1] -in $ids }); $disk = ($from | ForEach-Object { [long]$_[3] } | Measure-Object -Sum).Sum
  $free = (New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($at))).AvailableFreeSpace; if ($free -lt $disk + 4GB) { Fail ("The disk of this folder has {0:N1} GB free; {1:N1} GB are needed." -f ($free / 1GB), (($disk + 4GB) / 1GB)) }
  if (-not ('WebZip' -as [type])) { Add-Type -TypeDefinition ([IO.File]::ReadAllText("$S\webzip.cs")) -ReferencedAssemblies System.IO.Compression, System }
  [WebZip]::Received = 0; [WebZip]::Expected = [long](($from | ForEach-Object { [long]$_[2] } | Measure-Object -Sum).Sum * 1.02)
  foreach ($id in $ids) {
    $t = $rows | Where-Object { $_[0] -eq 'tool' -and $_[1] -eq $id }; $mine = @($from | Where-Object { $_[1] -eq $id })
    Write-Host ("{0}: {1} MB from {2} (licence: {3})" -f $t[2], [Math]::Ceiling(($mine | ForEach-Object { [long]$_[2] } | Measure-Object -Sum).Sum / 1MB), (($mine | ForEach-Object { ([Uri]$_[5]).Host } | Select-Object -Unique) -join ' and '), $t[4])
    if (Test-Path "$at\$id") { Remove-Item -LiteralPath "$at\$id" -Recurse -Force }
    foreach ($f in $mine) {
      try { $sum = [WebZip]::Get($f[5], $f[6], $(if ($f[7] -eq '-') { '' } else { $f[7] }), "$at\$($f[8])") } catch { Fail "$($t[2]) could not be downloaded: $($_.Exception.GetBaseException().Message)" }
      if ($sum -ne $f[4]) { Remove-Item -LiteralPath "$at\$id" -Recurse -Force; Fail "$($t[2]): not the expected files, thrown away ($($f[5]))." }
    }
    Set-Content "$at\$id.txt" (ToolMark $id)
  }
}

# Deletes them, if that was the choice.
function DropTools($at) {
  if (-not (Test-Path $at) -or ((Get-Item $at).Attributes -band [IO.FileAttributes]::ReparsePoint)) { return }
  foreach ($id in 'git', 'python', 'cpp') { foreach ($p in "$at\$id.txt", "$at\$id") { if (Test-Path $p) { Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction SilentlyContinue } } }
  if (-not (Get-ChildItem $at -Force)) { Remove-Item $at }
}
