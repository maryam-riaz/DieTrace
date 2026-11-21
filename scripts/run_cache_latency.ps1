<#
.SYNOPSIS
  Windows version of scripts/run_cache_latency.sh: builds the benchmark, saves ground truth, runs E2.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\run_cache_latency.ps1 -Name thinkpad-windows -Cpu 2
  powershell -ExecutionPolicy Bypass -File scripts\run_cache_latency.ps1 -Name thinkpad-windows -Cpu 2 -Extra "--max-kb","131072","--reps","11"

.NOTES
  Needs gcc on PATH (MSYS2 UCRT64: add C:\msys64\ucrt64\bin to PATH). See docs/setup.md.
  Plug in the charger, set power mode to Best performance, close other apps, and leave the laptop alone while it runs.
#>
param(
    [Parameter(Mandatory = $true)][string]$Name,   # results folder name, e.g. thinkpad-windows
    [int]$Cpu = 0,                                 # logical CPU to pin to
    [string[]]$Extra = @()                         # extra options passed to the benchmark
)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Get-Command gcc -ErrorAction SilentlyContinue)) {
    throw "gcc not found. Install MSYS2 and add C:\msys64\ucrt64\bin to PATH (see docs/setup.md)."
}

$outDir = "results\$Name"
New-Item -ItemType Directory -Force -Path "build", $outDir | Out-Null

# Build (same flags as the Makefile; __USE_MINGW_ANSI_STDIO makes %zu printing work on every MinGW flavour)
$exe = "build\bench_cache_latency.exe"
& gcc -O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE -D__USE_MINGW_ANSI_STDIO=1 -Isrc src\bench_cache_latency.c -o $exe -lm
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
$gt | Set-Content -Encoding utf8 "$outDir\ground_truth.txt"

# Run E2
$stamp = Get-Date -Format "yyyyMMdd_HHmm"
$csv = "$outDir\cache_latency_$stamp.csv"
& $exe --pin $Cpu --out $csv @Extra
if ($LASTEXITCODE -ne 0) { throw "benchmark failed" }
Write-Host "done -> $outDir"
