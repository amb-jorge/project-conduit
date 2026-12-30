# Average power over some seconds from the CPU's own energy counters (RAPL through WMI): watts.ps1 [seconds]
#   -> "PKG 38.2 W  cores 21.0 W  gpu 9.1 W". PKG = the whole chip. At a fixed frame rate in a fixed scene this is the steadiest
# figure for "how much does the game cost" on a laptop, where CPU and GPU share one budget and fps follow the temperature.
param([double]$Seconds = 15)
function Read-Energy { $h = @{}; Get-CimInstance Win32_PerfRawData_PowerMeterCounter_EnergyMeter | ForEach-Object { $h[$_.Name] = [double]$_.Energy }; $h.t = [Diagnostics.Stopwatch]::GetTimestamp(); $h }
$a = Read-Energy; Start-Sleep -Milliseconds ([int]($Seconds * 1000)); $b = Read-Energy
$dt = ($b.t - $a.t) / [Diagnostics.Stopwatch]::Frequency
$w = { param($n) ($b["RAPL_Package0_$n"] - $a["RAPL_Package0_$n"]) * 3.6e-9 / $dt }   # pWh -> J
"PKG {0:N1} W  cores {1:N1} W  gpu {2:N1} W" -f (& $w "PKG"), (& $w "PP0"), (& $w "PP1")
