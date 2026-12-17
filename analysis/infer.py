"""
infer.py - turn benchmark CSVs into inferred CPU parameters.

    python analysis/infer.py results/t480-windows/cache_latency_X.csv results/t480-windows/line_size_Y.csv

Each CSV's first line names its benchmark (# bench=...); the matching function below reads it.

E2 cache_levels(): plateaus are runs of neighbouring points whose latency differs by less than FLAT.
Runs closer than MERGE in latency are one level. A cache's capacity is where the curve crosses the
geometric mean of its plateau and the next one (interpolated in log-log), so a slow ramp (TLB misses,
physical page placement) does not move the answer much. Plateau latency = median of the plateau.
For repeated sweeps, cache_consensus() checks each plateau against the other runs before computing
crossings. A transient step can otherwise shift every subsequent cache label by one.

E3 line_size(): split method: the offsets where a load costs SPIKE x the median are line boundaries;
the line size is the median gap between them. pair method: the smallest d whose cost per load is
SPIKE x the d = 8 cost is the unit fetched from DRAM (the line, or a line pair if the adjacent-line
prefetcher is on).

E6/E7 branch_history(): baseline = median cost of the periodic patterns with period 8 to 64 (learned
by any modern predictor). Misprediction rate = (cost - baseline) / penalty, with penalty =
2 x (random - baseline) because a random pattern mispredicts about half the time (E7). The learned
length is the longest period before the rate first goes above LEARNED (10 percent).

E4 associativity(): per stride, the base cost is the median for k <= 4; the first k costing SPIKE x
the base means k - 1 lines fit. Ways = lines that fit at the largest stride (one set). The set span
(sets x line size) is the smallest stride at which that is still true.

E5 tlb(): extra = pages - lines (translation cost). The L1 dTLB holds the largest n before extra
first exceeds TLB_STEP cycles. The STLB hit cost is the median extra for n = 2 to 4 x dTLB entries;
the STLB holds the largest n before extra first exceeds twice that. Page walk cost = extra at the
largest n.

E8 prefetch(): hidden share of a pattern = 1 - cost / random cost. The prefetch reach is the largest
ascending stride with at least HIDDEN (half) of the latency hidden.

E9 replacement(): every measured sequence is replayed in a one-set cache under each policy
(sim/cache_sim.py) to get its predicted miss rate m. A least-squares line cost = hit + (miss - hit) x m
is fitted per policy; the policy with the smallest RMS error explains the data best, and the line
gives its hit and miss costs. Random replacement is averaged over RANDOM_SEEDS seeds.
"""
import argparse
import math
import os
import sys
from typing import NamedTuple

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sim"))
from cache_sim import POLICIES, Cache  # noqa: E402

FLAT = 0.08     # neighbouring points within 8 percent belong to the same plateau
MATCH = 0.08    # maximum relative difference between plateau medians across E2 runs (D16)
MERGE = 0.25    # plateaus within 25 percent of each other are the same level
MIN_POINTS = 3  # a plateau needs at least this many points
SPIKE = 1.3     # a cost this many times the baseline counts as a step
LEARNED = 0.10  # E6: a pattern counts as learned while under 10 percent of its branches mispredict
TLB_STEP = 3.0  # E5: extra cycles per load that count as TLB misses
HIDDEN = 0.5    # E8: a stride counts as prefetched when at least half the latency is hidden
RANDOM_SEEDS = 8
POLICY_NAMES = {"lru": "true LRU", "plru": "tree pseudo-LRU", "random": "random"}


def read_bench_csv(path):
    """Returns (metadata dict from the '# key=value' first line, DataFrame)."""
    with open(path, encoding="utf-8") as f:
        first = f.readline()
    meta = dict(item.split("=", 1) for item in first.lstrip("#").split() if "=" in item)
    return meta, pd.read_csv(path, comment="#")


def _plateaus(sizes, cycles):
    """Index ranges [start, end] of flat runs, merged when their latencies are close."""
    runs, start = [], 0
    for i in range(1, len(cycles) + 1):
        if i == len(cycles) or abs(math.log(cycles[i] / cycles[i - 1])) > math.log(1 + FLAT):
            if i - start >= 2:
                runs.append([start, i - 1])
            start = i
    merged = []
    for r in runs:
        if merged:
            a = cycles[merged[-1][0]:merged[-1][1] + 1].median()
            b = cycles[r[0]:r[1] + 1].median()
            if abs(math.log(b / a)) < math.log(1 + MERGE):
                merged[-1][1] = r[1]
                continue
        merged.append(r)
    return [r for r in merged if r[1] - r[0] + 1 >= MIN_POINTS]


def _crossing(sizes, cycles, lo, hi, target):
    """Size (log-interpolated) where the curve first rises through `target` between indices lo and hi."""
    for i in range(lo, hi):
        if cycles[i] < target <= cycles[i + 1]:
            f = math.log(target / cycles[i]) / math.log(cycles[i + 1] / cycles[i])
            return 2 ** (math.log2(sizes[i]) + f * (math.log2(sizes[i + 1]) - math.log2(sizes[i])))
    return None


class _Plateau(NamedTuple):
    start: int
    end: int
    low_bytes: int
    high_bytes: int
    cycles: float


def _candidates(df):
    sizes = df["size_bytes"].reset_index(drop=True)
    cycles = df["cycles_min"].reset_index(drop=True)
    return [_Plateau(a, b, sizes[a], sizes[b], float(cycles[a:b + 1].median()))
            for a, b in _plateaus(sizes, cycles)]


def _matches(p, q):
    # Compare byte ranges, since two sweeps can sample different sizes at the same row.
    return (max(p.low_bytes, q.low_bytes) <= min(p.high_bytes, q.high_bytes)
            and max(p.cycles, q.cycles) <= (1 + MATCH) * min(p.cycles, q.cycles))


def cache_consensus(df, references):
    """E2 levels and rejected (plateau, vote count) pairs. References must exclude df itself."""
    if len(references) < 2:
        return cache_levels(df), []
    candidates = _candidates(df)
    # The terminal range is the memory anchor, never a vote for a cache.
    peers = [_candidates(ref)[:-1] for ref in references]
    kept, rejected = [], []
    for p in candidates[:-1]:
        votes = sum(any(_matches(p, q) for q in run) for run in peers)
        if 2 * votes > len(peers):
            kept.append(p)
        else:
            rejected.append((p, votes))
    return _levels(df, kept + candidates[-1:]), rejected


def cache_levels(df):
    """E2: list of {level, size_bytes, cycles, ns} for each cache, then one entry for memory (size None)."""
    return _levels(df, _candidates(df))


def _levels(df, plats):
    sizes = df["size_bytes"].reset_index(drop=True)
    cycles = df["cycles_min"].reset_index(drop=True)
    ns = df["ns_min"].reset_index(drop=True)
    levels = []
    for k, p in enumerate(plats):
        entry = {"level": f"L{k + 1}", "size_bytes": None, "cycles": p.cycles,
                 "ns": float(ns[p.start:p.end + 1].median())}
        if k + 1 < len(plats):
            nxt = plats[k + 1]
            entry["size_bytes"] = _crossing(sizes, cycles, p.end, nxt.start, math.sqrt(p.cycles * nxt.cycles))
        else:
            entry["level"] = "memory"
            entry["cycles"], entry["ns"] = float(cycles.iloc[-1]), float(ns.iloc[-1])   # largest size measured
        levels.append(entry)
    return levels


def line_size(df):
    """E3: {'line_bytes': from split, 'boundaries': offsets of split spikes, 'pair_step_bytes': from pair}."""
    split = df[df["method"] == "split"]
    base = split["cycles_min"].median()
    spikes = list(split.loc[split["cycles_min"] > SPIKE * base, "offset_bytes"])
    gaps = [b - a for a, b in zip(spikes, spikes[1:])]
    line = int(pd.Series(gaps).median()) if gaps else None
    pair = df[df["method"] == "pair"].sort_values("offset_bytes")
    first = pair["cycles_min"].iloc[0]
    steps = pair.loc[pair["cycles_min"] > SPIKE * first, "offset_bytes"]
    return {"line_bytes": line, "boundaries": spikes, "pair_step_bytes": int(steps.iloc[0]) if len(steps) else None}


def branch_history(df):
    """E6/E7: {'baseline_cycles', 'penalty_cycles', 'learned_period', 'rates' (Series by period)}."""
    per = df[df["pattern"] == "periodic"].sort_values("period").set_index("period")["cycles_min"]
    base = float(per[(per.index >= 8) & (per.index <= 64)].median())
    penalty = 2.0 * (float(df.loc[df["pattern"] == "random", "cycles_min"].iloc[0]) - base)
    rates = (per - base) / penalty
    over = rates[(rates.index > 64) & (rates > LEARNED)]
    learned = int(rates.index[rates.index < over.index[0]].max()) if len(over) else int(rates.index.max())
    return {"baseline_cycles": base, "penalty_cycles": penalty, "learned_period": learned, "rates": rates}


def associativity(df):
    """E4: {'ways', 'set_span_bytes', 'fits' (lines that fit, by stride)}."""
    fits = {}
    for stride, g in df.groupby("stride_bytes"):
        g = g.sort_values("k")
        base = g.loc[g["k"] <= 4, "cycles_min"].median()
        over = g.loc[g["cycles_min"] > SPIKE * base, "k"]
        fits[int(stride)] = int(over.iloc[0]) - 1 if len(over) else None
    ways = fits[max(fits)]
    span = min(s for s, f in fits.items() if f == ways)
    return {"ways": ways, "set_span_bytes": span, "fits": fits}


def tlb(df):
    """E5: {'dtlb_entries', 'stlb_entries', 'stlb_hit_cycles', 'walk_cycles', 'extra' (Series by n)}."""
    pages = df[df["method"] == "pages"].set_index("n")["cycles_min"]
    lines = df[df["method"] == "lines"].set_index("n")["cycles_min"]
    extra = (pages - lines).sort_index()

    def last_before(mask):
        over = extra.index[mask]
        return int(extra.index[extra.index < over[0]].max()) if len(over) else None

    dtlb = last_before(extra > TLB_STEP)
    hit = float(extra[(extra.index >= 2 * dtlb) & (extra.index <= 4 * dtlb)].median())
    stlb = last_before((extra.index > dtlb) & (extra > 2 * hit))
    return {"dtlb_entries": dtlb, "stlb_entries": stlb, "stlb_hit_cycles": hit,
            "walk_cycles": float(extra.iloc[-1]), "extra": extra}


def prefetch(df):
    """E8: {'random_cycles', 'hidden' (Series by stride, ascending patterns), 'down_hidden', 'reach_bytes'}."""
    rnd = float(df.loc[df["pattern"] == "random", "cycles_min"].iloc[0])
    asc = df[df["pattern"] == "stride"].set_index("stride_bytes")["cycles_min"].sort_index()
    hidden = 1 - asc / rnd
    down = 1 - float(df.loc[df["pattern"] == "down", "cycles_min"].iloc[0]) / rnd
    reach = hidden.index[hidden >= HIDDEN]
    return {"random_cycles": rnd, "hidden": hidden, "down_hidden": down,
            "reach_bytes": int(reach.max()) if len(reach) else None}


def miss_rate(seq, ways, policy):
    """Steady-state miss rate of `seq` (line numbers, repeated) in one set of `ways` ways."""
    periods = max(20, 3000 // len(seq))
    seeds = RANDOM_SEEDS if policy == "random" else 1
    total = 0.0
    for seed in range(1, seeds + 1):
        c = Cache(ways * 64, 64, ways, policy=policy, seed=seed)
        for p in range(periods):
            if p == periods // 5:                 # the first fifth is warm-up
                c.reset_stats()
            for line in seq:
                c.access(line * 64)
        total += c.misses / (c.hits + c.misses)
    return total / seeds


def replacement(df, ways):
    """E9: {'best', 'rms' {policy: cycles}, 'fit' {policy: (hit, miss)}, 'predicted' {policy: [m]}, 'measured'}."""
    seqs = [[int(x) for x in str(s).split()] for s in df["sequence"]]
    y = list(df["cycles_min"])
    rms, fit, predicted = {}, {}, {}
    for policy in POLICIES:
        if policy == "plru" and ways & (ways - 1):
            continue                               # tree PLRU needs a power-of-two number of ways
        m = [miss_rate(s, ways, policy) for s in seqs]
        mm, my = sum(m) / len(m), sum(y) / len(y)
        var = sum((a - mm) ** 2 for a in m)
        slope = sum((a - mm) * (b - my) for a, b in zip(m, y)) / var if var else 0.0
        hit = my - slope * mm
        rms[policy] = math.sqrt(sum((b - hit - slope * a) ** 2 for a, b in zip(m, y)) / len(y))
        fit[policy] = (hit, hit + slope)
        predicted[policy] = m
    best = min(rms, key=rms.get)
    return {"best": best, "rms": rms, "fit": fit, "predicted": predicted, "measured": y}


def _fmt_size(b):
    return f"{b / 1048576:.1f} MB" if b >= 1048576 else f"{b / 1024:.0f} KB"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+")
    args = ap.parse_args()
    for path in args.csv:
        meta, df = read_bench_csv(path)
        bench = meta.get("bench")
        print(f"{path}  ({bench}, timer {meta.get('timer')})")
        if bench == "cache_latency":
            for e in cache_levels(df):
                size = f"{_fmt_size(e['size_bytes']):>9}" if e["size_bytes"] else "        -"
                print(f"  {e['level']:<7} size {size}   latency {e['cycles']:6.1f} cycles  {e['ns']:6.1f} ns")
        elif bench == "line_size":
            r = line_size(df)
            print(f"  line size {r['line_bytes']} B (split spikes at {r['boundaries']}); "
                  f"pair method steps at {r['pair_step_bytes']} B")
        elif bench == "branch_history":
            r = branch_history(df)
            print(f"  learned pattern length {r['learned_period']} branches; misprediction penalty "
                  f"{r['penalty_cycles']:.1f} cycles (baseline {r['baseline_cycles']:.2f} cycles per branch)")
        elif bench == "associativity":
            r = associativity(df)
            print(f"  L1d {r['ways']} ways; set span {r['set_span_bytes']} B; lines that fit by stride {r['fits']}")
        elif bench == "tlb":
            r = tlb(df)
            print(f"  L1 dTLB {r['dtlb_entries']} entries; STLB {r['stlb_entries']} entries "
                  f"(hit +{r['stlb_hit_cycles']:.1f} cycles); page walk +{r['walk_cycles']:.1f} cycles at the largest n")
        elif bench == "prefetch":
            r = prefetch(df)
            print(f"  hidden: sequential {100 * r['hidden'].iloc[0]:.0f}%, descending {100 * r['down_hidden']:.0f}%; "
                  f"strides up to {r['reach_bytes']} B have at least half the latency hidden")
        elif bench == "replacement":
            r = replacement(df, int(meta["ways"]))
            errs = ", ".join(f"{POLICY_NAMES[p]} {v:.2f}" for p, v in r["rms"].items())
            hit, miss = r["fit"][r["best"]]
            print(f"  L1d replacement: {POLICY_NAMES[r['best']]} (RMS error in cycles: {errs}); "
                  f"fitted hit {hit:.1f}, miss {miss:.1f} cycles")
        else:
            print("  no inference for this benchmark")


if __name__ == "__main__":
    main()
