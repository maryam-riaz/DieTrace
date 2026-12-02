# CPU Detective

Infer a real Intel CPU's cache and branch-predictor parameters from software alone: C microbenchmarks (timed with `rdtscp` + fences) measure, Python analyses, and a small cache simulator validates the results. CS-339 Computer Architecture project, NUST SEECS (Ahsan Adil, Maryam Riaz). Scope follows the submitted proposal, kept in `docs/proposal/`.

Start with [`PLAN.md`](PLAN.md) for the goals, experiments, status and measurement rules, and [`CONVENTIONS.md`](CONVENTIONS.md) before writing code or docs.

## Quick start

```bash
bash scripts/check_setup.sh     # Ubuntu: what is installed / missing (Windows: scripts\check_setup.ps1)
make                 # builds every benchmark in BENCHES (Makefile)
make test            # runs the cache simulator unit tests
scripts/run_experiments.sh mylaptop-ubuntu 2    # runs every experiment, saves results + ground truth in results/mylaptop-ubuntu/
python3 analysis/plot_latency.py results/mylaptop-ubuntu/cache_latency_<timestamp>.csv --mark L1=32K --out results/mylaptop-ubuntu/plot.png
```

Requirements: GCC or Clang, GNU make, Python 3 with `pandas`, `matplotlib` (and `pytest` for tests). On Windows use MSYS2/MinGW and `scripts\run_experiments.ps1`. Step-by-step setup for Ubuntu and Windows: [`docs/setup.md`](docs/setup.md).

## Layout

| Path | Purpose |
|---|---|
| `src/` | C microbenchmarks (`bench_*.c`) and shared helpers (`common/timer.h`) |
| `sim/` | Set-associative cache simulator and its tests |
| `analysis/` | Plotting and parameter-inference scripts |
| `scripts/` | Run scripts (`.sh` + `.ps1` pairs) that save results and ground truth; `build.ps1` builds on Windows |
| `results/<machine>-<os>/` | Measured CSVs, ground truth, plots, one folder per machine and OS |
| `machines/` | One file per test machine (copy `TEMPLATE.md`) |
| `docs/` | Research notes, decision log, reading list, submitted proposal |
| `report/` | Final LaTeX report |
| `CONVENTIONS.md` | Coding, docs and git conventions, and which file owns which fact |
| `CLAUDE.md` | Instructions for Claude Code |

## Rules for measuring
See [PLAN.md §5](PLAN.md#5-measurement-rules-follow-on-every-run).
