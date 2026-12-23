"""Compare the four archived configurations. Run python3 analysis/compare_platforms.py from the repo root."""
import argparse
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import infer
import report

PAIRS = [("T480", "Mint"), ("V15", "Ubuntu")]
COLORS = ["#28519a", "#bc5025"]


def band(ax, curves, label, color):
    values = pd.concat(curves, axis=1).sort_index()
    ax.fill_between(values.index, values.min(axis=1).values, values.max(axis=1).values,
                    color=color, alpha=.13, linewidth=0)
    ax.plot(values.index, values.median(axis=1), color=color, label=label, linewidth=2)


def platform(folder, axes, label, color):
    runs = report.load_runs(folder)
    for bench in ("cache_latency", "branch_history", "tlb"):
        if any(not m.get("timer", "").startswith("rdtscp") for _, m, _ in runs[bench]):
            raise ValueError(f"{folder.name} has no rdtscp sweeps for {bench}")
    caches = runs["cache_latency"]
    warnings = []
    estimates = report.e2_results(caches, warnings)
    for warning in warnings:
        print(folder.name, warning)
    tlbs = [infer.tlb(d) for _, _, d in runs["tlb"]]
    branches = [infer.branch_history(d) for _, _, d in runs["branch_history"]]
    band(axes[0], [d.set_index("size_bytes").cycles_min for _, _, d in caches], label, color)
    band(axes[1], [t["extra"] for t in tlbs], label, color)
    band(axes[2], [b["rates"] * 100 for b in branches], label, color)
    sizes = [r[2]["size_bytes"] for r in estimates if len(r) == 4 and r[2]["size_bytes"]]
    return {
        "platform": folder.name,
        "e2_runs": len(caches),
        "l3_mib": round(median(sizes) / 2**20, 3) if sizes else None,
        "dram_ns": round(median(r[-1]["ns"] for r in estimates), 2),
        "e5_runs": len(tlbs),
        "page_walk_cycles": round(median(t["walk_cycles"] for t in tlbs), 2),
        "e6_runs": len(branches),
        "learned_period": median(b["learned_period"] for b in branches),
        "penalty_cycles": round(median(b["penalty_cycles"] for b in branches), 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    args = parser.parse_args()
    fig, axes = plt.subplots(3, 2, figsize=(12, 10), sharey="row")
    fig.subplots_adjust(left=.09, right=.975, top=.857, bottom=.095, wspace=.11, hspace=.48)
    fig.text(.09, .95, "CPU Detective   /   Windows and Linux on the same processor",
             fontsize=18, weight="bold", color="#142e44")
    fig.text(.09, .914, "Median across rdtscp sweeps. Shading covers the full range at each point.",
             fontsize=11, color="#435968")
    rows = []
    for i, (machine, linux) in enumerate(PAIRS):
        col = axes[:, i]
        for os_name, color in zip(["Windows", linux], COLORS):
            folder = args.results / f"{machine}-{os_name}".lower()
            rows.append(platform(folder, col, os_name, color))
        for ax in col:
            ax.set_xscale("log", base=2)
            ax.spines[["right", "top"]].set_visible(False)
            ax.grid(axis="y", alpha=.23)
        col[0].set_title(machine, loc="left", weight="bold")
        col[0].legend(loc="upper left", frameon=False)
        col[0].set_yscale("log", base=2)
        col[0].set_xticks([2**k for k in (12, 15, 18, 20, 22, 24, 26)],
                          labels=["4 K", "32 K", "256 K", "1 M", "4 M", "16 M", "64 M"])
        col[0].set_yticks([4, 16, 64, 256], labels=[4, 16, 64, 256])
        col[0].set_xlabel("Working set (KiB / MiB)")
        col[1].set_xlabel("Number of 4 KiB pages")
        col[2].axhline(infer.LEARNED * 100, color="#52606d", linewidth=1, ls=":")
        col[2].set_xlabel("Repeating pattern length (branches)")
    axes[0, 0].set_ylabel("E2   Cycles per load")
    axes[1, 0].set_ylabel("E5   Extra cycles per load")
    axes[2, 0].set_ylabel("E6   Estimated miss rate (%)")
    fig.text(.09, .024, "E5 subtracts a packed-line control. The dotted E6 line marks the 10% learning threshold.",
             color="#435968")
    fig.savefig(args.results / "platforms.png", dpi=160)
    plt.close(fig)
    pd.DataFrame(rows).to_csv(args.results / "platforms.csv", index=False)


if __name__ == "__main__":
    main()
