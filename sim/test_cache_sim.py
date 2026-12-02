"""Unit tests for cache_sim.py. Run with:  python -m pytest sim"""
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


def test_tree_plru_victim_follows_the_tree():
    # 4 ways, one set. Fill A B C D (ways 0..3); touching A then C points the tree at B's half... victim is B.
    c = Cache(4 * 64, 64, 4, policy="plru")
    for a in (0, 1, 2, 3):
        c.access(a * 64)
    c.access(0)          # A in way 0: root now points right, left node points at way 1
    c.access(2 * 64)     # C in way 2: root now points left -> victim is way 1 (B)
    c.access(4 * 64)     # E evicts B
    assert c.access(1 * 64) is False
    assert c.access(0) is True


def test_policies_agree_while_the_set_is_not_full():
    for policy in ("lru", "plru", "random"):
        c = Cache(8 * 64, 64, 8, policy=policy)
        for _ in range(3):
            for a in range(8):
                c.access(a * 64)
        assert c.misses == 8 and c.hits == 16


def test_random_keeps_some_lines_of_a_too_large_cycle():
    lru = Cache(8 * 64, 64, 8, policy="lru")
    rnd = Cache(8 * 64, 64, 8, policy="random")
    for _ in range(50):
        for a in range(9):
            lru.access(a * 64)
            rnd.access(a * 64)
    assert lru.hits == 0          # LRU misses every access of a 9-line cycle in 8 ways
    assert rnd.hits > 0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
