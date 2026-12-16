"""The pi extension end to end: real pi, the real extension, figo as its child.

pi runs in RPC mode with a scripted model (``tests/fixtures/pi_scripted_model.ts``),
so the tests need no network or credentials. ``/paper`` starts figo with
the spec phase then runs in the pi session. Skipped when
``pi`` is not installed.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path

import pytest

from figo.figure.pack import resolve_pack
from tests.unit_tests.conftest import TEST_CONFIG

ROOT = Path(__file__).resolve().parents[2]
EXTENSION = ROOT / "pi" / "figo" / "index.ts"
MODEL = ROOT / "tests" / "fixtures" / "pi_scripted_model.ts"
IDEA = ROOT / "examples" / "papers" / "tinyloop.md"
#: Seconds a test may wait on pi; the scripted model answers at once.
TIMEOUT_S = 120


class Pi:
    """pi in RPC mode: commands in on stdin, events out on stdout (docs/rpc.md)."""

    def __init__(
        self, cwd: Path, sessions: Path | None = None, *, session: Path | None = None,
        env: dict[str, str] | None = None,
    ) -> None:  # fmt: skip
        """``sessions`` keeps pi's session files there; without it pi keeps none.
        ``session`` opens that session file; ``env`` adds environment variables."""
        keep = ["--session-dir", str(sessions)] if sessions else ["--no-session"]
        if session is not None:
            keep += ["--session", str(session)]
        command = ["pi", "--mode", "rpc", *keep, "-e", str(EXTENSION),
                   "-e", str(MODEL), "--provider", "faux", "--model", "script"]  # fmt: skip
        self.process = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        env={**os.environ, **(env or {})})  # fmt: skip

    def send(self, command: dict) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(json.dumps(command).encode() + b"\n")
        self.process.stdin.flush()

    def call(self, command: dict) -> dict:
        """Send a command and return its response, skipping the events between."""
        self.send(command)
        for event in self.events():
            if event.get("type") == "response" and event.get("id") == command["id"]:
                return event
        raise AssertionError(f"no response to {command}")

    def until_figo_exits(self) -> None:
        for event in self.events():
            if _figo_exited(event):
                return
        raise AssertionError("figo did not finish")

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


def _paper(cwd: Path, *options: str, sessions: Path | None = None) -> Pi:
    """pi with ``/figo-paper`` sent: the spec phase of the toy idea."""
    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    running = Pi(cwd, sessions)
    message = " ".join(["/figo-paper", str(IDEA), "--stop-after-spec", *options])
    running.send({"id": "1", "type": "prompt", "message": message})
    return running


@pytest.fixture
def pi(tmp_path: Path, home: Path) -> Iterator[Pi]:
    # tmp_path as the working folder: pi asks no project-trust question there.
    running = _paper(tmp_path, "--no-ask")
    yield running
    running.close()


def _figure(project: Path) -> Path:
    """The current figure pack inside a project, or a standalone pack."""
    return resolve_pack(project).root


def _figo_exited(event: dict) -> bool:
    """The extension clears the run's status line once figo is gone."""
    return (
        event.get("method") == "setStatus"
        and event.get("statusKey") == "figo-run"
        and "statusText" not in event
    )


def test_paper_runs_the_spec_phase_in_pi(pi: Pi, home: Path) -> None:
    tools: list[tuple[str, bool]] = []
    statuses: list[str] = []
    notes: list[dict] = []
    for event in pi.events():
        if event.get("type") == "tool_execution_end":
            tools.append((event["toolName"], event["isError"]))
        if event.get("method") == "setStatus" and event.get("statusText"):
            statuses.append(event["statusText"])
        entry = event.get("entry") or {}
        if entry.get("customType") == "figo-note":
            notes.append(entry["data"])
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
    assert any("spec" in text for text in statuses)
    assert any("reading a skill" in text for text in statuses)
    assert any("confirming the brief" in text for text in statuses)
    summary = next(note for note in notes if note.get("kind") == "summary")
    labels = [label for label, _ in summary["facts"]]
    assert summary["tone"] == "error"
    assert {"status", "time", "error"} <= set(labels)
    (project,) = (home / "packs" / "paper").iterdir()
    pack = resolve_pack(project).root
    assert (pack / "notes" / "brief.md").read_text(
        encoding="utf-8"
    ) == "# Brief\n\n## Assumptions\n\n- None\n"
    assert not (pack.parent / "outside.txt").exists()
    (result,) = pack.glob(".figo/runs/*/result.json")
    record = json.loads(result.read_text(encoding="utf-8"))
    assert record["planner"] == "pi"
    assert record["tool_calls"] == {"read_skill": 1, "confirm_brief": 1}
    assert record["gate_refusals"] >= 1
    assert record["planner_stats"]["model"] == "faux/script"


def test_the_status_line_ticks_while_the_model_waits(
    tmp_path: Path, home: Path
) -> None:
    running = Pi(tmp_path, env={"FIGO_FAUX_DELAY_MS": "6000"})
    try:
        running.send(
            {
                "id": "1",
                "type": "prompt",
                "message": f"/figo-paper {IDEA} --no-ask --stop-after-spec",
            }
        )
        statuses = []
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append((time.monotonic(), event["statusText"]))
            if sum("waiting on model" in text for _, text in statuses) >= 2:
                break
    finally:
        running.close()
    waits = [t for t, text in statuses if "waiting on model" in text]
    assert len(waits) >= 2
    gaps = [b - a for a, b in pairwise(waits)]
    # The ticker is 1 s; a loaded full-suite run can delay a tick, so allow 3.5 s.
    assert max(gaps) < 3.5


def test_auto_mode_takes_the_recommendation(tmp_path: Path, home: Path) -> None:
    running = Pi(tmp_path)
    notes: list[dict] = []
    statuses: list[str] = []
    dialogs: list[str] = []
    try:
        running.send({"id": "mode", "type": "prompt", "message": "/figo-mode auto"})
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
                if entry["data"]["title"].startswith("Auto mode"):
                    break
        running.send({"id": "1", "type": "prompt", "message": f"/figo-paper {IDEA}"})
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
            if event.get("method") in ("select", "input"):
                dialogs.append(event["method"])
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
            if _figo_exited(event):
                break
        running.send({"id": "manual", "type": "prompt", "message": "/figo-mode manual"})
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
                if entry["data"]["title"].startswith("Manual mode"):
                    break
    finally:
        running.close()
    assert any(note["title"].startswith("Auto mode") for note in notes)
    auto_status = next(text for text in statuses if "auto mode" in text)
    manual_status = next(text for text in statuses if "manual mode" in text)
    assert "f2 to switch" in auto_status
    assert "f2 to switch" in manual_status
    assert not dialogs, "auto mode opened a dialog"
    assert any(note["title"].startswith("↳ auto: ") for note in notes)


def test_ask_without_a_run_keeps_the_status_clean(tmp_path: Path, home: Path) -> None:
    running = Pi(tmp_path)
    statuses: list[str] = []
    notes: list[dict] = []
    try:
        running.send(
            {"id": "1", "type": "prompt", "message": "/figo-ask what is figo?"}
        )
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
            if event.get("type") == "response" and event.get("id") == "1":
                break
    finally:
        running.close()
    assert not any(re.search(r"\d{4,}h", text) for text in statuses)
    assert not any("waiting on model" in text for text in statuses)
    assert any("answering your question" in text for text in statuses)
    assert any("manual mode" in text for text in statuses)
    answer = next(note for note in notes if note["title"].startswith("/figo-ask"))
    assert answer["facts"] == [["model", "faux/script"]]


def test_stopping_acks_then_ends_the_run(tmp_path: Path, home: Path) -> None:
    # The first model reply is held back so the stop lands mid-run.
    running = Pi(tmp_path, env={"FIGO_FAUX_DELAY_MS": "6000"})
    started = None
    statuses, notes, exited = [], [], None
    try:
        running.send(
            {
                "id": "1",
                "type": "prompt",
                "message": f"/figo-paper {IDEA} --no-ask --stop-after-spec",
            }
        )
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
                if started is None and "spec" in event["statusText"]:
                    started = time.monotonic()
                    running.send(
                        {
                            "id": "stop",
                            "type": "prompt",
                            "message": "/figo-stop",
                            "streamingBehavior": "steer",
                        }
                    )
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
            if _figo_exited(event) and started is not None:
                exited = time.monotonic() - started
                break
    finally:
        running.close()
    assert started is not None
    assert any("stopping" in text for text in statuses)
    assert any(note["title"] == "Stopped" for note in notes)
    assert exited is not None and exited < 2.0


def test_a_stubborn_child_is_forced(tmp_path: Path, home: Path) -> None:
    # The extension asks `figo commands` while loading; only the run ignores INT.
    real = ROOT / ".venv" / "bin" / "figo"
    script = tmp_path / "stubborn.sh"
    script.write_text(
        "\n".join(
            [
                "#!/bin/sh",
                'case "$1" in',
                f'  commands|choices) exec "{real}" "$@";;',
                "esac",
                "trap '' INT",
                "sleep 30",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    script.chmod(0o755)
    running = Pi(tmp_path, env={"FIGO_BIN": str(script)})
    started = None
    notes = []
    exited = None
    try:
        running.send({"id": "1", "type": "prompt", "message": f"/figo-paper {IDEA}"})
        for event in running.events():
            if (
                event.get("method") == "setStatus"
                and event.get("statusText")
                and "preparing the paper" in event["statusText"]
            ):
                started = time.monotonic()
                running.send({"id": "stop", "type": "prompt", "message": "/figo-stop"})
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
            if _figo_exited(event) and started is not None:
                exited = time.monotonic() - started
                break
    finally:
        running.close()
    assert started is not None
    assert any(note["title"] == "Stopped (forced)" for note in notes)
    assert exited is not None and exited < 8.0


def test_escape_asks_before_cancelling_and_keep_waiting_reopens(
    tmp_path: Path, home: Path
) -> None:
    running = Pi(tmp_path)
    waiting, statuses, notes = False, [], []
    question_title = None
    question_again = False
    kept = False
    try:
        running.send({"id": "1", "type": "prompt", "message": f"/figo-paper {IDEA}"})
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
                waiting = waiting or "waiting for you" in event["statusText"]
            if event.get("method") == "select":
                title = event.get("title")
                if title == "Cancel the whole run?":
                    # First Escape: keep the run and reopen the same question.
                    if not kept:
                        kept = True
                        value = "Keep waiting"
                    else:
                        value = "Cancel run"
                    running.send(
                        {
                            "type": "extension_ui_response",
                            "id": event["id"],
                            "value": value,
                        }
                    )
                else:
                    if question_title is None:
                        question_title = title
                    elif title == question_title:
                        question_again = True
                    running.send(
                        {
                            "type": "extension_ui_response",
                            "id": event["id"],
                            "cancelled": True,
                        }
                    )
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
            if _figo_exited(event):
                break
    finally:
        running.close()
    assert waiting
    assert kept, "Escape did not ask before cancelling"
    assert question_again, "Keep waiting did not reopen the question"
    # The body note is written once, not again on the reopened dialog.
    head = str(question_title).split("\n")[0]
    assert sum(note["title"] == head for note in notes) <= 1
    assert any(note["title"] == "Cancelled" for note in notes)
    (project,) = (home / "packs" / "paper").iterdir()
    pack = _figure(project)
    assert not (pack / "figure_spec.json").exists()


def test_a_new_session_stops_the_task_and_pi_lives_on(pi: Pi) -> None:
    for event in pi.events():
        # Mid-phase, replace the session (as /new or /reload do).
        if event.get("type") == "tool_execution_end":
            pi.send({"id": "2", "type": "new_session"})
            break
    replies = []
    cleared = set()
    for event in pi.events():
        # The new session clears the stopped task's progress board (figo web).
        if event.get("method") == "setWidget" and not event.get("widgetLines"):
            cleared.add(event.get("widgetKey"))
        if event.get("type") == "response" and event.get("id") == "2":
            # Asked after the old runtime is gone: pi still answers.
            pi.send({"id": "3", "type": "get_state"})
        if event.get("type") == "response" and event.get("id") == "3":
            replies.append(event)
            break
    assert replies and replies[0]["success"] is True
    assert pi.process.poll() is None
    assert "figo-progress" in cleared


def test_a_long_question_keeps_its_dialog_short(tmp_path: Path, home: Path) -> None:
    """confirm_brief asks with the whole brief; the dialog shows its first line."""
    pi = _paper(tmp_path)
    titles = []
    waiting = False
    try:
        for event in pi.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                waiting = waiting or "waiting for you" in event["statusText"]
            if event.get("method") == "select":
                titles.append(event["title"])
                reply = {"id": event["id"], "value": event["options"][0]}
                pi.send({"type": "extension_ui_response", **reply})
            if _figo_exited(event):
                break
    finally:
        pi.close()
    assert waiting, "the status line never said it was waiting for the user"
    assert titles, "no question reached pi"
    assert titles[0].startswith(
        "Here is everything the figure will follow. Is it right?"
    )
    assert "# Brief" not in titles[0]


def test_resuming_a_pack_goes_back_to_its_session(tmp_path: Path, home: Path) -> None:
    pi = _paper(tmp_path, "--no-ask", sessions=tmp_path / "sessions")
    try:
        pi.until_figo_exits()
        first = pi.call({"id": "s1", "type": "get_state"})["data"]
        (project,) = (home / "packs" / "paper").iterdir()
        pack = resolve_pack(project).root
        recorded = json.loads((pack / "pack.json").read_text(encoding="utf-8"))
        # The session is named after the figure pack, and the pack knows its session.
        assert first["sessionName"] == f"figo · {pack.name}"
        assert recorded["pi_session"] == first["sessionFile"]

        pi.call({"id": "n", "type": "new_session"})
        assert (
            pi.call({"id": "s2", "type": "get_state"})["data"]["sessionFile"]
            != first["sessionFile"]
        )
        pi.send(
            {
                "id": "r",
                "type": "prompt",
                "message": f"/figo-paper {pack} --no-ask --stop-after-spec",
            }
        )
        for event in pi.events():
            if (
                event.get("method") == "select"
                and event.get("title") == "Continue this pack?"
            ):
                pi.send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "value": "Resume",
                    }
                )
                break
        pi.until_figo_exits()
        back = pi.call({"id": "s3", "type": "get_state"})["data"]
    finally:
        pi.close()
    assert back["sessionFile"] == first["sessionFile"]


def test_a_pack_without_its_session_opens_with_a_recap(
    tmp_path: Path, home: Path
) -> None:
    first = _paper(tmp_path, "--no-ask")  # pi keeps no session: the pack records none
    try:
        first.until_figo_exits()
    finally:
        first.close()
    (project,) = (home / "packs" / "paper").iterdir()
    pack = _figure(project)
    pi = Pi(tmp_path, tmp_path / "sessions")
    try:
        pi.send(
            {
                "id": "r",
                "type": "prompt",
                "message": f"/figo-paper {pack} --no-ask --stop-after-spec",
            }
        )
        titles = []
        for event in pi.events():
            if (
                event.get("method") == "select"
                and event.get("title") == "Continue this pack?"
            ):
                pi.send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "value": "Resume",
                    }
                )
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                titles.append(entry["data"]["title"])
            if _figo_exited(event):
                break
    finally:
        pi.close()
    assert titles[0] == "Where this task stands"


def test_starting_new_leaves_the_old_pack(tmp_path: Path, home: Path) -> None:
    first = _paper(tmp_path, "--no-ask")
    try:
        first.until_figo_exits()
    finally:
        first.close()
    (old_project,) = (home / "packs" / "paper").iterdir()
    old = _figure(old_project)
    before = (old / "pack.json").read_bytes()

    running = Pi(tmp_path)
    try:
        running.send(
            {
                "id": "1",
                "type": "prompt",
                "message": f"/figo-paper {old} --no-ask --stop-after-spec",
            }
        )
        for event in running.events():
            if (
                event.get("method") == "select"
                and event.get("title") == "Continue this pack?"
            ):
                running.send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "value": "Start new",
                    }
                )
            elif event.get("method") == "input":
                running.send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "value": str(IDEA),
                    }
                )
            if _figo_exited(event):
                break
    finally:
        running.close()
    assert (old / "pack.json").read_bytes() == before
    assert len(list((home / "packs" / "paper").iterdir())) == 2


def test_archiving_from_the_picker_hides_the_pack(tmp_path: Path, home: Path) -> None:
    first = _paper(tmp_path, "--no-ask")
    try:
        first.until_figo_exits()
    finally:
        first.close()
    (project,) = (home / "packs" / "paper").iterdir()
    pack = _figure(project)

    running = Pi(tmp_path)
    archived = False
    try:
        running.send(
            {
                "id": "1",
                "type": "prompt",
                "message": f"/figo-paper {pack} --no-ask",
            }
        )
        for event in running.events():
            if (
                event.get("method") == "select"
                and event.get("title") == "Continue this pack?"
            ):
                running.send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "value": "Archive",
                    }
                )
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                archived = archived or entry["data"]["title"].startswith("Archived ")
            if archived:
                break
    finally:
        running.close()
    data = json.loads((pack / "pack.json").read_text(encoding="utf-8"))
    assert data["archived"] is True


def test_a_failed_figo_shows_one_line(tmp_path: Path, home: Path) -> None:
    real = ROOT / ".venv" / "bin" / "figo"
    script = tmp_path / "failing.sh"
    script.write_text(
        "\n".join(
            [
                "#!/bin/sh",
                'case "$1" in',
                f'  commands|choices) exec "{real}" "$@";;',
                "esac",
                "echo boom >&2",
                "exit 1",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    script.chmod(0o755)

    running = Pi(tmp_path, env={"FIGO_BIN": str(script)})
    failed, statuses = None, []
    try:
        running.send({"id": "1", "type": "prompt", "message": f"/figo-paper {IDEA}"})
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note" and entry["data"][
                "title"
            ].startswith("figo failed"):
                failed = entry["data"]
            if failed and any("error" in text for text in statuses):
                break
    finally:
        running.close()
    assert failed is not None
    assert failed["title"] == "figo failed (exit 1)"
    assert failed["tone"] == "error"
    assert failed["lines"][0] == "boom"
    assert failed["facts"][0][0] == "log"


def test_one_run_at_a_time(tmp_path: Path, home: Path) -> None:
    running = Pi(tmp_path, env={"FIGO_FAUX_DELAY_MS": "6000"})
    warned = False
    try:
        running.send(
            {
                "id": "1",
                "type": "prompt",
                "message": f"/figo-paper {IDEA} --no-ask --stop-after-spec",
            }
        )
        started = False
        for event in running.events():
            if (
                event.get("method") == "setStatus"
                and event.get("statusText")
                and not started
            ):
                started = True
                running.send(
                    {
                        "id": "2",
                        "type": "prompt",
                        "message": f"/figo-paper {IDEA}",
                        "streamingBehavior": "steer",
                    }
                )
            if event.get("method") == "notify":
                warned = warned or "A figure task is running" in json.dumps(event)
            if warned:
                break
    finally:
        running.close()
    assert warned


def test_a_task_cut_off_by_quitting_pi_is_paused_and_its_pack_kept(
    tmp_path: Path, home: Path
) -> None:
    sessions = tmp_path / "sessions"
    first = _paper(tmp_path, "--no-ask", sessions=sessions)
    try:
        for event in first.events():
            # Mid-phase, pi goes away (the user quits it); figo goes with it.
            if event.get("type") == "tool_execution_end":
                break
        session = first.call({"id": "s", "type": "get_state"})["data"]["sessionFile"]
    finally:
        first.close()
    (project,) = (home / "packs" / "paper").iterdir()
    pack = _figure(project)
    spec = pack / "figure_spec.json"
    before = spec.read_bytes() if spec.is_file() else None

    # The session reopened: it says the task is paused, and its model, told so,
    # still may not write into the pack.
    pi = Pi(
        tmp_path,
        sessions,
        session=Path(session),
        env={
            "FIGO_FAUX_CALL": json.dumps(
                {"name": "write", "arguments": {"path": str(spec), "content": "{}"}}
            )
        },
    )
    try:
        writes = []
        pi.send({"id": "p", "type": "prompt", "message": "continue"})
        for event in pi.events():
            if (
                event.get("type") == "tool_execution_end"
                and event["toolName"] == "write"
            ):
                writes.append(event)
            if event.get("type") == "agent_end":
                break
    finally:
        pi.close()
    # A note appended while the session opens is not streamed over RPC; the
    # session file holds it, and the terminal shows it when the session loads.
    lines = Path(session).read_text(encoding="utf-8").splitlines()
    notes = [
        entry["data"]["title"]
        for entry in map(json.loads, lines)
        if entry.get("customType") == "figo-note"
    ]
    assert "Figure task paused" in notes
    assert writes and writes[0]["isError"] is True
    assert "read-only" in json.dumps(writes[0]["result"])
    assert (spec.read_bytes() if spec.is_file() else None) == before


def _notes(pi: Pi, until: str) -> list[dict]:
    """The notes figo writes into the session, up to the one titled ``until``."""
    found = []
    for event in pi.events():
        entry = event.get("entry") or {}
        if entry.get("customType") == "figo-note":
            found.append(entry["data"])
            if entry["data"]["title"].startswith(until):
                return found
        if event.get("method") == "confirm":
            # The user says no to whatever asks first.
            pi.send(
                {"type": "extension_ui_response", "id": event["id"], "confirmed": False}
            )
    raise AssertionError(f"no note {until!r}; saw {found}")


def test_figo_commands_run_from_pi_and_ask_before_acting(
    tmp_path: Path, home: Path
) -> None:
    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    pi = Pi(tmp_path)
    try:
        # The image models: listed with their keys hidden; switching asks first.
        pi.send({"id": "3", "type": "prompt", "message": "/figo-Imager show"})
        (models,) = _notes(pi, "/figo-Imager show")
        assert "| 1 | test-image |" in models["markdown"]
        assert "sk-test" not in models["markdown"]
        pi.send({"id": "4", "type": "prompt", "message": "/figo-Imager use 1"})
        (declined,) = _notes(pi, "/figo-Imager use")
        assert declined["lines"] == ["The user declined."]
    finally:
        pi.close()


def test_status_while_running_shows_the_phase_and_cost(
    tmp_path: Path, home: Path
) -> None:
    running = Pi(tmp_path, env={"FIGO_FAUX_DELAY_MS": "6000"})
    note = None
    try:
        running.send(
            {
                "id": "1",
                "type": "prompt",
                "message": f"/figo-paper {IDEA} --no-ask --stop-after-spec",
            }
        )
        asked = False
        for event in running.events():
            if (
                not asked
                and event.get("method") == "setStatus"
                and "spec" in event.get("statusText", "")
            ):
                asked = True
                running.send(
                    {
                        "id": "s",
                        "type": "prompt",
                        "message": "/figo-status",
                        "streamingBehavior": "steer",
                    }
                )
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note" and entry["data"][
                "title"
            ].startswith("Status of "):
                note = entry["data"]
                break
    finally:
        running.close()
    assert note is not None
    facts = dict(note["facts"])
    assert facts["status"] == "running"
    assert {"step", "time", "agent cost", "pack"} <= set(facts)


def test_status_shows_a_finished_pack_by_path(tmp_path: Path, home: Path) -> None:
    running = _paper(tmp_path, "--no-ask")
    try:
        running.until_figo_exits()
        (project,) = (home / "packs" / "paper").iterdir()
        pack = _figure(project)
        running.send(
            {"id": "s", "type": "prompt", "message": f"/figo-status {project}"}
        )
        note = None
        for event in running.events():
            entry = event.get("entry") or {}
            if (
                entry.get("customType") == "figo-note"
                and entry["data"]["title"] == f"Status of {pack.name}"
            ):
                note = entry["data"]
                break
    finally:
        running.close()
    assert note is not None
    assert {"status", "next", "log"} <= {label for label, _ in note["facts"]}


def test_history_lists_the_packs_and_their_state(tmp_path: Path, home: Path) -> None:
    running = _paper(tmp_path, "--no-ask")
    try:
        running.until_figo_exits()
        (project,) = (home / "packs" / "paper").iterdir()
        pack = _figure(project)
        running.send({"id": "h", "type": "prompt", "message": "/figo-history"})
        note = None
        for event in running.events():
            entry = event.get("entry") or {}
            if (
                entry.get("customType") == "figo-note"
                and entry["data"]["title"] == "Figure packs"
            ):
                note = entry["data"]
                break
    finally:
        running.close()
    assert note is not None
    value = next(value for label, value in note["facts"] if label == project.name)
    assert str(pack) in value


def test_revise_saves_the_edited_spec_without_running(tmp_path: Path) -> None:
    pack = tmp_path / "pack"
    pack.mkdir()
    (pack / "pack.json").write_text("{}", encoding="utf-8")
    spec = pack / "figure_spec.json"
    spec.write_text('{"old": true}', encoding="utf-8")
    running = Pi(tmp_path)
    saved = False
    try:
        running.send({"id": "r", "type": "prompt", "message": f"/figo-revise {pack}"})
        for event in running.events():
            if event.get("method") == "editor":
                running.send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "value": '{"new": true}',
                    }
                )
            elif event.get("method") == "confirm":
                running.send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "confirmed": False,
                    }
                )
            entry = event.get("entry") or {}
            if (
                entry.get("customType") == "figo-note"
                and entry["data"]["title"] == "Spec saved"
            ):
                saved = True
                break
    finally:
        running.close()
    assert saved
    assert spec.read_text(encoding="utf-8") == '{"new": true}'
    backup = pack / ".figo" / "figure_spec.before-revise.json"
    assert backup.read_text(encoding="utf-8") == '{"old": true}'


def test_view_renders_the_current_figure(tmp_path: Path, home: Path) -> None:
    running = _paper(tmp_path, "--no-ask")
    try:
        running.until_figo_exits()
        (project,) = (home / "packs" / "paper").iterdir()
        pack = _figure(project)
        (pack / "figure.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20">'
            '<rect width="20" height="20" fill="#ffffff"/>'
            '<circle cx="10" cy="10" r="4" fill="#333333"/></svg>',
            encoding="utf-8",
        )
        running.send({"id": "v", "type": "prompt", "message": f"/figo-view {project}"})
        note = None
        for event in running.events():
            entry = event.get("entry") or {}
            if (
                entry.get("customType") == "figo-note"
                and entry["data"]["title"] == f"Current figure: {project.name}"
            ):
                note = entry["data"]
                break
    finally:
        running.close()
    assert note is not None
    assert note["images"] and Path(note["images"][0]).is_file()


@pytest.mark.parametrize(
    ("arguments", "error", "text"),
    [({"command": "Imager show"}, False, "| 1 | test-image |"),
     ({"command": "pack check"}, True, "pack is required")],
)  # fmt: skip
def test_the_chat_model_runs_figo_commands_through_its_tool(
    tmp_path: Path, home: Path, arguments: dict, error: bool, text: str
) -> None:
    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    call = {"name": "figo_command", "arguments": arguments}
    pi = Pi(tmp_path, env={"FIGO_FAUX_CALL": json.dumps(call)})
    try:
        pi.send({"id": "p", "type": "prompt", "message": "what do you remember?"})
        for event in pi.events():
            if (
                event.get("type") == "tool_execution_end"
                and event["toolName"] == "figo_command"
            ):
                break
        else:
            raise AssertionError("figo_command never ran")
    finally:
        pi.close()
    assert event["isError"] is error
    assert text in json.dumps(event["result"])


def test_the_agents_python_in_a_phase_is_figos(tmp_path: Path, home: Path) -> None:
    """The agent's bash gets figo's Python first on PATH for the phase, so a
    script it writes imports figo's libraries whatever the user's python is."""
    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    # A user's own python first on PATH, as a conda base would be.
    own = tmp_path / "own-bin"
    own.mkdir()
    (own / "python").write_text("#!/bin/sh\necho not-figos-python\n", encoding="utf-8")
    (own / "python").chmod(0o755)
    script = "import sys, httpx; print(sys.executable)"
    call = {"name": "bash", "arguments": {"command": f'python -c "{script}"'}}
    running = Pi(
        tmp_path,
        env={
            "FIGO_FAUX_CALL": json.dumps(call),
            "PATH": f"{own}{os.pathsep}{os.environ['PATH']}",
        },
    )
    message = f"/figo-paper {IDEA} --stop-after-spec --no-ask"
    try:
        running.send({"id": "1", "type": "prompt", "message": message})
        for event in running.events():
            if (
                event.get("type") == "tool_execution_end"
                and event["toolName"] == "bash"
            ):
                break
        else:
            raise AssertionError("the bash call never ran")
    finally:
        running.close()
    output = json.dumps(event["result"])
    assert event["isError"] is False, output
    assert "not-figos-python" not in output
    # figo runs from the environment the tests run in: the checkout's .venv,
    # or /opt/venv in the Docker image (UV_PROJECT_ENVIRONMENT).
    assert str(Path(sys.executable).parent / "python") in output
