<#
.SYNOPSIS
  Checks that the Windows toolchain for CPU Detective is installed, and that the benchmark compiles and runs.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\check_setup.ps1
#>
$ErrorActionPreference = "Continue"
Set-Location (Join-Path $PSScriptRoot "..")
$script:problems = 0

function Show-Ok($name, $detail) {
    Write-Host ("  [ok]        {0,-10} {1}" -f $name, $detail) -ForegroundColor Green
}
function Show-Missing($name, $fix, [bool]$required = $true) {
    if ($required) { $script:problems++; $tag = "[MISSING]" } else { $tag = "[optional]" }
    Write-Host ("  {0,-11} {1,-10} {2}" -f $tag, $name, $fix) -ForegroundColor Yellow
}
function Get-FirstLine($exe, $arg) {
    try { (& $exe $arg 2>&1 | Select-Object -First 1) | Out-String } catch { "" }
}

Write-Host "CPU Detective: Windows setup check`n"
Write-Host "Tools"

# git
if (Get-Command git -ErrorAction SilentlyContinue) {
    Show-Ok "git" (Get-FirstLine git "--version").Trim()
    $gname = (git config --global user.name 2>$null)
    $gmail = (git config --global user.email 2>$null)
    if ($gname -and $gmail) { Show-Ok "git user" "name and email are set" }
    else { Show-Missing "git user" 'run: git config --global user.name "Your Name"  and  git config --global user.email "you@example.com"' $false }
} else {
    Show-Missing "git" "install Git for Windows from https://git-scm.com"
}

# gcc (required: the PowerShell run script compiles with it)
$gcc = Get-Command gcc -ErrorAction SilentlyContinue
if ($gcc) {
    Show-Ok "gcc" ((Get-FirstLine gcc "--version").Trim() + "   [" + $gcc.Source + "]")
} elseif (Test-Path "C:\msys64\ucrt64\bin\gcc.exe") {
    Show-Missing "gcc" "found in C:\msys64\ucrt64\bin but that folder is not on PATH. Add it to PATH, then open a NEW PowerShell window."
} else {
    Show-Missing "gcc" "install MSYS2 (msys2.org), then in the 'MSYS2 UCRT64' terminal: pacman -S --needed mingw-w64-ucrt-x86_64-gcc make   (see docs\setup.md)"
}

# make (optional on Windows: scripts\run_cache_latency.ps1 does not need it)
if ((Get-Command make -ErrorAction SilentlyContinue) -or (Get-Command mingw32-make -ErrorAction SilentlyContinue)) {
    Show-Ok "make" "found"
} else {
    Show-Missing "make" "not needed for the PowerShell scripts; install with pacman (see above) if you want 'make' on Windows" $false
}

# python (optional on Windows: plotting can be done on Ubuntu)
$py = $null
foreach ($cand in @("python", "py")) {
    if (Get-Command $cand -ErrorAction SilentlyContinue) {
        $v = (Get-FirstLine $cand "--version").Trim()
        if ($v -match "^Python 3") { $py = $cand; Show-Ok "python" "$v   (command: $cand)"; break }
    }
}
if (-not $py) {
    Show-Missing "python" "not found (the Microsoft Store shortcut does not count). Install from python.org, or just do plotting on Ubuntu." $false
} else {
    $mods = & $py -c "import pandas, matplotlib; print('ok')" 2>$null
    if ($mods -eq "ok") { Show-Ok "py modules" "pandas and matplotlib import fine" }
    else { Show-Missing "py modules" "run: $py -m pip install pandas matplotlib   (needed only for plotting on Windows)" $false }
}

# build and run test
Write-Host "`nBuild and run test (compiles the benchmark, runs a very short sweep)"
if ($gcc) {
    New-Item -ItemType Directory -Force -Path "build" | Out-Null
    $exe = "build\check_bench.exe"
    $cc = & gcc -O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE -D__USE_MINGW_ANSI_STDIO=1 -Isrc src\bench_cache_latency.c -o $exe -lm 2>&1
    if ($LASTEXITCODE -eq 0) {
        Show-Ok "compile" "src\bench_cache_latency.c built"
        $res = & $exe --min-kb 16 --max-kb 128 --per-doubling 1 --reps 3 --pin 0 2>&1 | ForEach-Object { "$_" }
        if ($LASTEXITCODE -eq 0 -and $res.Count -ge 3) {
            Show-Ok "run" "benchmark ran; first lines of output:"
            $res | Select-Object -First 6 | ForEach-Object { Write-Host "              $_" }
            if ($res[0] -notmatch "pin_ok=1") { Show-Missing "pinning" "could not pin to CPU 0 (results will be noisier); try another CPU number" $false }
            if ($res[0] -notmatch "timer=rdtscp") { Show-Missing "rdtscp" "benchmark fell back to wall-clock timing" $false }
        } else {
            Show-Missing "run" ("benchmark failed: " + ($res -join " "))
        }
        Remove-Item $exe -ErrorAction SilentlyContinue
    } else {
        Show-Missing "compile" ("gcc failed:`n" + ($cc -join "`n"))
    }
} else {
    Write-Host "  (skipped: gcc not available)"
}

# machine
Write-Host "`nMachine"
try {
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    Write-Host ("  CPU:               {0}" -f $cpu.Name.Trim())
    Write-Host ("  Cores / logical:   {0} / {1}" -f $cpu.NumberOfCores, $cpu.NumberOfLogicalProcessors)
    if ($cpu.Name -match "1[234]th Gen|Core\(TM\) Ultra") {
        Write-Host "  Note: this looks like a hybrid CPU (P + E cores). Pin to a P-core; Windows normally numbers P-core threads first."
    }
} catch { Write-Host "  CPU info unavailable" }
try {
    $bat = Get-CimInstance Win32_Battery -ErrorAction Stop | Select-Object -First 1
    if ($bat) {
        if ($bat.BatteryStatus -eq 2) { Write-Host "  Power:             plugged in (good)" }
        else { Write-Host "  Power:             ON BATTERY: plug in the charger before measuring" -ForegroundColor Yellow }
    }
} catch { }
try { Write-Host ("  Power plan:        " + ((powercfg /getactivescheme) -join " ")) } catch { }

Write-Host ""
if ($script:problems -eq 0) { Write-Host "All required items are OK. Next: scripts\run_cache_latency.ps1" -ForegroundColor Green }
else { Write-Host ("{0} required item(s) missing. Fix those first, then run this script again." -f $script:problems) -ForegroundColor Yellow }
