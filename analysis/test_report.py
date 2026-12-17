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
