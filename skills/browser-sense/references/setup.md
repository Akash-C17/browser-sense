# Set up browser-sense

This page is for the coding agent doing the setup. The person asked for this, so do the steps without asking about each one. Stop only where a step says **ask**.

There are four steps, and the setup is finished after the fourth:

1. [Run setup](#1-run-setup)
2. [Connect their Chrome](#2-connect-their-chrome)
3. [Say hello in the browser, together](#3-say-hello-in-the-browser-together)
4. [Finish](#4-finish)

Before the first command, tell the person: "This takes about three minutes, and I need you for two short steps. If you are asked whether I may run `pw`, you can choose *don't ask again*."

## 1. Run setup

```bash
python3 ~/.agents/skills/browser-sense/scripts/pw.py setup
```

On Windows:

```bash
python "$HOME/.agents/skills/browser-sense/scripts/pw.py" setup
```

If the skill is installed somewhere else, for example as a Claude Code plugin, run the `scripts/pw.py` that belongs to the folder this page is in.

- It takes under a minute on a normal connection. Allow 5 minutes for the first run.
- In Codex and Antigravity, run it outside the sandbox, like every `pw` command after it. In Codex you request escalated permissions, in Antigravity you set `BypassSandbox` to true.
- It downloads Microsoft's Playwright CLI and its small video encoder, puts Pillow in a private Python folder, and adds the command `pw` to `~/.local/bin`. It needs no admin rights and changes nothing else. Then it tests everything in a separate browser that closes itself. To see for yourself before you run it, read [scripts/pw_setup.py](../scripts/pw_setup.py).

Every line should start with ✓. If a line starts with ✗, it says what to do. **Ask** before you install Node.js or Google Chrome for the person, then run setup again. It keeps what already works.

The commands below use `~/.local/bin/pw`, which works even when `pw` alone is not found. If setup printed a different command, use that one.

## 2. Connect their Chrome

Microsoft's free **Playwright Extension** lets you open tabs in the person's own Chrome, where they are already signed in. Do not skip this step yourself; only the person can. If setup said their Chrome is already paired, go on to step 3.

Tell them what to do **before** you run the command, because they may not see what it prints:

> Now let's connect your own Chrome, so that I can use the sites you are signed in to. I am opening the page of the Playwright Extension, made by Microsoft.
>
> 1. Click **Add to Chrome**.
> 2. Click the extension's icon in the toolbar. It may be under the puzzle piece.
> 3. Copy the token on the page that opens. Don't paste it here, I'll notice when you have copied it.
>
> If you would rather not, say "skip". I'll use a separate browser without your logins.

Then run this. It opens the page in their Chrome, waits until the token is copied, and saves it:

```bash
~/.local/bin/pw pair --install
```

It waits up to 10 minutes. Run it as a background command if your harness wakes you when a background command exits (Claude Code and Antigravity do). Otherwise run it in the foreground with a `--timeout` your harness allows, and run it again if it ends with exit code 124.

- **It ends with exit code 0:** their Chrome is connected, and `pw doctor` calls it "your own Chrome". Go on to step 3.
- **They say "skip":** stop the command and go on to step 3. Everything works in a separate browser too. [logins.md](logins.md) says how to use logins there, and how to connect their Chrome later.

## 3. Say hello in the browser, together

Open the page and listen to it:

```bash
~/.local/bin/pw open --headed https://veer376.github.io/browser-sense/hello/
~/.local/bin/pw listen start '#thread' --name hello --on added --key data-id --new-at end
```

Tell them: "A page just opened in the browser. Write something in it. I'll hear it."

Then wait, in the background or in the foreground as in step 2:

```bash
~/.local/bin/pw listen next hello --timeout 5m
```

When it returns, `text` is what they wrote. Answer it in the page, in one short sentence of your own. Then show them the button that is on every page you work in:

```bash
~/.local/bin/pw replace '#agent' "Your answer" --submit
~/.local/bin/pw say "Press here to write to me. It works on every page I work in."
```

People often write back, so listen once more: `~/.local/bin/pw listen next --timeout 45s`. When a wait times out (exit code 124), say that it works and go on to step 4.

If a wait prints `"status": "note"`, they wrote to you there. Their words are in `notes`, and you answer with `pw say`.

## 4. Finish

```bash
~/.local/bin/pw close
```

Then tell the person, in a few short lines:

- that browser-sense is ready, and which browser it uses from now on: their own Chrome, or a separate one
- that a gold light around a page means you are working in it, and that the button in its corner is for telling you something while you work
- an example of what to ask next, such as "open my site on a phone-sized screen and record the checkout" or "watch this page and tell me when the build finishes"
- once, that if they find it useful, a star at https://github.com/Veer376/browser-sense helps other people find it. Do not star it for them.

Last, **ask** whether another coding agent on this computer should get browser-sense too. If they name some, add only those:

```bash
npx -y skills add Veer376/browser-sense -g -y -a claude-code -a codex -a antigravity -a antigravity-cli -a cursor
```

Leave out the names they did not ask for. For an agent that is not in this line, use its name from [the installer's list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md). The setup above counts for all of them, so they can start right away.

## If something goes wrong

| What you see | What to do |
|---|---|
| `ran this command inside its sandbox` | Run the same command outside the sandbox. |
| `Node.js is missing` or `too old` | **Ask**, then install Node.js 20 or newer (nodejs.org, `brew install node`, or on Windows `winget install OpenJS.NodeJS.LTS`). |
| `Google Chrome is missing` | **Ask** the person to install it from google.com/chrome. |
| On a Mac, `python3` opens a window about developer tools | The person clicks Install there and waits for it to finish. |
| On Windows, `python` is not found or opens the Microsoft Store | **Ask**, then run `winget install Python.Python.3.13` and use a new terminal. |
| On Linux, the clipboard cannot be read | **Ask**, then install `xclip`, or `wl-clipboard` on Wayland. |
| A warning at Contact sheets or Video | Everything else works. Run setup again later to add it. |
| `Chrome did not connect within 60s` | The extension is not in the Chrome profile they used last. They click into a window of the profile that has it, and you run `pw open` again. |
| ✗ at Browser | Run `pw diagnose --failures`, fix what it names, and run setup again. |
| `pw: command not found` | Use `~/.local/bin/pw`. |

## Remove it

```bash
npx -y skills remove browser-sense -g -y
rm ~/.local/bin/pw
rm -r ~/.local/share/browser-sense
rm -r ~/.local/state/pw-adapter
```

If it came as a Claude Code plugin, `claude plugin uninstall browser-sense` replaces the first line.

If `pw` belonged to another program, setup named the command `browser-sense`: remove `~/.local/bin/browser-sense` and leave `pw` alone.

On Windows the command is `~/.local/bin/pw.exe`. Playwright's video encoder, about 3 MB, is in a folder that other tools may share: `~/Library/Caches/ms-playwright`, on Windows `~/AppData/Local/ms-playwright`, on Linux `~/.cache/ms-playwright`.

`pw unpair` first, if their own Chrome was connected. The person removes the Playwright Extension in Chrome themselves, at `chrome://extensions`.
