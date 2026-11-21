#!/usr/bin/env bash
# Checks that everything needed to build and run CPU Detective is installed (Ubuntu / Linux).
# Run from anywhere:  bash scripts/check_setup.sh
cd "$(dirname "$0")/.."
problems=0

ok()   { printf "  [ok]        %-12s %s\n" "$1" "$2"; }
miss() { printf "  [MISSING]   %-12s %s\n" "$1" "$2"; problems=$((problems + 1)); }
opt()  { printf "  [optional]  %-12s %s\n" "$1" "$2"; }

echo "CPU Detective: Linux setup check"; echo
echo "Tools"
command -v gcc     >/dev/null && ok gcc     "$(gcc --version | head -1)"     || miss gcc     "sudo apt install build-essential"
command -v make    >/dev/null && ok make    "$(make --version | head -1)"    || miss make    "sudo apt install build-essential"
command -v git     >/dev/null && ok git     "$(git --version)"               || miss git     "sudo apt install git"
command -v objdump >/dev/null && ok objdump "$(objdump --version | head -1)" || miss objdump "sudo apt install binutils   (used to inspect compiled loops)"
command -v lscpu   >/dev/null && ok lscpu   "found"                          || miss lscpu   "sudo apt install util-linux"
if command -v python3 >/dev/null; then
    ok python3 "$(python3 --version)"
    python3 -c "import pandas, matplotlib" 2>/dev/null && ok "py modules" "pandas, matplotlib" \
        || miss "py modules" "sudo apt install python3-pandas python3-matplotlib"
    python3 -c "import pytest" 2>/dev/null && ok pytest "found" \
        || opt pytest "sudo apt install python3-pytest   (make test falls back to a plain run without it)"
else
    miss python3 "sudo apt install python3 python3-pandas python3-matplotlib python3-pytest"
fi
command -v perf >/dev/null && ok perf "found" \
    || opt perf "sudo apt install linux-tools-common linux-tools-generic   (later: branch-miss cross-check)"
[ -n "$(git config --global user.name 2>/dev/null)" ] && ok "git user" "name is set" \
    || opt "git user" 'git config --global user.name "Your Name"; git config --global user.email "you@example.com"'

echo; echo "Build and run test"
if command -v gcc >/dev/null && command -v make >/dev/null; then
    if make -s all >/dev/null 2>&1; then
        ok build "make succeeded"
        res=$(build/bench_cache_latency --min-kb 16 --max-kb 128 --per-doubling 1 --reps 3 --pin 0 2>&1)
        if [ "$(echo "$res" | wc -l)" -ge 3 ]; then
            ok run "benchmark ran; first lines of output:"
            echo "$res" | head -6 | sed 's/^/              /'
            echo "$res" | head -1 | grep -q "pin_ok=1"       || opt pinning "could not pin to CPU 0; try another CPU number"
            echo "$res" | head -1 | grep -q "timer=rdtscp"   || opt rdtscp  "benchmark fell back to wall-clock timing"
        else
            miss run "benchmark failed: $res"
        fi
    else
        miss build "make failed; run 'make' and read the error"
    fi
else
    echo "  (skipped: gcc/make not available)"
fi

echo; echo "Machine"
lscpu 2>/dev/null | grep -E "Model name|^CPU\(s\)|Thread|Core\(s\) per socket" | sed 's/^/  /'
tsc=$(grep -o -w -E 'constant_tsc|nonstop_tsc' /proc/cpuinfo 2>/dev/null | sort -u | tr '\n' ' ')
echo "  TSC flags:   ${tsc:-none found}  (want both constant_tsc and nonstop_tsc)"
echo "  Cache (cpu0):"
for d in /sys/devices/system/cpu/cpu0/cache/index*; do
    [ -d "$d" ] && echo "    L$(cat "$d/level") $(cat "$d/type"): $(cat "$d/size"), $(cat "$d/ways_of_associativity")-way, line $(cat "$d/coherency_line_size")"
done
echo "  Hybrid CPU? Look at 'lscpu -e': P-cores have the highest MAXMHZ. Pin to one of those."

echo
if [ "$problems" -eq 0 ]; then echo "All required items are OK. Next: scripts/run_cache_latency.sh thinkpad-ubuntu <cpu>"
else echo "$problems required item(s) missing. Install them, then run this script again."; fi
make -s clean >/dev/null 2>&1
