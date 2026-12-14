"""The real TUI: footer, branch hiding, F2, and the run strip, through a pseudo-terminal.

RPC tests cannot see the footer or a shortcut. This one starts pi in TUI mode
with the same scripted model, in a temporary git repository, and reads the
screen stream. It is the smoke test for the parts only a terminal has.
"""

from __future__ import annotations

import fcntl
import os
import pty
import re
import select
import shutil
import struct
import subprocess
import termios
import time
from pathlib import Path

import pytest

from tests.unit_tests.conftest import TEST_CONFIG

ROOT = Path(__file__).resolve().parents[2]
EXTENSION = ROOT / "pi" / "figo" / "index.ts"
MODEL = ROOT / "tests" / "fixtures" / "pi_scripted_model.ts"


def _clean(text: str) -> str:
    """Strip the CSI/OSC sequences the TUI uses; keep the words."""
    text = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", text)
    text = re.sub(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)", "", text)
    return re.sub(r"\x1b[()][A-Za-z0-9]", "", text)


def _read(master: int, seconds: float) -> str:
    end = time.monotonic() + seconds
    chunks: list[bytes] = []
    while time.monotonic() < end:
        ready, _, _ = select.select([master], [], [], 0.2)
        if not ready:
            continue
        try:
            chunks.append(os.read(master, 65536))
        except OSError:
            break
    return _clean(b"".join(chunks).decode("utf-8", "replace"))


def _wait_for(master: int, needle: str, seconds: float = 15.0) -> str:
    end = time.monotonic() + seconds
    seen = ""
    while time.monotonic() < end:
        seen += _read(master, 0.4)
        if needle in seen:
            return seen
    raise AssertionError(f"{needle!r} never appeared in the TUI; saw:\n{seen[-4000:]}")


@pytest.mark.skipif(shutil.which("pi") is None, reason="pi is not installed")
@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_tui_footer_hides_the_branch_and_f2_toggles(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.toml").write_text(TEST_CONFIG, encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"], cwd=repo, check=True
    )
    subprocess.run(["git", "config", "user.name", "test"], cwd=repo, check=True)
    (repo / "a.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=repo, check=True)
    subprocess.run(["git", "checkout", "-qb", "figo-test"], cwd=repo, check=True)

    master, slave = pty.openpty()
    # 40 rows: the scripted model makes its tool calls within milliseconds, and
    # in a short terminal a row can scroll above the screen before pi draws a
    # frame with it, so it would never reach the stream this test reads.
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 80, 0, 0))
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("WT_SESSION", "KITTY_WINDOW_ID")
    }
    env.update(
        {
            "TERM": "xterm-256color",
            "COLUMNS": "80",
            "LINES": "40",
            "FIGO_HOME": str(home),
            "PI_SKIP_VERSION_CHECK": "1",
        }
    )
    command = [
        "pi",
        "--no-session",
        "-e",
        str(EXTENSION),
        "-e",
        str(MODEL),
        "--provider",
        "faux",
        "--model",
        "script",
    ]
    process = subprocess.Popen(
        command, cwd=repo, stdin=slave, stdout=slave, stderr=slave, env=env
    )
    os.close(slave)
    try:
        _wait_for(master, "manual mode · f2 to switch")
        os.write(master, b"\x1bOQ")
        _wait_for(master, "auto mode · f2 to switch")
        os.write(master, b"\x1bOQ")
        _wait_for(master, "manual mode · f2 to switch")
        idea = ROOT / "examples" / "papers" / "tinyloop.md"
        os.write(master, f"/figo-paper {idea} --no-ask --stop-after-spec".encode())
        time.sleep(0.3)
        os.write(master, b"\r")
        # The tool row is the human action, not the tool name and raw arguments,
        # and the newest frame must be free of the branch.
        running = _wait_for(master, "figo reading a skill")
        assert "(figo-test)" not in running[-4000:], (
            "the footer still shows the git branch"
        )
        # The run strip above the editor names the pack as project/figure; the
        # TUI repaints only changed cells, so look for the label alone.
        strip = running + _read(master, 2.0)
        assert "tinyloop/fig-method" in strip
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
        os.close(master)
