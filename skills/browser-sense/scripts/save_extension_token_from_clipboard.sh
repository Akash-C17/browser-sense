#!/bin/sh
# Save the official Playwright Extension's auth token for trusted reconnect.
# Reads the macOS clipboard once (or standard input with --stdin), accepts either
# the bare token or a PLAYWRIGHT_MCP_EXTENSION_TOKEN=<token> line, and never
# prints the token.
set -eu
umask 077

usage() {
  echo "Usage: $0 <chrome|dia> [--stdin]" >&2
  exit 2
}

browser="${1:-}"
case "$browser" in
  chrome|dia) ;;
  *) usage ;;
esac
source=clipboard
if [ "$#" -gt 1 ]; then
  if [ "$#" -ne 2 ] || [ "$2" != "--stdin" ]; then
    usage
  fi
  source=stdin
fi

if [ "$source" = stdin ]; then
  raw="$(cat)"
else
  raw="$(/usr/bin/pbpaste)"
fi

# Trim surrounding whitespace, then accept: <token>, NAME=<token>,
# export NAME=<token>, each optionally quoted.
value="$(printf '%s' "$raw" | /usr/bin/sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
newline='
'
case "$value" in
  *"$newline"*)
    echo "The copied text has more than one line; copy only the Playwright extension token." >&2
    exit 1
    ;;
esac
value="${value#export }"
value="${value#PLAYWRIGHT_MCP_EXTENSION_TOKEN=}"
case "$value" in
  \"*\") value="${value#\"}"; value="${value%\"}" ;;
  \'*\') value="${value#\'}"; value="${value%\'}" ;;
esac

if ! printf '%s\n' "$value" | /usr/bin/grep -Eq '^[A-Za-z0-9_-]{43}$'; then
  echo "The copied text is not a valid Playwright extension token. Copy it again from the extension's Manage clients page." >&2
  exit 1
fi

config_dir="$HOME/.config/playwright-extension"
config_file="$config_dir/$browser.env"
/bin/mkdir -p "$config_dir"
/bin/chmod 700 "$config_dir"
temporary="$config_file.$$.tmp"
trap '/bin/rm -f "$temporary"' EXIT
/usr/bin/printf 'PLAYWRIGHT_MCP_EXTENSION_TOKEN=%s\n' "$value" > "$temporary"
/bin/chmod 600 "$temporary"
/bin/mv -f "$temporary" "$config_file"

echo "Saved trusted Playwright extension token for $browser."
