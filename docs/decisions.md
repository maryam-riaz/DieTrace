# Technical decisions

The numbers below match the references in the source code, hardware records and generated reports.

## D6. Measuring the core clock

Our first timing loop executed one dependent add per iteration. On the V15 under Ubuntu it reported 1.56 GHz when the core was running at 2.1 GHz. The loop branch limited throughput. We now run 32 dependent adds per iteration and take the fastest of several repeats in [timer.h](../src/common/timer.h). The timestamp counter runs at a fixed rate, so we estimate the core clock separately at each measurement point.

## D8. Supported platforms

We tested Intel x86-64 processors under Windows and Linux. The harness uses `rdtscp` and GCC or Clang inline assembly. We built the Windows binaries with GCC from MSYS2 UCRT64.

## D9. Windows virtualization

Both laptops ran Windows with virtualization-based security (VBS) active. Memory Integrity was on for the T480 and off for the V15. The [Windows runner](../scripts/run_experiments.ps1) records both settings in `ground_truth.txt`. We have no matched runs with VBS off, so we cannot tell how much it contributed to the timing differences.

## D15. Comparing L1 replacement policies

An L1 hit and an L2 hit differed by about eight cycles, less than the overhead of timing a single load. We averaged millions of dependent loads for each of 49 sequences in one L1 set. Some sequences revisit a line after filling the set, where true LRU and tree pseudo-LRU predict different miss rates.

We fitted the measured costs to the miss rates from each [simulated policy](../sim/cache_sim.py) and chose the smallest root mean square error. We checked the fitted hit and miss costs against the L1 and L2 latencies from E2.

## D16. Checking cache plateaus across sweeps

A short flat stretch can shift every subsequent cache label. With at least three sweeps, each other run gets one vote for a candidate plateau if the working sets overlap and the median costs in cycles agree within a factor of 1.08. A strict majority must support the plateau. The final memory plateau stays separate.

We recompute crossings on each original curve and keep all points in the plot. A tie, inconsistent level counts or a rejected plateau in every sweep prevents us from pooling the estimates and simulating the hierarchy. Single-file inference is unchanged.

We developed the rule using these sweeps. Replaying them checks for regressions. An artifact that recurs across runs can still pass.
