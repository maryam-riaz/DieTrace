# E2 layout controls on T480 Mint

A latency rise below the 256 KiB L2 capacity shifted the cache labels in two Mint rdtscp runs and one wall run. We tested whether changing the memory layout could produce such a rise while the random chain length stayed fixed.

![Original sweeps and layout controls](diagnostic.png)

Recreate this figure from the repository root with `python3 results/t480-mint/e2-layout/plot.py`.

## Measurements on 2026-12-17

Both controls used CPU 1, 64-byte nodes, a fixed shuffle seed for each chain, two warm-up traversals and seven timed repetitions. The table gives the median of the minimum nanoseconds per load across observations. The controls are separate from the full E2 sweeps and never enter the automatic report.

| Layout | 64 KiB | 128 KiB | 192 KiB |
|---|---:|---:|---:|
| Ordinary pages, pool 0 | 3.37 | 3.91 | 4.55 |
| Huge page, pool 1 | 3.37 | 3.36 | 3.37 |
| Balanced offsets within one huge page | 3.35 | 3.36 | 3.35 |
| Even offsets within that same huge page | 3.36 | 3.36 | 7.70 |

- [Regions](regions_20261217_1935.csv) used eight 256 KiB regions per pool, then revisited them in reverse order, with 500,000 hops per repetition. The [mapping checks](pools.txt) confirmed the requested backing before and after. Changing page size can affect both translation and cache placement.
- [Layouts](layout_20261217_1935.csv) used four passes, alternating the order of two layouts, with one million hops per repetition. Both stayed inside the same verified 2 MiB huge page. The even layout uses every other 4 KiB chunk. The balanced layout alternates between even and odd chunks every eight chunks.

Under a simple set-index model, the 1024 L2 sets split into 16 groups of 64 sets per 4 KiB chunk. Even chunks use only eight groups. With four ways this gives 128 KiB of effective capacity, consistent with the rise at 192 KiB. This supports set conflicts as a possible cause. The original E2 files contain no physical addresses or per-level miss counts, so they cannot establish that cause.

## Reproduction on this Linux machine

From the repository root, follow the measurement rules in [PLAN.md](../../../PLAN.md#5-measurement-rules-follow-on-every-run). These diagnostics require CPU 1 and transparent huge pages available on request. Neither program changes system-wide settings.

```bash
d=results/t480-mint/e2-layout
out=$(mktemp -d)
for name in regions layout; do
    gcc -O2 -std=gnu11 -Wall -Wextra -D_GNU_SOURCE -Isrc "$d/$name.c" -lm -o "$out/$name" || break
    "$out/$name" > "$out/$name.csv" || break
done
echo "$out"
```

Check that pool 0 reports 0 KiB and pool 1 reports 2048 KiB both times. The layout control exits with code 3 or 4 if its huge-page check fails before or after timing. Discard that attempt if either check fails.
