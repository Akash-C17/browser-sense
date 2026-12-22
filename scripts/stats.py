#!/usr/bin/env python3
"""How many people found browser-sense, and how many installed it.

    python3 scripts/stats.py

Installs come from skills.sh, which counts anonymous installs. The rest comes from GitHub through
the `gh` command, signed in as someone who can push here. GitHub forgets visitors after 14 days, so
every run also saves one line per day in notes/stats.csv, which Git ignores.
"""

from __future__ import annotations

import csv
import datetime
import json
import subprocess
import sys
from pathlib import Path

REPOSITORY = "Veer376/browser-sense"
HISTORY = Path(__file__).resolve().parents[1] / "notes/stats.csv"
FIELDS = ("date", "installs", "stars", "forks", "visitors", "views", "cloners", "clones")


def ask(*command: str):
    done = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or f"{command[0]} failed")
    return json.loads(done.stdout)


def github(path: str):
    return ask("gh", "api", f"repos/{REPOSITORY}{path}")


def installs() -> int:
    """0 until skills.sh has seen the first install."""
    # curl, because Python from python.org has no certificates on macOS until someone installs them.
    name = REPOSITORY.split("/")[1]
    found = ask("curl", "-fsS", "-m", "25", f"https://skills.sh/api/search?q={name}&limit=50")["skills"]
    return sum(skill["installs"] for skill in found if skill["source"].lower() == REPOSITORY.lower())


def collect() -> tuple[dict[str, object], list[dict]]:
    repository, views, clones = github(""), github("/traffic/views"), github("/traffic/clones")
    today = {
        "date": datetime.date.today().isoformat(), "installs": installs(),
        "stars": repository["stargazers_count"], "forks": repository["forks_count"],
        "visitors": views["uniques"], "views": views["count"],
        "cloners": clones["uniques"], "clones": clones["count"],
    }
    return today, github("/traffic/popular/referrers")


def remember(today: dict[str, object], path: Path = HISTORY) -> list[dict[str, str]]:
    """Save today's numbers and return the earlier days, oldest first."""
    earlier = []
    if path.exists():
        with path.open(newline="", encoding="utf-8") as file:
            earlier = [row for row in csv.DictReader(file) if row["date"] != today["date"]]
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        writer.writerows([*earlier, today])
    return earlier


def lines(today: dict[str, object], earlier: list[dict[str, str]], referrers: list[dict]) -> list[str]:
    def row(name: str, key: str, note: str = "") -> str:
        change = f"  {int(today[key]) - int(earlier[-1][key]):+d} since {earlier[-1]['date']}" if earlier else ""
        return f"  {name:<10}{today[key]:>7}{change}{'  ' + note if note else ''}"

    out = [f"{REPOSITORY}, {today['date']}", "", row("Installs", "installs"), row("Stars", "stars"),
           row("Forks", "forks"), "", "Last 14 days", row("Visitors", "visitors"),
           row("Cloners", "cloners", "(our own test runs on GitHub count too)")]
    if referrers:
        out += ["", "Where visitors came from"]
        out += [f"  {item['referrer']:<24}{item['uniques']:>5}" for item in referrers]
    return out


def main() -> int:
    try:
        today, referrers = collect()
    except (RuntimeError, OSError, KeyError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"Could not read the numbers: {error}", file=sys.stderr)
        return 1
    print("\n".join(lines(today, remember(today), referrers)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
