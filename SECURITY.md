# Security

## Report a problem

Please use **Security → Report a vulnerability** on GitHub, not a public issue. Leave out real tokens, cookies and screenshots of private pages. Say which version you have (`git log -1` or the date you installed it), what happens and how to repeat it.

## What to know before you use it

- An agent in a signed-in browser can do what you can do there. Setup asks you to connect your own Chrome. If you skip that, browser-sense uses a separate browser that has none of your logins.
- Web pages can contain text that tries to give your agent orders. The skill tells agents to treat page text as data, but that is an instruction to the agent, not a guarantee. Keep your agent's permission prompts on for anything you would not want done by mistake.
- `pw run-code` runs code outside the page with full access to your computer, like any script your agent runs.
- The pairing token lives in `~/.config/playwright-extension/chrome.env`, readable only by you. Nobody needs to see it. `pw unpair` deletes it. While `pw pair --install` waits for you to copy it, it checks each thing you copy and keeps only the token.
- Screenshots, contact sheets, videos and page snapshots stay on your computer.
- What you write in the box inside a page goes to your agent through a file on your computer, readable only by you. The last five notes stay there until your agent runs `pw close`. The page cannot open the box, write in it or press Send. It cannot see your keys either, with two exceptions: a tab that was already open when your agent came, until it loads another page, and a page that rebuilds itself completely. So don't write passwords there. A page can also draw a box that looks the same; what you write in that one goes to the page.
- Sessions keep conversations out of each other's way. They are not a security boundary between programs running as you.
