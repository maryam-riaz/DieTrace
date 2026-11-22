"""
compare_runs.py - overlay several cache-latency runs (different OSes, machines or settings) on one figure.

    python analysis/compare_runs.py --run Windows=results/thinkpad-windows/cache_latency_X.csv \
                                    --run Ubuntu=results/thinkpad-ubuntu/cache_latency_Y.csv \
                                    --mark L1=32K --mark L2=256K --mark L3=4M --out results/compare_os.png

Left panel: ns per load. Right panel: core cycles per load (cycles_min column), which is the fair way to
compare runs whose core clock differed. The CSV 'cycles_min' column is used as written by the benchmark.
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

COLORS = ["#1f77b4", "#d95f02", "#1b9e77", "#7570b3"]


def parse_size(text):
    text = text.strip().upper()
    mult = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}
    return int(float(text[:-1]) * mult[text[-1]]) if text[-1] in mult else int(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", required=True, help="LABEL=path/to/csv (repeat)")
    ap.add_argument("--mark", action="append", default=[], help="LABEL=SIZE, e.g. L1=32K")
    ap.add_argument("--title", default="Pointer-chase latency vs working-set size")
    ap.add_argument("--out", default="compare.png")
    args = ap.parse_args()

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharex=True)
    for i, item in enumerate(args.run):
        label, path = item.split("=", 1)
        df = pd.read_csv(path, comment="#")
        c = COLORS[i % len(COLORS)]
        axes[0].plot(df["size_bytes"], df["ns_min"], marker="o", ms=3, color=c, label=label)
        axes[1].plot(df["size_bytes"], df["cycles_min"], marker="o", ms=3, color=c, label=label)

    for ax, ylabel in zip(axes, ["ns per dependent load", "core cycles per dependent load"]):
        for item in args.mark:
            name, size = item.split("=")
            ax.axvline(parse_size(size), color="gray", ls="--", lw=0.8)
            ax.text(parse_size(size), 0.02, f" {name}", transform=ax.get_xaxis_transform(), fontsize=8, color="gray", va="bottom")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xlabel("working set (bytes)")
        ax.set_ylabel(ylabel)
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
    fig.suptitle(args.title)
    fig.tight_layout()
    fig.savefig(args.out, dpi=150)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
