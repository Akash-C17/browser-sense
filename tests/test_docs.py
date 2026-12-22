"""The references are read by agents, so a wrong command or a dead link in them is a bug."""

import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/browser-sense"
SCRIPTS = SKILL / "scripts"
SPEC = importlib.util.spec_from_file_location("pw_docs", SCRIPTS / "pw.py")
pw = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pw)

AGENT_DOCS = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
ALL_DOCS = [*AGENT_DOCS, *sorted(ROOT.glob("*.md")), *sorted(SCRIPTS.rglob("*.md"))]
FENCE = re.compile(r"```\w*\n(.*?)```", re.S)
# Playwright CLI 0.1.19 commands the references mention; `pw upstream --help` lists all of them.
UPSTREAM = set("""open close goto type click dblclick fill drag drop hover select upload check uncheck
snapshot find eval dialog-accept dialog-dismiss resize go-back go-forward reload press keydown keyup
screenshot pdf requests request console run-code""".split())
ADAPTER = {"setup", "doctor", "pair", "unpair", "observe", "listen", "notes", "say", "replace", "diagnose", "upstream"}


class DocsTests(unittest.TestCase):
    def test_every_documented_command_exists(self):
        two_words = {first for first, _ in pw.ALIASES}
        for doc in AGENT_DOCS:
            text = doc.read_text(encoding="utf-8")
            code = "\n".join(FENCE.findall(text)) + "\n" + "\n".join(re.findall(r"`([^`\n]+)`", text))
            for match in re.finditer(r"(?:^|[\s(/])pw ((?:--?[\w-]+(?:=\S+)? )*)([a-z][a-z-]*)(?: ([a-z]+))?", code, re.M):
                command, second = match.group(2), match.group(3)
                with self.subTest(doc=doc.name, command=match.group(0).strip()):
                    if command in two_words:
                        self.assertIn((command, second), pw.ALIASES)
                    else:
                        self.assertIn(command, UPSTREAM | ADAPTER)

    def test_links_between_files_work(self):
        for doc in ALL_DOCS:
            text = FENCE.sub("", doc.read_text(encoding="utf-8"))
            for target in re.findall(r"(?:\]\(|src=\")([^)\"#]+)(?:#[\w-]+)?[)\"]", text):
                if "://" not in target:
                    with self.subTest(doc=doc.name, target=target):
                        self.assertTrue((doc.parent / target).exists(), "missing file")

    def test_links_to_headings_work(self):
        def slugs(path):
            headings = re.findall(r"^#+ (.+)$", FENCE.sub("", path.read_text(encoding="utf-8")), re.M)
            return {re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-") for heading in headings}
        for doc in ALL_DOCS:
            for target, anchor in re.findall(r"\]\(([^)#]*)#([\w-]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in target:
                    with self.subTest(doc=doc.name, anchor=anchor):
                        self.assertIn(anchor, slugs(doc.parent / target if target else doc))

    def test_the_plugin_file_names_this_skill(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], SKILL.name)
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")
        self.assertTrue((ROOT / ".claude-plugin/icon.png").read_bytes().startswith(b"\x89PNG"))

    def test_skill_metadata_is_complete_and_short_enough_to_load(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"---\nname: (\S+)\ndescription: (.+)\n---\n", text)
        self.assertEqual(front.group(1), SKILL.name)
        self.assertLessEqual(len(front.group(2)), 1024)
        self.assertLess(len(text.split()), 900)

    def test_the_prompt_is_the_same_everywhere(self):
        prompt = re.search(r"```text\n(Install the browser-sense skill.*?)```",
                           (ROOT / "README.md").read_text(encoding="utf-8"), re.S).group(1).strip()
        website = (ROOT / "website/index.html").read_text(encoding="utf-8")
        self.assertIn(prompt, website)
        self.assertIn("references/setup.md", prompt)
        self.assertIn("outside your sandbox", prompt, "Codex cannot create ~/.agents inside its own")

    def test_help_mentions_every_adapter_command(self):
        text = pw._help()
        for command in ADAPTER:
            self.assertIn(f"pw {command}", text)


if __name__ == "__main__":
    unittest.main()
