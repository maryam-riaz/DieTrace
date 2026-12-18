# Conventions

How we write code, docs and commits in this repo. This file is the only place these rules live: other files link here and never copy them.

## 1. Principles

- **No over-engineering.** Write the simplest code that does the job the current experiment needs. No abstraction until there is a second real user of it.
- **A feature is complete or absent.** Implemented, run and documented, or not in the repo at all. No `TODO`, "later", stubs, placeholder hooks, unused options, speculative config or dead code. Delete code; do not comment it out.
- **Scope:** Intel x86-64, GCC/Clang, Windows (MSYS2 UCRT64) and Linux (decision D8). No code paths for other platforms.
- **One source of truth.** Every fact has one owning file (table below). Elsewhere, link to it.

## 2. Where each fact lives

| Topic | Owner |
|---|---|
| Goals, scope, experiments, schedule, **status** | [`PLAN.md`](PLAN.md) (status: the Status column in §4) |
| Measurement rules | [`PLAN.md` §5](PLAN.md#5-measurement-rules-follow-on-every-run) |
| Install, build, run steps per OS | [`docs/setup.md`](docs/setup.md) |
| Quick start and repo layout | [`README.md`](README.md) |
| Why we chose something | [`docs/decisions.md`](docs/decisions.md) |
| What we tried and found | [`docs/research-notes.md`](docs/research-notes.md) |
| Hardware, OS setup and ground truth of a machine | `machines/<machine>.md` (template: [`machines/TEMPLATE.md`](machines/TEMPLATE.md)) |
| Compiler flags | [`Makefile`](Makefile) (`scripts/build.ps1` reads them from there) |
| Reading list | [`docs/references.md`](docs/references.md) |
| Viva demo steps | [`docs/demo.md`](docs/demo.md) |
| Coding, docs and git conventions | this file |
| Instructions for Claude Code | [`CLAUDE.md`](CLAUDE.md) |

## 3. Layout and naming

- `src/bench_<name>.c`: one experiment per binary, listed in `BENCHES` in the Makefile. Its header comment names the experiment ID (E1 to E9), the idea, the usage and the CSV columns.
- Helper programs that are not experiments (`src/cpu_info.c`) are listed in `TOOLS` in the Makefile.
- Shared C helpers go in `src/common/` only.
- Results: `results/<machine>-<os>/<bench>_<YYYYMMDD_HHMM>.csv`, plus `ground_truth.txt` in the same folder. `analysis/report.py` writes the plots and `report.md` to `results/<machine>-<os>/report/`.
- Machine files: `machines/<machine>.md`, one per laptop (both OSes in one file).
- Dates in docs: `YYYY-MM-DD`.
- Use the experiment IDs from PLAN.md §4 in file headers, branch names, commits and notes.

## 4. C

- `-std=gnu11 -O2`; the build must have **zero warnings** with `-Wall -Wextra`.
- Functions that are not shared are `static`.
- Command-line options: `--kebab-case value`. Unknown or incomplete option: message on stderr, exit 2. Runtime failure: message on stderr, exit 1.
- Random numbers come from a fixed seed so runs are reproducible.
- Wrap every measured result in `DO_NOT_OPTIMIZE`. Check the hot loop in the assembly (`objdump -d`) and note what you saw in the research notes.

## 5. CSV output

- Line 1: `# key=value key=value ...` metadata (bench, timer, pinned CPU, clock estimates).
- Line 2: header. Column names are `snake_case` with a unit suffix: `_bytes`, `_ns`, `_cycles`, `_ghz`.
- Never overwrite a results file; the timestamp in the name keeps runs apart.

## 6. Python

- Python 3 with `pandas`, `matplotlib` and `pytest` only.
- Command-line scripts use `argparse` and `matplotlib.use("Agg")`; read benchmark CSVs with `pd.read_csv(path, comment="#")`.
- A helper used by more than one analysis script goes in `analysis/common.py`.
- Tests live next to the code as `test_*.py` and run with `make test` (or `python -m pytest -q sim analysis`).

## 7. Scripts

- Every run script exists as a pair, `scripts/<name>.sh` (Linux) and `scripts/<name>.ps1` (Windows), with the same behaviour and the same output files.
- Scripts move to the repo root themselves, so they work from any folder.
- Windows builds go through `scripts/build.ps1`.
- Ground-truth output must never contain a hostname, username or serial number.

## 8. Docs

- Put a new fact in its owner file (§2) and link to it from anywhere else.
- Research-note row: `| YYYY-MM-DD | Who | What was tried | Result / what it means |`, newest at the bottom.
- Decision entry: `## Dn - Title`, then **Chosen**, **Considered**, **Why**. Numbers are never reused.
- When work changes an experiment's state, update the Status column in PLAN.md §4 in the same commit.

## 9. Git

**Branches:** `<type>/<short-kebab-name>` off `main`, for example `feat/e3-line-size`, `fix/tsc-calibration`, `docs/setup-windows`, `chore/conventions`.

**Commits:** `<type>(<scope>): <short description>`. Imperative, lower case, no full stop, at most about 72 characters. Add a body when the reason is not obvious.

| Type | Use for |
|---|---|
| `feat` | a new benchmark, analysis step or capability |
| `fix` | a bug fix |
| `refactor` | a code change that keeps behaviour the same |
| `docs` | documentation only |
| `test` | adding or changing tests |
| `chore` | build files, scripts, repo upkeep, committing measured results |

Scope is the area touched: `harness` (`src/common/`, Makefile), an experiment ID (`e2`, `e3`, ...), `sim`, `analysis`, `scripts`, `results`, or the doc name (`plan`, `setup`, `decisions`, `research-notes`, `conventions`, `claude`).
Examples: `feat(e3): add stride-sweep line-size benchmark`, `chore(results): add E2 V15 Windows run`, `docs(setup): fix ground-truth plot example`.

**Rules**
- `main` always builds and runs.
- Always pull first: `git pull` on `main` before creating a branch, and pull (or rebase on) the latest `main` before pushing. Resolve conflicts locally and check the build and tests still pass before you push.
- Default: branch, pull request, review by the other teammate (reviewers: PLAN.md §8), merge.
- Exception: a small change to a single file (or an equally small change, such as a typo fixed in two places) may be pushed straight to `main` once the person making it has confirmed that.
- Small, frequent commits.
- Commit the CSVs and plots the report cites; raw dumps go in `data/raw/` (not committed).
- Before committing results, open `ground_truth.txt` and check for personal data.
- The repo stays private until submission. Tag the submitted version `v1.0-submission`.
