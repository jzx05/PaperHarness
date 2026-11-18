"""The dashboard over ``TestClient``: real tasks with the scripted planner.

The run happens on a worker thread as it does in the product; the tests wait
for the task to settle and then read the same files the browser reads — the
event log, the pack detail, the renders. Nothing here reaches a model.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from paperharness.dashboard import runner, server
from paperharness.figure.intent import DefaultAsker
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


def _start(
    client: TestClient,
    monkeypatch,
    *,
    stop_after_spec: bool = False,
    choose_on_page: bool = False,
) -> runner.Task:
    """Start a task as the form does, with the scripted planner standing in for the agent.

    The blueprint is taken as recommended unless ``choose_on_page``, where the
    test answers the page's question itself.
    """
    chooser = None if choose_on_page else DefaultAsker()
    monkeypatch.setattr(
        runner,
        "default_agent",
        lambda: AgentOptions(planner="scripted", script=SCRIPT, chooser=chooser),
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
    assert detail["files"]["source"] == "figure.svg"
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


def test_deciding_records_the_choice_and_rewrites_the_report(
    client, monkeypatch
) -> None:
    task = _start(client, monkeypatch)
    _wait(task)
    name = task.pack.root.name
    response = client.post(
        f"/api/packs/{name}/decide", json={"choice": "reject", "note": "square corners"}
    )
    assert response.status_code == 200, response.text
    detail = response.json()["pack"]
    assert detail["decision"]["choice"] == "reject"
    assert "square corners" in (task.pack.root / "report.md").read_text(
        encoding="utf-8"
    )
    # An unknown choice is a usage error, not a recorded decision.
    assert (
        client.post(f"/api/packs/{name}/decide", json={"choice": "maybe"}).status_code
        == 400
    )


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
    assert (
        client.post("/api/packs/nowhere/decide", json={"choice": "accept"}).status_code
        == 404
    )


# ---------------------------------------------------------------------------
# arXiv and LaTeX inputs
# ---------------------------------------------------------------------------


def _scripted(monkeypatch) -> None:
    monkeypatch.setattr(
        runner,
        "default_agent",
        lambda: AgentOptions(planner="scripted", script=SCRIPT, chooser=DefaultAsker()),
    )


def test_an_arxiv_id_starts_a_run_that_delivers_a_figure(
    client, monkeypatch, tmp_path
) -> None:
    """The whole path from a typed ID: fetch, read the LaTeX, then both sessions."""
    from tests.unit_tests.arxiv_double import Arxiv

    network = Arxiv(tmp_path)
    monkeypatch.setattr(
        "paperharness.sources.acquire.default_arxiv_client",
        lambda: network.client(tmp_path),
    )
    _scripted(monkeypatch)
    response = client.post(
        "/api/tasks", data={"arxiv": "https://arxiv.org/abs/2605.99999"}
    )
    assert response.status_code == 202, response.text
    task = server.TASKS[response.json()["task"]["id"]]
    _wait(task)
    assert task.pack is not None, task.error
    # Named after the paper's title, not after a file the user never had.
    assert task.pack.root.name.endswith("tiny-loop-for-graphs")
    assert task.pack.meta["inputs"]["kind"] == "arxiv"
    assert task.pack.meta["inputs"]["text_from"] == "latex"
    assert task.pack.meta["result"] is not None  # delivered
    assert task.phase == ""  # the pre-pack phase is cleared once the pack exists
    detail = client.get(f"/api/packs/{task.pack.root.name}").json()
    assert detail["inputs"]["source"] == "arXiv:2605.99999v1"


def test_the_pre_pack_phase_is_visible_while_the_paper_is_fetched(
    client, monkeypatch
) -> None:
    import threading

    gate, seen = threading.Event(), {}

    def slow(source, **kwargs):
        # While create_pack runs, no pack and no event log exist yet.
        seen["phase"] = next(iter(server.TASKS.values())).phase
        seen["summary"] = client.get(f"/api/tasks/{next(iter(server.TASKS))}").json()[
            "task"
        ]
        gate.set()
        raise RuntimeError("stop here")

    monkeypatch.setattr("paperharness.figure.pipeline.create_pack", slow)
    _scripted(monkeypatch)
    response = client.post("/api/tasks", data={"arxiv": "2605.99999"})
    assert response.status_code == 202
    task = server.TASKS[response.json()["task"]["id"]]
    _wait(task)
    assert gate.is_set() and "arXiv" in seen["phase"] and "2605.99999" in seen["phase"]
    assert seen["summary"]["phase"] == seen["phase"] and seen["summary"]["pack"] is None
    assert task.status == "failed" and "stop here" in task.error


def test_a_latex_archive_upload_becomes_a_pack(client, monkeypatch, tmp_path) -> None:
    from tests.unit_tests.arxiv_double import project_files
    from tests.unit_tests.helpers import tarball

    _scripted(monkeypatch)
    response = client.post(
        "/api/tasks",
        files={"input_file": ("paper.tar.gz", tarball(project_files(tmp_path)))},
    )
    assert response.status_code == 202, response.text
    task = server.TASKS[response.json()["task"]["id"]]
    _wait(task)
    assert task.pack is not None, task.error
    assert (
        task.pack.meta["inputs"]["kind"] == "latex" and not task.pack.pdf_path.exists()
    )


def test_the_paper_is_a_file_or_an_arxiv_id_never_both_or_neither(
    client, tmp_path
) -> None:
    neither = client.post("/api/tasks", data={})
    assert neither.status_code == 400 and "one of the two" in neither.json()["error"]
    both = client.post(
        "/api/tasks",
        files={"input_file": ("tinyloop.md", TOY_PAPER.read_bytes())},
        data={"arxiv": "2605.11987"},
    )
    assert both.status_code == 400 and "one of the two" in both.json()["error"]
    # Neither request started anything.
    assert not server.TASKS


@pytest.mark.parametrize(
    "typed", ["not an id", "2605", "https://example.com/abs/2605.11987", "paper.pdf"]
)
def test_something_that_is_not_an_arxiv_id_is_refused_at_the_door(
    client, typed: str
) -> None:
    response = client.post("/api/tasks", data={"arxiv": typed})
    assert response.status_code == 400 and "not an arXiv ID" in response.json()["error"]
    assert not server.TASKS


def test_upload_suffixes_follow_what_the_command_line_accepts(client) -> None:
    for name in ("a.docx", "a.exe", "a"):
        assert (
            client.post("/api/tasks", files={"input_file": (name, b"x")}).status_code
            == 400
        )


def test_the_blueprint_is_chosen_on_the_page(client, monkeypatch) -> None:
    import time

    task = _start(client, monkeypatch, choose_on_page=True)
    question = None
    for _ in range(300):
        question = client.get(f"/api/tasks/{task.id}").json()["task"]["question"]
        if question:
            break
        time.sleep(0.1)
    assert question is not None, task.error
    assert question["options"][0].startswith("c1:")
    refused = client.post(
        f"/api/tasks/{task.id}/answer", json={"id": "q-other", "option": 0}
    )
    assert refused.status_code == 409
    for body in ({"id": question["id"], "option": "abc"}, [1]):
        bad = client.post(f"/api/tasks/{task.id}/answer", json=body)
        assert bad.status_code == 400
    answered = client.post(
        f"/api/tasks/{task.id}/answer", json={"id": question["id"], "option": 0}
    )
    assert answered.status_code == 200, answered.text
    _wait(task)
    assert task.status in ("passed", "needs_decision"), task.error
    blueprint = task.pack.meta["blueprint"]
    assert blueprint["chosen"] == "c1" and blueprint["chosen_by"] == "user"
    assert (
        client.get(f"/api/packs/{task.pack.root.name}").json()["files"]["blueprint"]
        == "blueprint/blueprint.png"
    )


def test_the_form_takes_style_references_and_a_built_in_style(
    client, monkeypatch
) -> None:
    from tests.unit_tests.helpers import make_png

    styles = client.get("/api/styles").json()["styles"]
    assert {"name": "line-art", "title": "Line Art"} in styles
    monkeypatch.setattr(
        runner,
        "default_agent",
        lambda: AgentOptions(planner="scripted", script=SCRIPT, chooser=DefaultAsker()),
    )
    paper = ("input_file", ("tinyloop.md", TOY_PAPER.read_bytes()))
    refused = client.post("/api/tasks", files=[paper], data={"style_preset": "comic"})
    assert refused.status_code == 400
    response = client.post(
        "/api/tasks",
        files=[paper, ("references", ("look.png", make_png(30, 20, (0, 90, 0))))],
        data={"style_preset": "line-art"},
    )
    assert response.status_code == 202, response.text
    task = server.TASKS[response.json()["task"]["id"]]
    _wait(task)
    assert task.pack is not None and task.pack.options.style_preset == "line-art"
    assert (task.pack.references_dir / "ref-1.png").is_file()
    name = task.pack.root.name
    kept = client.post(f"/api/packs/{name}/favorite", json={"candidate": "c1"})
    assert kept.status_code == 200 and kept.json()["favorite"].endswith("-c1.png")
    assert client.post("/api/packs/none/favorite", json={}).status_code == 404


def test_the_library_page_reviews_figures_doubtful_first(client, tmp_path) -> None:
    from paperharness.library.store import Exemplar, Library

    library = Library.default()
    png = (DEMO_DIR / "blueprint.png").read_bytes()
    for name in ("a", "b"):
        library.add(Exemplar(f"src/{name}", f"Paper {name}", f"Caption {name}"), png)
    library.get("src/b").quality = {"short_side": 100.0, "edge": 10.0}  # flagged
    library.save()
    page = client.get("/api/library").json()
    assert [i["id"] for i in page["items"]] == ["src/b", "src/a"]
    assert page["items"][0]["flags"] == ["small", "blurry"]
    assert client.get("/api/library/image/src/a").status_code == 200
    assert client.get("/api/library/image/../../config.toml").status_code == 404
    counts = client.post("/api/library/review",
                         json={"reviews": {"src/a": "keep", "src/b": "drop"}}).json()["counts"]  # fmt: skip
    assert counts == {"": 0, "keep": 1, "drop": 1}
    assert [e.id for e in Library.default().usable()] == ["src/a"]
