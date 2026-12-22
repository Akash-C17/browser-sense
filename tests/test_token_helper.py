from __future__ import annotations

import importlib.util
import os
import secrets
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/browser-sense/scripts"
HELPER = SCRIPTS / "save_extension_token_from_clipboard.sh"
SPEC = importlib.util.spec_from_file_location("pw_token_helper", SCRIPTS / "pw.py")
assert SPEC and SPEC.loader
pw = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pw)


class TokenHelperTests(unittest.TestCase):
    """The helper is exercised through --stdin so tests never touch the real clipboard."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.home = Path(self.directory.name)
        self.token = secrets.token_urlsafe(32)
        self.assertEqual(len(self.token), 43)

    def tearDown(self):
        self.directory.cleanup()

    def save(self, text: str, *args: str) -> subprocess.CompletedProcess[str]:
        env = {"HOME": str(self.home), "PATH": "/usr/bin:/bin"}
        return subprocess.run(["sh", str(HELPER), *(args or ("chrome", "--stdin"))], input=text,
                              env=env, text=True, capture_output=True, check=False)

    @property
    def saved(self) -> Path:
        return self.home / ".config/playwright-extension/chrome.env"

    def test_accepts_every_shape_the_extension_might_copy(self):
        shapes = (
            self.token,
            f"PLAYWRIGHT_MCP_EXTENSION_TOKEN={self.token}",
            f"export PLAYWRIGHT_MCP_EXTENSION_TOKEN={self.token}",
            f'PLAYWRIGHT_MCP_EXTENSION_TOKEN="{self.token}"',
            f"'{self.token}'",
            f"  {self.token}\n",
        )
        for text in shapes:
            with self.subTest(text=text.replace(self.token, "<token>")):
                self.saved.unlink(missing_ok=True)
                result = self.save(text)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.saved.read_text(), f"PLAYWRIGHT_MCP_EXTENSION_TOKEN={self.token}\n")
                self.assertNotIn(self.token, result.stdout + result.stderr)

    def test_saved_file_is_private_and_readable_by_the_adapter(self):
        self.assertEqual(self.save(self.token).returncode, 0)
        self.assertEqual(stat.S_IMODE(self.saved.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.saved.parent.stat().st_mode), 0o700)
        self.assertEqual(pw._read_token(self.saved), self.token)
        self.assertEqual([path.name for path in self.saved.parent.iterdir()], ["chrome.env"])

    def test_rejects_anything_else_without_writing(self):
        for text in ("", "hello", self.token[:-1], f"{self.token}x", f"OTHER={self.token}",
                     f"PLAYWRIGHT_MCP_EXTENSION_TOKEN=junk\n{self.token}"):
            with self.subTest(text=text.replace(self.token, "<token>")):
                result = self.save(text)
                self.assertEqual(result.returncode, 1)
                self.assertFalse(self.saved.exists())
                self.assertNotIn(self.token, result.stdout + result.stderr)

    def test_replaces_an_older_token(self):
        self.assertEqual(self.save(self.token).returncode, 0)
        newer = secrets.token_urlsafe(32)
        self.assertEqual(self.save(newer).returncode, 0)
        self.assertEqual(pw._read_token(self.saved), newer)

    def test_usage_errors(self):
        for args in (("firefox",), ("chrome", "--clipboard"), ("chrome", "--stdin", "extra")):
            with self.subTest(args=args):
                self.assertEqual(self.save(self.token, *args).returncode, 2)


if __name__ == "__main__":
    unittest.main()
