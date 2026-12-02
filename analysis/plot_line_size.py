"""
plot_line_size.py - plot the E3 line-size results: one panel per method (pair, stride, split).

    python analysis/plot_line_size.py results/mybox/line_size_X.csv --line 64 --out results/mybox/line_size.png

--line draws a dashed line at the documented line size. Cycles per load (cycles_min) on every panel.
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

PANELS = [
    ("pair", "pair: load base, then base + d (random 1 KB regions)", "d (bytes)", True),
    ("stride", "stride: nodes d bytes apart, in address order", "d (bytes)", True),
    ("split", "split: pointer at offset o in a 512 B slot (in L1)", "o (bytes)", False),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--line", type=int, help="documented line size in bytes")
    ap.add_argument("--out", default="line_size.png")
    args = ap.parse_args()

    df = pd.read_csv(args.csv, comment="#")
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    for ax, (method, title, xlabel, log_x) in zip(axes, PANELS):
        d = df[df["method"] == method]
        ax.plot(d["offset_bytes"], d["cycles_min"], marker="o", ms=3)
        if log_x:
            ax.set_xscale("log", base=2)
            ax.set_xticks(d["offset_bytes"])
            ax.set_xticklabels(d["offset_bytes"])
        if args.line:
            marks = [args.line] if log_x else range(args.line, int(d["offset_bytes"].max()) + 8, args.line)
            for m in marks:
                ax.axvline(m, color="gray", ls="--", lw=0.8)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("core cycles per load")
        ax.set_ylim(bottom=0)
        ax.grid(True, alpha=0.3)
    fig.suptitle("E3: cache line size" + (f" (dashed: documented {args.line} B)" if args.line else ""))
    fig.tight_layout()
    fig.savefig(args.out, dpi=150)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
