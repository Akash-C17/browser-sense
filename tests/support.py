"""What the tests have to know about the computer they run on."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/browser-sense/scripts"
ADAPTER = SCRIPTS / "pw.py"
sys.path.insert(0, str(SCRIPTS))
import pw  # noqa: E402
import pw_system as system  # noqa: E402

WINDOWS = system.WINDOWS


class Scratch:
    """A temporary folder. Windows cannot delete one while a browser that is just ending still uses it."""

    def __init__(self, prefix: str = "bs-", dir: str | None = None):  # noqa: A002
        self.name = tempfile.mkdtemp(prefix=prefix, dir=dir)

    def cleanup(self) -> None:
        for _ in range(20 if WINDOWS else 1):
            shutil.rmtree(self.name, ignore_errors=WINDOWS)
            if not os.path.exists(self.name):
                return
            time.sleep(0.25)


def sockets() -> Scratch:
    """The name of a socket has to be short. Windows has no files for them."""
    return Scratch("bs-sock-", None if WINDOWS else "/tmp")


def home(folder: Path) -> dict[str, str]:
    """What makes this folder the person's home."""
    return {"HOME": str(folder), "USERPROFILE": str(folder), "LOCALAPPDATA": str(folder / "AppData/Local"),
            "APPDATA": str(folder / "AppData/Roaming")} if WINDOWS else {"HOME": str(folder)}


def new_computer(folder: Path) -> dict[str, str]:
    """An empty home, and nothing of the developer's on PATH."""
    if not WINDOWS:
        return {**home(folder), "PATH": "/usr/bin:/bin"}
    needed = ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP")
    system32 = os.path.join(os.environ["SYSTEMROOT"], "System32")
    return {**{name: os.environ[name] for name in needed if name in os.environ}, **home(folder),
            "PATH": f"{system32};{system32}\\WindowsPowerShell\\v1.0"}


def playwright_cli() -> list[str]:
    """The Playwright CLI that this version of the skill installs, downloaded once for all live tests."""
    if not os.environ.get("PW_PLAYWRIGHT_CLI"):
        shared = ROOT / ".cache/home"
        shared.mkdir(parents=True, exist_ok=True)
        with mock.patch.dict(os.environ, home(shared)):
            command = pw._cli_base(dict(os.environ))
        os.environ["PW_PLAYWRIGHT_CLI"] = shlex.join(Path(part).as_posix() for part in command)
    return shlex.split(os.environ["PW_PLAYWRIGHT_CLI"])


def as_a_person(env: dict[str, str]) -> dict[str, str]:
    """On Windows the tests themselves run in Python's UTF-8 mode. The skill has to work without it."""
    return {key: value for key, value in env.items() if key != "PYTHONUTF8"}


def processes(words: str) -> list[int]:
    """Ids only: printing other processes' command lines can expose their environment."""
    if WINDOWS:
        command = [*system.POWERSHELL, "Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and "
                   f"$_.CommandLine -like '*{words}*' }} | ForEach-Object {{ $_.ProcessId }}"]
    else:
        command = ["pgrep", "-f", words]
    return [int(line) for line in subprocess.run(command, text=True, capture_output=True, check=False).stdout.split()]
