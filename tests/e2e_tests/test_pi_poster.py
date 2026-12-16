"""``/figo-poster`` in a real pi: the extension, figo as its child, a scripted model.

The pack is past its brief and template steps, so ``/figo-poster <pack>``
resumes at the fill. The model writes one card; figo measures the poster on the write (pi's
``tool_result`` hook), the gate passes, and the phase ends when the model
answers in text.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from tests.e2e_tests.test_pi_extension import Pi, _figo_exited, home  # noqa: F401
from tests.unit_tests.figo.poster.test_toolkit import PICTURE, _run


def test_poster_fills_a_card_in_pi(tmp_path: Path, home: Path) -> None:  # noqa: F811
    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    run = _run(tmp_path)
    card = PICTURE + '<p data-spec-id="gain">A 42% gain.</p>'
    call = {"name": "write", "arguments": {"path": "cards/a.html", "content": card}}
    running = Pi(tmp_path, env={"FIGO_FAUX_CALL": json.dumps(call)})
    try:
        running.send({"id": "1", "type": "prompt", "message": f"/figo-poster {run}"})
        tools = []
        statuses = []
        notes = []
        asked = []
        for event in running.events():
            # Going on with a pack asks first, as /figo-paper does.
            if (
                event.get("type") == "extension_ui_request"
                and event.get("title") == "Continue this pack?"
            ):
                asked.append(event["options"])
                running.send({"type": "extension_ui_response", "id": event["id"],
                              "value": "Resume"})  # fmt: skip
            if event.get("type") == "tool_execution_end":
                tools.append((event["toolName"], event["isError"]))
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append(event["statusText"])
            entry = event.get("entry") or {}
            if entry.get("customType") == "figo-note":
                notes.append(entry["data"])
            if _figo_exited(event):
                break
    finally:
        running.close()

    assert asked == [["Resume", "Start new", "Archive"]]
    assert tools == [("write", False)]
    assert any("fill" in text for text in statuses)
    assert any("gate passed" in text for text in statuses)
    summary = next(note for note in notes if note.get("kind") == "summary")
    assert ["gate", "passed"] in summary["facts"]
    assert {"agent cost", "next", "file"} <= {label for label, _ in summary["facts"]}
    history = json.loads((run / "history.json").read_text(encoding="utf-8"))
    assert history[-1]["side"] == {"a": 0, "b": 0}
    (result,) = run.glob("sessions/*/result.json")
    outcome = json.loads(result.read_text(encoding="utf-8"))
    assert outcome["passed"] and outcome["gate_refusals"] == 0
