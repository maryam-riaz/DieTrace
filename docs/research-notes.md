# Research notes

Use this as a running log. One entry per finding, newest at the bottom. Keep it factual: what was tried, what happened, what it means.

## Open research questions (answer these with experiments or reading, then record the answer below)

1. **Line size.** Which method gives a clean, prefetcher-proof signal on real hardware: a stride sweep over a sequential dependent chain, or a block-wise random walk? Where does each fail?
2. **Associativity beyond L1.** L2/L3 are physically indexed (and Intel L3 uses hashed slices), so a virtual-address stride does not map to one set. Is this measurable with huge pages, or do we limit the claim to L1 and say why?
3. **Branch predictor.** What does "history length" mean for the tests we can run (periodic random pattern length vs. number of distinct branches)? What exactly can we claim from the curve?
4. **Mispredict penalty.** Perf counters (Linux) vs. pure timing difference: how close do they agree?
5. **Hybrid CPUs.** If a laptop has P- and E-cores, which logical CPUs are P-cores and how do we pin to each one? *Not applicable to the ThinkPad (i3-10110U is not hybrid); still open for the second CPU.*
6. **Hypervisors/WSL.** Does running under WSL2 / a VM change the curves (TLB, noise)? Decide whether to allow it or require native runs. *Answered: native runs only (decision D7).*

## Log

| Date | Who | What was tried | Result / what it means |
|---|---|---|---|
| 2026-11-22 | Maryam | E2 (pointer chase, 4 KB to 64 MB) on the Lenovo V15 G1 IML, Windows 11, core 2, Balanced plan, plugged in. First version of the clock code; the CSVs and plot from this run were removed after the 23 Nov rerun with the corrected clock code (still in git history). | L1 steps at 32 KB (4.0 cycles), L2 at 256 KB (12 cycles), L3 plateau ~10.6 ns (~43 cycles) with the drop near 4 MB, DRAM ~73 ns (~300 cycles). All three knees match the documented sizes. Points near the L2 and L3 capacities differ between runs (3.5 MB: 18.7 ns vs 12.0 ns), probably because the OS gives different physical pages each run and L2/L3 are physically indexed, so repeat runs and combine them. The slow ramp from 256 KB to 1 MB probably mixes L3 latency with L1 data-TLB misses (64 entries x 4 KB = 256 KB reach): E5 is needed to separate them. |
| 2026-11-23 | Maryam | E2 on the same laptop under Ubuntu 24.04, CPU 1, performance profile, plugged in. Ubuntu had turbo off by default (`no_turbo = 1`, clock 2.1 GHz) and the first clock estimate read 1.56 GHz; fixed the estimator (decision D6), enabled turbo, reran. | Same cache sizes and cycle latencies as Windows within about 3 percent (L1 4.0, L2 about 12, L3 about 42, DRAM about 288 cycles). Linux ground truth confirms 32 KB 8-way / 256 KB 4-way / 4 MB 16-way, 64 B lines, invariant TSC. Difference: on Ubuntu the L2 step is smeared (latency rises from about 100 KB instead of staying flat to 256 KB); Windows shows a sharp step. Hypothesis: physical page placement (Windows spreads pages across cache colours, Linux does not); test with 2 MB huge pages. |
| | | | |
