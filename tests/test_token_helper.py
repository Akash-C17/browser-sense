"""The token of the Playwright Extension: every shape it is copied in, and nothing else."""

from __future__ import annotations

import contextlib
import io
import secrets
import stat
import unittest
from pathlib import Path
from unittest import mock

from support import WINDOWS, Scratch, pw

setup = pw.setup


class TokenTests(unittest.TestCase):
    def setUp(self):
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        self.saved = Path(scratch.name) / ".config/playwright-extension/chrome.env"
        self.token = secrets.token_urlsafe(32)
        self.assertEqual(len(self.token), 43)

    def pair(self, text: str, *args: str) -> tuple[int, str]:
        said = io.StringIO()
        with mock.patch.object(setup.sys, "stdin", io.StringIO(text)), \
                contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            code = setup.pair(["--stdin", *args], self.saved)
        self.assertNotIn(self.token[:-1], said.getvalue())
        return code, said.getvalue()

    def test_accepts_every_shape_the_extension_might_copy(self):
        for text in (
            self.token,
            f"PLAYWRIGHT_MCP_EXTENSION_TOKEN={self.token}",
            f"export PLAYWRIGHT_MCP_EXTENSION_TOKEN={self.token}",
            f'PLAYWRIGHT_MCP_EXTENSION_TOKEN="{self.token}"',
            f"'{self.token}'",
            f"  {self.token}\r\n",
        ):
            with self.subTest(text=text.replace(self.token, "<token>")):
                self.saved.unlink(missing_ok=True)
                self.assertEqual(self.pair(text)[0], 0)
                self.assertEqual(self.saved.read_text(encoding="utf-8"), f"PLAYWRIGHT_MCP_EXTENSION_TOKEN={self.token}\n")

    def test_the_file_is_private_and_readable_by_the_adapter(self):
        self.assertEqual(self.pair(self.token)[0], 0)
        if not WINDOWS:
            self.assertEqual(stat.S_IMODE(self.saved.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(self.saved.parent.stat().st_mode), 0o700)
        self.assertEqual(pw._read_token(self.saved), self.token)
        self.assertEqual([path.name for path in self.saved.parent.iterdir()], ["chrome.env"])

    def test_rejects_anything_else_without_writing_or_repeating_it(self):
        for text in ("", "hello", self.token[:-1], f"{self.token}x", f"OTHER={self.token}", f"'{self.token}\"",
                     f"PLAYWRIGHT_MCP_EXTENSION_TOKEN=junk\n{self.token}"):
            with self.subTest(text=text.replace(self.token, "<token>")):
                code, said = self.pair(text)
                self.assertEqual(code, 1)
                self.assertIn("The copied text", said)
                self.assertFalse(self.saved.exists())

    def test_replaces_an_older_token(self):
        self.assertEqual(self.pair(self.token)[0], 0)
        newer = secrets.token_urlsafe(32)
        self.assertEqual(self.pair(newer)[0], 0)
        self.assertEqual(pw._read_token(self.saved), newer)

    def test_the_dia_browser_has_a_file_of_its_own(self):
        code, said = self.pair(self.token, "--dia")
        self.assertEqual(code, 0)
        self.assertNotIn("your own Chrome", said)
        self.assertFalse(self.saved.exists())
        self.assertEqual(pw._read_token(self.saved.with_name("dia.env")), self.token)


if __name__ == "__main__":
    unittest.main()
