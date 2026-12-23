# Contributing

Small, focused changes are the easiest to accept. For something bigger, open an issue first.

## Where things are

| Folder | What is in it |
|---|---|
| `skills/browser-sense/` | Everything that gets installed: the skill, its references and the `pw` command |
| `tests/` | Unit tests, and live tests that drive a real browser |
| `website/` | The website, including the page people meet during setup (`setup/`) |
| `scripts/brand.cjs` | Redraws the icons and the website's cursor after you change the cursor in the skill |

## Run the tests

You need macOS, Windows or Linux, Python 3.9 or newer, Node.js 20 or newer and Google Chrome. The tests for contact sheets also need Pillow (`python3 -m pip install Pillow`) and are skipped without it.

```bash
python3 -m unittest discover -s tests
```

The live tests start their own headless browsers with temporary home folders. They never touch your Chrome profile.

```bash
python3 scripts/e2e.py
```

## Before you open a pull request

- Add a test that fails without your change.
- Change the matching page in `references/`: agents read those, so a wrong sentence there is a bug.
- When the skill itself changed, raise the version in `.claude-plugin/plugin.json` and in `skills/browser-sense/scripts/pw_update.py`. People who installed it as a Claude Code plugin get the change only then.
- Leave tokens, cookies and recordings of private pages out of commits. `python3 scripts/check_publication.py` looks for the usual accidents.

By contributing you agree that your work is licensed under the [Apache License 2.0](LICENSE).
