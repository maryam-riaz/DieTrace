# Decision log

One entry per design decision: what we chose, what else we considered, and why. The report's methodology draws on these entries.

## D1 - Project is software only: microbenchmarks + analysis + simulator
- **Chosen:** C microbenchmarks measure real CPUs; Python infers parameters; a small cache simulator checks the inferred numbers.
- **Considered:** pure simulation (no real measurements); RTL/Vivado design.
- **Why:** measuring real silicon from software is how CPU parameters are discovered when vendors do not publish them, and the simulator closes the loop by showing the inferred parameters reproduce the measured curves.

## D2 - Pointer chasing with a random single cycle for latency tests
- **Chosen:** dependent loads through a randomly linked cycle of nodes.
- **Considered:** sequential array sums (bandwidth, prefetcher hides latency); random indices without dependence (out-of-order overlaps the misses).
- **Why:** dependent loads run one at a time, so the test measures latency rather than throughput, and random order defeats the prefetcher.

## D3 - Report min and median over repeats
- **Chosen:** several repeats per point; plot min (least interference) and median (typical).
- **Why:** noise from the OS and frequency changes only ever slows a run down, so the minimum is closest to the true hardware time.

## D4 - Timing with rdtscp + lfence (as in the proposal), wall clock as cross-check
- **Chosen:** `tsc_begin()` / `tsc_end()` in `timer.h`; ticks converted with a calibrated TSC rate; `--timer wall` available.
- **Why:** the proposal specifies it, and `lfence` with `rdtscp` stops the CPU from reordering the timed code past the timestamps. Cycles come from the separate core-clock estimate (E1).

## D5 - Scope follows the proposal; simulator validation and associativity pulled forward
- **Chosen:** proposal's core tier first; then associativity, simulator validation, TLB, replacement policy, prefetcher.
- **Why:** Objective 3 names simulator validation; associativity is cheap and a prerequisite for replacement policy.

## D6 - Core-clock estimate uses an unrolled add chain (32 adds per loop pass)
- **Chosen:** `estimate_ghz_n()` in `timer.h` runs 32 dependent adds per loop pass and keeps the fastest of several repeats.
- **Considered:** one add per loop pass (the first version).
- **Why:** with one add per pass the loop branch became the bottleneck. On Skylake-family cores, a tiny loop that straddles a 32-byte code boundary runs from the slow decoders (the JCC-erratum microcode fix), so the estimate was about 25 percent low (1.56 GHz instead of 2.1 GHz on the Ubuntu run of 2026-11-23). Unrolling hides the loop overhead.

## D7 - Native runs only; dual boot gives the Windows-vs-Linux comparison
- **Chosen:** the Lenovo V15 G1 IML (`v15`) runs Windows 11 and Ubuntu 24.04 natively (dual boot). Windows builds use MSYS2 UCRT64 gcc. No WSL or VM runs.
- **Considered:** WSL2 or a VM for Linux; a live USB.
- **Why:** virtualisation changes TLB behaviour and adds noise (research question 6). Dual boot gives the same hardware under both OSes, which is proposal Objective 1.

## D8 - Platform scope: Intel x86-64, Windows and Linux only
- **Chosen:** code supports only x86-64 with GCC/Clang on Windows (MinGW) and Linux. Other targets fail at compile time.
- **Considered:** keeping aarch64 and macOS code paths (Apple Silicon laptops).
- **Why:** the harness is built on `rdtscp`, and the proposal names Intel machines. Code for platforms we never run cannot be tested, so it is not kept.

## D9 - Windows runs keep the default security settings (VBS / hypervisor)
- **Chosen:** measure Windows as it is installed. Do not turn off virtualization-based security (VBS), Memory Integrity or the hypervisor for measurements. Record their state with every run (`scripts\run_experiments.ps1` saves the VBS status and whether Memory Integrity is running in `ground_truth.txt`).
- **Considered:** turning the hypervisor off for "bare-metal" Windows numbers (tried on the T480, 2026-11-28, see `docs/research-notes.md`).
- **Why:** on current Windows 11 the hypervisor is kept running by several features (Windows Hello Enhanced Sign-in Security, WSL2, Memory Integrity). Turning it off needs admin changes, a reboot and a PIN reset, and some drivers then stop Memory Integrity coming back on. The default setup is also what real users run. In the report, VBS is described as a Windows feature we measured with: security that costs some speed, because with Windows on a hypervisor every TLB miss walks two levels of page tables. Our own data does not isolate this cost (no hypervisor-off run), so the report states it as an expected effect with a literature reference, not as a measured number.

## D10 - E3 infers the line size from split loads; pair and stride are kept as findings
- **Chosen:** three methods in `bench_line_size.c`. The answer comes from **split**: a dependent load whose 8 bytes cross a line boundary costs extra (4 to 11 cycles on the T480 test run), so the spikes repeat every line size. **pair** (second load at base + d in random 1 KB regions) and **stride** (classic sequential stride sweep) are reported alongside.
- **Considered:** pair alone (planned as the main method); stride alone (the textbook method).
- **Why:** in the first T480 test, pair stepped at 128 B, not 64 B: the L2 adjacent-line prefetcher fetches lines in 128 B pairs from DRAM. Stride rose smoothly with no knee because the prefetchers hide the misses. Split works inside L1, where no prefetcher acts, so it gives the line size directly; the other two show what the prefetchers do.

## D11 - E6 branch written in inline asm, with one taken jump on both outcomes; E7 included
- **Chosen:** the measured branch is `test` + `jz` in inline asm, and the not-taken path ends with a `jmp`, so every iteration runs exactly one taken jump. The misprediction penalty (E7) comes from a 1 Mi-entry random pattern: penalty = 2 x (random - learned baseline). The baseline is the median cost of the periodic patterns with period 8 to 64.
- **Considered:** a plain C `if` (gcc can turn it into a conditional move); an always-taken baseline.
- **Why:** taken branches have their own throughput cost, so with only one outcome taken the always-taken loop was slower than learned patterns (3.5 vs about 2.7 cycles per branch) and the baseline was wrong. E7 costs no extra benchmark, so it is included although the proposal does not list it.

## D12 - E5 subtracts a packed-lines control and staggers the node offsets
- **Chosen:** one load per page (node at line (i + i / 64) mod 64 of page i) minus a control with the same number of lines packed into a few pages; the control keeps the fastest of 4 buffer regions; on Linux the buffer is marked `MADV_NOHUGEPAGE`.
- **Considered:** the page chain alone; node offset (i mod 64) x 64.
- **Why:** once the lines no longer fit in L1 the page chain also pays data-cache misses, which the control removes. With offset (i mod 64) x 64, Windows' page colouring put 609 pages into 64 L2 sets and the data spilled to L3 (a false "STLB" step at 609 pages). Packed pages can also share L2 sets by chance (one test run read 31 instead of 12 cycles), hence the best of 4 regions. Huge pages would hide the TLB entirely.

## D13 - Second CPU and the run plan: every experiment as one suite on both laptops
- **Chosen:** the second CPU is Ahsan's ThinkPad T480 (i5-8350U). Each laptop runs the whole suite (`scripts/run_experiments.*`, 3 rdtscp runs and 1 `--timer wall` run) natively on both of its OSes: V15 on Windows 11 and Ubuntu 24.04, T480 on Windows 11 and Linux Mint.
- **Considered:** one PR and one run per experiment.
- **Why:** one suite run per OS keeps every experiment under the same recorded conditions, and two CPUs on two OSes each gives both the cross-CPU and the cross-OS comparison (proposal Objective 1).

## D14 - E8 measures the hidden share of the memory latency, one load per line
- **Chosen:** a dependent chain over 64 MB with one node per 64 B line, in ascending orders with strides of 64 B to 8 KB, descending, and random. Hidden share = 1 - cost / random cost; the reach is the largest stride with at least half hidden.
- **Considered:** timing independent loads (bandwidth) per pattern, the original plan.
- **Why:** with dependent loads the core cannot overlap misses itself, so any speed-up over random order comes from the prefetchers alone. One load per line keeps E8 separate from E3, where several loads share a line.

## D15 - E9 picks the policy whose simulated miss rates fit the measured costs best
- **Chosen:** dependent loads replay 49 fixed sequences in one L1 set (lines 4 KB apart): cyclic, hot lines plus a cold pool, and fill-then-re-touch sequences. Each sequence is simulated under true LRU, tree pseudo-LRU and random (`sim/cache_sim.py`), and a line cost = hit + (miss - hit) x predicted miss rate is fitted per policy; the smallest RMS error wins.
- **Considered:** timing single loads to see which line was evicted (the original plan). Hit and miss differ by only about 8 cycles, less than the timer overhead.
- **Why:** averaging millions of loads per sequence makes the cost precise, and the fit also returns the hit and miss costs, which must agree with the L1 and L2 latencies from E2 (a built-in check). The re-touch sequences were chosen in the simulator because LRU and tree-PLRU predict clearly different miss rates for them (for example 80 vs 50 percent). Limited to L1: L2 and L3 sets depend on physical addresses.

## D16 - E2 checks plateau agreement across repeated sweeps
- **Chosen:** for three or more sweeps in a report, compare each candidate cache plateau with the other runs in the same folder. A peer votes once if a cache plateau overlaps in working-set bytes and its median cycle cost differs by a factor of at most 1.08. Keep a strict majority, then recompute the geometric-mean crossings on each original curve. The final memory plateau stays separate. Report skipped plateaus and keep every point in the plot. A tied vote, inconsistent level counts, or removal of a plateau from every run prevents pooling cache estimates and simulating them. At least one sweep must retain all its levels because a genuine level with variable latency can lose every vote. Single-file inference is unchanged.
- **Considered:** tightening the flatness threshold, averaging the curves first, or using the documented sizes to choose steps. The first two depend on the particular curves, and choosing by documented size would invalidate the comparison.
- **Why:** a short intermediate step can shift every later cache label. The repeated sweeps let us check whether the step recurs. The 8 percent matching tolerance uses the same scale as the original flatness test. The saved curves helped develop this rule, so the replay is a regression check. A repeatable artifact can still pass it.

## D17 - Report validation criteria
- **Chosen:** keep the criteria from PLAN.md §6 and the existing report code. Compare unrounded median capacities to the documented value divided and multiplied by 2^0.25 inclusive. Require exact line size and L1d ways. A TLB count agrees when the reference lies in the interval from the last passing sample inclusive to the next exclusive. Use the proposed 15 percent latency check only with a directly comparable independent reference. Otherwise report the observed spread and leave external latency validation unscored.
- **Considered:** rounding before comparison, substituting the supplementary huge-page crossing, or treating the fitted simulator as an independent latency reference.
- **Why:** the original acceptance band predates the Mint follow-up. The narrower experiment uses different endpoints. Simulation reuses fitted costs. The 5.015 MiB Mint median therefore remains outside tolerance. We fixed these rules after collecting the data, so they are not a preregistration.
