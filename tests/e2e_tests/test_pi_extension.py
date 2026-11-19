"""The pi extension end to end: real pi, the real extension, figo as its child.

pi runs in RPC mode with a scripted model (``tests/fixtures/pi_scripted_model.ts``),
so the test needs no network or credentials. ``/paper`` starts figo with
``--planner pi``; the spec phase then runs in the pi session. The test checks
that figo's tools reach the model, that pi's own file tools are held to the
pack, that the gate decides when the phase ends, and that the run record
says so. Skipped when ``pi`` is not installed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from tests.unit_tests.conftest import TEST_CONFIG

ROOT = Path(__file__).resolve().parents[2]
EXTENSION = ROOT / "pi" / "figo" / "index.ts"
MODEL = ROOT / "tests" / "fixtures" / "pi_scripted_model.ts"
IDEA = ROOT / "examples" / "papers" / "tinyloop.md"
#: Seconds the whole run may take; the scripted model answers at once.
TIMEOUT_S = 120


def test_paper_runs_the_spec_phase_in_pi(tmp_path: Path, monkeypatch) -> None:
    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.toml").write_text(TEST_CONFIG, encoding="utf-8")
    monkeypatch.setenv("FIGO_HOME", str(home))
    command = ["pi", "--mode", "rpc", "--no-session", "-e", str(EXTENSION),
               "-e", str(MODEL), "--provider", "faux", "--model", "script"]  # fmt: skip
    # tmp_path as the working folder: pi asks no project-trust question there.
    pi = subprocess.Popen(command, cwd=tmp_path, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)  # fmt: skip
    assert pi.stdin is not None and pi.stdout is not None
    prompt = f"/paper {IDEA} --no-ask --stop-after-spec"
    pi.stdin.write(
        json.dumps({"id": "1", "type": "prompt", "message": prompt}).encode() + b"\n"
    )
    pi.stdin.flush()
    tools: list[tuple[str, bool]] = []
    deadline = time.monotonic() + TIMEOUT_S
    try:
        while time.monotonic() < deadline and (line := pi.stdout.readline()):
            event = json.loads(line)
            if event.get("type") == "tool_execution_end":
                tools.append((event["toolName"], event["isError"]))
            # figo has exited once the extension clears its status line.
            if event.get("method") == "setStatus" and "statusText" not in event:
                break
    finally:
        pi.stdin.close()
        pi.terminate()
        pi.wait(timeout=30)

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
