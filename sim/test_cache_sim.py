"""Unit tests for cache_sim.py. Run with:  python -m pytest sim   (or just: python sim/test_cache_sim.py)"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from cache_sim import Cache, avg_latency  # noqa: E402


def test_direct_mapped_conflict():
    # 1 KB, 64 B lines, 1 way => 16 sets. Addresses 0 and 1024 map to the same set and keep evicting each other.
    c = Cache(1024, 64, 1)
    for _ in range(4):
        c.access(0)
        c.access(1024)
    assert c.hits == 0 and c.misses == 8


def test_two_ways_remove_the_conflict():
    c = Cache(2048, 64, 2)          # 16 sets, 2 ways; 0 and 1024 share a set but both fit
    for _ in range(4):
        c.access(0)
        c.access(1024)
    assert c.misses == 2 and c.hits == 6


def test_lru_evicts_least_recently_used():
    c = Cache(2 * 64, 64, 2)        # one set, two ways
    c.access(0)
    c.access(64)
    c.access(0)                     # 0 is now most recent, 64 is LRU
    c.access(128)                   # evicts 64
    assert c.access(0) is True
    assert c.access(64) is False


def test_latency_curve_has_a_step_at_capacity():
    spec = [(8 * 1024, 64, 4, 1.0)]
    inside = avg_latency(spec, 50.0, 4 * 1024, 64)
    outside = avg_latency(spec, 50.0, 32 * 1024, 64)
    assert inside < 1.5             # fits: essentially all hits
    assert outside > 40.0           # 4x too big with LRU + cyclic access: nearly all misses


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
