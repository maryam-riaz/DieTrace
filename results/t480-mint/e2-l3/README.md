# E2 follow-up on the T480 L3 transition

On 2026-12-17 we compared 4 KiB and 2 MiB pages in three paired sweeps on CPU 1. The latency rise shifted to larger working sets on huge pages in every pair. The [full-suite result](../report/report.md) remains 5.02 MiB against the documented 6 MiB. Its lower acceptance bound is 5.045 MiB. The narrower sweeps below answer a different question about the shape of the transition.

![Latency and paired differences](transition.png)

## What changed the estimate?

The table gives medians across the three runs. The [per-run table](markers.csv) includes the endpoint costs and crossing sizes.

| Transition marker | 4 KiB pages | 2 MiB pages |
|---|---:|---:|
| Geometric midpoint, 12 points per doubling | 5.14 MiB | 6.16 MiB |
| Same threshold, every third point | 5.15 MiB | 6.21 MiB |
| Arithmetic midpoint, 12 points per doubling | 5.93 MiB | 6.50 MiB |
| Geometric midpoint using minimum ns per load | 5.15 MiB | 6.16 MiB |
| Geometric midpoint using median ns per load | 4.89 MiB | 5.77 MiB |

- **Page size.** The geometric crossing in cycles moved later by 0.71 to 1.10 MiB in each pair. At 5.99 MiB the three ordinary-page measurements were 148, 148 and 143 cycles per load, compared with 65, 115 and 56 on huge pages. Huge pages change translation overhead and physical placement together. These runs cannot separate the effects or identify the mapping in the original sweeps.
- **Sampling.** Keeping every third point recreates four points per doubling with the same threshold and underlying timings. The median changed by 0.005 MiB on ordinary pages and 0.050 MiB on huge pages, though one individual huge-page crossing shifted by 0.33 MiB. Finer spacing alone does not explain the gap between page types.
- **Estimator.** The arithmetic midpoint moves the crossing later, especially on the broader ordinary-page curve. The choice of threshold matters even with identical data. We kept the original E2 rule and tolerance. The observed effect also persists in raw nanoseconds, independent of the local clock conversion.

## Method and limitations

Each curve has 49 sizes from 1 to 16 MiB. We take the median cost in the 1 to 1.5 MiB band and the 12 to 16 MiB band, then interpolate the first upward crossing in log size and log latency using the E2 crossing function. The default target is the geometric mean of the two band costs. The arithmetic variant changes only that target. The 6 MiB line appears only for comparison.

This window ends before the full DRAM plateau. Consequently these markers describe the observed rise and cannot substitute for the cache estimates from a 4 KiB to 64 MiB sweep. The low-band median also changes from 42.9 to 35.5 cycles with page size, so the measured plateau includes more than cache lookup time.

Each process made two fresh, aligned 16 MiB mappings and requested ordinary or huge pages locally. The program checked the exact mapping size and AnonHugePages in /proc/self/smaps before timing each point and again at the end. It used the E2 random chain with 64-byte nodes, identical shuffle order for each pair, two warm-up traversals, seven repetitions of 2,097,152 dependent loads (at least eight full traversals), and rdtscp timing. Full E2 uses 20 million loads per repetition. We alternated which mapping went first at each size and reversed the starting order for the second run. GCC 13.3.0 at -O2 retained the dependent loads in objdump.

After QEMU exited, the system was 95 percent idle over five seconds. The performance profile was active. The [31 monitoring samples](monitor_20261217_195805.csv) from 19:58:05 to 20:00:31 PKT showed AC power, turbo enabled, the performance governor on CPU 1, a peak sampled package temperature of 63 °C and unchanged throttle counts. Local clock estimates varied from 3.15 to 3.58 GHz. All 294 point measurements are retained.

## Reproduce

From the repository root, regenerate the table and figure from the saved measurements with

```bash
python3 results/t480-mint/e2-l3/analyze.py
```

For a fresh measurement on this T480, follow [the measurement rules](../../../PLAN.md#5-measurement-rules-follow-on-every-run). The Linux helper uses per-mapping advice and exits with an error if the requested page backing is unavailable. Use a new directory to keep the archived data intact.

```bash
d=results/t480-mint/e2-l3
out=$(mktemp -d)
gcc -O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE -Isrc "$d/sweep.c" -lm -o "$out/sweep" &&
for reverse in 0 1 0; do
    "$out/sweep" "$reverse" > "$out/l3_$(date +%Y%m%d_%H%M%S).csv" || break
done
echo "$out"
```
