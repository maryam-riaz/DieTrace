#!/usr/bin/env bash
# Run the benchmarks on THIS machine and save the results plus the ground truth to compare with.
# Usage: scripts/run_experiments.sh <machine-os> [cpu-to-pin] [bench ...] [--option value ...]
#   bench: a name from BENCHES in the Makefile without "bench_" (e.g. cache_latency, line_size); none = all of them.
#   Options go to every benchmark named, so give a benchmark-specific option (e.g. --max-kb) with one bench only.
#   e.g. scripts/run_experiments.sh v15-ubuntu 1
#        scripts/run_experiments.sh v15-ubuntu 1 line_size --timer wall
#        scripts/run_experiments.sh v15-ubuntu 1 cache_latency --max-kb 131072 --reps 11
set -euo pipefail
cd "$(dirname "$0")/.."

NAME="${1:?usage: $0 <machine-os> [cpu-to-pin] [bench ...] [--option value ...]}"
PIN="${2:-0}"
shift $(( $# < 2 ? $# : 2 ))
BENCH=(); OPTS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --*) OPTS+=("$1" "${2:?option $1 needs a value}"); shift 2 ;;
    *)   BENCH+=("$1"); shift ;;
  esac
done
if [ ${#BENCH[@]} -eq 0 ]; then
  read -r -a BENCH <<< "$(sed -n 's/^BENCHES := //p' Makefile | sed 's#build/bench_##g')"
fi
OUT="results/$NAME"
mkdir -p "$OUT"

make -s all

# Ground truth from Linux sysfs (scripts/run_experiments.ps1 does the same on Windows).
{
  echo "## lscpu"; lscpu 2>/dev/null || echo "lscpu not available"
  echo; echo "## sysfs cache description (cpu$PIN)"
  for d in /sys/devices/system/cpu/cpu"$PIN"/cache/index*; do
    [ -d "$d" ] || continue
    echo "$(basename "$d"): level=$(cat "$d/level") type=$(cat "$d/type") size=$(cat "$d/size") line=$(cat "$d/coherency_line_size") ways=$(cat "$d/ways_of_associativity") sets=$(cat "$d/number_of_sets")"
  done
  echo; build/cpu_info
  echo; echo "## transparent huge pages (E5 assumes 4 KB pages)"; cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || echo "not available"
  echo; echo "## turbo and governor"
  echo "no_turbo: $(cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null || echo n/a)  governor: $(cat /sys/devices/system/cpu/cpu"$PIN"/cpufreq/scaling_governor 2>/dev/null || echo n/a)"
} > "$OUT/ground_truth.txt" 2>&1 || true

# Follow the measurement rules in PLAN.md section 5 before and during the run.
for b in "${BENCH[@]}"; do
  [ -x "build/bench_$b" ] || { echo "unknown bench: $b" >&2; exit 2; }
  echo "running $b ..."
  "build/bench_$b" --pin "$PIN" --out "$OUT/${b}_$(date +%Y%m%d_%H%M).csv" ${OPTS[@]+"${OPTS[@]}"}
done
echo "done -> $OUT"
