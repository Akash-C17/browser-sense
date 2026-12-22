"""Live: the cursor in a real browser, on its own, without the adapter."""

import os
import subprocess
import unittest
from pathlib import Path

E2E = os.environ.get("BROWSER_SENSE_E2E") == "1"
CLI = "@playwright/cli@0.1.19"


@unittest.skipUnless(E2E, "Live browser test: python3 scripts/e2e.py")
class VisualSystemE2E(unittest.TestCase):
    def test_the_cursor_moves_for_a_reason_and_stays_out_of_screenshots(self):
        found = subprocess.run(
            ["npx", "--yes", "--package", CLI, "-c", "command -v playwright-cli"],
            text=True, capture_output=True, timeout=120, check=True,
        )
        module = Path(found.stdout.strip().splitlines()[-1]).parent.parent / "playwright-core"
        result = subprocess.run(
            ["node", str(Path(__file__).with_name("visual_system_browser.cjs"))],
            env=dict(os.environ, PW_TEST_PLAYWRIGHT_MODULE=str(module)),
            text=True, capture_output=True, timeout=120, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
