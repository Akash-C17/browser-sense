"""The numbers the maintainer looks at. No network."""

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/stats.py"
SPEC = importlib.util.spec_from_file_location("stats", SCRIPT)
stats = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(stats)


class StatsTests(unittest.TestCase):
    def test_only_installs_of_this_repository_count(self):
        answer = {"skills": [{"source": "veer376/browser-sense", "installs": 12},
                             {"source": "someone/browser-sense", "installs": 900}]}
        with mock.patch.object(stats, "ask", return_value=answer):
            self.assertEqual(stats.installs(), 12)
        with mock.patch.object(stats, "ask", return_value={"skills": []}):
            self.assertEqual(stats.installs(), 0)

    def test_history_keeps_one_line_a_day_and_shows_the_change(self):
        day = dict.fromkeys(stats.FIELDS, 5)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "notes/stats.csv"
            self.assertEqual(stats.remember({**day, "date": "2026-12-22"}, path), [])
            stats.remember({**day, "date": "2026-12-23", "stars": 6}, path)
            earlier = stats.remember({**day, "date": "2026-12-23", "stars": 9}, path)
            self.assertEqual([row["date"] for row in earlier], ["2026-12-22"])
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 3)
        text = "\n".join(stats.lines({**day, "date": "2026-12-23", "stars": 9}, earlier,
                                     [{"referrer": "linkedin.com", "uniques": 40}]))
        self.assertRegex(text, r"Stars +9 +\+4 since 2026-12-22")
        self.assertRegex(text, r"linkedin\.com +40")


if __name__ == "__main__":
    unittest.main()
