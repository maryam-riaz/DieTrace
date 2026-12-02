"""
plot_branch_history.py - plot E6: misprediction rate vs the period of a random branch pattern.

    python analysis/plot_branch_history.py results/mybox/branch_history_X.csv --out results/mybox/branch_history.png

Left: cycles per branch (the random pattern as a dashed line). Right: misprediction rate derived as in
analysis/infer.py, with the inferred learned length and the misprediction penalty (E7) in the title.
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from infer import LEARNED, branch_history, read_bench_csv  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default="branch_history.png")
    args = ap.parse_args()

    _, df = read_bench_csv(args.csv)
    r = branch_history(df)
    per = df[df["pattern"] == "periodic"].sort_values("period")
    rnd = float(df.loc[df["pattern"] == "random", "cycles_min"].iloc[0])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2))
    a1.plot(per["period"], per["cycles_min"], marker="o", ms=3, label="periodic pattern")
    a1.axhline(rnd, color="gray", ls="--", lw=0.8, label="random pattern")
    a1.set_ylabel("core cycles per branch")
    a1.set_ylim(bottom=0)
    a1.legend()
    a2.plot(r["rates"].index, 100 * r["rates"], marker="o", ms=3)
    a2.axhline(100 * LEARNED, color="gray", ls=":", lw=0.8)
    a2.axvline(r["learned_period"], color="gray", ls="--", lw=0.8)
    a2.set_ylabel("mispredicted branches (%)")
    for ax in (a1, a2):
        ax.set_xscale("log", base=2)
        ax.set_xlabel("pattern period P (branches)")
        ax.grid(True, which="both", alpha=0.3)
    fig.suptitle(f"E6: learned up to P = {r['learned_period']}; "
                 f"E7: misprediction penalty {r['penalty_cycles']:.1f} cycles")
    fig.tight_layout()
    fig.savefig(args.out, dpi=150)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
