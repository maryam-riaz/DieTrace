# CLAUDE.md

CPU Detective infers an Intel CPU's cache and branch-predictor parameters from timing microbenchmarks (C), analyses them (Python) and validates them with a cache simulator. Overview: [`README.md`](README.md).

## Read first
- [`CONVENTIONS.md`](CONVENTIONS.md): binding rules for code, docs, branches and commits, and which file owns which fact. Follow it exactly.
- [`PLAN.md`](PLAN.md): scope, experiment order (§3), experiment details and **status** (§4), measurement rules (§5).
- For a specific experiment, also read its rows in `docs/research-notes.md` and the related entries in `docs/decisions.md`.

## Environment
- The dev machine is Windows 11. gcc is MSYS2 UCRT64; `make` is usually not on PATH, so build with `scripts\build.ps1` (it uses the Makefile's flags).
- If gcc exits with code 1 and no output, `C:\msys64\ucrt64\bin` is not first on PATH; prepend it for the session.
- Commands to build, test, run and plot: README Quick start and [`docs/setup.md`](docs/setup.md). Do not copy them here.

## Rules for Claude
- Do not run full benchmark sweeps without asking: they take minutes and need an idle, plugged-in machine. Tiny sweeps (`--min-kb 16 --max-kb 64 --per-doubling 1 --reps 3`) are fine for checking a build.
- Never invent, edit or "clean up" measured numbers in `results/`, research notes or machine files.
- Build only what the current task needs. Do not add options, platforms or hooks for later (CONVENTIONS.md §1).
- Put findings in `docs/research-notes.md` and design choices in `docs/decisions.md`, in the formats from CONVENTIONS.md §8.
- Commit in the CONVENTIONS.md §9 format. Use a branch and pull request unless the change is small enough for the direct-to-`main` exception there. Follow §9's pull-first rule. Always ask before pushing (to any branch) or opening a pull request.

## Before calling a change done
- The build has zero warnings and `python -m pytest -q sim analysis` passes.
- Scripts you touched were run (both `.sh` and `.ps1` when the pair changed, or say which one could not be run).
- The PLAN.md §4 Status column is updated if an experiment's state changed.
- No fact was copied into a second file.
