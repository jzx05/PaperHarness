"""The pi process behind ``figo web``: its command, its JSONL framing, its life."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from figo.web.rpc import PiProcess, pi_argv
from figo.web.settings import Settings

FAKE = Path(__file__).with_name("fake_pi.py")


def _fake(tmp_path: Path, scenario: dict) -> PiProcess:
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(scenario, ensure_ascii=False), encoding="utf-8")
    pi = PiProcess([sys.executable, str(FAKE), str(path)], cwd=tmp_path,
                   env={"FAKE_PI_LOG": str(tmp_path / "sent.jsonl")})  # fmt: skip
    pi.start()
    return pi


def test_records_split_only_on_newline(tmp_path: Path) -> None:
    # A JSON string may hold U+2028 and U+2029; only LF ends a record.
    text = "line separator paragraph"
    pi = _fake(tmp_path, {"start": [{"type": "note", "text": text}]})
    try:
        first = next(pi.records())
        assert first == {"type": "note", "text": text}
    finally:
        pi.stop()


def test_a_command_reaches_pi_and_its_response_comes_back(tmp_path: Path) -> None:
    pi = _fake(tmp_path, {})
    try:
        pi.send({"id": "1", "type": "get_state", "note": "科研项目"})
        response = next(pi.records())
        assert response["type"] == "response" and response["id"] == "1"
        sent = (tmp_path / "sent.jsonl").read_text(encoding="utf-8")
        assert "科研项目" in sent  # sent as UTF-8, not escaped away
    finally:
        pi.stop()


def test_stop_ends_the_process(tmp_path: Path) -> None:
    pi = _fake(tmp_path, {})
    assert pi.alive
    pi.stop()
    assert not pi.alive


def test_records_end_when_pi_exits(tmp_path: Path) -> None:
    pi = _fake(tmp_path, {})
    pi.send({"type": "exit"})
    deadline = time.monotonic() + 5
    assert list(pi.records()) == []
    while pi.alive and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not pi.alive


def test_pi_runs_the_extension_in_rpc_mode(isolated_home: Path) -> None:
    settings = Settings.load()
    argv = pi_argv(settings)
    assert Path(argv[0]).name.startswith("pi") and argv[1:3] == ["--mode", "rpc"]
    assert ["-e", str(settings.extension)] == argv[
        argv.index("-e") : argv.index("-e") + 2
    ]
    assert str(settings.sessions) == argv[argv.index("--session-dir") + 1]
    # Project trust is granted for this process only: no prompt pi cannot show.
    assert "--approve" in argv
    # The user's own extensions stay out: the figo package pi has installed
    # would register figo's commands a second time, and pi refuses to start.
    assert argv.index("-ne") < argv.index("-e")
