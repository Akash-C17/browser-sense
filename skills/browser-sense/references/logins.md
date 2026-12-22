# Sites that need a login

The browser `pw open` starts by default forgets everything when it closes. When a task needs a site the person is signed in to, there are two ways. **Ask** which one they want.

| | A separate browser that remembers | The person's own Chrome |
|---|---|---|
| Signed in to | only the sites they sign in to in that window | everything they already use |
| Preparation | none | Microsoft's Playwright Extension, once: two clicks and a copy |
| Good for | WhatsApp Web, dashboards, most sites | Google accounts, which often refuse sign-in in automated browsers |

Whichever they choose, the person types their own passwords and codes. You never do.

## A separate browser that remembers

```bash
pw open --headed --profile ~/.local/share/browser-sense/profile https://web.whatsapp.com
```

Ask the person to sign in in that window, and wait until they say it is done. Every later `pw open` with the same `--profile` is still signed in, in any conversation, with or without `--headed`.

Only one conversation can have that folder open at a time. Run `pw close` when you are finished. To make the browser forget, close it and delete the folder.

## The person's own Chrome

Microsoft's **Playwright Extension** connects `pw` to their Chrome. You get the tabs you open and any tab they hand to you, in a tab group of your own.

1. Tell the person what this gives you, and **ask** whether to go ahead.
2. Open the extension's page in their Chrome:

   ```bash
   pw pair --install
   ```

3. Ask them to do this, then say "done":
   - click **Add to Chrome**
   - click the Playwright Extension's icon in the toolbar (it may be under the puzzle piece)
   - copy the token on the page that opens, without pasting it into the chat
4. Save the token from the clipboard, and connect:

   ```bash
   pw pair
   pw close
   pw open https://example.com
   pw snapshot
   ```

`pw pair` reads the clipboard once, checks that it holds a token, and saves it in `~/.config/playwright-extension/chrome.env`, readable only by the person. Never print it or ask for it in the chat.

From then on `pw open` uses their Chrome, in every conversation. To use the separate browser for one task, put `PW_BROWSER_MODE=standalone` in front of each command. `pw unpair` deletes the token and goes back to the separate browser for good.

### If it does not connect

| What you see | What to do |
|---|---|
| `Chrome did not connect within 60s` | The extension is missing from the Chrome profile used last. Ask the person to click into a window of the profile that has it, then run `pw open` again. |
| `not a valid Playwright extension token` | Something else was on the clipboard. They copy the token again and you run `pw pair` again. |
| Chrome asks to allow the connection | The token was changed. They can allow it once, or copy the new token for `pw pair`. |

### Be a good guest

- Work only in the tabs you opened or were given.
- Leave the active tab and window alone.
- Run `pw close` when the task is finished.
