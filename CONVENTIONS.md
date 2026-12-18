# Conventions

How we write code, docs and commits in this repo. These rules live only here; other files link to this one.

## 1. Principles

- **Keep it simple.** Write the simplest code that does the job the current experiment needs. Add an abstraction only when a second real user exists.
- **A feature is complete or absent.** It is implemented, run and documented, or it is not in the repo. No `TODO`, stubs, placeholder hooks, unused options or dead code. Delete code instead of commenting it out.
- **Scope:** Intel x86-64, GCC or Clang, Windows (MSYS2 UCRT64) and Linux (decision D8). No code paths for other platforms.
- **One source of truth.** Every fact has one owning file (table below). Other files link to it.

## 2. Where each fact lives

| Topic | Owner |
|---|---|
| Scope, experiments, **status** | [`PLAN.md`](PLAN.md) (status: the Status column in §4) |
| Measurement rules | [`PLAN.md` §5](PLAN.md#5-measurement-rules-follow-on-every-run) |
| Install, build and run steps per OS | [`docs/setup.md`](docs/setup.md) |
| Quick start and repo layout | [`README.md`](README.md) |
| Why we chose something | [`docs/decisions.md`](docs/decisions.md) |
| What we tried and found | [`docs/research-notes.md`](docs/research-notes.md) |
| Hardware, OS setup and ground truth of a machine | `machines/<machine>.md` (template: [`machines/TEMPLATE.md`](machines/TEMPLATE.md)) |
| Compiler flags | [`Makefile`](Makefile) (`scripts/build.ps1` reads them from there) |
| Reading list | [`docs/references.md`](docs/references.md) |
| Viva demo steps | [`docs/demo.md`](docs/demo.md) |
| Final course report | [`report/CPU_Detective_Report.pdf`](report/CPU_Detective_Report.pdf) |
| Coding, docs and git conventions | this file |
| Instructions for Claude Code | [`CLAUDE.md`](CLAUDE.md) |

## 3. Layout and naming

- `src/bench_<name>.c`: one experiment per binary, listed in `BENCHES` in the Makefile. Its header comment names the experiment ID (E1 to E9), the idea, the usage and the CSV columns.
- Helper programs that are not experiments (`src/cpu_info.c`, `src/pmc.c`) are listed in `TOOLS` in the Makefile.
- Shared C helpers go in `src/common/` only.
- Results: `results/<machine>-<os>/<bench>_<YYYYMMDD_HHMM>.csv`, plus `ground_truth.txt` in the same folder. `analysis/report.py` writes the plots and `report.md` to `results/<machine>-<os>/report/`.
- Machine files: `machines/<machine>.md`, one per laptop, covering both OSes.
- Dates in docs: `YYYY-MM-DD`.
- Use the experiment IDs from PLAN.md §4 in file headers, branch names, commits and notes.

## 4. C

- `-std=gnu11 -O2`; the build must have **zero warnings** with `-Wall -Wextra`.
- Functions that are not shared are `static`.
- Command-line options are `--kebab-case value`. An unknown or incomplete option prints a message on stderr and exits 2. A runtime failure prints a message on stderr and exits 1.
- Random numbers come from a fixed seed so runs are reproducible.
- Wrap every measured result in `DO_NOT_OPTIMIZE`. Check the hot loop in the assembly (`objdump -d`) and note what you saw in the research notes.

## 5. CSV output

- Line 1 is `# key=value key=value ...` metadata (bench, timer, pinned CPU, clock estimates).
- Line 2 is the header. Column names are `snake_case` with a unit suffix: `_bytes`, `_ns`, `_cycles`, `_ghz`.
- Never overwrite a results file; the timestamp in the name keeps runs apart.

## 6. Python

- Python 3 with `pandas`, `matplotlib` and `pytest` only.
- Command-line scripts use `argparse` and `matplotlib.use("Agg")`, and read benchmark CSVs with `pd.read_csv(path, comment="#")`.
- A helper used by more than one analysis script goes in `analysis/common.py`.
- Tests live next to the code as `test_*.py` and run with `make test` (or `python -m pytest -q sim analysis`).

## 7. Scripts

- Every run script exists as a pair, `scripts/<name>.sh` (Linux) and `scripts/<name>.ps1` (Windows), with the same behaviour and output files.
- Scripts change to the repo root themselves, so they work from any folder.
- Windows builds go through `scripts/build.ps1`.
- Ground-truth output must never contain a hostname, username or serial number.

## 8. Docs

- Put a new fact in its owner file (§2) and link to it from anywhere else.
- A research-note row is `| YYYY-MM-DD | Who | What was tried | Result / what it means |`, newest at the bottom.
- A decision entry is `## Dn - Title`, then **Chosen**, **Considered**, **Why**. Numbers are never reused.
- When work changes an experiment's state, update the Status column in PLAN.md §4 in the same commit.

## 9. Git

- Branches are `<type>/<short-kebab-name>` off `main`. Commits are `<type>(<scope>): <short description>`: imperative, lower case, no full stop, about 72 characters at most, with a body when the reason is not obvious.
- Types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore` (build files, scripts, upkeep, committed results). The scope is the area touched: `harness`, an experiment ID (`e2`), `sim`, `analysis`, `scripts`, `results`, or a doc name (`plan`, `setup`, `report`).
- `main` always builds and runs. Pull before branching and before pushing. Changes go through a pull request reviewed by the other teammate; a small change to a single file may go straight to `main` once its author has confirmed that.
- Commit the CSVs and plots the report cites. Raw dumps go in `data/raw/`, which git ignores. Check `ground_truth.txt` for personal data before committing it.
- The repo stays private until submission. The submitted version is tagged `v1.0-submission`.
