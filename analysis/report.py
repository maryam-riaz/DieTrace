"""
report.py - one command per results folder: plots plus a table of inferred vs documented values.

    python analysis/report.py results/t480-windows

Reads every CSV in the folder (the first line names the benchmark) and infers each experiment's
parameters (analysis/infer.py) from every rdtscp run: the table shows the median over runs and the
range. The documented values come from the ground-truth table in machines/<machine>.md, where
<machine> is the folder name up to the last '-' (t480-windows -> t480). The cache simulator is run
with the inferred parameters (sizes, latencies and line size measured; L1 ways from E4; L2 and L3
ways documented, as E4 can only measure L1) and drawn over the measured E2 curves.
Writes results/<folder>/report/report.md and one PNG per experiment. Pure function of the CSVs and
the machine file, so anyone can regenerate it.
"""
import argparse
import glob
import math
import os
import re
import statistics
import sys

import infer
import plots

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sim"))
from cache_sim import avg_latency  # noqa: E402

STEP = 2 ** 0.25   # one E2 sweep step (4 points per doubling): the capacity tolerance in section 10 of the course report


def documented(machine_md):
    """Ground-truth rows of machines/<machine>.md: {'L1d': {'bytes', 'line', 'ways'}, 'L1 dTLB': {'entries', 'ways'}, ...}."""
    units = {"B": 1, "KB": 1024, "MB": 1024 ** 2}
    out = {}
    if not os.path.exists(machine_md):
        return out
    for line in open(machine_md, encoding="utf-8"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not re.match(r"L1d|L2|L3|L1 dTLB|STLB", cells[0]):
            continue
        key = re.match(r"L1d|L2|L3|L1 dTLB|STLB", cells[0]).group(0)
        row = {"ways": int(cells[3]) if cells[3].isdigit() else None}
        m = re.match(r"([\d.]+)\s*(B|KB|MB)\b", cells[1])
        if m:
            row["bytes"] = int(float(m.group(1)) * units[m.group(2)])
        m = re.match(r"(\d+)\s*entries", cells[1])
        if m:
            row["entries"] = int(m.group(1))
        m = re.match(r"(\d+)\s*B", cells[2])
        if m:
            row["line"] = int(m.group(1))
        out[key] = row
    return out


def cpu_name(machine_md):
    if os.path.exists(machine_md):
        for line in open(machine_md, encoding="utf-8"):
            if line.startswith("| CPU model string |"):
                return line.split("|")[2].strip()
    return "unknown CPU (no machine file)"


def load_runs(folder):
    """{bench: [(file name, meta, df)]} for the rdtscp runs (all runs when a bench has none)."""
    runs = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        meta, df = infer.read_bench_csv(path)
        runs.setdefault(meta.get("bench"), []).append((os.path.basename(path), meta, df))
    for bench, lst in runs.items():
        tsc = [r for r in lst if r[1].get("timer", "").startswith("rdtscp")]
        runs[bench] = tsc or lst
    return runs


def spread(values, fmt):
    """'median (min to max, n runs)' or just the value for one run."""
    vals = [v for v in values if v is not None]
    if not vals:
        return "-"
    med = statistics.median(vals)
    if len(vals) == 1:
        return fmt(med)
    if fmt(min(vals)) == fmt(max(vals)):
        return f"{fmt(med)} ({len(vals)} runs, all the same)"
    return f"{fmt(med)} ({fmt(min(vals))} to {fmt(max(vals))}, {len(vals)} runs)"


def size_str(b):
    if b is None:
        return "-"
    return f"{b / 1048576:.1f} MB" if b >= 1048576 else f"{b / 1024:.0f} KB"


def mark(ok):
    return "yes" if ok else "**no**"


def e2_results(runs, warnings):
    """Match repeated E2 sweeps before pooling estimates by cache level."""
    frames = [df for _, _, df in runs]
    results = []
    tied = False
    intact = False
    for i, (filename, _, df) in enumerate(runs):
        levels, rejected = infer.cache_consensus(df, frames[:i] + frames[i + 1:])
        intact |= not rejected
        for p, votes in rejected:
            warnings.append(f"In `{filename}`, the {p.cycles:.1f}-cycle plateau from "
                            f"{size_str(p.low_bytes)} to {size_str(p.high_bytes)} was "
                            f"supported by {votes} of {len(runs) - 1} other runs. "
                            "The plot retains these points but the detector skips this plateau.")
            tied |= 2 * votes == len(runs) - 1
        # Even when no flat region was detected the largest measured point is available.
        results.append(levels or [{"cycles": df["cycles_min"].iloc[-1], "ns": df["ns_min"].iloc[-1]}])
    # Equal counts alone are insufficient: voting can erase the same real level
    # from every sweep when its latency varies. Require one intact reference.
    if not intact:
        warnings.append("Every run lost a plateau during voting. A real level may have been removed "
                        "from every sweep, so cache estimates and simulation are omitted.")
    elif tied or len({len(r) for r in results}) > 1:
        warnings.append("The runs disagree on cache levels. Cache estimates and simulation are omitted "
                        "to avoid combining different levels.")
    else:
        return results
    return [r[-1:] for r in results]


def simulate(levels, line, ways, mem_cycles, max_bytes):
    """Simulated cycles per load over the E2 size range; levels = [(size, cycles)], ways per level."""
    spec = []
    for (size, cyc), w in zip(levels, ways):
        unit = line * w
        spec.append((max(1, round(size / unit)) * unit, line, w, cyc))
    sizes, cycles, kb = [], [], 4.0
    while kb * 1024 <= max_bytes * 1.0001:
        s = int(kb * 1024) // line * line
        sizes.append(s)
        cycles.append(avg_latency(spec, mem_cycles, s, line, passes=1))
        kb *= STEP
    return sizes, cycles, spec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="results/<machine>-<os>")
    args = ap.parse_args()

    folder = os.path.normpath(args.folder)
    name = os.path.basename(folder)
    machine = name.rsplit("-", 1)[0]
    machine_md = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(folder))), "machines", f"{machine}.md")
    doc = documented(machine_md)
    runs = load_runs(folder)
    out_dir = os.path.join(folder, "report")
    os.makedirs(out_dir, exist_ok=True)

    warnings = []
    rows = []          # (parameter, inferred, documented, matches)
    sections = []      # markdown blocks, one per experiment
    line = (doc.get("L1d") or {}).get("line", 64)
    l1_ways = None

    if "line_size" in runs:
        res = [infer.line_size(df) for _, _, df in runs["line_size"]]
        lines = [r["line_bytes"] for r in res]
        line_inf = statistics.median([v for v in lines if v]) if any(lines) else None
        d = (doc.get("L1d") or {}).get("line")
        rows.append(("Line size (E3, split method)", spread(lines, lambda v: f"{v:.0f} B"),
                     f"{d} B" if d else "-", mark(line_inf == d) if d and line_inf else "-"))
        rows.append(("Unit fetched from DRAM (E3, pair method)", spread([r["pair_step_bytes"] for r in res], lambda v: f"{v:.0f} B"), "-", "-"))
        if line_inf:
            line = int(line_inf)
        plots.line_size(runs["line_size"][-1][2], os.path.join(out_dir, "e3_line_size.png"), line=d)
        sections.append(("E3: line size", "e3_line_size.png", runs["line_size"][-1][0]))

    if "associativity" in runs:
        res = [infer.associativity(df) for _, _, df in runs["associativity"]]
        l1_ways = int(statistics.median([r["ways"] for r in res]))
        d = doc.get("L1d") or {}
        rows.append(("L1d ways (E4)", spread([r["ways"] for r in res], lambda v: f"{v:.0f}"),
                     str(d.get("ways", "-")), mark(l1_ways == d["ways"]) if d.get("ways") else "-"))
        span = statistics.median([r["set_span_bytes"] for r in res])
        rows.append(("L1d sets (E4: set span / line size)", f"{span / line:.0f}",
                     f"{d['bytes'] // (line * d['ways'])}" if d.get("bytes") and d.get("ways") else "-",
                     mark(span / line == d["bytes"] // (line * d["ways"])) if d.get("bytes") and d.get("ways") else "-"))
        plots.associativity(runs["associativity"][-1][2], os.path.join(out_dir, "e4_associativity.png"), res[-1])
        sections.append(("E4: L1d associativity", "e4_associativity.png", runs["associativity"][-1][0]))

    if "cache_latency" in runs:
        res = e2_results(runs["cache_latency"], warnings)
        names = ["L1d", "L2", "L3"]
        extra = sum(len(r) > len(names) + 1 for r in res)
        if extra:
            warnings.append(f"{extra} of {len(res)} E2 runs have extra plateaus. The table lists only "
                            "the first three levels in order. Their labels may be unreliable.")
        inferred_levels = []
        for i, lvl in enumerate(names):
            sizes = [r[i]["size_bytes"] for r in res if len(r) > i + 1]
            cyc = [r[i]["cycles"] for r in res if len(r) > i + 1]
            ns = [r[i]["ns"] for r in res if len(r) > i + 1]
            d = (doc.get(lvl) or {}).get("bytes")
            # A plateau can have a measured latency but no crossing to the next level.
            missing = sizes.count(None)
            if missing:
                warnings.append(f"{lvl} size unavailable in {missing} E2 run(s). Size statistics omit missing "
                                "crossings and latency statistics retain the measured plateaus.")
                sizes = [v for v in sizes if v is not None]
            med = statistics.median(sizes) if sizes else None
            ok = d is not None and med is not None and d / STEP <= med <= d * STEP
            rows.append((f"{lvl} size (E2)", spread(sizes, size_str), size_str(d), mark(ok) if d and med else "-"))
            rows.append((f"{lvl} latency (E2)", spread(cyc, lambda v: f"{v:.1f} cycles") + "; " + spread(ns, lambda v: f"{v:.1f} ns"), "-", "-"))
            if med:
                inferred_levels.append((med, statistics.median(cyc)))
        mem_c = [r[-1]["cycles"] for r in res]
        mem_ns = [r[-1]["ns"] for r in res]
        rows.append(("Memory latency at the largest size (E2)",
                     spread(mem_c, lambda v: f"{v:.0f} cycles") + "; " + spread(mem_ns, lambda v: f"{v:.1f} ns"), "-", "-"))

        sim, spec_text = None, "not run: E2 did not find three cache levels"
        ways = [l1_ways or (doc.get("L1d") or {}).get("ways"), (doc.get("L2") or {}).get("ways"), (doc.get("L3") or {}).get("ways")]
        if extra:
            spec_text = "not run: ambiguous extra cache levels"
        elif len(inferred_levels) == 3 and all(ways):
            max_bytes = int(runs["cache_latency"][0][2]["size_bytes"].max())
            s, c, spec = simulate(inferred_levels, line, ways, statistics.median(mem_c), max_bytes)
            sim = (s, c)
            spec_text = "; ".join(f"L{i + 1} {size_str(sz)}, {w}-way, {cyc:.1f} cycles" for i, (sz, _, w, cyc) in enumerate(spec))
            spec_text += f"; memory {statistics.median(mem_c):.0f} cycles; line {line} B; true LRU"
        marks = [(lvl, (doc.get(lvl) or {}).get("bytes")) for lvl in names if (doc.get(lvl) or {}).get("bytes")]
        labelled = [(f"{f} ({m.get('timer', '?')})", df) for f, m, df in runs["cache_latency"]]
        plots.cache_latency(labelled, os.path.join(out_dir, "e2_cache_latency.png"), marks=marks, sim=sim)
        method = (f" A cache plateau must overlap in working-set size and agree within {infer.MATCH:.0%} "
                  "in cycles with a strict majority of the other runs (D16)." if len(res) >= 3 else "")
        sections.append(("E2: cache sizes and latencies, with the simulator validation", "e2_cache_latency.png",
                         ", ".join(f for f, _, _ in runs["cache_latency"]) + f".{method} Simulator parameters: {spec_text}"))

    if "tlb" in runs:
        res = [infer.tlb(df) for _, _, df in runs["tlb"]]
        for key, label in (("dtlb_entries", "L1 dTLB"), ("stlb_entries", "STLB")):
            vals = [r[key] for r in res]
            d = (doc.get(label) or {}).get("entries")
            ok = None
            if d and all(vals):
                ns = list(res[0]["extra"].index)
                med = statistics.median(vals)
                nxt = next((n for n in ns if n > med), math.inf)
                ok = med <= d < nxt               # last n without misses <= documented < next sweep point
            rows.append((f"{label} entries, 4 KB pages (E5)", spread(vals, lambda v: f"{v:.0f}"),
                         str(d) if d else "-", mark(ok) if ok is not None else "-"))
        rows.append(("STLB hit cost (E5)", spread([r["stlb_hit_cycles"] for r in res], lambda v: f"+{v:.1f} cycles"), "-", "-"))
        rows.append(("Page walk cost at the largest n (E5)", spread([r["walk_cycles"] for r in res], lambda v: f"+{v:.0f} cycles"), "-", "-"))
        plots.tlb(runs["tlb"][-1][2], os.path.join(out_dir, "e5_tlb.png"), res[-1])
        sections.append(("E5: TLB", "e5_tlb.png", runs["tlb"][-1][0]))

    if "branch_history" in runs:
        res = [infer.branch_history(df) for _, _, df in runs["branch_history"]]
        rows.append(("Learned branch pattern length (E6)", spread([r["learned_period"] for r in res], lambda v: f"{v:.0f} branches"), "-", "-"))
        rows.append(("Misprediction penalty (E7)", spread([r["penalty_cycles"] for r in res], lambda v: f"{v:.1f} cycles"), "-", "-"))
        plots.branch_history(runs["branch_history"][-1][2], os.path.join(out_dir, "e6_branch_history.png"), res[-1])
        sections.append(("E6 and E7: branch predictor", "e6_branch_history.png", runs["branch_history"][-1][0]))

    if "prefetch" in runs:
        res = [infer.prefetch(df) for _, _, df in runs["prefetch"]]
        rows.append(("Latency hidden by prefetchers, sequential / descending (E8)",
                     spread([r["hidden"].iloc[0] * 100 for r in res], lambda v: f"{v:.0f}%") + " / " +
                     spread([r["down_hidden"] * 100 for r in res], lambda v: f"{v:.0f}%"), "-", "-"))
        rows.append(("Largest stride with at least half hidden (E8)", spread([r["reach_bytes"] for r in res], lambda v: f"{v:.0f} B"), "-", "-"))
        plots.prefetch(runs["prefetch"][-1][2], os.path.join(out_dir, "e8_prefetch.png"), res[-1])
        sections.append(("E8: hardware prefetchers", "e8_prefetch.png", runs["prefetch"][-1][0]))

    if "replacement" in runs:
        res = [infer.replacement(df, int(m["ways"])) for _, m, df in runs["replacement"]]
        bests = [r["best"] for r in res]
        top = max(set(bests), key=bests.count)
        errs = ", ".join(f"{infer.POLICY_NAMES[p]} {v:.2f}" for p, v in res[-1]["rms"].items())
        rows.append(("L1d replacement policy (E9)", f"{infer.POLICY_NAMES[top]} (best fit in {bests.count(top)} of {len(bests)} runs; "
                     f"RMS error in cycles, last run: {errs})", "-", "-"))
        plots.replacement(runs["replacement"][-1][2], os.path.join(out_dir, "e9_replacement.png"), res[-1])
        sections.append(("E9: L1d replacement policy", "e9_replacement.png", runs["replacement"][-1][0]))

    clocks = [float(m["cpu_ghz_est"]) for lst in runs.values() for _, m, _ in lst if "cpu_ghz_est" in m]
    md = [f"# CPU Detective report: {name}", "",
          f"- CPU: {cpu_name(machine_md)} (machine file: `machines/{machine}.md`)",
          f"- Core clock while measuring: {spread(clocks, lambda v: f'{v:.2f} GHz')}",
          "- Inferred values: median over the rdtscp runs in this folder (range and number of runs in brackets).",
          *[f"- **E2 warning:** {w}" for w in warnings],
          f"- Sizes match when within one sweep step (a factor of {STEP:.2f}); TLB entries match when the documented "
          "value lies between the last size without misses and the next size measured.",
          "- Generated by `python analysis/report.py " + folder.replace(os.sep, "/") + "`. Do not edit by hand.", "",
          "| Parameter | Inferred | Documented | Matches |", "|---|---|---|---|"]
    md += [f"| {p} | {i} | {d} | {m} |" for p, i, d, m in rows]
    for title, png, source in sections:
        md += ["", f"## {title}", "", f"![{title}]({png})", "", f"Data: {source}"]
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("wrote", os.path.join(out_dir, "report.md"))


if __name__ == "__main__":
    main()
