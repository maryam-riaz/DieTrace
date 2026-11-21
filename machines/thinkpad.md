# Machine: thinkpad (Maryam's Lenovo ThinkPad, dual boot Windows 11 / Ubuntu)

Hardware is shared by both OSes; the per-OS fields are filled in for Windows and are still TODO for Ubuntu.
Do not put serial numbers, usernames or hostnames in this repo.

| Field | Value |
|---|---|
| Owner | Maryam |
| Model (laptop) | Lenovo ThinkPad (exact model: TODO) |
| CPU model string | Intel(R) Core(TM) i3-10110U @ 2.10GHz |
| Architecture / generation | Comet Lake (10th gen), 2 cores / 4 threads |
| Core types (P/E cores?) | Not hybrid (all cores identical) |
| Logical CPU used for pinning | 2 (Windows numbering) |
| OS + version | Windows 11 Pro 10.0.21996 (Ubuntu: TODO) |
| Compiler + version + flags | Windows: gcc 16.2.0 (MSYS2 UCRT64), `-O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE -D__USE_MINGW_ANSI_STDIO=1` (Ubuntu: TODO) |
| Power mode / plugged in? | Windows: Balanced plan, plugged in (Ubuntu: TODO) |
| Running natively or in a VM / WSL? | Native on both OSes (dual boot) |
| Invariant TSC? (`constant_tsc` + `nonstop_tsc` flags, or CPU-Z/Coreinfo) | TODO: check on Ubuntu (`grep -o -w -E 'constant_tsc\|nonstop_tsc' /proc/cpuinfo`). Measured TSC rate 2.592 GHz; core clock ~4.05 GHz (turbo) |
| Same laptop also run under the other OS? | Yes: Windows done 22 Nov 2026, Ubuntu TODO |
| Notes (browser closed, battery saver off, ...) | |

## Ground truth (what the CPU is *documented* to have)

| Level | Size | Line | Ways | Source (command or URL) |
|---|---|---|---|---|
| L1d | 32 KB per core | 64 B (confirm on Ubuntu) | 8 | Windows Win32_CacheMemory (reports 128 KB = 2 cores x (32 KB data + 32 KB instruction)); associativity decoded from its code |
| L2 | 256 KB per core | 64 B (confirm) | 4 | Win32_CacheMemory (reports 512 KB = 2 x 256 KB) |
| L3 | 4 MB shared | 64 B (confirm) | 16 | Win32_Processor L3CacheSize = 4096 KB; associativity from Win32_CacheMemory |

How to get it
- Linux: `lscpu`, `cat /sys/devices/system/cpu/cpu0/cache/index*/{level,type,size,ways_of_associativity,coherency_line_size}` (scripts/run_cache_latency.sh saves this automatically)
- Windows: Sysinternals `coreinfo -c`, or CPU-Z (Caches tab), or Task Manager > Performance > CPU
- macOS: `sysctl hw.l1dcachesize hw.l2cachesize hw.cachelinesize` (Apple Silicon reports per-core-type values with `hw.perflevel0.*`)
- Any OS: the CPU's page on WikiChip / the vendor spec sheet (cite the URL)

Note: sizes and associativity above are from the Windows tool output, with the associativity codes decoded by us. Confirm against Ubuntu `sysfs` (`results/thinkpad-ubuntu/ground_truth.txt`) and the Intel spec page, then remove this note.
