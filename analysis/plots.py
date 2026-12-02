"""
plots.py - one figure per experiment, used by analysis/report.py.

Every function takes DataFrames read by infer.read_bench_csv (plus inferred / documented values)
and writes one PNG. Cycles per load or per branch (cycles_min) are plotted throughout.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from infer import HIDDEN, LEARNED, POLICY_NAMES  # noqa: E402


def _finish(fig, out):
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def cache_latency(runs, out, marks=(), sim=None):
    """E2: runs = [(label, df)]; marks = [(label, bytes)] documented sizes; sim = (sizes, cycles) or None."""
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for label, df in runs:
        ax.plot(df["size_bytes"], df["cycles_min"], marker="o", ms=2.5, lw=1, label=label)
    if sim is not None:
        ax.plot(sim[0], sim[1], ls="--", color="black", lw=1.2, label="cache simulator (inferred parameters)")
    for label, size in marks:
        ax.axvline(size, color="gray", ls="--", lw=0.8)
        ax.text(size, 0.03, f" {label}", transform=ax.get_xaxis_transform(), fontsize=8, color="gray")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("working set (bytes)")
    ax.set_ylabel("core cycles per dependent load")
    ax.set_title("E2: pointer-chase latency vs working-set size (dashed lines: documented sizes)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")
    _finish(fig, out)


def line_size(df, out, line=None):
    """E3: one panel per method."""
    panels = [("pair", "pair: load base, then base + d (random 1 KB regions)", "d (bytes)", True),
              ("stride", "stride: nodes d bytes apart, in address order", "d (bytes)", True),
              ("split", "split: pointer at offset o in a 512 B slot (in L1)", "o (bytes)", False)]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    for ax, (method, title, xlabel, log_x) in zip(axes, panels):
        d = df[df["method"] == method]
        ax.plot(d["offset_bytes"], d["cycles_min"], marker="o", ms=3)
        if log_x:
            ax.set_xscale("log", base=2)
            ax.set_xticks(d["offset_bytes"])
            ax.set_xticklabels(d["offset_bytes"])
        if line:
            for m in ([line] if log_x else range(line, int(d["offset_bytes"].max()) + 8, line)):
                ax.axvline(m, color="gray", ls="--", lw=0.8)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("core cycles per load")
        ax.set_ylim(bottom=0)
        ax.grid(True, alpha=0.3)
    fig.suptitle("E3: cache line size" + (f" (dashed: documented {line} B)" if line else ""))
    _finish(fig, out)


def associativity(df, out, inferred):
    """E4: cycles per load vs k, one line per stride."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for stride, g in df.groupby("stride_bytes"):
        g = g.sort_values("k")
        ax.plot(g["k"], g["cycles_min"], marker="o", ms=3, label=f"stride {stride} B")
    ax.set_xlabel("k (addresses in the chain)")
    ax.set_ylabel("core cycles per load")
    ax.set_ylim(bottom=0)
    ax.grid(True, alpha=0.3)
    ax.legend()
    ax.set_title(f"E4: L1d associativity: {inferred['ways']} ways, set span {inferred['set_span_bytes']} B")
    _finish(fig, out)


def tlb(df, out, inferred):
    """E5: left, pages and lines (control); right, the difference (translation cost)."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.3))
    for method, label in (("pages", "one load per page"), ("lines", "same lines packed (control)")):
        d = df[df["method"] == method].sort_values("n")
        a1.plot(d["n"], d["cycles_min"], marker="o", ms=3, label=label)
    a1.set_ylabel("core cycles per load")
    a1.legend()
    extra = inferred["extra"]
    a2.plot(extra.index, extra.values, marker="o", ms=3)
    for n in (inferred["dtlb_entries"], inferred["stlb_entries"]):
        if n:
            a2.axvline(n, color="gray", ls="--", lw=0.8)
    a2.set_ylabel("extra cycles per load (pages - lines)")
    for ax in (a1, a2):
        ax.set_xscale("log", base=2)
        ax.set_xlabel("n (pages, or lines for the control)")
        ax.grid(True, which="both", alpha=0.3)
    fig.suptitle(f"E5: L1 dTLB {inferred['dtlb_entries']} entries, STLB about {inferred['stlb_entries']} entries "
                 f"(hit +{inferred['stlb_hit_cycles']:.1f} cycles), page walk +{inferred['walk_cycles']:.0f} cycles")
    _finish(fig, out)


def branch_history(df, out, inferred):
    """E6/E7: left, cycles per branch; right, misprediction rate."""
    per = df[df["pattern"] == "periodic"].sort_values("period")
    rnd = float(df.loc[df["pattern"] == "random", "cycles_min"].iloc[0])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2))
    a1.plot(per["period"], per["cycles_min"], marker="o", ms=3, label="periodic pattern")
    a1.axhline(rnd, color="gray", ls="--", lw=0.8, label="random pattern")
    a1.set_ylabel("core cycles per branch")
    a1.set_ylim(bottom=0)
    a1.legend()
    rates = inferred["rates"]
    a2.plot(rates.index, 100 * rates, marker="o", ms=3)
    a2.axhline(100 * LEARNED, color="gray", ls=":", lw=0.8)
    a2.axvline(inferred["learned_period"], color="gray", ls="--", lw=0.8)
    a2.set_ylabel("mispredicted branches (%)")
    for ax in (a1, a2):
        ax.set_xscale("log", base=2)
        ax.set_xlabel("pattern period P (branches)")
        ax.grid(True, which="both", alpha=0.3)
    fig.suptitle(f"E6: learned up to P = {inferred['learned_period']}; "
                 f"E7: misprediction penalty {inferred['penalty_cycles']:.1f} cycles")
    _finish(fig, out)


def prefetch(df, out, inferred):
    """E8: left, cycles per load for each ascending stride (descending and random as lines);
    right, the share of the random-access latency the prefetchers hide."""
    asc = df[df["pattern"] == "stride"].sort_values("stride_bytes")
    down = float(df.loc[df["pattern"] == "down", "cycles_min"].iloc[0])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2))
    a1.plot(asc["stride_bytes"], asc["cycles_min"], marker="o", ms=4, label="ascending, stride d")
    a1.axhline(down, color="tab:green", ls=":", lw=1, label="descending, 64 B")
    a1.axhline(inferred["random_cycles"], color="gray", ls="--", lw=0.8, label="random order")
    a1.set_ylabel("core cycles per load")
    a1.set_ylim(bottom=0)
    a1.legend()
    a2.plot(inferred["hidden"].index, 100 * inferred["hidden"], marker="o", ms=4)
    a2.axhline(100 * HIDDEN, color="gray", ls=":", lw=0.8)
    a2.axvline(4096, color="gray", ls="--", lw=0.8)
    a2.text(4096, 0.95, " 4 KB page", transform=a2.get_xaxis_transform(), fontsize=8, color="gray")
    a2.set_ylabel("latency hidden by prefetchers (%)")
    a2.set_ylim(0, 100)
    for ax in (a1, a2):
        ax.set_xscale("log", base=2)
        ax.set_xlabel("stride d (bytes)")
        ax.grid(True, which="both", alpha=0.3)
    fig.suptitle(f"E8: prefetchers hide {100 * inferred['hidden'].iloc[0]:.0f}% of the latency for sequential access; "
                 f"at least half up to {inferred['reach_bytes']} B strides")
    _finish(fig, out)


def replacement(df, out, inferred):
    """E9: measured cycles vs the miss rate each policy predicts, one panel per policy, with the fitted line."""
    policies = list(inferred["rms"])
    fig, axes = plt.subplots(1, len(policies), figsize=(4.4 * len(policies), 4.2), sharey=True)
    y = inferred["measured"]
    for ax, p in zip(axes, policies):
        m = inferred["predicted"][p]
        for kind in dict.fromkeys(df["kind"]):
            idx = [i for i, k in enumerate(df["kind"]) if k == kind]
            ax.scatter([m[i] for i in idx], [y[i] for i in idx], s=14, label=kind)
        hit, miss = inferred["fit"][p]
        ax.plot([0, 1], [hit, miss], color="black", lw=0.8)
        best = " (best)" if p == inferred["best"] else ""
        ax.set_title(f"{POLICY_NAMES[p]}{best}: RMS error {inferred['rms'][p]:.2f} cycles", fontsize=9)
        ax.set_xlabel("predicted miss rate")
        ax.set_xlim(-0.05, 1.05)
        ax.grid(True, alpha=0.3)
    axes[0].set_ylabel("measured core cycles per load")
    axes[0].legend(fontsize=8)
    fig.suptitle("E9: L1d replacement policy. Each dot is one access sequence in one L1 set.")
    _finish(fig, out)
