# CPU Detective

Infer a real Intel CPU's cache and branch-predictor parameters from software alone: C microbenchmarks (timed with `rdtscp` + fences) measure, Python analyses, and a small cache simulator validates the results. CS-339 Computer Architecture project, NUST SEECS (Ahsan Adil, Maryam Riaz). Scope follows the submitted proposal, kept in `docs/proposal/`.

Start with [`PLAN.md`](PLAN.md) for the goals, experiments, status and measurement rules, and [`CONVENTIONS.md`](CONVENTIONS.md) before writing code or docs.

## Quick start

```bash
bash scripts/check_setup.sh     # Ubuntu: what is installed / missing (Windows: scripts\check_setup.ps1)
make                 # builds every benchmark in BENCHES (Makefile)
make test            # runs the simulator and analysis unit tests
scripts/run_experiments.sh mylaptop-ubuntu 2    # runs every experiment, saves results + ground truth in results/mylaptop-ubuntu/
python3 analysis/report.py results/mylaptop-ubuntu   # plots + inferred vs documented table in results/mylaptop-ubuntu/report/
```

Requirements: GCC or Clang, GNU make, Python 3 with `pandas`, `matplotlib` (and `pytest` for tests). On Windows use MSYS2/MinGW and `scripts\run_experiments.ps1`. Step-by-step setup for Ubuntu and Windows: [`docs/setup.md`](docs/setup.md).

## Course report

The [CPU Detective report](report/CPU_Detective_Report.pdf) covers E1–E9, the simulator, and the Mint L3 follow-up. See [report build options](report/README.md) for a local rebuild or a standalone Overleaf project.

## Compare the four measured configurations

Run `python3 analysis/compare_platforms.py` from the repository root to regenerate the [Windows/Linux comparison](results/platforms.png) and [median estimates and sweep counts](results/platforms.csv). The comparison uses the same rdtscp files as the per-machine reports. See the [research notes](docs/research-notes.md) for the controls and limitations.

## Layout

| Path | Purpose |
|---|---|
| `src/` | C microbenchmarks (`bench_*.c`), `cpu_info.c` (the CPU's own cache/TLB description), `pmc.c` (Linux-only hardware-counter helper for the E7 cross-check) and shared helpers (`common/`) |
| `sim/` | Set-associative cache simulator and its tests |
| `analysis/` | Parameter inference (`infer.py`), the per-folder report (`report.py`, `plots.py`) and cross-run plots (`compare_runs.py`) |
| `scripts/` | Run scripts (`.sh` + `.ps1` pairs) that save results and ground truth; `build.ps1` builds on Windows |
| `results/<machine>-<os>/` | Measured CSVs, ground truth, plots, one folder per machine and OS |
| `machines/` | One file per test machine (copy `TEMPLATE.md`) |
| `docs/` | Research notes, decision log, reading list, demo steps, submitted proposal |
| `report/` | Final LaTeX report |
| `CONVENTIONS.md` | Coding, docs and git conventions, and which file owns which fact |
| `CLAUDE.md` | Instructions for Claude Code |

## Rules for measuring
See [PLAN.md §5](PLAN.md#5-measurement-rules-follow-on-every-run).
