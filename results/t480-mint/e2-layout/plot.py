"""Recreate the E2 diagnostic figure from the four Mint sweeps and two layout controls."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

folder = Path(__file__).resolve().parent
fig, (sweeps, controls) = plt.subplots(1, 2, figsize=(12, 5.2))
fig.subplots_adjust(left=.075, right=.975, top=.77, bottom=.2, wspace=.25)
fig.text(.075, .91, "Why a single Mint sweep can suggest an extra cache", fontsize=18, weight="bold", color="#142e44")
fig.text(.075, .845, "ThinkPad T480   /   Pointer chase on CPU 1   /   17 Dec 2026", fontsize=11, color="#455f74")
for ax in (sweeps, controls):
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.grid(axis="y", color="#dfe7eb")
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
    ax.set_xlabel("Working set (KiB)", labelpad=10)

sweeps.set_title("A   Original Mint measurements", loc="left", weight="bold", pad=10)
sweeps.set_xscale("log", base=2)
colors = ["#bd5422", "#14796b", "#3051a0", "#6d627c"]
for time, color in zip(["1859", "1904", "1909", "1913"], colors):
    df = pd.read_csv(folder.parent / f"cache_latency_20261217_{time}.csv", comment="#")
    wall = time == "1913"
    label = f"{time[:2]}:{time[2:]}" + (" wall" if wall else "")
    sweeps.plot(df.size_bytes / 1024, df.cycles_min, ".--" if wall else ".-", color=color, label=label, lw=1.65)
ticks = [32, 64, 128, 256, 512, 1024, 2048]
sweeps.set_xticks(ticks, labels=ticks)
sweeps.set(xlim=(32, 2048), ylim=(0, 51), ylabel="Cycles per load")
sweeps.axvspan(76, 256, color="#f7e6b6", alpha=.52)
sweeps.text(81, 30, "Variable rise", fontsize=10, color="#814611")
sweeps.legend(frameon=False, loc="upper left", ncol=2, fontsize=9)

controls.set_title("B   Layout controls at fixed chain lengths", loc="left", weight="bold", pad=10)
regions = pd.read_csv(folder / "regions_20261217_1935.csv")
layout = pd.read_csv(folder / "layout_20261217_1935.csv")
for df, color, label in [(regions[regions.pool == 0], colors[0], "Ordinary 4 KiB pages"),
                         (layout[layout.layout == "balanced"], colors[1], "Huge page, balanced offsets"),
                         (layout[layout.layout == "even"], colors[2], "Same huge page, even offsets")]:
    g = df.groupby("kib").ns_min
    controls.plot(g.median().index, g.median(), "o-", label=label, color=color, lw=2)
    controls.fill_between(g.min().index, g.min().values, g.max().values, color=color, alpha=.14)
controls.set(xticks=[64, 128, 192], xlim=(55, 201), ylim=(2.8, 9.4), ylabel="Nanoseconds per load")
controls.legend(frameon=False, loc="upper left", fontsize=9)
fig.text(.075, .045, "A   Shading marks the early rise.      B   Lines show medians of seven-repeat minima. "
         "Shading spans the observations.", fontsize=10, color="#455f74")
fig.savefig(folder / "diagnostic.png", dpi=160)
