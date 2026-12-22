"""The cursor is the project's mark: one drawing, the same everywhere."""

import shutil
import struct
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BrandTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_the_website_and_the_icons_show_the_cursor_of_the_skill(self):
        result = subprocess.run(["node", str(ROOT / "scripts/brand.cjs"), "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_pictures_have_the_sizes_the_pages_ask_for(self):
        for name, size in (("skills/browser-sense/assets/icon.png", (256, 256)), ("website/media/og.png", (1200, 630)),
                           ("website/media/contact-sheet.png", (1560, 424)),
                           ("website/media/contact-sheet-phone.png", (780, 848))):
            data = (ROOT / name).read_bytes()
            with self.subTest(name=name):
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II", data[16:24]), size)


if __name__ == "__main__":
    unittest.main()
