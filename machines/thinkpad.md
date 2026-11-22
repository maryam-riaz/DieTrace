# Machine: Lenovo V15 G1 IML (dual boot Windows 11 / Ubuntu 24.04)

Maryam's laptop. The result folders and this file are named `thinkpad` for historical reasons; the actual model is a **Lenovo V15 G1 IML**.
The hardware is shared by both OSes; per-OS fields are given for each.
Do not put serial numbers, usernames or hostnames in this repo.

| Field | Value |
|---|---|
| Owner | Maryam |
| Model (laptop) | Lenovo V15 G1 IML |
| CPU model string | Intel(R) Core(TM) i3-10110U @ 2.10GHz (max turbo 4.1 GHz) |
| Architecture / generation | Comet Lake (10th gen), 2 cores / 4 threads |
| Core types (P/E cores?) | Not hybrid (all cores identical) |
| Logical CPU used for pinning | Windows: 2. Ubuntu: 1 (same physical core 1, as far as the numbering shows: Ubuntu CPUs 1 and 3 are the two threads of core 1) |
| OS + version | Windows 11 Pro 10.0.21996; Ubuntu 24.04 |
| Compiler + version + flags | Windows: gcc 16.2.0 (MSYS2 UCRT64), `-O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE -D__USE_MINGW_ANSI_STDIO=1`. Ubuntu: gcc 13.3.0, `-O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE` |
| Power mode / plugged in? | Windows: Balanced plan, plugged in (first run; rerun planned). Ubuntu: power profile `performance`, governor `performance`, plugged in |
| Turbo | Windows: on (core clock about 4.05 GHz). Ubuntu: **off by default** (`intel_pstate/no_turbo = 1`, clock stuck at 2.1 GHz); enabled with `echo 0 \| sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo` before the main run (about 4.08 GHz). Always record the clock with every run. |
| Running natively or in a VM / WSL? | Native on both OSes (dual boot) |
| Invariant TSC? | Yes: `constant_tsc` and `nonstop_tsc` flags present (Ubuntu `/proc/cpuinfo`; same hardware on Windows). TSC rate 2.592 GHz |
| Same laptop also run under the other OS? | Yes: Windows 22 Nov 2026, Ubuntu 23 Nov 2026 |

## Ground truth (what the CPU is *documented* to have)

| Level | Size | Line | Ways | Source |
|---|---|---|---|---|
| L1d | 32 KB per core (64 sets) | 64 B | 8 | Ubuntu sysfs (`results/thinkpad-ubuntu/ground_truth.txt`) |
| L2 | 256 KB per core (1024 sets) | 64 B | 4 | Ubuntu sysfs |
| L3 | 4 MB shared (4096 sets) | 64 B | 16 | Ubuntu sysfs |

The Windows tool output (`Win32_CacheMemory`) agrees: it reports totals over both cores (L1 128 KB = 2 x (32 KB data + 32 KB instruction), L2 512 KB = 2 x 256 KB), with matching associativity codes.

## How to get the same information on another machine
- Linux: `lscpu`, `cat /sys/devices/system/cpu/cpu0/cache/index*/{level,type,size,ways_of_associativity,coherency_line_size}` (scripts/run_cache_latency.sh saves this automatically)
- Windows: Sysinternals `coreinfo -c`, or CPU-Z (Caches tab), or Task Manager > Performance > CPU; scripts\run_cache_latency.ps1 saves what Windows reports
- macOS: `sysctl hw.l1dcachesize hw.l2cachesize hw.cachelinesize`
- Any OS: the CPU's page on WikiChip / the vendor spec sheet (cite the URL)
