# Commit Cartographer

Map Git repository behavior into actionable engineering intelligence.

Commit Cartographer reads `git log` and produces author stats, churn hotspots,
risk signals, bus-factor hints, daily velocity, and JSON reports. It works on
any local git repo and needs no SaaS access.

## Features

- Author contribution summary
- File hotspot/churn ranking
- Commit cadence by day
- Bus factor approximation
- Risk flags for large commits and concentrated ownership
- JSON export for CI dashboards
- Human-readable CLI report
- No dependencies beyond Python and git

## Quick start

```bash
python commit_cartographer.py /path/to/repo
python commit_cartographer.py . --since "90 days ago" --json report.json
python commit_cartographer.py . --max-commits 500
```

## Use cases

- Pre-acquisition repo diligence
- OSS maintainer analytics
- Engineering team retrospectives
- CI-generated repository health reports

## License

MIT
