"""Unit tests for infer.py on synthetic curves. Run with:  python -m pytest analysis"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from infer import (associativity, branch_history, cache_consensus, cache_levels, line_size,  # noqa: E402
                   miss_rate, prefetch, replacement, tlb)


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


def test_transient_step_is_skipped_before_recomputing_crossings():
    caps = [(32768, 4), (262144, 12), (4194304, 42)]
    clean = e2_curve(caps, 280)
    noisy = e2_curve([caps[0], (98304, 12), (262144, 18), caps[2]], 280)
    original = cache_levels(noisy)
    assert len(original) == 5
    assert cache_consensus(noisy, [clean]) == (original, [])
    levels, rejected = cache_consensus(noisy, [clean, e2_curve(caps, 280, per_doubling=8)])
    assert [(p.cycles, votes) for p, votes in rejected] == [(18, 0)]
    assert [level["cycles"] for level in levels] == [4, 12, 42, 280]
    assert 262144 <= levels[1]["size_bytes"] <= 262144 * 2 ** 0.25
    assert levels[2:] == cache_levels(clean)[2:]
    assert cache_levels(noisy) == original


def test_real_fourth_level_survives_a_strict_majority_of_peers():
    caps = [(32768, 4), (262144, 12), (2097152, 32), (8388608, 75)]
    curve = e2_curve(caps, 300)
    other = e2_curve(caps[:-1], 300)
    levels, rejected = cache_consensus(curve, [other, curve.copy(), curve.copy()])
    assert not rejected
    assert levels == cache_levels(curve)
    assert levels[3]["level"] == "L4"


def test_equal_latencies_at_disjoint_sizes_do_not_match():
    curve = e2_curve([(32768, 4), (262144, 12)], 200)
    shifted = curve.copy()
    shifted["size_bytes"] *= 32
    levels, rejected = cache_consensus(curve, [shifted, shifted.copy()])
    assert [p.cycles for p, _ in rejected] == [4, 12]
    assert levels == [cache_levels(curve)[-1]]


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


def test_prefetch_hidden_share_and_reach():
    rows = [{"pattern": "stride", "stride_bytes": s, "cycles_min": c}
            for s, c in ((64, 20.0), (128, 60.0), (256, 100.0), (512, 160.0), (1024, 250.0))]
    rows += [{"pattern": "down", "stride_bytes": 64, "cycles_min": 25.0},
             {"pattern": "random", "stride_bytes": 0, "cycles_min": 400.0}]
    r = prefetch(pd.DataFrame(rows))
    assert r["hidden"][64] == 0.95
    assert r["down_hidden"] == 1 - 25.0 / 400.0
    assert r["reach_bytes"] == 512                 # 160/400 = 40 % left, 60 % hidden; 1024 B: 37.5 % hidden


def test_replacement_picks_the_policy_that_generated_the_data():
    seqs = [list(range(n)) for n in range(1, 13)]
    for t in (1, 2, 3, 4, 6):
        seq = []
        for r in range(2):
            seq += list(range(8)) + list(range(t)) + [8 + r]
        seqs.append(seq)
    for policy in ("lru", "plru"):
        rows = [{"sequence": " ".join(map(str, s)), "cycles_min": 4.0 + 8.0 * miss_rate(s, 8, policy)} for s in seqs]
        r = replacement(pd.DataFrame(rows), 8)
        assert r["best"] == policy
        hit, miss = r["fit"][policy]
        assert abs(hit - 4.0) < 1e-6 and abs(miss - 12.0) < 1e-6
