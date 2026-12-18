# CPU Detective: Execution Plan

Course: CS-339 Computer Architecture (NUST SEECS, BSCS-14C) · Team: Ahsan Adil (523193), Maryam Riaz (521875) · Plan created: 21 Nov 2026
Aligned with the submitted proposal "CPU Detective: Reverse-Engineering CPU Microarchitecture with Microbenchmarks" (`docs/proposal/CPU_Detective_Proposal.pdf`).

---

## 1. What we are building

A tool that runs carefully designed microbenchmarks on a real Intel processor and infers its hidden cache and branch-predictor parameters from timing alone. Python scripts turn the raw timings into inferred parameters and an auto-generated report; we validate the answers against published specifications and against a small cache simulator fed with the inferred parameters.

**Why software-only is enough (core of the methodology justification):** the project is about architecture knowledge, not building a chip. Microbenchmarking is how researchers discover undocumented CPU behaviour (the proposal cites Abel and Reineke, ISPASS 2014, and nanoBench). The challenge is measurement science: isolating one hardware effect at a time on a noisy machine whose out-of-order engine, prefetchers and branch predictor are actively hiding what we want to see.

## 2. Scope (as promised in the proposal)

| Tier | Items |
|---|---|
| **Core** | Measurement harness (rdtscp + fences, core pinning, warm-up, min/median; works on **Windows and Linux**; Intel machines) · L1/L2/L3 sizes and latencies · cache line size · branch-predictor history length · auto-generated report with graphs and a CPU fingerprint |
| **Extended** (if time permits) | Cache associativity · TLB entries and reach · replacement-policy classification (LRU-like, pseudo-LRU, random) · cache-simulator validation · prefetcher detection |
| **Out of scope** | Security attacks or exploits, kernel drivers, anything beyond standard user-level programs |

Planning decisions on top of the proposal (change them if you disagree):

1. **Simulator validation is also Objective 3**, so treat it as "core-lite": the simulator already exists in the repo, and extending it is cheap compared with its value in the report.
2. **Associativity comes first among the extended items.** It is cheap and the replacement-policy test needs it.
3. **Mispredict penalty (E7)** is not in the proposal. It is a by-product of E6; do it only if it costs under half a day.
4. **Intel x86-64 on Windows and Linux only** (decision D8): the harness is x86 `rdtscp`, and the proposal says Intel.
5. **Two CPUs minimum.** Even better: run one laptop under both Windows and Linux. That directly demonstrates Objective 1 (stable timings on both OSes).

Extended-item order: associativity → simulator validation → TLB → replacement policy → prefetcher.

## 3. Method pipeline (same as Figure 1 in the proposal)

```
 C microbenchmarks ──▶ timing harness ──▶ raw CSV ──▶ Python analysis ──▶ cache simulator ──▶ validation ──▶ auto-generated report
 (size, line, assoc,   rdtscp + lfence,   results/     (plots, knee        (fed with the      (simulated vs.   (graphs + CPU
  TLB, replacement,    pinning, warm-up,  <machine>/   detection =         inferred           measured;        fingerprint)
  branch history)      min/median                      inferred params)    parameters)        published specs)
```

Order of experiments matters: **E1 clock → E3 line size → E2 capacity/latency → E6 branches → E4 associativity → E5 TLB → E9 replacement policy**. Later tests use values found by earlier ones (for example, node spacing in E2 is the line size from E3, and E9 needs the number of ways from E4).

## 4. Experiments

The **Status** column is the single place where project progress is tracked. Update it in the same commit as the work.

| ID | Tier | Status | Question | Technique | Output | Expected signature | Main pitfall |
|---|---|---|---|---|---|---|---|
| E1 | core | Done (`timer.h`, decision D6) | What clock did the core really run at? | Chain of dependent 1-cycle adds; adds/ns = GHz. | GHz per run | Near the advertised clock or turbo | Turbo/power saving. We saw 2.7 to 3.0 GHz between runs on a test VM, so measure it next to every experiment, or take the max of several runs. |
| E2 | core | Done on two CPUs: Lenovo V15 (Windows + Ubuntu) and T480 (Windows 2026-12-03 and Linux Mint 2026-12-17, cross-run plateau check D16 gives Mint L2 278 KB and L3 5.02 MB, just outside tolerance for L3, [paired page-size follow-up](results/t480-mint/e2-l3/README.md) complete); V15 Windows and Ubuntu rerun with the full suite 2026-12-05; both Windows machines with VBS on, Best performance (decision D9) | Cache capacities and latencies (L1/L2/L3) | Random-cycle pointer chase, sweep working set 4 KB to 64+ MB (`bench_cache_latency.c`). | ns and cycles per load vs size | Plateaus; a step at each capacity; plateau height = latency | Prefetcher or overlap hides latency if the chain is not dependent and random. TLB misses add a slow ramp before the L2/L3 steps (visible in our first test run). Make the sweep go well past L3 size. |
| E3 | core | Implemented (`bench_line_size.c`: pair, stride and split-load methods, decision D10); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05); T480 Linux Mint (2026-12-17) | Cache line size | Open research question: stride sweep over a dependent chain on a buffer bigger than L2; also a block-wise random walk; compare both | ns/access vs stride | Cost rises with stride, then flattens at the line size | Prefetchers can flatten the knee. Cross-check with the documented value. |
| E6 | core | Implemented (`bench_branch_history.c`, decision D11); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05); T480 Linux Mint (2026-12-17) | Branch-predictor history length | Loop with one data-dependent branch following a random taken/not-taken pattern that repeats with period P; sweep P | mispredict rate (or ns/branch) vs P | Near zero for small P, rises once P exceeds what the predictor can memorise | The compiler turns the branch into a conditional move. Check the assembly (`objdump -d`) and use barriers or `-O1`. Also define precisely what "history length" means for this test (research question 3). |
| E7 | optional | Implemented (derived from the E6 random pattern in `analysis/infer.py`); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05), with a hardware-counter cross-check on the V15 Ubuntu (`results/v15-ubuntu/perf/`); T480 Linux Mint (2026-12-17) | Mispredict penalty | Same loop, predictable vs random; (time difference) / (mispredicts) x GHz | cycles | Typically 10 to 20 cycles on modern cores | Needs the real clock (E1). On Linux, cross-check with `perf stat` branch-misses. |
| E4 | extended | Implemented for L1 (`bench_associativity.c`); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05); T480 Linux Mint (2026-12-17) | Associativity | Cycle through k addresses spaced by a large power-of-two stride; sweep k and stride | ns/access vs k | Sharp jump when k exceeds the number of ways | Works for L1 (index bits inside the page offset). L2/L3 are physically indexed (and Intel L3 uses hashed slices), so limit the claim to L1 or use huge pages. |
| E5 | extended | Implemented (`bench_tlb.c`, decision D12); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05); T480 Linux Mint (2026-12-17) | TLB entries and reach | One element per page, sweep number of pages | ns/load vs pages | Step when pages exceed TLB entries | OS may use huge pages and hide the effect. |
| E9 | extended | Implemented for L1 (`bench_replacement.c`, simulator extended with tree-PLRU and random, decision D15); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05); T480 Linux Mint (2026-12-17) | Replacement policy (LRU-like, pseudo-LRU, random) | Pick one L1 set with a power-of-two stride; fill it with its `ways` lines, re-reference a chosen subset, access one new line to force an eviction, then probe which lines still hit; compare with simulated LRU, tree-PLRU and random (needs the simulator extended with those policies) | Hit pattern per test sequence | One simulated policy reproduces the measured pattern | Hit vs miss differs by only a few cycles for L1 vs L2 (about 5 vs 16 cycles in our test VM), so aggregate many repeats or use Linux `perf_event_open` (user-level) miss counts. Random policy needs statistics. Follow Abel and Reineke. |
| E8 | extended | Implemented (`bench_prefetch.c`, decision D14); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05); T480 Linux Mint (2026-12-17) | Hardware prefetcher | Sequential, strided and random access of the same buffer | ns/access per pattern | Sequential and small stride much faster than random | Must not disturb E2/E3, which rely on defeating the prefetcher. |
| R | core | Implemented (`analysis/report.py`: table, plots, simulator validation on E2); run on the T480 Windows (2026-12-03) the V15 Windows and the V15 Ubuntu (2026-12-05); T480 Linux Mint (2026-12-17) | Auto-generated report with CPU fingerprint | `analysis/report.py`: one command turns a `results/<machine>/` folder into plots plus a summary table (inferred vs documented) | Markdown/HTML or PDF | One page per CPU | Keep it a pure function of the CSVs so anyone can regenerate it. |

## 5. Measurement rules (follow on every run)

1. Plug in the charger, set the power plan to best performance, close the browser and chat apps, and leave the laptop alone during the run.
2. Pin the thread to one core (`pin_to_cpu`). On hybrid Intel CPUs (P and E cores) pin to a P-core and record which one.
3. Timing: `rdtscp` with `lfence` (`tsc_begin()` / `tsc_end()`) as in the proposal. The TSC ticks at a constant rate that is not the core clock, so convert ticks to ns with `tsc_ghz()` and to core cycles with E1. Check that the CPU has an invariant TSC (`constant_tsc` / `nonstop_tsc` flags in `lscpu` on Linux, or CPU-Z / Coreinfo on Windows). Use wall-clock timing (`--timer wall`) as a cross-check.
4. Warm up before timing. Repeat each point at least 7 times and keep **min** and **median**.
5. Compile with the same flags everywhere (`-O2`) and inspect the assembly of the hot loops for E2, E4, E6, E9 to confirm the intended instructions are there.
6. Fill in `machines/<name>.md` before the first run (OS, compiler, power mode, VM or native).
7. Never overwrite results: files are named by date/time and kept in `results/<machine>/`.
8. Prefer native runs. If WSL2 or a VM is the only option, say so in the report because virtualisation changes TLB behaviour and noise. On Windows, keep VBS and the hypervisor as installed (decision D9).
9. Run the **same code on Windows and on Linux** (at least on one laptop) and compare the curves. Differences go in the report as a measurement-stability result.

## 6. Validation and success criteria (proposed: confirm together)

- **Against documented specs:** inferred L1/L2/L3 capacity matches ground truth to within one sweep step (4 points per doubling, so the knee is located to about 19 percent); inferred line size exact; latency plateaus within about 15 percent of published values (or perf-counter values). Same for associativity (exact) if attempted.
- **Against the simulator:** with the inferred parameters, the simulated curve has steps at the same sizes as the measured curve. Where it does not (TLB ramp, prefetch effects), explain why in the report. The simulator does not model physical addressing, prefetchers or overlap.
- **Across machines and OSes:** the tool, unchanged, gives sensible answers on at least two CPUs, and on Windows and Linux. Differences in the expected direction are a good result.
- **Negative results are fine** if explained (for example, L3 associativity not measurable because of slice hashing).

## 7. Schedule (relative days; Day 0 = 2026-11-21)

| When | Goal | Exit check |
|---|---|---|
| **Day 0** | Repo + folder set up, builds on both laptops, `machines/<name>.md` filled, first E2 run and plot on each laptop | `make` works; plot shows steps at ground-truth sizes |
| Days 1-3 | Harness solid on **Windows and Linux** (rdtscp, pinning, build flags); E2 on both laptops; E3 line size | Same code gives comparable curves on both OSes; line size inferred |
| Days 4-6 | E6 branch history length; `analysis/infer.py` knee detection; first version of `analysis/report.py` | Core tier works end to end on two CPUs |
| Days 7-9 | Extended: E4 associativity; simulator validation figure | Table: inferred vs documented; measured vs simulated plot |
| Days 10-12 | Extended: E5 TLB, then E9 replacement policy (extend simulator with LRU / tree-PLRU / random); E8 only if time is left | At least one extended item beyond associativity |
| Days 13-14 | Freeze experiments. Final report (LaTeX), polished auto-report, demo script, README | Report draft read by both |

Rule: **do not start an extended item until the core tier works on two machines.**

## 8. Team split (suggested starting point; swap freely)

| Area | Lead | Reviewer |
|---|---|---|
| E2, E3, cache simulator, cache plots, E4, E9 | Maryam | Ahsan |
| E6, E7, perf cross-check, branch plots, E5 | Ahsan | Maryam |
| Harness (E1, timer, build on Windows and Linux), `report.py`, repo hygiene | shared | shared |
| Final report writing | split by section; both read everything | |

Everyone must be able to explain every experiment in the viva, so each lead walks the other through their code once it works.

## 9. Git workflow

Branch names, commit messages, what to commit and the privacy rules are in [`CONVENTIONS.md`](CONVENTIONS.md).

## 10. Risks and fallbacks

| Risk | Likelihood | Fallback |
|---|---|---|
| Harness must run on both Windows and Linux but the Linux scripts do not run on Windows | High | Resolved: MSYS2 UCRT64 gcc plus PowerShell scripts on Windows; native dual boot for Linux (decision D7) |
| Hybrid P/E cores give mixed results | Medium | Pin to a P-core; list core types in the machine file; E-core run as a bonus comparison |
| Noisy data (background tasks, thermal throttling, changing clock) | High | Rules in section 5; min of repeats; rerun in a cooler period; report the spread |
| Compiler removes or rewrites a benchmark loop | Medium | Inspect assembly; use `DO_NOT_OPTIMIZE`; lower optimisation for that file |
| `rdtscp` is not reliable (no invariant TSC, VM interference) | Low on laptops | Check flags; cross-check with wall-clock timing; note it in the machine file |
| L2/L3 associativity cannot be inferred | High | Limit claim to L1; explain physical indexing and slice hashing as a finding |
| Replacement-policy test too noisy without hardware counters | Medium to high | Aggregate repeats; use Linux `perf_event_open` (still user-level); fall back to "LRU-like vs not LRU" only |
| Time runs short | Medium | Drop extended items from the end of the list; protect the core tier, the report and the two-machine results |

## 11. Final deliverables checklist

- [x] Submitted proposal archived in `docs/proposal/`
- [x] Clean Linux build and test suite verified
- [x] Final Windows clean-build check using [the Windows setup instructions](docs/setup.md) (2026-12-18, [research notes](docs/research-notes.md))
- [x] Four CPU/OS results folders with ground truth and linked machine records
- [x] Auto-generated reports with plots and inferred vs documented tables
- [x] Simulator validation figures and [cross-platform comparison](results/platforms.png)
- [x] LaTeX report and compiled PDF, including limitations and reproduction instructions
- [ ] Both teammates review the report
- [ ] [Demo steps](docs/demo.md) (commands checked; presentation not yet rehearsed) and per-person viva notes
- [ ] Submission tag after final review
