"""Opt-in: `pw open` in existing-Chrome mode when the Playwright Extension never answers.

Run with `python3 scripts/e2e.py attach`. Uses the real Playwright CLI with a temporary HOME and
socket directory, and a stand-in "Chrome" that opens nothing, so no
extension can connect. Never touches the personal Chrome profile.
"""

from __future__ import annotations

import os
import subprocess
import sys
import shutil
import time
import unittest
from pathlib import Path
from uuid import uuid4

import support

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "skills/browser-sense/scripts/pw.py"
E2E = os.environ.get("BROWSER_SENSE_E2E") == "1"
INSTALL_URL = "https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm"


@unittest.skipUnless(E2E, "Opt-in browser E2E (BROWSER_SENSE_E2E=1)")
class MissingExtensionE2E(unittest.TestCase):
    def test_open_gives_up_with_install_help_and_leaves_nothing_running(self):
        support.playwright_cli()
        scratch, sockets = support.Scratch("bs-attach-", os.environ.get("BROWSER_SENSE_E2E_SCRATCH")), support.sockets()
        self.addCleanup(scratch.cleanup)
        self.addCleanup(sockets.cleanup)
        home = Path(scratch.name) / "home"
        home.mkdir()
        env = {key: value for key, value in support.as_a_person(dict(os.environ)).items() if key == "PW_PLAYWRIGHT_CLI"
               or not key.startswith(("PLAYWRIGHT_", "PW_", "LOCAL_SYSTEM_", "CODEX_", "CLAUDE_CODE_SESSION_ID"))}
        env.update(support.home(home), PWTEST_SOCKETS_DIR=sockets.name, PW_OUTPUT_DIR=str(Path(scratch.name) / "out"),
                   PW_BROWSER_MODE="existing", PW_ACTION_VISUALS="0", PW_ATTACH_TIMEOUT="8",
                   PLAYWRIGHT_MCP_EXECUTABLE_PATH=shutil.which("hostname"), PYTHONDONTWRITEBYTECODE="1")
        session = "bs-noext-" + uuid4().hex[:8]
        started = time.monotonic()
        result = subprocess.run([sys.executable, str(ADAPTER), f"--session={session}", "open"],
                                env=env, cwd=scratch.name, encoding="utf-8", capture_output=True, timeout=90, check=False)
        self.assertEqual(result.returncode, 1, result.stderr[-800:])
        self.assertLess(time.monotonic() - started, 60)
        self.assertIn("did not connect within 8s", result.stderr)
        self.assertIn(INSTALL_URL, result.stderr)
        words = f"cliDaemon.js {session}"
        deadline = time.monotonic() + 10
        while support.processes(words) and time.monotonic() < deadline:
            time.sleep(0.2)
        leftover = support.processes(words)
        for pid in leftover:
            os.kill(pid, 15)
        self.assertEqual(leftover, [], "a Playwright CLI process was left waiting for the extension")


if __name__ == "__main__":
    unittest.main()
