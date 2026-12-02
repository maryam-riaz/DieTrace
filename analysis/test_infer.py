"""Unit tests for infer.py on synthetic curves. Run with:  python -m pytest analysis"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from infer import associativity, branch_history, cache_levels, line_size, tlb  # noqa: E402


def e2_curve(levels, mem, per_doubling=4, lo_kb=4, hi_kb=65536):
    """Ideal step curve: latency of the smallest level that holds the working set."""
    rows, kb = [], float(lo_kb)
    while kb <= hi_kb * 1.0001:
        size = int(kb * 1024)
        cyc = next((c for cap, c in levels if size <= cap), mem)
        rows.append({"size_bytes": size, "cycles_min": cyc, "ns_min": cyc / 3.0})
        kb *= 2 ** (1 / per_doubling)
    return pd.DataFrame(rows)


def test_three_levels_found_within_one_sweep_step():
    caps = [(32 * 1024, 4.0), (256 * 1024, 12.0), (6 * 1024 * 1024, 42.0)]
    got = cache_levels(e2_curve(caps, 300.0))
    assert [e["level"] for e in got] == ["L1", "L2", "L3", "memory"]
    for (cap, cyc), e in zip(caps, got):
        assert cap <= e["size_bytes"] <= cap * 2 ** 0.25      # step lies between the last point inside and the next
        assert e["cycles"] == cyc
    assert got[-1]["cycles"] == 300.0


def test_noise_within_flat_tolerance_does_not_add_levels():
    df = e2_curve([(32 * 1024, 4.0), (256 * 1024, 12.0)], 200.0)
    df["cycles_min"] = df["cycles_min"] * [1.03 if i % 2 else 0.98 for i in range(len(df))]
    assert len(cache_levels(df)) == 3


def test_line_size_from_split_spikes_and_pair_step():
    rows = [{"method": "split", "offset_bytes": o, "cycles_min": 11.0 if o % 64 == 60 else 4.0} for o in range(0, 256, 4)]
    rows += [{"method": "pair", "offset_bytes": d, "cycles_min": 160.0 if d < 128 else 280.0} for d in (8, 16, 32, 64, 128, 256)]
    r = line_size(pd.DataFrame(rows))
    assert r["line_bytes"] == 64
    assert r["boundaries"] == [60, 124, 188, 252]
    assert r["pair_step_bytes"] == 128


def test_branch_history_learned_length_and_penalty():
    periods = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048]
    rows = [{"pattern": "periodic", "period": p, "cycles_min": 4.0 if p <= 512 else 14.0} for p in periods]
    rows.append({"pattern": "random", "period": 0, "cycles_min": 14.0})
    r = branch_history(pd.DataFrame(rows))
    assert r["baseline_cycles"] == 4.0
    assert r["penalty_cycles"] == 20.0
    assert r["learned_period"] == 512


def test_associativity_ways_and_set_span():
    rows = []
    for stride, fit in ((1024, 32), (2048, 16), (4096, 8), (8192, 8)):
        rows += [{"stride_bytes": stride, "k": k, "cycles_min": 4.0 if k <= fit else 12.0} for k in range(1, 41)]
    r = associativity(pd.DataFrame(rows))
    assert r["ways"] == 8
    assert r["set_span_bytes"] == 4096
    assert r["fits"][1024] == 32


def test_tlb_entries_and_costs():
    ns = [8, 16, 32, 64, 76, 128, 256, 512, 1024, 1448, 1722, 4096]
    extra = {n: 0.0 if n <= 64 else (9.0 if n <= 1448 else 40.0) for n in ns}
    rows = [{"method": "lines", "n": n, "cycles_min": 4.0} for n in ns]
    rows += [{"method": "pages", "n": n, "cycles_min": 4.0 + extra[n]} for n in ns]
    r = tlb(pd.DataFrame(rows))
    assert r["dtlb_entries"] == 64
    assert r["stlb_entries"] == 1448
    assert r["stlb_hit_cycles"] == 9.0
    assert r["walk_cycles"] == 40.0
