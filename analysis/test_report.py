"""Regression tests for E2 report aggregation."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import report  # noqa: E402


@pytest.mark.parametrize("second, expected", [(32768, "32 KB"), (None, "-")])
def test_missing_crossing(tmp_path, monkeypatch, second, expected):
    def levels(size):
        return [{"size_bytes": size, "cycles": 4, "ns": 1}, {"cycles": 300, "ns": 80}]

    runs = [("first.csv", {}, None), ("second.csv", {}, second)]
    monkeypatch.setattr(sys, "argv", ["report.py", str(tmp_path)])
    monkeypatch.setattr(report, "load_runs", lambda folder: {"cache_latency": runs})
    monkeypatch.setattr(report.infer, "cache_levels", levels)
    monkeypatch.setattr(report.plots, "cache_latency", lambda *args, **kwargs: None)
    report.main()
    md = (tmp_path / "report/report.md").read_text()
    assert "L1d size unavailable" in md
    assert f"| L1d size (E2) | {expected} |" in md
    assert "4.0 cycles (2 runs, all the same)" in md


def test_tied_votes_do_not_relabel_a_possible_middle_cache():
    from test_infer import e2_curve

    two = e2_curve([(32768, 4), (4194304, 42)], 280)
    three = e2_curve([(32768, 4), (262144, 12), (4194304, 42)], 280)
    runs = [("a", {}, three), ("b", {}, three.copy()), ("c", {}, two)]
    warnings = []
    results = report.e2_results(runs, warnings)
    assert all(len(r) == 1 and r[0]["cycles"] == 280 for r in results)
    assert "supported by 1 of 2" in warnings[0]
    assert "omitted" in warnings[-1]


def test_e2_report_uses_other_tsc_runs_and_keeps_all_measurements(tmp_path, monkeypatch):
    from test_infer import e2_curve

    clean = e2_curve([(32768, 4), (262144, 12), (4194304, 42)], 280)
    extra = e2_curve([(32768, 4), (98304, 12), (262144, 18), (4194304, 42)], 280)
    for name, df in [("a", clean), ("b", clean), ("c", extra), ("wall", extra)]:
        timer = "wall_clock" if name == "wall" else "rdtscp+lfence"
        with (tmp_path / f"{name}.csv").open("w") as f:
            f.write(f"# bench=cache_latency timer={timer}\n")
            df.to_csv(f, index=False)
    plotted = []
    monkeypatch.setattr(sys, "argv", ["report.py", str(tmp_path)])
    monkeypatch.setattr(report.plots, "cache_latency", lambda curves, *a, **kw: plotted.extend(curves))
    report.main()
    md = (tmp_path / "report/report.md").read_text()
    assert "supported by 0 of 2" in md and "wall.csv" not in md
    assert "| L3 latency (E2) | 42.0 cycles (3 runs, all the same)" in md
    assert len(plotted) == 3 and 18 in plotted[2][1]["cycles_min"].values


def test_disagreement_with_no_ties_preserves_memory_measurements():
    from test_infer import e2_curve

    # Three curves support L2, but a fourth is missing that plateau.
    three = e2_curve([(32768, 4), (262144, 12), (4194304, 42)], 280)
    two = e2_curve([(32768, 4), (4194304, 42)], 310)
    runs = [(str(i), {}, three.copy()) for i in range(3)] + [("short", {}, two)]
    warnings = []
    results = report.e2_results(runs, warnings)
    assert [len(r) for r in results] == [1] * 4
    assert [r[-1]["cycles"] for r in results] == [280, 280, 280, 310]
    assert "omitted" in warnings[-1]


def test_variable_middle_latency_cannot_shift_every_cache_label(tmp_path, monkeypatch):
    from test_infer import e2_curve

    for cost in (10, 12, 14):
        curve = e2_curve([(32768, 4), (262144, cost), (4194304, 42)], 280)
        with (tmp_path / f"{cost}.csv").open("w") as f:
            f.write("# bench=cache_latency timer=rdtscp+lfence\n")
            curve.to_csv(f, index=False)
    monkeypatch.setattr(sys, "argv", ["report.py", str(tmp_path)])

    def check_plot(curves, out, marks, sim):
        assert len(curves) == 3 and sim is None

    monkeypatch.setattr(report.plots, "cache_latency", check_plot)
    report.main()
    md = (tmp_path / "report/report.md").read_text()
    assert "Every run lost a plateau" in md
    assert "| L2 latency (E2) | 42" not in md
    assert "| L1d size (E2) | - |" in md
    assert "280 cycles (3 runs, all the same)" in md
