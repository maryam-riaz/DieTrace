# Decision log

One short entry per design decision: what we chose, what else we considered, why. This feeds the "methodology justification" section of the report.

## D1 - Project is software only: microbenchmarks + analysis + simulator
- **Chosen:** C microbenchmarks measure real CPUs; Python infers parameters; a small cache simulator checks the inferred numbers.
- **Considered:** pure simulation (no real measurements); RTL/Vivado design.
- **Why:** measuring real silicon from software is how CPU parameters are discovered when vendors do not publish them, and the simulator closes the loop by showing the inferred parameters reproduce the measured curves.

## D2 - Pointer chasing with a random single cycle for latency tests
- **Chosen:** dependent loads through a randomly linked cycle of nodes.
- **Considered:** sequential array sums (bandwidth, prefetcher hides latency); random indices without dependence (out-of-order overlaps the misses).
- **Why:** dependence serialises loads (measures latency, not throughput); random order defeats the prefetcher.

## D3 - Report min and median over repeats
- **Chosen:** several repeats per point; plot min (least interference) and median (typical).
- **Why:** noise from the OS and frequency changes only ever slows a run down, so the minimum is closest to the true hardware time.

## D4 - Timing with rdtscp + lfence (as in the proposal), wall clock as cross-check
- **Chosen:** `tsc_begin()` / `tsc_end()` in `timer.h`; ticks converted with a calibrated TSC rate; `--timer wall` available.
- **Why:** the proposal specifies it; lfence/rdtscp keep the timed region from blending with surrounding instructions. Cycles come from the separate core-clock estimate (E1).

## D5 - Scope follows the proposal; simulator validation and associativity pulled forward
- **Chosen:** proposal's core tier first; then associativity, simulator validation, TLB, replacement policy, prefetcher.
- **Why:** Objective 3 names simulator validation; associativity is cheap and a prerequisite for replacement policy.

## Open decisions (fill in, then move up into numbered entries)
- [ ] Operating system for each machine; which laptop is also run under the other OS (Windows and Linux)
- [ ] Windows build route (MinGW/MSYS2 or WSL) and Linux route (installed, dual boot, or live USB)
- [ ] Success criteria for "inferred matches ground truth" (see PLAN.md section 6)
- [ ] Whether to include E7 (mispredict penalty), which the proposal does not list
- [ ] Any extra CPU (must be Intel x86 to fit the proposal)
