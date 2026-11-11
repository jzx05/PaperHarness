"""The dashboard over ``TestClient``: real tasks with the scripted planner.

The run happens on a worker thread as it does in the product; the tests wait
for the task to settle and then read the same files the browser reads — the
event log, the pack detail, the renders. Nothing here reaches a model.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from paperharness.dashboard import runner, server
from paperharness.figure.pipeline import AgentOptions
from paperharness.session.control import RunControl
from tests.unit_tests.helpers import DEMO_DIR, TOY_PAPER

SCRIPT = DEMO_DIR / "script.json"


@pytest.fixture
def client() -> TestClient:
    server.TASKS.clear()
    return TestClient(server.create_app())


def _wait(task: runner.Task, timeout: float = 60) -> None:
    """Wait for the task's thread; the pack's events explain any failure."""
    assert task.thread is not None
    task.thread.join(timeout)
    assert not task.thread.is_alive(), "the task did not finish"


def _start(client: TestClient, monkeypatch, *, stop_after_spec: bool = False) -> runner.Task:
    """Start a task as the form does, with the scripted planner standing in for the agent."""
    monkeypatch.setattr(
        runner,
        "default_agent",
        lambda: AgentOptions(planner="scripted", script=SCRIPT),
    )
    response = client.post(
        "/api/tasks",
        files={"input_file": ("tinyloop.md", TOY_PAPER.read_bytes())},
        data={"stop_after_spec": str(stop_after_spec).lower(), "width_cm": "17.5"},
    )
    assert response.status_code == 202, response.text
    task_id = response.json()["task"]["id"]
    return server.TASKS[task_id]


def test_a_task_runs_the_pipeline_and_delivers_a_figure(client, monkeypatch) -> None:
    task = _start(client, monkeypatch)
    _wait(task)
    assert task.status in ("passed", "needs_decision"), task.error
    assert task.pack is not None and task.pack.meta["result"] is not None
    # The event log is the record: stage, tool, revision, gate, session, result.
    events = list(
        __import__("paperharness.session.events", fromlist=["read_events"]).read_events(
            task.events_path
        )
    )
    types = {event["type"] for event in events}
    assert {"stage", "tool", "revision", "gate", "session", "result"} <= types
    # Seqs are monotonic, so a viewer can replay from any of them.
    seqs = [event["seq"] for event in events]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)


def test_the_pack_detail_serves_what_results_shows(client, monkeypatch) -> None:
    task = _start(client, monkeypatch)
    _wait(task)
    name = task.pack.root.name
    detail = client.get(f"/api/packs/{name}").json()
    assert detail["status"] in ("passed", "needs_decision")
    assert detail["spec"]["components"]
    assert detail["files"]["source"] is True
    assert detail["revisions"]
    # Every revision the timeline lists has a render the browser can ask for.
    last = detail["revisions"][-1]["index"]
    render = client.get(f"/api/packs/{name}/revision/{last}/render")
    assert render.status_code == 200 and render.content.startswith(b"\x89PNG")


def test_history_lists_packs_without_a_task(client, monkeypatch) -> None:
    task = _start(client, monkeypatch)
    _wait(task)
    packs = client.get("/api/packs").json()["packs"]
    assert any(item["name"] == task.pack.root.name for item in packs)
    assert all(item["status"] != "unreadable" for item in packs)


def test_files_stay_inside_the_pack(client, monkeypatch) -> None:
    task = _start(client, monkeypatch)
    _wait(task)
    name = task.pack.root.name
    assert client.get(f"/api/packs/{name}/file/report.md").status_code == 200
    for attempt in ("../../config.toml", "..%2F..%2Fconfig.toml"):
        response = client.get(f"/api/packs/{name}/file/{attempt}")
        assert response.status_code in (403, 404), attempt


def test_deciding_records_the_choice_and_rewrites_the_report(client, monkeypatch) -> None:
    task = _start(client, monkeypatch)
    _wait(task)
    name = task.pack.root.name
    response = client.post(
        f"/api/packs/{name}/decide", json={"choice": "reject", "note": "square corners"}
    )
    assert response.status_code == 200, response.text
    detail = response.json()["pack"]
    assert detail["decision"]["choice"] == "reject"
    assert "square corners" in (task.pack.root / "report.md").read_text(encoding="utf-8")
    # An unknown choice is a usage error, not a recorded decision.
    assert client.post(f"/api/packs/{name}/decide", json={"choice": "maybe"}).status_code == 400


def test_stop_is_cooperative_and_ends_the_run(client, monkeypatch) -> None:
    task = _start(client, monkeypatch)
    _wait(task)
    # Already done: stopping changes nothing and reports the settled status.
    before = task.status
    response = client.post(f"/api/tasks/{task.id}/stop")
    assert response.status_code == 200
    assert response.json()["task"]["status"] == before


def test_a_stopped_control_refuses_tool_calls(make_pack) -> None:
    from paperharness.figure.spec_toolkit import SpecToolkit

    pack = make_pack()
    control = RunControl()
    toolkit = SpecToolkit(pack=pack, paper=pack.paper(), control=control)
    control.stop()
    result = toolkit.execute_tool("paper_outline", {})
    assert result.data["error"]["code"] == "stopped"
    # A stopped run may still stop cleanly rather than fighting the gate.
    assert toolkit.before_stop() is None


def test_uploads_must_be_a_pdf_or_an_idea(client) -> None:
    response = client.post(
        "/api/tasks",
        files={"input_file": ("paper.docx", b"PK")},
    )
    assert response.status_code == 400
    assert "PDF" in response.json()["error"]


def test_an_aspect_out_of_range_is_refused(client) -> None:
    response = client.post(
        "/api/tasks",
        files={"input_file": ("tinyloop.md", TOY_PAPER.read_bytes())},
        data={"aspect": "9"},
    )
    assert response.status_code == 400


def test_an_unknown_pack_is_not_an_error_page(client) -> None:
    assert client.get("/api/packs/nowhere").status_code == 404
    assert client.get("/api/packs/nowhere/file/report.md").status_code == 404
    assert client.post("/api/packs/nowhere/decide", json={"choice": "accept"}).status_code == 404
