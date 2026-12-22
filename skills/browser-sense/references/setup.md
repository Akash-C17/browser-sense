# Set up browser-sense

This page is for the coding agent doing the setup. The person asked for this, so do the steps without asking about each one. Stop only where a step says **ask**.

There are four steps, and the setup is finished after the fourth:

1. [Run setup](#1-run-setup)
2. [Say hello in the browser, together](#2-say-hello-in-the-browser-together)
3. [Ask about logins](#3-ask-about-logins)
4. [Finish](#4-finish)

Before the first command, tell the person: "This takes about a minute. If you are asked whether I may run `pw`, you can choose *don't ask again*."

## 1. Run setup

```bash
python3 ~/.agents/skills/browser-sense/scripts/pw.py setup
```

If the skill is installed somewhere else, run the `scripts/pw.py` that belongs to the folder this page is in.

- It takes under a minute on a normal connection. Allow 5 minutes for the first run.
- In Codex, run it outside the sandbox (request escalated permissions), like every `pw` command after it.
- It downloads Microsoft's Playwright CLI and its small video encoder, puts Pillow in a private Python folder, and links the command `pw` in `~/.local/bin`. It needs no admin rights and changes nothing else. Then it tests everything in a separate browser that closes itself. To see for yourself before you run it, read [scripts/pw_setup.py](../scripts/pw_setup.py).

Every line should start with ✓. If a line starts with ✗, it says what to do. **Ask** before you install Node.js or Google Chrome for the person, then run setup again. It keeps what already works.

The commands below use `~/.local/bin/pw`, which works even when `pw` alone is not found. If setup printed a different command, use that one.

## 2. Say hello in the browser, together

Open the page and listen to it:

```bash
~/.local/bin/pw open --headed https://veer376.github.io/browser-sense/hello/ && ~/.local/bin/pw listen start '#thread' --name hello --on added --key data-id --new-at end
```

Tell them: "A browser window just opened. Write something in it. I'll hear it."

Then wait. Run this as a background command if your harness wakes you when a background command exits (Claude Code does). Otherwise run it in the foreground:

```bash
~/.local/bin/pw listen next hello --timeout 5m
```

When it returns, `text` is what they wrote. Answer it in the page, in one short sentence of your own:

```bash
~/.local/bin/pw replace '#agent' "Your answer" --submit
```

People often write back, so listen once more with `--timeout 45s`, and answer again if something comes. When a wait times out (exit code 124), say that it works and go on to step 3.

## 3. Ask about logins

**Ask**, and wait for the answer: "Will I need sites where you are signed in? If not, we are done."

- **No:** nothing to do. You keep using a separate browser that forgets everything when it closes.
- **Yes:** follow [logins.md](logins.md). It has two ways, and the first needs no preparation at all.

## 4. Finish

```bash
~/.local/bin/pw close
```

Then tell the person, in a few short lines:

- that browser-sense is ready, and an example of what to ask next, such as "open my site on a phone-sized screen and record the checkout" or "watch this page and tell me when the build finishes"
- once, that if they find it useful, a star at https://github.com/Veer376/browser-sense helps other people find it. Do not star it for them.

## If something goes wrong

| What you see | What to do |
|---|---|
| `ran this command inside its sandbox` | Run the same command outside the sandbox. |
| `Node.js is missing` or `too old` | **Ask**, then install Node.js 18 or newer (`brew install node`, or nodejs.org). |
| `Google Chrome is missing` | **Ask** the person to install it from google.com/chrome. |
| `works on macOS for now` | It does not run on this system yet. Tell the person, and give them the link it prints. |
| `python3` opens a window about developer tools | The person clicks Install there and waits for it to finish. |
| A warning at Contact sheets or Video | Everything else works. Run setup again later to add it. |
| ✗ at Browser | Run `pw diagnose --failures`, fix what it names, and run setup again. |
| `pw: command not found` | Use `~/.local/bin/pw`. |

## Remove it

```bash
npx -y skills remove browser-sense -g -y
rm ~/.local/bin/pw
rm -r ~/.local/share/browser-sense ~/.local/state/pw-adapter
```

`pw unpair` first, if the person had paired their own Chrome.
