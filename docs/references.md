# Reading list

Titles and authors are from memory: **search for each one, confirm the details, and add the link and publication info before citing it in the report.**

## From our submitted proposal (still confirm page/venue details before the final report)
- [1] A. Abel and J. Reineke, "Reverse engineering of cache replacement policies in Intel microprocessors and their evaluation," Proc. IEEE ISPASS, 2014. Needed for the replacement-policy experiment (E9).
- [2] A. Abel and J. Reineke, "nanoBench: A low-overhead tool for running microbenchmarks on x86 systems," arXiv:1911.03282. Read how it controls noise and uses performance counters.

## Core technique papers and tools
- Saavedra and Smith, "Measuring cache and TLB performance and their effect on benchmark runtimes", IEEE Transactions on Computers, 1995. The classic stride-sweep method.
- Stefan Manegold (CWI), "Calibrator": a cache and TLB calibration tool built on the same idea as this project. Read how it finds sizes, line sizes and latencies.
- Ulrich Drepper, "What Every Programmer Should Know About Memory" (2007). Cache structure, associativity, TLBs, prefetching.
- Agner Fog, "The microarchitecture of Intel, AMD and VIA CPUs" (and his "Optimizing software in C++"). Branch prediction behaviour per CPU generation.

## Measurement rigor
- Mytkowicz et al., "Producing wrong data without doing anything obviously wrong!", ASPLOS 2009. How innocent environment changes bias results. Cite this in the methodology section.
- Bhargava et al., "Accelerating two-dimensional page walks for virtualized systems", ASPLOS 2008. Why a TLB miss costs more under a hypervisor (nested page tables). Cite it for the VBS discussion (decision D9).
- Linux `perf_event_open(2)` man page: hardware counters for cache misses and branch mispredictions (ground truth for the branch experiments).

## Ground truth for comparison
- WikiChip (per-CPU cache sizes, ways, latencies).
- Chips and Cheese articles (CPU reviews built on pointer-chasing latency tests: good for sanity-checking your curves).
- Intel documentation for each test CPU (cite the exact page).

## Textbook
- Hennessy and Patterson, *Computer Architecture: A Quantitative Approach*: memory hierarchy chapter, and the branch prediction section of the instruction-level parallelism chapter.
- Course lecture slides: Lectures 27 to 34 (caches, virtual memory) and Lectures 25 to 26 (hazards, branch handling).
