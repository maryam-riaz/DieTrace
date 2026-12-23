# Machine: <short-name, e.g. v15>

Copy this file to `machines/<short-name>.md`. Record the settings before measuring and complete the hardware table after the first run.
Do not put serial numbers, usernames or hostnames in this repo.

| Field | Value |
|---|---|
| Owner | |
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

The runner saves the output of `build/cpu_info` in `ground_truth.txt`. Use CPUID leaf 4 for caches and leaf 2 or 0x18 for TLBs. Record the source for each row. The report generator reads the row names and units directly, so use values such as `32 KB`, `64 B` and `64 entries`.
