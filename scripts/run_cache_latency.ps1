<#
.SYNOPSIS
  Windows version of scripts/run_cache_latency.sh: builds the benchmark, saves ground truth, runs E2.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\run_cache_latency.ps1 -Name thinkpad-windows -Cpu 2
  powershell -ExecutionPolicy Bypass -File scripts\run_cache_latency.ps1 -Name thinkpad-windows -Cpu 2 --max-kb 131072 --reps 11

.NOTES
  Needs gcc on PATH (MSYS2 UCRT64: add C:\msys64\ucrt64\bin to PATH). See docs/setup.md.
  Follow the measurement rules in PLAN.md section 5 before and during the run.
#>
param(
    [Parameter(Mandatory = $true)][string]$Name,   # results folder name, e.g. thinkpad-windows
    [int]$Cpu = 0,                                 # logical CPU to pin to
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Extra = @()   # any further arguments go to the benchmark
)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Get-Command gcc -ErrorAction SilentlyContinue)) {
    throw "gcc not found. Install MSYS2 and add C:\msys64\ucrt64\bin to PATH (see docs/setup.md)."
}

$outDir = "results\$Name"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$exe = "build\bench_cache_latency.exe"
& (Join-Path $PSScriptRoot "build.ps1") -Source src\bench_cache_latency.c -Out $exe
if ($LASTEXITCODE -ne 0) { throw "compile failed" }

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
$gt += "## Virtualization-based security (Hyper-V under Windows changes TLB behaviour; see docs/decisions.md D7)"
try {
    $dg = Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard -ClassName Win32_DeviceGuard -ErrorAction Stop
    $gt += "VBS status: $($dg.VirtualizationBasedSecurityStatus) (0 off, 1 enabled but not running, 2 running)"
} catch { $gt += "unavailable: $_" }
$gt | Set-Content -Encoding utf8 "$outDir\ground_truth.txt"

# Run E2
$stamp = Get-Date -Format "yyyyMMdd_HHmm"
$csv = "$outDir\cache_latency_$stamp.csv"
& $exe --pin $Cpu --out $csv @Extra
if ($LASTEXITCODE -ne 0) { throw "benchmark failed" }
Write-Host "done -> $outDir"
