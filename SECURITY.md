# Security

## Report a problem

Please use **Security → Report a vulnerability** on GitHub, not a public issue. Leave out real tokens, cookies and screenshots of private pages. Say which version you have (`git log -1` or the date you installed it), what happens and how to repeat it.

## What to know before you use it

- An agent in a signed-in browser can do what you can do there. Setup asks you to connect your own Chrome. If you skip that, browser-sense uses a separate browser that has none of your logins.
- Web pages can contain text that tries to give your agent orders. The skill tells agents to treat page text as data, but that is an instruction to the agent, not a guarantee. Keep your agent's permission prompts on for anything you would not want done by mistake.
- `pw run-code` runs code outside the page with full access to your computer, like any script your agent runs.
- The pairing token lives in `~/.config/playwright-extension/chrome.env`, readable only by you. Nobody needs to see it. `pw unpair` deletes it. While `pw pair --install` waits for you to copy it, it checks each thing you copy and keeps only the token.
- Screenshots, contact sheets, videos and page snapshots stay on your computer.
- Sessions keep conversations out of each other's way. They are not a security boundary between programs running as you.
