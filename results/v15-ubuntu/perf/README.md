# E7 hardware-counter cross-check (V15, Ubuntu)

One E6 run with user-mode hardware counters sampled every 100 ms, as a check on the misprediction penalty that `analysis/infer.py` derives from timing alone. The `perf` command was not installed for this kernel, so [`src/pmc.c`](../../../src/pmc.c) reads the same counters through `perf_event_open`. It works like `perf stat -I 100 -e cycles,branches,branch-misses`.

Files
- `branch_history_20261205_2012.csv`: the benchmark's own output for this run (same format as the E6 CSVs one folder up).
- `branch_history_counters_20261205_2012.csv`: counter deltas per 100 ms interval (`time_s, cycles, branches, branch_misses`).

How it was run, with the helper at its current path (CPU 1, turbo on, performance governor, on AC, `kernel.perf_event_paranoid=1`)

```
make build/pmc
build/pmc 100 build/bench_branch_history --pin 1 --out <file>.csv > <counters>.csv
```

These files sit in a subfolder so that `analysis/report.py` does not read them.

## Misprediction penalty from the counters

Each loop iteration of `bench_branch_history` executes 2.5 branch instructions: the pattern's `jz`, the `jmp` on the not-taken path (half the iterations), and the loop branch. So `branches / 2.5` is the number of pattern branches in an interval.

1. **Misprediction share.** On the plateau where the predictor fails (89 full intervals with `branch_misses / branches` of 0.18 or more), misses per branch peak at 0.2008, and the median is 0.198. Times 2.5, that is 0.49 to 0.50 mispredictions per pattern branch. This matches the 50 % that the timing method assumes (`analysis/infer.py`, E7).
2. **Penalty, least squares.** Fit `cycles = a x branches + p x branch_misses` over the 145 full intervals (the last, partial interval is left out). This gives a = 2.05 cycles per branch and **p = 27.2 cycles per misprediction**.
3. **Penalty, per interval.** Take `(cycles per iteration - 4.17) / (mispredictions per iteration)` for each plateau interval, where 4.17 is the learned-pattern cost (median `cycles_min` for periods 8 to 64 in this run's benchmark CSV). The smallest value is 25.8 cycles. The others are higher (median 28.4) because an interval also holds the untimed setup between sweep points, which adds cycles without mispredictions.

The benchmark's own timing estimate for the same run is 2 x (17.586 - 4.172) = 26.8 cycles.

Our preliminary estimate of 25.1 to 26.9 cycles came from an unsaved analysis on 5 December 2026. The [measurement notes](../../../docs/measurement-notes.md) and course report use the least-squares estimate above, which you can reproduce from the archived intervals.
