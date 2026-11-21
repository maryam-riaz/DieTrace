# CPU Detective

Infer a real Intel CPU's cache and branch-predictor parameters from software alone: C microbenchmarks (timed with `rdtscp` + fences) measure, Python analyses, and a small cache simulator validates the results. CS-339 Computer Architecture project, NUST SEECS (Ahsan Adil, Maryam Riaz). Scope follows the submitted proposal, kept in `docs/proposal/`.

Start with [`PLAN.md`](PLAN.md) for the goals, experiments, schedule and rules.

## Quick start

```bash
bash scripts/check_setup.sh     # Ubuntu: what is installed / missing (Windows: scripts\check_setup.ps1)
make                 # builds build/bench_cache_latency
make test            # runs the cache simulator unit tests
scripts/run_cache_latency.sh mylaptop 2    # runs E2, saves results + ground truth in results/mylaptop/
python3 analysis/plot_latency.py results/mylaptop/cache_latency_*.csv --mark L1=32K --out results/mylaptop/plot.png
```

Requirements: GCC or Clang, GNU make, Python 3 with `pandas`, `matplotlib` (and `pytest` for tests). On Windows use MSYS2/MinGW and `scripts\run_cache_latency.ps1`. Step-by-step setup for Ubuntu and Windows: [`docs/setup.md`](docs/setup.md).

## Layout

| Path | Purpose |
|---|---|
| `src/` | C microbenchmarks (`bench_*.c`) and shared helpers (`common/timer.h`) |
| `sim/` | Set-associative cache simulator and its tests |
| `analysis/` | Plotting and parameter-inference scripts |
| `scripts/` | Run scripts that save results and ground truth |
| `results/<machine>/` | Measured CSVs, ground truth, plots, one folder per CPU |
| `machines/` | One file per test machine (copy `TEMPLATE.md`) |
| `docs/` | Research notes, decision log, reading list, submitted proposal |
| `report/` | Final LaTeX report |

## Rules for measuring
Plug in the charger, close other apps, pin to one core, repeat runs, record the environment in `machines/<name>.md`. Full list in PLAN.md section 5.
