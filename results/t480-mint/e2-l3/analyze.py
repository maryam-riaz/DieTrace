"""Compare local L3 transition markers, independent of full-sweep cache inference."""
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parents[2] / "analysis"))
import infer  # noqa: E402

MIB = 2**20


def crossing(df, target, column="cycles_min"):
    df = df.reset_index(drop=True)
    size = infer._crossing(df.size_bytes, df[column], 0, len(df) - 1, target)
    if size is None:
        raise ValueError("No upward crossing in this window")
    return size / MIB


def markers(df):
    # End bands are fixed before analysis. The upper band is not a full DRAM plateau.
    size = df.size_bytes / MIB
    low = df.loc[size.between(1, 1.5)]
    high = df.loc[size.between(12, 16)]
    lo, hi = low.cycles_min.median(), high.cycles_min.median()
    geometric = math.sqrt(lo * hi)
    result = dict(low_cycles=lo, high_cycles=hi, geometric_mib=crossing(df, geometric),
                  arithmetic_mib=crossing(df, (lo + hi) / 2),
                  coarse_mib=crossing(df.iloc[::3], geometric))
    for column in ("ns_min", "ns_median"):
        target = math.sqrt(low[column].median() * high[column].median())
        result[column + "_mib"] = crossing(df, target, column)
    return result


def main():
    paths = sorted(BASE.glob("l3_*.csv"))
    if len(paths) != 3:
        raise ValueError("Expected three completed paired sweeps")
    rows = []
    curves = {4: [], 2048: []}
    for path in paths:
        meta, data = infer.read_bench_csv(path)
        if meta["pin_ok"] != "1" or meta["pinned_cpu"] != "1" or len(data) != 98:
            raise ValueError(f"Invalid sweep in {path}")
        if data.isna().any().any() or (data.ns_min > data.ns_median).any():
            raise ValueError(f"Invalid timing in {path}")
        for page, runs in curves.items():
            df = data[data.page_kib == page].reset_index(drop=True)
            if (list(df.point) != list(range(49)) or not df.size_bytes.is_monotonic_increasing
                    or df.size_bytes.iloc[0] != MIB or df.size_bytes.iloc[-1] != 16 * MIB):
                raise ValueError(f"Invalid size grid in {path}")
            rows.append(dict(file=path.name, page_kib=page, **markers(df)))
            runs.append(df.set_index("size_bytes").cycles_min)
        if not curves[4][-1].index.equals(curves[2048][-1].index):
            raise ValueError("Mismatched page-size grids")
    table = pd.DataFrame(rows)
    table.to_csv(BASE / "markers.csv", index=False, float_format="%.4f")
    print(table.to_string(index=False))
    print("Medians by page size")
    print(table.groupby("page_kib").median(numeric_only=True))
    print("Largest absolute shift from decimation (MiB):",
          abs(table.geometric_mib - table.coarse_mib).max())
    fig, (ax, paired) = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [1.65, 1]})
    fig.subplots_adjust(left=.08, right=.98, bottom=.20, top=.75, wspace=.26)
    fig.text(.08, .9, "T480 Mint   /   The L3 transition under two page sizes",
             fontsize=17, weight="bold", color="#142e44")
    fig.text(.08, .825, "Three paired sweeps on CPU 1. Lines show medians and shading spans the three runs.",
             fontsize=11, color="#435968")
    for a in (ax, paired):
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", alpha=.22)
        a.set_axisbelow(True)
    for page, color, label in [(4, "#28519a", "4 KiB pages"), (2048, "#bc5025", "2 MiB pages")]:
        values = pd.concat(curves[page], axis=1)
        x = values.index / MIB
        ax.plot(x, values.median(axis=1), color=color, label=label, linewidth=2)
        ax.fill_between(x, values.min(axis=1).values, values.max(axis=1).values, color=color, alpha=.16)
    ax.axvline(6, ls=":", color="#52606d", label="Documented 6 MiB")
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 2, 4, 6, 8, 12, 16], labels=[1, 2, 4, 6, 8, 12, 16])
    ax.set(xlabel="Working set (MiB)", ylabel="Cycles per dependent load")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    delta = pd.concat([a - b for a, b in zip(curves[4], curves[2048])], axis=1)
    paired.axhline(0, color="#52606d", ls=":")
    paired.plot(x, delta.median(axis=1), color="#086961", linewidth=2)
    paired.fill_between(x, delta.min(axis=1).values, delta.max(axis=1).values, color="#086961", alpha=.16)
    paired.set_xscale("log", base=2)
    paired.set_xticks([1, 2, 4, 6, 8, 16], labels=[1, 2, 4, 6, 8, 16])
    paired.set(xlabel="Working set (MiB)", ylabel="4 KiB minus 2 MiB (cycles per load)")
    fig.text(.08, .045, "Positive differences indicate slower loads on ordinary pages. The dotted vertical line is a reference only.",
             fontsize=10, color="#435968")
    fig.savefig(BASE / "transition.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
