# Clock and load of the core classes while something runs: clocks.ps1 [seconds]  (P = performance cores, E = efficiency, LP = low power)
param([int]$Seconds = 8)
$n = 0; $s = @{}
$t = (Get-Date).AddSeconds($Seconds)
while ((Get-Date) -lt $t) {
  Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation | Where-Object { $_.Name -match '^0,\d+$' } | ForEach-Object {
    $i = [int]($_.Name -split ",")[1]; if (-not $s[$i]) { $s[$i] = @(0.0, 0.0, 0.0) }
    $s[$i][0] += $_.PercentProcessorTime; $s[$i][1] += [double]$_.ActualFrequency * $_.PercentProcessorTime; $s[$i][2] += $_.PercentProcessorUtility }
  $n++ ; Start-Sleep -Milliseconds 700 }
$row = foreach ($i in ($s.Keys | Sort-Object)) { "{0}:{1:N0}%@{2:N0}" -f $i, ($s[$i][0] / $n), $(if ($s[$i][0]) { $s[$i][1] / $s[$i][0] } else { 0 }) }
$row -join "  "
