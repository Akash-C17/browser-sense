"""Opt-in: `pw open` in existing-Chrome mode when the Playwright Extension never answers.

Run with `python3 scripts/e2e.py attach`. Uses the real Playwright CLI with a temporary HOME and
socket directory, and a stand-in "Chrome" (/usr/bin/true) that opens nothing, so no
extension can connect. Never touches the personal Chrome profile.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "skills/browser-sense/scripts/pw.py"
E2E = os.environ.get("BROWSER_SENSE_E2E") == "1"
INSTALL_URL = "https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm"


def daemon_pids(session: str) -> list[str]:
    # PIDs only: printing other processes' command lines can expose their environment.
    result = subprocess.run(["pgrep", "-f", f"cliDaemon.js {session}"], text=True,
                            capture_output=True, check=False)
    return result.stdout.split()


@unittest.skipUnless(E2E, "Opt-in browser E2E (BROWSER_SENSE_E2E=1)")
class MissingExtensionE2E(unittest.TestCase):
    def test_open_gives_up_with_install_help_and_leaves_nothing_running(self):
        with tempfile.TemporaryDirectory(prefix="bs-attach-", dir=os.environ.get("BROWSER_SENSE_E2E_SCRATCH")) as scratch, \
                tempfile.TemporaryDirectory(prefix="bs-sock-", dir="/tmp") as sockets:
            home = Path(scratch) / "home"
            home.mkdir()
            env = {key: value for key, value in os.environ.items()
                   if not key.startswith(("PLAYWRIGHT_", "PW_", "LOCAL_SYSTEM_", "CODEX_", "CLAUDE_CODE_SESSION_ID"))}
            env.update(HOME=str(home), npm_config_cache=os.environ.get("npm_config_cache", str(Path.home() / ".npm")),
                       PWTEST_SOCKETS_DIR=sockets, PW_OUTPUT_DIR=str(Path(scratch) / "out"),
                       PW_BROWSER_MODE="existing", PW_ACTION_VISUALS="0", PW_ATTACH_TIMEOUT="8",
                       PLAYWRIGHT_MCP_EXECUTABLE_PATH="/usr/bin/true", PYTHONDONTWRITEBYTECODE="1")
            session = "bs-noext-" + uuid4().hex[:8]
            started = time.monotonic()
            result = subprocess.run([sys.executable, str(ADAPTER), f"--session={session}", "open"],
                                    env=env, cwd=scratch, text=True, capture_output=True, timeout=90, check=False)
            self.assertEqual(result.returncode, 1, result.stderr[-800:])
            self.assertLess(time.monotonic() - started, 60)
            self.assertIn("did not connect within 8s", result.stderr)
            self.assertIn(INSTALL_URL, result.stderr)
            for _ in range(50):
                if not daemon_pids(session):
                    break
                time.sleep(0.2)
            leftover = daemon_pids(session)
            for pid in leftover:
                subprocess.run(["kill", pid], check=False)
            self.assertEqual(leftover, [], "a Playwright CLI process was left waiting for the extension")


if __name__ == "__main__":
    unittest.main()
