#!/usr/bin/env python3
"""Run the live browser tests, several at a time.

    python3 scripts/e2e.py                     everything
    python3 scripts/e2e.py setup listen        only tests whose name contains one of these
    python3 scripts/e2e.py --part 1/3          a third of them (CI runs the parts side by side)

Every group of tests gets its own process, temporary home folder and headless browser.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def names(suite: unittest.TestSuite) -> list[str]:
    found: list[str] = []
    for item in suite:
        found.extend(names(item) if isinstance(item, unittest.TestSuite) else [item.id()])
    return found


# Windows itself ran out of network buffers for a moment. It says nothing about the skill.
MACHINE_TROUBLE = "ERR_NO_BUFFER_SPACE"


def only_machine_trouble(report: str) -> bool:
    failures = report.split("=" * 70)[1:]
    return bool(failures) and all(MACHINE_TROUBLE in failure for failure in failures)


def run(group: list[str], again: bool = True) -> tuple[bool, float, str]:
    started = time.monotonic()
    result = subprocess.run(
        [sys.executable, "-m", "unittest", *group], cwd=ROOT / "tests", encoding="utf-8", errors="replace",
        capture_output=True, env=dict(os.environ, BROWSER_SENSE_E2E="1"), check=False,
    )
    if result.returncode != 0 and again and only_machine_trouble(result.stderr):
        print(f"{MACHINE_TROUBLE}: this machine had no network for a moment. Running the group once more.", flush=True)
        return run(group, again=False)
    return result.returncode == 0, time.monotonic() - started, result.stderr


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the live browser tests, several at a time.")
    parser.add_argument("only", nargs="*", help="run only tests whose name contains one of these words")
    parser.add_argument("--jobs", type=int, default=4, help="how many browsers at a time (default 4)")
    parser.add_argument("--part", default="1/1", help="which part to run, such as 2/3")
    options = parser.parse_args()
    part, parts = (int(number) for number in options.part.split("/"))

    sys.path.insert(0, str(ROOT / "tests"))
    tests = sorted(names(unittest.defaultTestLoader.discover(str(ROOT / "tests"), "test_*_e2e.py")))
    broken = [test for test in tests if "_FailedTest" in test]
    if broken:
        print("Could not load:", *broken, sep="\n  ")
        return 1
    if options.only:
        tests = [test for test in tests if any(word in test for word in options.only)]
    tests = tests[part - 1 :: parts]
    groups = [group for group in (tests[start :: options.jobs] for start in range(options.jobs)) if group]
    print(f"{len(tests)} tests in {len(groups)} groups", flush=True)
    import support
    support.playwright_cli()  # downloads it the first time, for all groups
    good = bool(tests)
    with concurrent.futures.ThreadPoolExecutor(options.jobs) as pool:
        for passed, seconds, output in pool.map(run, groups):
            good &= passed
            print(f"{'passed' if passed else 'FAILED'} in {seconds:.0f} s: {output.strip().splitlines()[-1]}")
            if not passed:
                print(output)
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
