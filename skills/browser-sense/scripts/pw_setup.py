"""`pw setup`, `pw pair` and `pw unpair`: from nothing installed to a working browser.

Everything lands in the user's own folders and nothing needs admin rights:

  ~/.npm                               Microsoft's Playwright CLI (npx cache)
  ~/Library/Caches/ms-playwright       its video encoder, about 1 MB
  ~/.local/share/browser-sense/python  a private Python with Pillow, for contact sheets
  ~/.local/bin/pw                      the command itself

Setup is safe to repeat: it keeps what works and adds what is missing.
"""

from __future__ import annotations

import argparse
import contextlib
import http.server
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable

import pw_listen as listen

SCRIPTS = Path(__file__).resolve().parent
ADAPTER = SCRIPTS / "pw.py"
HELLO_URL = "https://veer376.github.io/browser-sense/hello/"
REQUEST_URL = "https://github.com/Veer376/browser-sense/issues/new?template=idea.yml"
EXTENSION_URL = (
    "https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm"
)
MINIMUM_NODE = 18
PILLOW = "Pillow>=10,<13"
DOWNLOAD_SECONDS = 300
CHECK_SECONDS = 60
PAIR_SECONDS = 600
CHECK_SESSION = "setup-check"
# The self-test must not claim its session for one conversation: the next one repeats it.
IDENTITY = (
    "CLAUDE_CODE_SESSION_ID",
    "CODEX_SESSION_ID",
    "CODEX_THREAD_ID",
    "LOCAL_SYSTEM_CONVERSATION_ID",
    "PLAYWRIGHT_CLI_SESSION",
)
CHECK_PAGE = """<!doctype html><title>browser-sense check</title>
<h1>browser-sense check</h1>
<button onclick="this.textContent = 'clicked'; setTimeout(say, 2500)">press me</button>
<ul id="log"></ul>
<script>
  function say() {
    const line = document.createElement('li');
    line.textContent = 'something happened';
    document.getElementById('log').append(line);
  }
</script>
"""


class SetupProblem(RuntimeError):
    """Something only the person, or a command outside a sandbox, can fix."""


def sandbox_problem(env: dict[str, str]) -> str | None:
    """Codex and Claude Code can run commands in a sandbox where Chrome cannot start; say so at once."""
    if env.get("CODEX_SANDBOX") or env.get("CODEX_SANDBOX_NETWORK_DISABLED"):
        agent, how = "Codex", "request escalated permissions for it"
    elif env.get("SANDBOX_RUNTIME"):
        agent, how = "Claude Code", "turn the sandbox off for this one command"
    else:
        return None
    return (
        f"{agent} ran this command inside its sandbox, which blocks the network, ~/.local and Chrome. "
        f"Run the same command again outside the sandbox ({how})."
    )


# --------------------------------------------------------------------------
# Pillow, in a private Python


def private_python() -> Path:
    return Path.home() / ".local/share/browser-sense/python/bin/python3"


def has_pillow(python: Path | None = None) -> bool:
    if python is None:
        return importlib.util.find_spec("PIL") is not None
    if not python.is_file():
        return False
    result = subprocess.run([str(python), "-c", "import PIL.Image"], capture_output=True, check=False)
    return result.returncode == 0


def use_private_python(argv: list[str]) -> None:
    """Restart `pw observe` under the private Python when only that one has Pillow."""
    python = private_python()
    if os.environ.get("PW_PRIVATE_PYTHON") or has_pillow() or not python.is_file():
        return
    os.execve(
        str(python), [str(python), str(ADAPTER), *argv], dict(os.environ, PW_PRIVATE_PYTHON="1")
    )


def ensure_pillow() -> str:
    if has_pillow():
        return "already there"
    python = private_python()
    if has_pillow(python):
        return "already there"
    folder = python.parent.parent
    folder.parent.mkdir(parents=True, exist_ok=True)
    commands = [
        [sys.executable, "-m", "venv", "--clear", str(folder)],
        [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
         "--only-binary=:all:", PILLOW],
    ]
    for command in commands:
        try:
            result = subprocess.run(
                command, text=True, capture_output=True, check=False, timeout=DOWNLOAD_SECONDS
            )
        except subprocess.TimeoutExpired as exc:
            raise SetupProblem("installing Pillow took too long") from exc
        if result.returncode:
            detail = (result.stderr.strip() or result.stdout.strip() or "unknown error").splitlines()
            raise SetupProblem(f"could not install Pillow: {detail[-1]}")
    return "installed in a private folder"


# --------------------------------------------------------------------------
# The `pw` command


def _is_ours(path: Path) -> bool:
    try:
        return path.resolve(strict=True) == ADAPTER
    except OSError:
        return False


def _is_stale(path: Path) -> bool:
    """A link left behind by an earlier copy of this skill that has since moved."""
    if not path.is_symlink() or path.exists():
        return False
    return os.readlink(path).endswith("/browser-sense/scripts/pw.py")


def ensure_command() -> tuple[str, str]:
    """Return (command to type, what happened). Never replaces somebody else's command."""
    folder = Path.home() / ".local/bin"
    for name in ("pw", "browser-sense"):
        target = folder / name
        found = shutil.which(name)
        if _is_ours(target):
            return _typed(name, target), "already there"
        if _is_stale(target):
            target.unlink()
        elif target.exists() or target.is_symlink() or (found and not _is_ours(Path(found))):
            continue
        folder.mkdir(parents=True, exist_ok=True)
        if not os.access(ADAPTER, os.X_OK):
            ADAPTER.chmod(ADAPTER.stat().st_mode | 0o755)
        target.symlink_to(ADAPTER)
        return _typed(name, target), "installed"
    return f"python3 {ADAPTER}", "not installed: `pw` already belongs to another program"


def linked_command() -> str | None:
    """What to type for this skill. ~/.local/bin is often not on PATH, and the full path works all the same."""
    folder = Path.home() / ".local/bin"
    return next((_typed(name, folder / name) for name in ("pw", "browser-sense") if _is_ours(folder / name)), None)


def _typed(name: str, target: Path) -> str:
    found = shutil.which(name)
    return name if found and _is_ours(Path(found)) else str(target)


# --------------------------------------------------------------------------
# Prerequisites


def check_computer(env: dict[str, str]) -> str | None:
    """Only macOS is tested. A chosen browser path lets someone try it elsewhere."""
    if sys.platform == "darwin" or env.get("PLAYWRIGHT_MCP_EXECUTABLE_PATH"):
        return None
    raise SetupProblem(f"browser-sense works on macOS for now. To ask for this system: {REQUEST_URL}")


def check_node(env: dict[str, str]) -> str:
    node = shutil.which("node", path=env.get("PATH"))
    advice = "Install Node.js 18 or newer from https://nodejs.org (or `brew install node`), then run setup again."
    if not node or not shutil.which("npx", path=env.get("PATH")):
        raise SetupProblem(f"Node.js is missing. {advice}")
    version = subprocess.run([node, "--version"], text=True, capture_output=True, check=False).stdout.strip()
    major = re.match(r"v(\d+)\.", version)
    if not major or int(major.group(1)) < MINIMUM_NODE:
        raise SetupProblem(f"Node.js is too old ({version or 'unknown version'}). {advice}")
    return version


def check_chrome(env: dict[str, str]) -> str:
    executable = env.get("PLAYWRIGHT_MCP_EXECUTABLE_PATH")
    if not executable or not os.access(executable, os.X_OK):
        raise SetupProblem(
            "Google Chrome is missing. Install it from https://www.google.com/chrome, then run setup again."
        )
    return "found"


def fetch_cli(command: list[str], env: dict[str, str]) -> str:
    try:
        result = subprocess.run(
            [*command, "--version"], env=env, text=True, capture_output=True, check=False,
            timeout=DOWNLOAD_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise SetupProblem("downloading Playwright CLI took too long; check the network and try again") from exc
    if result.returncode:
        lines = [line for line in result.stderr.splitlines() if line.strip()] or ["unknown error"]
        raise SetupProblem(f"Playwright CLI could not be downloaded: {lines[0]}")
    return result.stdout.strip().splitlines()[-1]


def fetch_video_encoder(command: list[str], env: dict[str, str]) -> str:
    """Playwright CLI records video only once its own small ffmpeg build is installed."""
    try:
        result = subprocess.run(
            [*command, "install-browser", "ffmpeg"], env=env, text=True, capture_output=True,
            check=False, timeout=DOWNLOAD_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise SetupProblem("downloading the video encoder took too long") from exc
    if result.returncode:
        raise SetupProblem("the video encoder could not be downloaded")
    return "ready"


# --------------------------------------------------------------------------
# Self-test: hands, eyes and ears on a page this command serves itself


@contextlib.contextmanager
def _check_page():
    class Page(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - name required by http.server
            body = CHECK_PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


class SelfTest:
    """Drives this same adapter, in a separate headless browser that is closed afterwards."""

    def __init__(self, source_env: dict[str, str], output: str):
        self.env = {key: value for key, value in source_env.items() if key not in IDENTITY}
        self.env.update(PW_BROWSER_MODE="standalone", PW_OUTPUT_DIR=output)
        self.video = Path(output) / "check.webm"

    def pw(self, *args: str) -> str:
        try:
            result = subprocess.run(
                [sys.executable, str(ADAPTER), f"--session={CHECK_SESSION}", *args],
                env=self.env, text=True, capture_output=True, check=False, timeout=CHECK_SECONDS,
            )
        except subprocess.TimeoutExpired as exc:
            raise SetupProblem(f"`pw {args[0]}` did not answer within {CHECK_SECONDS} s") from exc
        if result.returncode:
            lines = [line for line in (result.stderr or result.stdout).splitlines() if line.strip()]
            raise SetupProblem(f"`pw {args[0]}` failed: {lines[0] if lines else 'no output'}")
        return result.stdout

    def hands(self, url: str, video: bool) -> str:
        self.pw("open", url)
        if video:
            self.pw("video", "start", str(self.video))
        self.pw("listen", "start", "#log", "--name", "check", "--on", "added", "--debounce", "0")
        self.pw("click", "button")
        if self.pw("--raw", "eval", "() => document.querySelector('button').textContent").strip() != '"clicked"':
            raise SetupProblem("the click did not reach the page")
        return "opened a test page and pressed its button"

    def ears(self) -> str:
        event = json.loads(self.pw("listen", "next", "check", "--timeout", "20s", "--include-self"))
        if event.get("text") != "something happened":
            raise SetupProblem("the listener reported the wrong change")
        return "woke up when the page changed"

    def eyes(self, sheets: bool, video: bool) -> str:
        did = ["took a screenshot"]
        self.pw("screenshot")
        if sheets:
            report = json.loads(self.pw("observe", "--duration", "1s", "--every", "500ms", "--json"))
            if not report["contactSheets"] or not all(Path(sheet).is_file() for sheet in report["contactSheets"]):
                raise SetupProblem("no contact sheet was written")
            did.append("made a contact sheet")
        if video:
            self.pw("video", "stop")
            did.append("recorded a video")
        return ", ".join(did)

    def close(self) -> None:
        with contextlib.suppress(SetupProblem):
            self.pw("close")


# --------------------------------------------------------------------------
# Commands


class Report:
    def __init__(self, as_json: bool):
        self.as_json = as_json
        self.steps: list[dict[str, str]] = []

    @contextlib.contextmanager
    def patience(self, doing: str):
        """Say what is going on when a step takes a while, so that nobody thinks it hangs."""
        timer = threading.Timer(2, lambda: print(f"    {doing}...", flush=True))
        timer.daemon = True
        if not self.as_json:
            timer.start()
        try:
            yield
        finally:
            timer.cancel()

    def add(self, name: str, status: str, detail: str) -> None:
        self.steps.append({"name": name, "status": status, "detail": detail})
        if not self.as_json:
            mark = {"ok": "✓", "warning": "!", "problem": "✗"}[status]
            print(f"  {mark} {name:<15}{detail}", flush=True)

    def finish(self, status: str, **extra: str) -> None:
        if self.as_json:
            print(json.dumps({"status": status, **extra, "steps": self.steps}, indent=2))


def setup(
    raw_args: list[str],
    source_env: dict[str, str],
    environment: Callable[[dict[str, str]], dict[str, str]],
    cli: Callable[[dict[str, str]], list[str]],
) -> int:
    parser = argparse.ArgumentParser(
        prog="pw setup",
        description="Install what is missing, then test hands, eyes and ears. Safe to repeat.",
    )
    parser.add_argument("--json", action="store_true", help="print one JSON object instead of a list")
    options = parser.parse_args(raw_args)
    report = Report(options.json)
    if not options.json:
        print("Setting up browser-sense. The first run downloads a few files.\n", flush=True)
    env = environment(source_env)

    try:
        check_computer(env)
    except SetupProblem as exc:
        report.add("This computer", "problem", str(exc))
        report.finish("not_supported")
        return 1
    checks = [
        ("Node.js", lambda: check_node(env)),
        ("Google Chrome", lambda: check_chrome(env)),
        ("Playwright CLI", lambda: fetch_cli(cli(env), env)),
    ]
    blocked = False
    for name, check in checks:
        if blocked and name == "Playwright CLI":
            break
        try:
            with report.patience("downloading Playwright CLI, about 60 MB the first time"):
                detail = check()
            report.add(name, "ok", detail)
        except SetupProblem as exc:
            report.add(name, "problem", str(exc))
            blocked = True
    if blocked:
        report.finish("needs_you")
        return 1

    works = {}
    for name, install, needs_it, doing in (
        ("Contact sheets", ensure_pillow, "pw observe", "downloading Pillow, which draws them"),
        ("Video", lambda: fetch_video_encoder(cli(env), env), "pw video", "downloading the video encoder"),
    ):
        try:
            with report.patience(doing):
                detail = install()
            report.add(name, "ok", detail)
            works[name] = True
        except SetupProblem as exc:
            works[name] = False
            report.add(name, "warning", f"{exc}. Everything except `{needs_it}` works.")
    command, detail = ensure_command()
    report.add("Command", "ok" if "not installed" not in detail else "warning", f"{command} ({detail})")

    if not options.json:
        print("\nTesting on a page of its own, in a separate browser:\n", flush=True)
    with tempfile.TemporaryDirectory(prefix="browser-sense-") as output, _check_page() as url:
        test = SelfTest(source_env, output)
        try:
            with report.patience("starting the browser"):
                detail = test.hands(url, works["Video"])
            report.add("Hands", "ok", detail)
            report.add("Ears", "ok", test.ears())
            report.add("Eyes", "ok", test.eyes(works["Contact sheets"], works["Video"]))
        except SetupProblem as exc:
            report.add("Browser", "problem", str(exc))
            report.finish("failed", command=command)
            return 1
        finally:
            test.close()

    mode = env["PW_BROWSER_MODE"]
    report.finish("ready", command=command, browser=mode, hello=HELLO_URL)
    if not options.json:
        print("\nReady. " + (
            "It uses your own Chrome, which is already paired."
            if mode == "existing"
            else "Until their own Chrome is connected, it uses a separate browser without any logins."
        ))
        steps = [f"Say hello:             {command} open --headed {HELLO_URL}", f"Finish:                {command} close"]
        if mode != "existing":
            steps.insert(0, f"Connect their Chrome:  {command} pair --install")
        print("\nNext, together with the person. references/setup.md says how, from step 2 on:")
        for number, step in enumerate(steps, 1):
            print(f"  {number}. {step}")
    return 0


# Asks macOS how often the clipboard has changed, which does not reveal what is on it.
CLIPBOARD_JS = """
ObjC.import('AppKit');
function run([seen, seconds]) {
  const board = $.NSPasteboard.generalPasteboard, end = Date.now() + Number(seconds) * 1000;
  while (String(board.changeCount) === seen && Date.now() < end) delay(0.4);
  return String(board.changeCount);
}
"""


def _clipboard_change(seen: str, seconds: float) -> str:
    """Wait until something new is copied, and return the clipboard's new change count."""
    result = subprocess.run(
        ["/usr/bin/osascript", "-l", "JavaScript", "-e", CLIPBOARD_JS, seen, f"{seconds:.1f}"],
        text=True, capture_output=True, check=False,
    )
    if result.returncode:
        raise OSError("the clipboard could not be watched")
    return result.stdout.strip()


def _save_token(*options: str, quiet: bool = False) -> int:
    helper = str(SCRIPTS / "save_extension_token_from_clipboard.sh")
    return subprocess.run(["/bin/sh", helper, "chrome", *options], check=False, capture_output=quiet).returncode


def _wait_for_token(seen: str, seconds: float | None) -> int:
    """Look at the clipboard only when the person has just copied something."""
    deadline = time.monotonic() + (24 * 3600 if seconds is None else seconds)
    while True:
        change = _clipboard_change(seen, max(deadline - time.monotonic(), 0))
        if change == seen:
            return listen.EXIT_TIMEOUT
        seen = change
        if _save_token(quiet=True) == 0:
            return 0


def pair(raw_args: list[str], token_file: Path) -> int:
    parser = argparse.ArgumentParser(
        prog="pw pair",
        description="Let the agent use your own Chrome, with your logins, from now on.",
    )
    parser.add_argument(
        "--install", action="store_true",
        help="open the Playwright Extension's page in your Chrome, and wait until its token is copied",
    )
    parser.add_argument(
        "--timeout", type=listen.timeout, default=PAIR_SECONDS, metavar="TIME",
        help="how long --install waits (default 10m)",
    )
    parser.add_argument("--stdin", action="store_true", help="read the token from standard input, not the clipboard")
    options = parser.parse_args(raw_args)
    if options.install:
        code = _install_and_wait(options.timeout)
    else:
        code = _save_token(*(["--stdin"] if options.stdin else []))
    if code == 0:
        print(f"Saved in {token_file}, readable only by you. From now on `pw open` uses your own Chrome.")
        print("If this session has a separate browser open, run `pw close` first.")
    return code


def _install_and_wait(seconds: float | None) -> int:
    seen = _clipboard_change("", 0)
    if _save_token(quiet=True) == 0:  # copied before this command ran, or while an earlier one was stopped
        return 0
    result = subprocess.run(["/usr/bin/open", "-a", "Google Chrome", EXTENSION_URL], check=False)
    if result.returncode:
        print(f"Open this page in Chrome: {EXTENSION_URL}")
    print("1. Click \"Add to Chrome\".")
    print("2. Click the Playwright Extension's icon in the toolbar. It may be under the puzzle piece.")
    print("3. Copy the token on the page that opens. Do not paste it anywhere.")
    print("Waiting until it is copied...", flush=True)
    code = _wait_for_token(seen, seconds)
    if code:
        print("No token was copied in time. Run the same command again to go on waiting.")
    return code


def unpair(raw_args: list[str], token_file: Path) -> int:
    argparse.ArgumentParser(
        prog="pw unpair", description="Forget your own Chrome and go back to a separate browser."
    ).parse_args(raw_args)
    if token_file.is_file():
        token_file.unlink()
        print("Unpaired: the saved token is deleted. `pw open` uses a separate browser again.")
    else:
        print("Nothing to forget: your own Chrome is not paired.")
    return 0
