"""
cache_sim.py - small set-associative cache simulator used to VALIDATE what the microbenchmarks infer.

Idea: take the cache parameters that CPU Detective inferred (size, line size, ways), replay the same
pointer-chase access pattern in this simulator, and check that the predicted latency curve has its
steps in the same places as the measured curve. If it does, the inferred parameters explain the data.

Usage examples
    python sim/cache_sim.py --level 32768,64,8,1.2 --level 1048576,64,16,4 --level 33554432,64,16,15 \
                            --mem-ns 80 --max-kb 65536 --out results/sim_example.csv

    --level SIZE_BYTES,LINE_BYTES,WAYS,HIT_NS     (repeat for L1, L2, L3 ...; closest level first)

Model (deliberately simple, state this in the report):
  * every level uses true LRU replacement
  * on a miss the line is installed in every level it missed in (no write traffic, loads only)
  * latency of an access = HIT_NS of the first level that hits, or mem-ns if all levels miss
  * physical addressing, page colouring, prefetchers and out-of-order overlap are NOT modelled
"""
import argparse
import csv
import random
import sys


class Cache:
    """One set-associative cache level with LRU replacement."""

    def __init__(self, size, line, ways, hit_ns=0.0):
        if size % (line * ways) != 0:
            raise ValueError("size must be a multiple of line*ways")
        self.size, self.line, self.ways, self.hit_ns = size, line, ways, hit_ns
        self.num_sets = size // (line * ways)
        # each set is a list of tags ordered most-recently-used first
        self.sets = [[] for _ in range(self.num_sets)]
        self.hits = 0
        self.misses = 0

    def access(self, addr):
        """Return True on hit. Installs the line on a miss (evicting the LRU line if the set is full)."""
        block = addr // self.line
        s = self.sets[block % self.num_sets]
        tag = block // self.num_sets
        if tag in s:
            s.remove(tag)
            s.insert(0, tag)
            self.hits += 1
            return True
        s.insert(0, tag)
        if len(s) > self.ways:
            s.pop()
        self.misses += 1
        return False

    def reset_stats(self):
        self.hits = self.misses = 0


class Hierarchy:
    """A chain of cache levels in front of main memory."""

    def __init__(self, levels, mem_ns):
        self.levels = levels
        self.mem_ns = mem_ns

    def access(self, addr):
        """Return the latency in ns of one load."""
        for lvl in self.levels:
            if lvl.access(addr):          # hit here: stop; closer levels already installed the line on their miss
                return lvl.hit_ns
        return self.mem_ns                # missed everywhere (every level installed the line on its miss)


def pointer_chase_addresses(num_nodes, stride, seed=1):
    """Addresses visited by one pass over a random single-cycle chain of `num_nodes` nodes."""
    rnd = random.Random(seed)
    order = list(range(num_nodes))
    rnd.shuffle(order)
    return [n * stride for n in order]


def avg_latency(levels_spec, mem_ns, size_bytes, stride, passes=3):
    """Average ns per load for a pointer chase over `size_bytes`; the first pass is warm-up only."""
    levels = [Cache(*spec) for spec in levels_spec]
    h = Hierarchy(levels, mem_ns)
    nodes = max(2, size_bytes // stride)
    addrs = pointer_chase_addresses(nodes, stride)
    for a in addrs:                      # warm-up pass
        h.access(a)
    total, count = 0.0, 0
    for _ in range(passes):
        for a in addrs:
            total += h.access(a)
            count += 1
    return total / count


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--level", action="append", required=True,
                    help="SIZE_BYTES,LINE_BYTES,WAYS,HIT_NS (repeat per level)")
    ap.add_argument("--mem-ns", type=float, default=80.0)
    ap.add_argument("--stride", type=int, default=64)
    ap.add_argument("--min-kb", type=float, default=4)
    ap.add_argument("--max-kb", type=float, default=16384)
    ap.add_argument("--per-doubling", type=int, default=4)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    spec = []
    for item in args.level:
        size, line, ways, hit = item.split(",")
        spec.append((int(size), int(line), int(ways), float(hit)))

    out = open(args.out, "w", newline="") if args.out else sys.stdout
    w = csv.writer(out)
    w.writerow(["size_bytes", "ns_sim"])
    kb = args.min_kb
    step = 2 ** (1.0 / args.per_doubling)
    while kb <= args.max_kb * 1.0001:
        size = int(kb * 1024) // args.stride * args.stride
        w.writerow([size, f"{avg_latency(spec, args.mem_ns, size, args.stride):.4f}"])
        kb *= step
    if args.out:
        out.close()


if __name__ == "__main__":
    main()
