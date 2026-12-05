# E7 hardware-counter cross-check (V15, Ubuntu)

One E6 run with user-mode hardware counters sampled every 100 ms, as a check on the misprediction penalty that `analysis/infer.py` derives from timing alone. The `perf` command was not installed for this kernel, so `pmc.c` reads the same counters through `perf_event_open`. It works like `perf stat -I 100 -e cycles,branches,branch-misses`.

Files
- `branch_history_20261205_2012.csv`: the benchmark's own output for this run (same format as the E6 CSVs one folder up).
- `branch_history_counters_20261205_2012.csv`: counter deltas per 100 ms interval (`time_s, cycles, branches, branch_misses`).
- `pmc.c`: the helper that produced the counter file.

How it was run (CPU 1, turbo on, performance governor, on AC, `kernel.perf_event_paranoid=1`)

```
gcc -O2 -Wall -Wextra results/v15-ubuntu/perf/pmc.c -o build/pmc
build/pmc 100 build/bench_branch_history --pin 1 --out <file>.csv > <counters>.csv
```

These files sit in a subfolder so that `analysis/report.py` does not read them.
