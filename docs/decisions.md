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

## D6 - Core-clock estimate uses an unrolled add chain (32 adds per loop pass)
- **Chosen:** `estimate_ghz_n()` in `timer.h` runs 32 dependent adds per loop pass and keeps the fastest of several repeats.
- **Considered:** one add per loop pass (the first version).
- **Why:** with one add per pass the loop branch became the bottleneck. On Skylake-family cores, a tiny loop that straddles a 32-byte code boundary runs from the slow decoders (the JCC-erratum microcode fix), so the estimate was about 25 percent low (1.56 GHz instead of 2.1 GHz on the Ubuntu run of 2026-11-23). Unrolling hides the loop overhead.

## D7 - Native runs only; dual boot gives the Windows-vs-Linux comparison
- **Chosen:** the ThinkPad (Lenovo V15 G1 IML) runs Windows 11 and Ubuntu 24.04 natively (dual boot). Windows builds use MSYS2 UCRT64 gcc. No WSL or VM runs.
- **Considered:** WSL2 or a VM for Linux; a live USB.
- **Why:** virtualisation changes TLB behaviour and adds noise (research question 6). Dual boot gives the same hardware under both OSes, which is proposal Objective 1.

## D8 - Platform scope: Intel x86-64, Windows and Linux only
- **Chosen:** code supports only x86-64 with GCC/Clang on Windows (MinGW) and Linux. Other targets fail at compile time.
- **Considered:** keeping aarch64 and macOS code paths (Apple Silicon laptops).
- **Why:** the harness is built on `rdtscp`, and the proposal names Intel machines. Code for platforms we never run cannot be tested, so it is not kept.

## D9 - Windows runs keep the default security settings (VBS / hypervisor)
- **Chosen:** measure Windows as it is installed. Do not turn off virtualization-based security (VBS), Memory Integrity or the hypervisor for measurements. Record their state with every run (`scripts\run_cache_latency.ps1` saves the VBS status in `ground_truth.txt`; note Memory Integrity in `machines/<machine>.md`).
- **Considered:** turning the hypervisor off for "bare-metal" Windows numbers (tried on the T480, 2026-11-28, see `docs/research-notes.md`).
- **Why:** on current Windows 11 the hypervisor is kept running by several features (Windows Hello Enhanced Sign-in Security, WSL2, Memory Integrity). Turning it off needs admin changes, a reboot and a PIN reset, and some drivers then stop Memory Integrity coming back on. The default setup is also what real users run. In the report, VBS is described as a Windows feature we measured with: security that costs some speed, because with Windows on a hypervisor every TLB miss walks two levels of page tables. Our own data does not isolate this cost (no hypervisor-off run), so the report states it as an expected effect with a literature reference, not as a measured number.

## Open decisions (fill in, then move up into numbered entries)
- [ ] Success criteria for "inferred matches ground truth" (see PLAN.md section 6)
- [ ] Whether to include E7 (mispredict penalty), which the proposal does not list
- [ ] Second CPU (must be Intel x86 to fit the proposal; PLAN.md requires two)
