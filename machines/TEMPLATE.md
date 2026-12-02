# Machine: <short-name, e.g. v15>

Copy this file to `machines/<short-name>.md` and fill it in BEFORE the first measurement run.
Do not put serial numbers, usernames or hostnames in this repo.

| Field | Value |
|---|---|
| Owner | Maryam / Ahsan |
| Model (laptop) | |
| CPU model string | |
| Architecture / generation | |
| Core types (P/E cores?) | |
| Logical CPU used for pinning | |
| OS + version | |
| Compiler + version + flags | |
| Power mode / plugged in? | |
| Running natively or in a VM / WSL? | |
| Invariant TSC? (`constant_tsc` + `nonstop_tsc` flags, or CPU-Z/Coreinfo) | |
| Same laptop also run under the other OS? | |
| Notes (browser closed, battery saver off, ...) | |

## Ground truth (what the CPU is *documented* to have)

| Level | Size | Line | Ways | Source (command or URL) |
|---|---|---|---|---|
| L1d | | | | |
| L2 | | | | |
| L3 | | | | |
| L1 dTLB (4 KB pages) | entries | - | | |
| STLB (4 KB / 2 MB pages) | entries | - | | |

How to get it: run `scripts/run_experiments.sh` or `scripts\run_experiments.ps1` once. `ground_truth.txt` then holds the CPU's own description from `build/cpu_info` (CPUID leaf 4 for the caches, leaf 2 or 0x18 for the TLBs); copy the numbers here and name the leaf as the source. `analysis/report.py` reads this table, so keep the row names and the "64 B", "32 KB", "64 entries" style.
