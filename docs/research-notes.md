# Research notes

Use this as a running log. One entry per finding, newest at the bottom. Keep it factual: what was tried, what happened, what it means.

## Open research questions (answer these with experiments or reading, then record the answer below)

1. **Line size.** Which method gives a clean, prefetcher-proof signal on real hardware: a stride sweep over a sequential dependent chain, or a block-wise random walk? Where does each fail?
2. **Associativity beyond L1.** L2/L3 are physically indexed (and Intel L3 uses hashed slices), so a virtual-address stride does not map to one set. Is this measurable with huge pages, or do we limit the claim to L1 and say why?
3. **Branch predictor.** What does "history length" mean for the tests we can run (periodic random pattern length vs. number of distinct branches)? What exactly can we claim from the curve?
4. **Mispredict penalty.** Perf counters (Linux) vs. pure timing difference: how close do they agree?
5. **Hybrid CPUs.** If a laptop has P- and E-cores, which logical CPUs are P-cores and how do we pin to each one?
6. **Hypervisors/WSL.** Does running under WSL2 / a VM change the curves (TLB, noise)? Decide whether to allow it or require native runs.

## Log

| Date | Who | What was tried | Result / what it means |
|---|---|---|---|
| 2026-11-22 | Maryam | E2 (pointer chase, 4 KB to 64 MB) on the ThinkPad, Windows 11, core 2, Balanced plan, plugged in. Files `cache_latency_20261122_0128.csv` (full) and `..._0127.csv` (cut off at 6 MB, ignore). | L1 steps at 32 KB (4.0 cycles), L2 at 256 KB (12 cycles), L3 plateau ~10.6 ns (~43 cycles) with the drop near 4 MB, DRAM ~73 ns (~300 cycles). All three knees match the documented sizes. Points near the L2 and L3 capacities differ between runs (3.5 MB: 18.7 ns vs 12.0 ns), probably because the OS gives different physical pages each run and L2/L3 are physically indexed, so repeat runs and combine them. The slow ramp from 256 KB to 1 MB probably mixes L3 latency with L1 data-TLB misses (64 entries x 4 KB = 256 KB reach): E5 is needed to separate them. |
| | | | |
