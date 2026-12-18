# CPU Detective: project plan and status

Course: CS-339 Computer Architecture (NUST SEECS, BSCS-14C). Team: Ahsan Adil (523193), Maryam Riaz (521875). Plan created 2026-11-21.
The plan follows the submitted proposal, "CPU Detective: Reverse-Engineering CPU Microarchitecture with Microbenchmarks" (`docs/proposal/CPU_Detective_Proposal.pdf`).

## 1. What we built

CPU Detective runs microbenchmarks on a real Intel processor and infers its cache and branch-predictor parameters from timing alone. Python scripts turn the timings into parameters and a per-machine report. We check the answers against published specifications and against a small cache simulator fed with the inferred values.

Software alone is enough because the project is about architecture knowledge, not hardware design. Researchers find undocumented CPU behaviour this way (the proposal cites Abel and Reineke, ISPASS 2014, and nanoBench). The difficulty is measurement: isolating one effect at a time on a machine whose out-of-order engine, prefetchers and branch predictor hide latency by design.

## 2. Scope

| Tier | Items |
|---|---|
| Core | Measurement harness (rdtscp + fences, core pinning, warm-up, min and median; Windows and Linux; Intel) · L1/L2/L3 sizes and latencies · cache line size · branch-predictor history length · auto-generated report with plots |
| Extended | Cache associativity · TLB entries and reach · replacement policy (LRU-like, pseudo-LRU, random) · simulator validation · prefetcher detection |
| Out of scope | Security attacks or exploits, kernel drivers, anything beyond user-level programs |

We added four decisions to the proposal. Simulator validation counts as core, because it is the proposal's Objective 3 and the simulator already existed. The mispredict penalty (E7) came free with E6, so we included it. The harness targets Intel x86-64 on Windows and Linux only (decision D8). Each of two laptops ran under both OSes, which shows Objective 1 (stable timings on both OSes) directly.

## 3. Method pipeline (same as Figure 1 in the proposal)

```
 C microbenchmarks ──▶ timing harness ──▶ raw CSV ──▶ Python analysis ──▶ cache simulator ──▶ validation ──▶ auto-generated report
 (size, line, assoc,   rdtscp + lfence,   results/     (plots, knee        (fed with the      (simulated vs.   (graphs + CPU
  TLB, replacement,    pinning, warm-up,  <machine>/   detection =         inferred           measured;        fingerprint)
  branch history)      min/median                      inferred params)    parameters)        published specs)
```

Experiments ran in dependency order: E1 clock, E3 line size, E2 capacity and latency, E6 branches, E4 associativity, E5 TLB, E9 replacement policy. E2 spaces its nodes by the line size from E3, and E9 needs the number of ways from E4.

## 4. Experiments

The Status column is where project progress is tracked. The four configurations are T480 Windows, T480 Linux Mint, V15 Windows and V15 Ubuntu.

| ID | Tier | Status | Question | Technique | Output | Expected signature | Main pitfall |
|---|---|---|---|---|---|---|---|
| E1 | core | Done (`timer.h`, decision D6) | What clock did the core really run at? | Chain of dependent 1-cycle adds; adds per ns = GHz. | GHz per run | Near the advertised or turbo clock | Turbo and power saving change the clock between runs, so it is measured next to every data point. |
| E2 | core | Done on all four configurations: T480 Windows 2026-12-03, V15 Windows and Ubuntu 2026-12-05, T480 Mint 2026-12-17. Windows ran with VBS on and Best performance (D9). With the cross-run plateau check (D16), Mint gives L2 278 KB and L3 5.02 MB, just outside tolerance for L3; the [paired page-size follow-up](results/t480-mint/e2-l3/README.md) is complete. | Cache capacities and latencies (L1/L2/L3) | Random-cycle pointer chase, working set 4 KB to 64 MB (`bench_cache_latency.c`). | ns and cycles per load vs size | A plateau per level; plateau height = latency | Prefetching or overlap hides latency unless the chain is dependent and random. TLB misses add a slow ramp before the L2/L3 steps. |
| E3 | core | Done on all four configurations (`bench_line_size.c`: pair, stride and split-load methods, D10) | Cache line size | Split loads across line boundaries, plus pair and stride sweeps | ns per access vs offset or stride | Spikes repeat at the line size | Prefetchers flatten the stride knee; split works inside L1, where they do not act. |
| E6 | core | Done on all four configurations (`bench_branch_history.c`, D11) | Branch-predictor history length | One data-dependent branch follows a random taken/not-taken pattern of period P; sweep P | Mispredict rate (from ns per branch) vs P | Near zero for small P, rising once P exceeds what the predictor can learn | gcc may turn the branch into a conditional move, so it is inline asm, checked in `objdump`. "History length" here means the longest pattern learned for one branch in this loop. |
| E7 | optional | Done on all four configurations (derived from the E6 random pattern in `analysis/infer.py`), with a hardware-counter cross-check on V15 Ubuntu (`results/v15-ubuntu/perf/`) | Mispredict penalty | Predictable vs random pattern: 2 x (random - baseline) cycles | cycles | Typically 10 to 20 cycles on modern cores | Needs the real clock from E1. |
| E4 | extended | Done for L1 on all four configurations (`bench_associativity.c`) | Associativity | Cycle through k addresses one power-of-two stride apart; sweep k and stride | ns per access vs k | Jump when k exceeds the number of ways | L1 only: L2 and L3 are physically indexed, and Intel L3 hashes addresses into slices. |
| E5 | extended | Done on all four configurations (`bench_tlb.c`, D12) | TLB entries and reach | One load per page minus a packed-lines control; sweep the number of pages | ns per load vs pages | Step when pages exceed the TLB entries | Huge pages would hide the effect; data-cache misses look like TLB misses without the control. |
| E9 | extended | Done for L1 on all four configurations (`bench_replacement.c`, simulator extended with tree-PLRU and random, D15) | Replacement policy (LRU-like, pseudo-LRU, random) | Replay 49 access sequences in one L1 set; fit the costs to each simulated policy's miss rates | Best-fitting policy per run | One simulated policy matches the measured costs | Hit and miss differ by only about 8 cycles, so single evictions cannot be timed; millions of loads per sequence are averaged. |
| E8 | extended | Done on all four configurations (`bench_prefetch.c`, D14) | Hardware prefetcher | Dependent chain over 64 MB in sequential, strided and random order | ns per access per pattern | Sequential and small strides much faster than random | Must not disturb E2 and E3, which rely on defeating the prefetcher. |
| R | core | Done for all four configurations (`analysis/report.py`: table, plots, simulator validation on E2) | Auto-generated report | One command turns a `results/<machine>-<os>/` folder into plots and an inferred-vs-documented table | Markdown report with plots | One page per configuration | It must stay a pure function of the CSVs so anyone can regenerate it. |

## 5. Measurement rules (follow on every run)

1. Plug in the charger, set the power plan to best performance, close the browser and chat apps, and leave the laptop alone during the run.
2. Pin the thread to one core (`pin_to_cpu`). On hybrid Intel CPUs (P and E cores), pin to a P-core and record which one.
3. Time with `rdtscp` and `lfence` (`tsc_begin()` / `tsc_end()`). The TSC ticks at a constant rate that is not the core clock, so convert ticks to ns with `tsc_ghz()` and to core cycles with E1. Check that the CPU has an invariant TSC (`constant_tsc` and `nonstop_tsc` in `lscpu` on Linux, or CPU-Z / Coreinfo on Windows). Use wall-clock timing (`--timer wall`) as a cross-check.
4. Warm up before timing. Repeat each point at least 7 times and keep the min and the median.
5. Compile with the same flags everywhere (`-O2`) and inspect the assembly of the hot loops for E2, E4, E6 and E9.
6. Fill in `machines/<name>.md` before the first run (OS, compiler, power mode, VM or native).
7. Never overwrite results: files are named by date and time and kept in `results/<machine>-<os>/`.
8. Run natively, not in WSL2 or a VM, because virtualisation changes TLB behaviour and noise. On Windows, keep VBS and the hypervisor as installed (decision D9).
9. Run the same code on Windows and on Linux on each laptop and compare the curves. Differences are a measurement-stability result for the report.

## 6. Validation and success criteria

- **Documented specs.** Inferred L1/L2/L3 capacity matches within one sweep step (4 points per doubling, a factor of 1.19). Line size and associativity must be exact. Latency plateaus are compared with a published or counter value only where one exists (decision D17).
- **Simulator.** With the inferred parameters, the simulated curve has its steps at the same sizes as the measured curve. Where it does not (TLB ramp, prefetch effects), the report explains why. The simulator does not model physical addressing, prefetchers or overlap.
- **Machines and OSes.** The unchanged tool gives sensible answers on two CPUs, each under Windows and Linux.
- **Negative results** are reported with their explanation (for example, L3 associativity cannot be measured because of slice hashing).

## 7. Team split

| Area | Lead | Reviewer |
|---|---|---|
| E2, E3, cache simulator, cache plots, E4, E9 | Maryam | Ahsan |
| E6, E7, perf cross-check, branch plots, E5 | Ahsan | Maryam |
| Harness (E1, timer, Windows and Linux builds), `report.py`, repo upkeep | shared | shared |
| Final report writing | split by section; both read everything | |

Each of us must be able to explain every experiment in the viva, so each lead walked the other through their code.

## 8. Final deliverables checklist

- [x] Submitted proposal archived in `docs/proposal/`
- [x] Clean Linux build and test suite verified
- [x] Final Windows clean-build check using [the Windows setup instructions](docs/setup.md) (2026-12-18, [research notes](docs/research-notes.md))
- [x] Four CPU/OS results folders with ground truth and linked machine records
- [x] Auto-generated reports with plots and inferred vs documented tables
- [x] Simulator validation figures and [cross-platform comparison](results/platforms.png)
- [x] Course report (PDF), including limitations and reproduction instructions
- [ ] Both teammates review the report
- [ ] [Demo steps](docs/demo.md) (commands checked; presentation not yet rehearsed) and per-person viva notes
- [ ] Submission tag after final review
