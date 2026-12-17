"""Regenerate the E7 dot plot from individual archived timing files."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "analysis"))
import infer  # noqa: E402

fig, ax = plt.subplots(figsize=(9, 2.35))
folders = ["t480-windows", "t480-mint", "v15-windows", "v15-ubuntu"]
for y, folder in enumerate(folders):
    for file in sorted((here.parent / "results" / folder).glob("branch_history_*.csv")):
        meta, frame = infer.read_bench_csv(file)
        value = infer.branch_history(frame)["penalty_cycles"]
        wall = meta["timer"] == "wall_clock"
        ax.scatter(value, y, s=65 if wall else 35, marker="D" if wall else "o",
                   facecolors="none" if wall else "#28519a",
                   edgecolors="#bc5025" if wall else "#28519a", linewidths=1.3,
                   label="Wall clock" if wall else "TSC", zorder=3 if wall else 2)
ax.set_yticks(range(4), ["T480 Windows", "T480 Mint", "V15 Windows", "V15 Ubuntu"])
ax.set_ylim(3.48, -.48)
ax.set_xlabel("Estimated cycles per misprediction")
ax.set_xlim(18.7, 27.3)
ax.grid(axis="x", alpha=.2)
ax.spines[["top", "right", "left"]].set_visible(False)
handles, labels = ax.get_legend_handles_labels()
legend = dict(zip(labels, handles))
ax.legend(legend.values(), legend.keys(), loc="center", frameon=False)
fig.tight_layout()
(here / "figures").mkdir(exist_ok=True)
fig.savefig(here / "figures/penalties.pdf", metadata={"CreationDate": None})
