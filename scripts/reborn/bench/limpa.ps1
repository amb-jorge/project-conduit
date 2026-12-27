$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path; $py = if ($env:RB_PYTHON) { $env:RB_PYTHON } else { "python" }
# ends the helpers of my own bench runs (aovivo/praca/drive and the bench game under $root), nothing else
Get-CimInstance Win32_Process -Filter "name='python.exe' or name='powershell.exe'" | Where-Object { $_.CommandLine -match 'aovivo\.py|praca\.(py|ps1)|drive\.ps1 start|abmed\.py|route\.py' -and $_.ProcessId -ne $PID } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Get-Process inFamousRecomp -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$root\*" } | Stop-Process -Force
