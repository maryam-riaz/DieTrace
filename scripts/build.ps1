<#
.SYNOPSIS
  Compiles one benchmark on Windows with the CFLAGS and LDLIBS defined in the Makefile (the single source of build flags).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\build.ps1 -Source src\bench_cache_latency.c -Out build\bench_cache_latency.exe

.NOTES
  Needs gcc on PATH (MSYS2 UCRT64). __USE_MINGW_ANSI_STDIO makes %zu printing work on every MinGW flavour.
  Exit code is gcc's.
#>
param(
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Out
)
$root = Join-Path $PSScriptRoot ".."
$make = Get-Content (Join-Path $root "Makefile")
$cflags = (($make | Select-String '^CFLAGS\s*\?=\s*(.+)$').Matches[0].Groups[1].Value).Trim() -split '\s+'
$ldlibs = (($make | Select-String '^LDLIBS\s*\?=\s*(.+)$').Matches[0].Groups[1].Value).Trim() -split '\s+'

Push-Location $root
New-Item -ItemType Directory -Force -Path (Split-Path $Out -Parent) | Out-Null
& gcc @cflags "-D__USE_MINGW_ANSI_STDIO=1" -Isrc $Source -o $Out @ldlibs
$code = $LASTEXITCODE
Pop-Location
exit $code
