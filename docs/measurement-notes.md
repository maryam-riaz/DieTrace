# Measurement notes

The [comparison](../results/platforms.png) includes all 18 archived E2 timestamp-counter sweeps. The reports also use earlier cache measurements and reruns, so E2 has more runs than the other experiments on some systems. We checked wall-clock sweeps separately.

## Runs worth checking

| Configuration | Observation |
|---|---|
| [T480 Windows](../results/t480-windows/report/report.md) | On 3 December the 03:27 sweep took 99 cycles per load at 2 MiB, compared with about 45 in the other runs. The disturbance was confined to 2–8 MiB. We kept both that sweep and the 07:03 rerun. |
| [V15 Windows](../results/v15-windows/report/report.md) | The early L3 rise in the 18:06 wall-clock sweep on 2 December did not recur in two more wall-clock runs. On 5 December the second suite pass ran at a lower clock and measured a page-walk cost of 90.7 cycles, compared with 43.5–44.3 in the other passes. We retained both outliers. |
| [V15 Ubuntu](../machines/v15.md) | Turbo was off by default. We enabled it before the recorded measurements. The E2 summary includes the 23 November sweep and three timestamp-counter sweeps from 5 December. |
| [T480 Mint](../results/t480-mint/report/report.md) | On 17 December the 18:59 and 19:09 sweeps showed an extra plateau below 256 KiB. Neither plateau passed the [cross-run check](decisions.md#d16-checking-cache-plateaus-across-sweeps). Both remain visible in the plot. |

## Follow-up experiments

The [Mint layout controls](../results/t480-mint/e2-layout/README.md) showed that concentrating addresses in fewer cache sets could produce an early rise. The original sweeps lack the physical addresses needed to confirm that explanation.

In the [paired L3 sweeps](../results/t480-mint/e2-l3/README.md), huge pages moved the transition later in all three pairs. Those sweeps cover a narrower range of working sets. The original 5.02 MiB estimate remains below the acceptance limit for a 6 MiB cache.

The [Ubuntu counter trace](../results/v15-ubuntu/perf/README.md) gave 27.2 cycles per misprediction by least squares, compared with 26.8 from timing in the same run. Mint denied access to the counters. The Windows runs have no matching counter traces.

Both Linux installations crossed the branch miss threshold between periods 64 and 76. The OS, compiler and other settings varied together, so these runs cannot tell us which change accounts for the difference from Windows.
