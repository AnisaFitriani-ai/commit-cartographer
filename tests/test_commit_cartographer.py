from collections import Counter
from pathlib import Path

from commit_cartographer import Commit, build_report, estimate_bus_factor


def test_bus_factor_estimate():
    assert estimate_bus_factor(Counter({"A": 6, "B": 3, "C": 1}), 10) == 1
    assert estimate_bus_factor(Counter({"A": 4, "B": 4, "C": 2}), 10) == 2


def test_build_report_flags_concentration(tmp_path: Path):
    commits = [
        Commit(str(i), "Alice", "a@example.com", "2026-01-01", "msg", ("app.py",))
        for i in range(7)
    ] + [
        Commit("8", "Bob", "b@example.com", "2026-01-02", "msg", ("README.md",))
    ]
    report = build_report(tmp_path, commits)
    assert report.commit_count == 8
    assert report.top_authors[0]["author"] == "Alice"
    assert report.file_hotspots[0]["file"] == "app.py"
    assert any("Ownership concentration" in flag for flag in report.risk_flags)
