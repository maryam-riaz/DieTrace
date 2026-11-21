"""
plot_latency.py - plot the cache latency curve (and optionally a simulator curve on top).

    python analysis/plot_latency.py results/mybox/cache_latency.csv \
        --sim results/mybox/sim.csv --mark L1=32K --mark L2=1M --out results/mybox/cache_latency.png

--mark draws a dashed line at a known (ground-truth) cache size so you can see how well the knees line up.
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402


def parse_size(text):
    text = text.strip().upper()
    mult = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}
    return int(float(text[:-1]) * mult[text[-1]]) if text[-1] in mult else int(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--sim", help="CSV produced by sim/cache_sim.py")
    ap.add_argument("--mark", action="append", default=[], help="LABEL=SIZE, e.g. L1=32K")
    ap.add_argument("--out", default="cache_latency.png")
    ap.add_argument("--title", default="Pointer-chase latency vs working-set size")
    args = ap.parse_args()

    df = pd.read_csv(args.csv, comment="#")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(df["size_bytes"], df["ns_min"], marker="o", ms=3, label="measured (min of reps)")
    ax.plot(df["size_bytes"], df["ns_median"], ls=":", label="measured (median)")

    if args.sim:
        sim = pd.read_csv(args.sim)
        ax.plot(sim["size_bytes"], sim["ns_sim"], ls="--", label="cache simulator")

    for item in args.mark:
        label, size = item.split("=")
        ax.axvline(parse_size(size), color="gray", ls="--", lw=0.8)
        ax.text(parse_size(size), ax.get_ylim()[1], f" {label}", va="top", fontsize=8, color="gray")

    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("working set (bytes)")
    ax.set_ylabel("ns per dependent load")
    ax.set_title(args.title)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.out, dpi=150)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
