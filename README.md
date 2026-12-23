# DieTrace

Ahsan Adil and Maryam Riaz · CS-339 Computer Architecture, NUST SEECS

[Interactive experiments](https://dietrace.pages.dev/) · [Course report](report/DieTrace_Report.pdf) · [Setup guide](docs/setup.md)

We timed small C programs on two Intel laptops under Windows and Linux to see what we could learn about their caches, TLBs and branch predictors. Python estimates the hardware parameters from the timings. We compared the estimates with hardware records and replayed the access patterns in a cache simulator.

We submitted the [original proposal](docs/proposal/CPU_Detective_Proposal.pdf) under the name CPU Detective.

## What we found

All four configurations showed 64-byte cache lines and an eight-way L1 data cache. Eleven of twelve median cache capacities fell within one sweep step of the documented size. The T480 under Mint gave 5.02 MiB for a 6 MiB L3. In a [separate test](results/t480-mint/e2-l3/README.md), changing the page size shifted the transition from 5.14 to 6.16 MiB.

The longest repeating branch pattern that met our learning threshold had a median period of 64 on both Linux installations, 512 on V15 Windows and 609 on T480 Windows. We couldn't isolate the cause of that difference.

## Reproduce the results

From the repository root on Linux, with GNU make, Python 3, pandas, Matplotlib and pytest installed, run

```bash
make test
python3 analysis/report.py results/t480-mint
python3 analysis/compare_platforms.py
```

This rebuilds one report and the [four-way comparison](results/platforms.png) from the [saved measurements](results/). Appendix A of the course report covers all four reports and the follow-up plots. To collect new data, follow the [measurement protocol](docs/setup.md#measurement-protocol).

| Hardware | Windows | Linux |
|---|---|---|
| [ThinkPad T480](machines/t480.md) | [Windows 11](results/t480-windows/report/report.md) | [Mint](results/t480-mint/report/report.md) |
| [Lenovo V15](machines/v15.md) | [Windows 11](results/v15-windows/report/report.md) | [Ubuntu](results/v15-ubuntu/report/report.md) |

The [measurement notes](docs/measurement-notes.md) explain unusual runs and link to the follow-up experiments. The [technical decisions](docs/decisions.md) explain how we calibrated the clock and checked cache estimates across runs.

## Code

- [src/](src/) contains the benchmarks and timing harness.
- [scripts/](scripts/) builds and runs the suite on Windows and Linux.
- [analysis/](analysis/) estimates parameters and generates reports and plots.
- [sim/](sim/) models LRU, tree pseudo-LRU and random replacement.
