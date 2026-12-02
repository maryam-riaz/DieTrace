<#
.SYNOPSIS
  Windows version of scripts/run_experiments.sh: builds the benchmarks, saves ground truth, runs them.

.DESCRIPTION
  Bench names come from BENCHES in the Makefile without "bench_" (cache_latency, line_size); none = all of them.
  Options (--name value) go to every benchmark named, so give a benchmark-specific option (e.g. --max-kb) with one bench only.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\run_experiments.ps1 -Name v15-windows -Cpu 2
  powershell -ExecutionPolicy Bypass -File scripts\run_experiments.ps1 -Name v15-windows -Cpu 2 line_size --timer wall
  powershell -ExecutionPolicy Bypass -File scripts\run_experiments.ps1 -Name v15-windows -Cpu 2 cache_latency --max-kb 131072 --reps 11

.NOTES
  Needs gcc on PATH (MSYS2 UCRT64: add C:\msys64\ucrt64\bin to PATH). See docs/setup.md.
  Follow the measurement rules in PLAN.md section 5 before and during the run.
#>
param(
    [Parameter(Mandatory = $true)][string]$Name,   # results folder name, e.g. v15-windows
    [int]$Cpu = 0,                                 # logical CPU to pin to
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest = @()   # bench names, then --option value pairs
)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Get-Command gcc -ErrorAction SilentlyContinue)) {
    throw "gcc not found. Install MSYS2 and add C:\msys64\ucrt64\bin to PATH (see docs/setup.md)."
}

$benches = @(); $opts = @()
for ($i = 0; $i -lt $Rest.Count; $i++) {
    if ($Rest[$i] -like "--*") {
        if ($i + 1 -ge $Rest.Count) { throw "option $($Rest[$i]) needs a value" }
        $opts += $Rest[$i], $Rest[$i + 1]; $i++
    } else { $benches += $Rest[$i] }
}
$all = ((Get-Content Makefile | Select-String '^BENCHES := (.+)$').Matches[0].Groups[1].Value -split '\s+') -replace '^build/bench_', ''
if ($benches.Count -eq 0) { $benches = $all }
foreach ($b in $benches) { if ($all -notcontains $b) { throw "unknown bench: $b (known: $($all -join ', '))" } }

$outDir = "results\$Name"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

foreach ($b in $benches) {
    & (Join-Path $PSScriptRoot "build.ps1") -Source "src\bench_$b.c" -Out "build\bench_$b.exe"
    if ($LASTEXITCODE -ne 0) { throw "compile of bench_$b failed" }
}

# Ground truth. Only named properties are saved, so the computer name never ends up in the file.
$gt = @()
$gt += "## Win32_Processor"
try { $gt += (Get-CimInstance Win32_Processor | Format-List Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, L2CacheSize, L3CacheSize | Out-String) }
catch { $gt += "unavailable: $_" }
$gt += "## Win32_CacheMemory (may be empty or incomplete on some machines; fill machines/<name>.md from CPU-Z or Coreinfo too)"
try { $gt += (Get-CimInstance Win32_CacheMemory | Format-List Purpose, Level, InstalledSize, MaxCacheSize, Associativity, CacheType, LineSize, BlockSize | Out-String) }
catch { $gt += "unavailable: $_" }
$gt += "## OS"
try { $gt += (Get-CimInstance Win32_OperatingSystem | Format-List Caption, Version, BuildNumber | Out-String) } catch { $gt += "unavailable: $_" }
$gt += "## Power plan"
try { $gt += (powercfg /getactivescheme | Out-String) } catch { $gt += "unavailable: $_" }
# Windows 11 power-mode slider. It is stored apart from the plan, so powercfg shows "Balanced" even on Best performance.
$gt += "## Power mode (slider, on AC)"
$modes = @{ "ded574b5-45a0-4f42-8737-46345c09c238" = "Best performance"; "961cc777-2547-4f9d-8174-7d86181b8a7a" = "Best power efficiency"; "00000000-0000-0000-0000-000000000000" = "Balanced" }
try {
    $overlay = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes" -ErrorAction Stop).ActiveOverlayAcPowerScheme
    if ($modes.ContainsKey("$overlay")) { $gt += $modes["$overlay"] } else { $gt += "unknown ($overlay)" }
} catch { $gt += "unavailable: $_" }
$gt += "## Virtualization-based security (Windows runs on Hyper-V when running; see docs/decisions.md D9)"
try {
    $dg = Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard -ClassName Win32_DeviceGuard -ErrorAction Stop
    $gt += "VBS status: $($dg.VirtualizationBasedSecurityStatus) (0 off, 1 enabled but not running, 2 running)"
    $gt += "Security services running: $(@($dg.SecurityServicesRunning) -join ',') (2 = Memory Integrity; 0 or empty = none)"
} catch { $gt += "unavailable: $_" }
$gt | Set-Content -Encoding utf8 "$outDir\ground_truth.txt"

foreach ($b in $benches) {
    Write-Host "running $b ..."
    $csv = "$outDir\$($b)_$(Get-Date -Format 'yyyyMMdd_HHmm').csv"
    & "build\bench_$b.exe" --pin $Cpu --out $csv @opts
    if ($LASTEXITCODE -ne 0) { throw "bench_$b failed" }
}
Write-Host "done -> $outDir"
