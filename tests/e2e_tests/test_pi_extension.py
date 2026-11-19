"""The pi extension end to end: real pi, the real extension, figo as its child.

pi runs in RPC mode with a scripted model (``tests/fixtures/pi_scripted_model.ts``),
so the tests need no network or credentials. ``/paper`` starts figo with
``--planner pi``; the spec phase then runs in the pi session. Skipped when
``pi`` is not installed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.unit_tests.conftest import TEST_CONFIG

ROOT = Path(__file__).resolve().parents[2]
EXTENSION = ROOT / "pi" / "figo" / "index.ts"
MODEL = ROOT / "tests" / "fixtures" / "pi_scripted_model.ts"
IDEA = ROOT / "examples" / "papers" / "tinyloop.md"
#: Seconds a test may wait on pi; the scripted model answers at once.
TIMEOUT_S = 120


class Pi:
    """pi in RPC mode: commands in on stdin, events out on stdout (docs/rpc.md)."""

    def __init__(self, cwd: Path) -> None:
        command = ["pi", "--mode", "rpc", "--no-session", "-e", str(EXTENSION),
                   "-e", str(MODEL), "--provider", "faux", "--model", "script"]  # fmt: skip
        self.process = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)  # fmt: skip

    def send(self, command: dict) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(json.dumps(command).encode() + b"\n")
        self.process.stdin.flush()

    def events(self) -> Iterator[dict]:
        assert self.process.stdout is not None
        deadline = time.monotonic() + TIMEOUT_S
        while time.monotonic() < deadline and (line := self.process.stdout.readline()):
            yield json.loads(line)

    def close(self) -> None:
        if self.process.stdin is not None:
            self.process.stdin.close()
        self.process.terminate()
        self.process.wait(timeout=30)


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.toml").write_text(TEST_CONFIG, encoding="utf-8")
    monkeypatch.setenv("FIGO_HOME", str(home))
    return home


def _paper(cwd: Path, *options: str) -> Pi:
    """pi with ``/paper`` sent: the spec phase of the toy idea."""
    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    running = Pi(cwd)
    message = " ".join(["/paper", str(IDEA), "--stop-after-spec", *options])
    running.send({"id": "1", "type": "prompt", "message": message})
    return running


@pytest.fixture
def pi(tmp_path: Path, home: Path) -> Iterator[Pi]:
    # tmp_path as the working folder: pi asks no project-trust question there.
    running = _paper(tmp_path, "--no-ask")
    yield running
    running.close()


def _figo_exited(event: dict) -> bool:
    """The extension clears its status line once figo is gone."""
    return event.get("method") == "setStatus" and "statusText" not in event


def test_paper_runs_the_spec_phase_in_pi(pi: Pi, home: Path) -> None:
    tools: list[tuple[str, bool]] = []
    for event in pi.events():
        if event.get("type") == "tool_execution_end":
            tools.append((event["toolName"], event["isError"]))
        if _figo_exited(event):
            break

    # confirm_brief reads the note written in the same response: run in order, it finds it.
    assert tools[:5] == [
        ("ls", False),
        ("read_skill", False),
        ("write", False),
        ("confirm_brief", False),
        ("write", True),
    ]
    (pack,) = (home / "packs").iterdir()
    assert (pack / "notes" / "brief.md").read_text(encoding="utf-8") == "# Brief\n"
    assert not (pack.parent / "outside.txt").exists()
    (result,) = pack.glob(".figo/runs/*/result.json")
    record = json.loads(result.read_text(encoding="utf-8"))
    assert record["planner"] == "pi"
    assert record["tool_calls"] == {"read_skill": 1, "confirm_brief": 1}
    assert record["gate_refusals"] >= 1
    assert record["planner_stats"]["model"] == "faux/script"


def test_a_new_session_stops_the_task_and_pi_lives_on(pi: Pi) -> None:
    for event in pi.events():
        # Mid-phase, replace the session (as /new or /reload do).
        if event.get("type") == "tool_execution_end":
            pi.send({"id": "2", "type": "new_session"})
            break
    replies = []
    for event in pi.events():
        if event.get("type") == "response" and event.get("id") == "2":
            # Asked after the old runtime is gone: pi still answers.
            pi.send({"id": "3", "type": "get_state"})
        if event.get("type") == "response" and event.get("id") == "3":
            replies.append(event)
            break
    assert replies and replies[0]["success"] is True
    assert pi.process.poll() is None


def test_a_long_question_keeps_its_dialog_short(tmp_path: Path, home: Path) -> None:
    """confirm_brief asks with the whole brief; the dialog shows its first line."""
    pi = _paper(tmp_path)
    titles = []
    try:
        for event in pi.events():
            if event.get("method") == "select":
                titles.append(event["title"])
                reply = {"id": event["id"], "value": event["options"][0]}
                pi.send({"type": "extension_ui_response", **reply})
            if _figo_exited(event):
                break
    finally:
        pi.close()
    assert titles, "no question reached pi"
    assert titles[0].startswith(
        "Here is everything the figure will follow. Is it right?"
    )
    assert "# Brief" not in titles[0]
