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
| | | | |
