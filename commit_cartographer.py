#!/usr/bin/env python3
"""Git repository activity analyzer."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class Commit:
    sha: str
    author: str
    email: str
    date: str
    subject: str
    files: tuple[str, ...]


@dataclass(frozen=True)
class RepoReport:
    repo: str
    commit_count: int
    author_count: int
    top_authors: list[dict[str, int | str]]
    file_hotspots: list[dict[str, int | str]]
    commits_by_day: dict[str, int]
    bus_factor_estimate: int
    risk_flags: list[str]


def run_git(repo: Path, args: list[str]) -> str:
    result = subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True, check=True)
    return result.stdout


def parse_log(repo: Path, since: str | None = None, max_commits: int = 1000) -> list[Commit]:
    fmt = "%x1f%H%x1f%an%x1f%ae%x1f%ad%x1f%s"
    cmd = ["log", f"--max-count={max_commits}", "--date=short", f"--pretty=format:{fmt}", "--name-only"]
    if since:
        cmd.insert(1, f"--since={since}")
    raw = run_git(repo, cmd)
    commits: list[Commit] = []
    current: dict[str, str] | None = None
    files: list[str] = []
    for line in raw.splitlines():
        if line.startswith("\x1f"):
            if current:
                commits.append(Commit(files=tuple(files), **current))
            parts = line.split("\x1f")
            current = {"sha": parts[1], "author": parts[2], "email": parts[3], "date": parts[4], "subject": parts[5]}
            files = []
        elif line.strip():
            files.append(line.strip())
    if current:
        commits.append(Commit(files=tuple(files), **current))
    return commits


def estimate_bus_factor(author_counts: Counter[str], total_commits: int) -> int:
    covered = 0
    for index, count in enumerate(sorted(author_counts.values(), reverse=True), start=1):
        covered += count
        if total_commits and covered / total_commits >= 0.5:
            return index
    return 0


def build_report(repo: Path, commits: list[Commit]) -> RepoReport:
    author_counts: Counter[str] = Counter(c.author for c in commits)
    file_counts: Counter[str] = Counter(file for c in commits for file in c.files)
    day_counts: Counter[str] = Counter(c.date for c in commits)
    risk_flags: list[str] = []
    if commits:
        top_author, top_count = author_counts.most_common(1)[0]
        if top_count / len(commits) >= 0.6:
            risk_flags.append(f"Ownership concentration: {top_author} authored {top_count}/{len(commits)} commits")
        large_commits = [c for c in commits if len(c.files) >= 25]
        if large_commits:
            risk_flags.append(f"Large commit risk: {len(large_commits)} commits touched 25+ files")
        if len(author_counts) <= 2 and len(commits) >= 10:
            risk_flags.append("Low bus factor: repository activity depends on <=2 authors")
    return RepoReport(
        repo=str(repo.resolve()),
        commit_count=len(commits),
        author_count=len(author_counts),
        top_authors=[{"author": a, "commits": c} for a, c in author_counts.most_common(10)],
        file_hotspots=[{"file": f, "touches": c} for f, c in file_counts.most_common(20)],
        commits_by_day=dict(sorted(day_counts.items())),
        bus_factor_estimate=estimate_bus_factor(author_counts, len(commits)),
        risk_flags=risk_flags,
    )


def print_report(report: RepoReport) -> None:
    print(f"Repo:      {report.repo}")
    print(f"Commits:   {report.commit_count}")
    print(f"Authors:   {report.author_count}")
    print(f"Bus factor estimate: {report.bus_factor_estimate}")
    print("\nTop authors:")
    for row in report.top_authors[:5]:
        print(f"  {row['author']}: {row['commits']}")
    print("\nHotspots:")
    for row in report.file_hotspots[:8]:
        print(f"  {row['file']}: {row['touches']} touches")
    if report.risk_flags:
        print("\nRisk flags:")
        for flag in report.risk_flags:
            print(f"  - {flag}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Git repository activity analyzer")
    parser.add_argument("repo", type=Path, help="Path to git repository")
    parser.add_argument("--since", help='Git-compatible date, e.g. "90 days ago"')
    parser.add_argument("--max-commits", type=int, default=1000)
    parser.add_argument("--json", type=Path, help="Write JSON report")
    args = parser.parse_args()
    if not (args.repo / ".git").exists():
        raise SystemExit(f"Not a git repo: {args.repo}")
    commits = parse_log(args.repo, args.since, args.max_commits)
    report = build_report(args.repo, commits)
    print_report(report)
    if args.json:
        args.json.write_text(json.dumps(asdict(report), indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
