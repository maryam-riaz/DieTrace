#!/usr/bin/env bash
# Run the cache latency benchmark on THIS machine and save the results plus the ground truth to compare with.
# Usage: scripts/run_cache_latency.sh <machine-name> [cpu-to-pin] [extra benchmark options]
#   e.g. scripts/run_cache_latency.sh thinkpad 2
#        scripts/run_cache_latency.sh thinkpad 2 --max-kb 131072 --reps 11
set -euo pipefail
cd "$(dirname "$0")/.."

NAME="${1:?usage: $0 <machine-name> [cpu-to-pin]}"
PIN="${2:-0}"
shift $(( $# < 2 ? $# : 2 ))   # whatever is left is passed to the benchmark
OUT="results/$NAME"
mkdir -p "$OUT"

make -s all

# Ground truth (Linux). On Windows/macOS fill machines/<name>.md by hand - see machines/TEMPLATE.md.
{
  echo "## lscpu"; lscpu 2>/dev/null || echo "lscpu not available"
  echo; echo "## sysfs cache description (cpu$PIN)"
  for d in /sys/devices/system/cpu/cpu"$PIN"/cache/index*; do
    [ -d "$d" ] || continue
    echo "$(basename "$d"): level=$(cat "$d/level") type=$(cat "$d/type") size=$(cat "$d/size") line=$(cat "$d/coherency_line_size") ways=$(cat "$d/ways_of_associativity") sets=$(cat "$d/number_of_sets")"
  done
} > "$OUT/ground_truth.txt" 2>&1 || true

# Plug in the charger, close other apps, and do not touch the machine while this runs.
build/bench_cache_latency --pin "$PIN" --out "$OUT/cache_latency_$(date +%Y%m%d_%H%M).csv" "$@"
echo "done -> $OUT"
