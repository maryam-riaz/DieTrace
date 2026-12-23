"""Export only the archived measurements used by the public page."""
import argparse
import json
import sys
from pathlib import Path
from statistics import median

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parent
sys.path.insert(0, str(ROOT / "analysis"))

import infer
import report


def platform(folder, label):
    runs = report.load_runs(ROOT / "results" / folder)
    specs = report.documented(ROOT / "machines" / (folder.split("-")[0] + ".md"))
    sweeps = runs["cache_latency"]
    warnings = []
    levels = report.e2_results(sweeps, warnings)
    for warning in warnings:
        print(folder, warning)
    if any(len(row) != 4 for row in levels):
        raise ValueError(f"{folder}: expected three cache levels and memory")
    caches = []
    for i, name in enumerate(["L1d", "L2", "L3"]):
        reference = specs[name]["bytes"]
        estimate = round(median(row[i]["size_bytes"] for row in levels
                                if row[i]["size_bytes"] is not None), 3)
        caches.append(dict(name=name, reference=reference, estimate=estimate,
                           match=reference / report.STEP <= estimate <= reference * report.STEP))
    frames = [df.set_index("size_bytes").cycles_min for _, _, df in sweeps]
    if not all(frame.index.equals(frames[0].index) for frame in frames):
        raise ValueError(f"{folder}: E2 sweeps use different sizes")
    branches = [infer.branch_history(df) for _, _, df in runs["branch_history"]]
    return dict(label=label, caches=caches, runs=len(frames),
                sizes=frames[0].index.tolist(),
                cycles=[round(median(group), 3) for group in zip(*frames)],
                period=int(median(b["learned_period"] for b in branches)),
                penalty=round(median(b["penalty_cycles"] for b in branches), 1))


def export():
    windows = ROOT / "results" / "t480-windows"
    # These are the individual runs illustrated in the T480 Windows report.
    _, sets = infer.read_bench_csv(windows / "associativity_20261203_0331.csv")
    _, line = infer.read_bench_csv(windows / "line_size_20261203_0331.csv")
    split = line[line.method == "split"]
    if split.offset_bytes.tolist() != list(range(0, 256, 4)):
        raise ValueError("Unexpected E3 offset grid")
    spacing = {}
    for stride in (1024, 2048, 4096):
        sample = sets[sets.stride_bytes == stride].set_index("k")
        spacing[stride] = sample.loc[list(range(1, 17)), "cycles_min"].tolist()
    return dict(platforms=[
        platform("t480-windows", "T480 / Windows 11"),
        platform("t480-mint", "T480 / Linux Mint"),
        platform("v15-windows", "V15 / Windows 11"),
        platform("v15-ubuntu", "V15 / Ubuntu"),
    ], spacing=spacing, split=split.cycles_min.tolist())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the published data is stale")
    path = SITE / "src" / "measurements.json"
    check = parser.parse_args().check
    data = json.dumps(export(), allow_nan=False, separators=(",", ":")) + "\n"
    if check:
        if path.read_text() != data:
            sys.exit("Regenerate site/src/measurements.json with site/scripts/export_data.py")
    else:
        path.write_text(data, encoding="utf-8", newline="\n")
