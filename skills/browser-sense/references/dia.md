# Dia

Use this only when the person asks for the Dia browser. Dia has to be opened by macOS, so `pw` needs a small launcher:

```bash
export PLAYWRIGHT_MCP_EXECUTABLE_PATH="<skill folder>/scripts/playwright_dia_launcher.sh"
export PLAYWRIGHT_MCP_EXTENSION_TOKEN_FILE="$HOME/.config/playwright-extension/dia.env"
pw open <url>
```

Set both variables for every `pw` command of the task. If Dia does not connect, say so. Do not switch to Chrome on your own.

## Pair once

The person installs the Playwright Extension in Dia, clicks its toolbar icon and copies the token on the page that opens, without pasting it into the chat. Then run:

```bash
"<skill folder>/scripts/save_extension_token_from_clipboard.sh" dia
```
