# Machine: <short-name, e.g. thinkpad>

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

How to get it
- Linux: `lscpu`, `cat /sys/devices/system/cpu/cpu0/cache/index*/{level,type,size,ways_of_associativity,coherency_line_size}` (scripts/run_cache_latency.sh saves this automatically)
- Windows: Sysinternals `coreinfo -c`, or CPU-Z (Caches tab), or Task Manager > Performance > CPU
- macOS: `sysctl hw.l1dcachesize hw.l2cachesize hw.cachelinesize` (Apple Silicon reports per-core-type values with `hw.perflevel0.*`)
- Any OS: the CPU's page on WikiChip / the vendor spec sheet (cite the URL)
