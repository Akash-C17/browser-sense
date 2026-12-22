"""Live: the cursor in a real browser, on its own, without the adapter."""

import os
import subprocess
import time
import unittest
from pathlib import Path

from test_listen_e2e import LiveSession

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

    def test_an_open_alert_does_not_block_the_agent(self):
        live = LiveSession("bs-alert-")
        live.env["PW_ACTION_VISUALS"] = "1"
        try:
            self.assertEqual(live.run("open", live.base + "/listen-chat.html").returncode, 0)
            live.opened = True
            live.run("eval", "() => { setTimeout(() => alert('Sure?'), 200); return 1; }")
            time.sleep(0.5)
            # The page cannot be read now, and the agent has to be told so instead of waiting for ever.
            blocked = live.run("snapshot", timeout=20)
            self.assertIn("dialog", blocked.stdout + blocked.stderr)
            self.assertEqual(live.run("dialog-accept", timeout=20).returncode, 0)
            self.assertEqual(live.run("snapshot", timeout=20).returncode, 0)
        finally:
            live.close()


if __name__ == "__main__":
    unittest.main()
