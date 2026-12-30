# Where the bench scripts find the game: this repository; a portable copy (INF_PORTABLE = folder with game\, hdd0\, flash\); or each
# folder by itself (INF_GAME = the disc folder that holds PS3_GAME, INF_HDD0, INF_FLASH).
$Game = "$root\Infamous"; $Hdd0 = "$root/work/hdd0"; $Flash = "$root/work/flash"
if ($env:INF_PORTABLE) { $Game = "$env:INF_PORTABLE\game"; $Hdd0 = "$env:INF_PORTABLE\hdd0"; $Flash = "$env:INF_PORTABLE\flash" }
if ($env:INF_GAME) { $Game = $env:INF_GAME }; if ($env:INF_HDD0) { $Hdd0 = $env:INF_HDD0 }; if ($env:INF_FLASH) { $Flash = $env:INF_FLASH }
$Py = $env:RB_PYTHON, "$root\.venv\Scripts\python.exe", "$root\python\python.exe", "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $Py) { $Py = "python" }
if (Test-Path "$root\paths.local.ps1") { . "$root\paths.local.ps1" }   # this PC's own ($Game, $Hdd0, $Flash, $Py); git-ignored
