# CPU Detective

CPU Detective finds an Intel processor's cache, TLB, replacement policy and branch-predictor parameters from timing alone, using ordinary user-level programs. C microbenchmarks time one hardware effect at a time with `rdtscp`, Python turns the timings into parameters and a report, and a small cache simulator checks that the inferred values reproduce the measured curves.

CS-339 Computer Architecture project, NUST SEECS, by Ahsan Adil and Maryam Riaz. The scope follows the submitted proposal in `docs/proposal/`.

**Read the [course report (PDF)](report/CPU_Detective_Report.pdf)** for the method, all nine experiments, validation and limitations.

## Results

We ran the same code on two laptops, each under Windows and Linux. Values are medians over the runs in each [per-configuration report](#where-the-results-are).

| | T480 Windows | T480 Mint | V15 Windows | V15 Ubuntu | Documented |
|---|---|---|---|---|---|
| CPU | i5-8350U | i5-8350U | i3-10110U | i3-10110U | |
| L1d / L2 size | 35 KB / 296 KB | 35 KB / 278 KB | 35 KB / 299 KB | 35 KB / 272 KB | 32 KB / 256 KB |
| L3 size | 5.2 MB | 5.0 MB | 4.2 MB | 3.9 MB | 6 MB (T480), 4 MB (V15) |
| Latency L1 / L2 / L3 (cycles) | 4.0 / 12.0 / 43.0 | 4.0 / 12.1 / 42.5 | 4.0 / 12.0 / 40.5 | 4.0 / 12.0 / 39.8 | |
| Line size, L1d ways | 64 B, 8 | 64 B, 8 | 64 B, 8 | 64 B, 8 | 64 B, 8 |
| dTLB / STLB entries | 64 / 1448 | 64 / 1448 | 64 / 1448 | 64 / 1448 | 64 / 1536 |
| L1d replacement | tree pseudo-LRU | tree pseudo-LRU | tree pseudo-LRU | tree pseudo-LRU | |
| Learned branch pattern | 609 | 64 | 512 | 64 | |
| Mispredict penalty (cycles) | 19.7 | 26.2 | 19.9 | 26.0 | |

Every size matched the documented value within one sweep step (a factor of 1.19) except the Mint L3. The STLB count matches because 1536 falls between 1448 and the next size measured. Two results stay open, and the report discusses both: the Mint L3 estimate, which moves to 6.16 MB with huge pages, and the shorter branch patterns learned under Linux.

## Quick start

```bash
bash scripts/check_setup.sh                          # Linux: what is installed or missing (Windows: scripts\check_setup.ps1)
make                                                 # builds every benchmark (Windows: scripts\build.ps1)
make test                                            # simulator and analysis tests
scripts/run_experiments.sh mylaptop-ubuntu 2         # runs every experiment, pinned to CPU 2; saves results/mylaptop-ubuntu/
python3 analysis/report.py results/mylaptop-ubuntu   # plots and inferred-vs-documented table in results/mylaptop-ubuntu/report/
```

You need GCC or Clang, GNU make, and Python 3 with `pandas`, `matplotlib` and `pytest`. On Windows use MSYS2 UCRT64 and `scripts\run_experiments.ps1`. Step-by-step setup for both OSes, and the measurement rules to follow before a run, are in [`docs/setup.md`](docs/setup.md).

To regenerate every report and plot from the saved data without measuring again, run the commands in Appendix A of the report.

## Where the results are

- Per-configuration reports: [T480 Windows](results/t480-windows/report/report.md), [T480 Mint](results/t480-mint/report/report.md), [V15 Windows](results/v15-windows/report/report.md), [V15 Ubuntu](results/v15-ubuntu/report/report.md).
- [Windows vs Linux comparison](results/platforms.png) and its [medians](results/platforms.csv), from `python3 analysis/compare_platforms.py`.
- Follow-up experiments: [Mint L3 page-size test](results/t480-mint/e2-l3/README.md), [Mint L2 layout test](results/t480-mint/e2-layout/README.md), [E7 hardware-counter check](results/v15-ubuntu/perf/README.md).
- Hardware descriptions and run settings: [`machines/t480.md`](machines/t480.md), [`machines/v15.md`](machines/v15.md).

## Layout

| Path | Contents |
|---|---|
| `src/` | C microbenchmarks (`bench_*.c`), `cpu_info.c` (the CPU's own cache and TLB description), `pmc.c` (Linux hardware-counter helper for E7) and shared helpers (`common/`) |
| `sim/` | Set-associative cache simulator (LRU, tree pseudo-LRU, random) and its tests |
| `analysis/` | Parameter inference (`infer.py`), the per-folder report (`report.py`, `plots.py`) and the cross-platform comparison (`compare_platforms.py`) |
| `scripts/` | Setup checks and run scripts (`.sh` and `.ps1` pairs); `build.ps1` builds on Windows |
| `results/<machine>-<os>/` | Measured CSVs, ground truth and the generated report for each configuration |
| `machines/` | One file per laptop (`TEMPLATE.md` for a new one) |
| `report/` | The course report (PDF) |
| `docs/` | Setup guide, decision log, research notes, reading list, viva demo steps and the submitted proposal |
| `PLAN.md` | Scope, experiment status, measurement rules and validation criteria |
| `CONVENTIONS.md` | Coding, docs and git conventions, and which file owns which fact |
| `CLAUDE.md` | Instructions for Claude Code |
