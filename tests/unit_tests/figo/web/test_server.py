"""The web server: the token, the routes, and what reaches pi."""

from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from figo.web.relay import Relay
from figo.web.rpc import PiProcess
from figo.web.server import create_app
from figo.web.settings import Settings

FAKE = Path(__file__).with_name("fake_pi.py")
SELECT = {"type": "extension_ui_request", "id": "ui-1", "method": "select",
          "title": "Pick one", "options": ["a", "b"]}  # fmt: skip


@pytest.fixture
def scenario() -> dict:
    return {}


@pytest.fixture
def app(isolated_home: Path, tmp_path: Path, scenario: dict) -> Iterator[tuple]:
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(scenario), encoding="utf-8")
    settings = Settings.load()
    pi = PiProcess([sys.executable, str(FAKE), str(path)], cwd=tmp_path,
                   env={"FAKE_PI_LOG": str(tmp_path / "sent.jsonl")})  # fmt: skip
    relay = Relay(pi)
    relay.start()
    try:
        yield TestClient(create_app(settings, relay)), settings, relay, tmp_path
    finally:
        relay.stop()


def _sent(tmp_path: Path, kind: str, timeout: float = 5) -> list[dict]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        path = tmp_path / "sent.jsonl"
        if path.exists():
            found = [
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
            ]
            found = [c for c in found if c["type"] == kind]
            if found:
                return found
        time.sleep(0.05)
    return []


def _until_dialog(relay: Relay, timeout: float = 5) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and relay.state()["dialog"] is None:
        time.sleep(0.05)


def test_every_route_needs_the_token(app) -> None:
    client, settings, *_ = app
    for path in ("/", "/api/projects", "/api/state", "/static/app.js"):
        assert client.get(path).status_code == 403, path
    assert client.post("/api/prompt", json={"text": "x"}).status_code == 403
    assert client.get(f"/api/projects?token={settings.token}x").status_code == 403


def test_the_token_in_the_url_sets_a_cookie(app) -> None:
    client, settings, *_ = app
    page = client.get(f"/?token={settings.token}")
    assert page.status_code == 200 and "<title>Figo" in page.text
    # The cookie alone opens the API.
    assert client.get("/api/projects").status_code == 200


def test_a_new_figure_sends_figo_paper(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    reply = client.post("/api/new", json={"input": "/data/科研 项目/a.pdf", "aspect": "16:9",
                                          "style": 'the "warm" one'})  # fmt: skip
    assert reply.status_code == 200, reply.text
    (prompt,) = _sent(tmp_path, "prompt")
    assert prompt["message"] == (
        '/figo-paper "/data/科研 项目/a.pdf" --aspect 16:9 --style \'the "warm" one\''
    )


def test_a_typed_idea_becomes_a_file(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    idea = "# A diffusion planner\n\nThe planner denoises 科研 trajectories."
    assert client.post("/api/new", json={"idea": idea}).status_code == 200
    (prompt,) = _sent(tmp_path, "prompt")
    path = Path(prompt["message"].removeprefix("/figo-paper "))
    assert path == settings.uploads / "a-diffusion-planner" / "idea.md"
    assert path.read_text(encoding="utf-8") == idea


def test_a_new_edit_and_a_new_poster_send_their_commands(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    image = "/data/科研 项目/figure 2.png"
    assert (
        client.post("/api/new", json={"task": "edit", "input": image}).status_code
        == 200
    )
    assert (
        client.post(
            "/api/new", json={"task": "poster", "input": "2605.11987"}
        ).status_code
        == 200
    )
    sent = [c["message"] for c in _sent(tmp_path, "prompt")]
    deadline = time.monotonic() + 5
    while len(sent) < 2 and time.monotonic() < deadline:
        time.sleep(0.05)
        sent = [c["message"] for c in _sent(tmp_path, "prompt")]
    assert sent == [f'/figo-edit "{image}"', "/figo-poster 2605.11987"]


def test_an_edit_or_a_poster_refuses_what_only_a_figure_takes(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    for body in (
        {"task": "edit", "idea": "# A planner"},
        {"task": "poster", "idea": "# A planner"},
        {"task": "edit", "input": "a.png", "aspect": "16:9"},
        {"task": "poster", "input": "a.pdf", "style": "warm"},
        {"task": "edit"},
        {"task": "video", "input": "a.pdf"},
    ):
        reply = client.post("/api/new", json=body)
        assert reply.status_code == 422, body
    assert _sent(tmp_path, "prompt", timeout=0.3) == []
    # A refused idea is not left behind as a file.
    assert not settings.uploads.exists() or not any(settings.uploads.iterdir())


@pytest.mark.parametrize("scenario", [{"start": [{"type": "agent_start"}]}])
def test_a_new_figure_while_busy_is_409(app) -> None:
    client, settings, relay, _ = app
    client.cookies.set("figo_web", settings.token)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and not relay.state()["busy"]:
        time.sleep(0.05)
    reply = client.post("/api/new", json={"input": "2605.11987"})
    assert reply.status_code == 409 and "running" in reply.json()["error"]


@pytest.mark.parametrize("scenario", [{"start": [SELECT]}])
def test_answering_twice_is_409(app) -> None:
    client, settings, relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    _until_dialog(relay)
    assert (
        client.post("/api/answer", json={"id": "ui-1", "value": "b"}).status_code == 200
    )
    assert (
        client.post("/api/answer", json={"id": "ui-1", "value": "a"}).status_code == 409
    )
    (answer,) = _sent(tmp_path, "extension_ui_response")
    assert answer == {"type": "extension_ui_response", "id": "ui-1", "value": "b"}


def test_an_upload_keeps_only_a_safe_name(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    reply = client.post(
        "/api/upload", params={"name": "../../evil.PDF"}, content=b"%PDF-1.4"
    )
    assert reply.status_code == 200
    stored = Path(reply.json()["path"])
    # The name survives (figo names the pack after it), in a folder of its own.
    assert stored == settings.uploads / "evil" / "evil.pdf"
    assert stored.read_bytes() == b"%PDF-1.4"
    again = client.post("/api/upload", params={"name": "evil.pdf"}, content=b"2")
    assert Path(again.json()["path"]) == settings.uploads / "evil-2" / "evil.pdf"
    refused = client.post("/api/upload", params={"name": "run.exe"}, content=b"MZ")
    assert refused.status_code == 400


def test_files_are_served_only_from_inside_a_pack(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    fig = settings.packs / "paper" / "proj" / "figures" / "fig-method"
    fig.mkdir(parents=True)
    (fig / "pack.json").write_text("{}", encoding="utf-8")
    (fig / "说明.md").write_text("笔记", encoding="utf-8")
    base = "/api/figures/proj/fig-method/file"
    ok = client.get(base, params={"path": "说明.md"})
    assert ok.status_code == 200 and ok.content.decode() == "笔记"
    for bad in ("../../../../etc/passwd", "/etc/passwd", "nope.md"):
        assert client.get(base, params={"path": bad}).status_code == 404, bad
    assert client.get("/api/figures/../x/file", params={"path": "a"}).status_code == 404


@pytest.mark.parametrize("scenario", [{"start": [SELECT]}])
def test_the_state_holds_the_open_dialog(app) -> None:
    client, settings, relay, _ = app
    client.cookies.set("figo_web", settings.token)
    _until_dialog(relay)
    state = client.get("/api/state").json()
    assert state["dialog"]["id"] == "ui-1" and state["pi"] == "running"


def test_stop_and_mode_go_to_the_extension(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    assert client.post("/api/mode", json={"mode": "auto"}).status_code == 200
    assert client.post("/api/stop").status_code == 200
    assert client.post("/api/mode", json={"mode": "fast"}).status_code == 422
    sent = [p["message"] for p in _sent(tmp_path, "prompt")]
    deadline = time.monotonic() + 5
    while len(sent) < 2 and time.monotonic() < deadline:
        time.sleep(0.05)
        sent = [p["message"] for p in _sent(tmp_path, "prompt")]
    assert sent == ["/figo-mode auto", "/figo-stop"]


@pytest.mark.parametrize("scenario", [{"start": [SELECT]}])
def test_the_event_stream_starts_with_the_state(app) -> None:
    import asyncio

    from figo.web.server import event_stream

    _client, _settings, relay, _ = app
    _until_dialog(relay)

    async def first_two() -> list[str]:
        stream = event_stream(relay, _never)
        chunks = [await anext(stream)]
        relay.prompt("hello")  # the fake pi answers with a response, not an item
        relay._publish({"kind": "notify", "message": "hi", "level": "info"})
        chunks.append(await anext(stream))
        await stream.aclose()
        return chunks

    state, item = asyncio.run(first_two())
    assert state.startswith("event: state\ndata: ")
    assert json.loads(state.split("data: ", 1)[1])["dialog"]["id"] == "ui-1"
    assert json.loads(item.removeprefix("data: "))["message"] == "hi"
    assert relay._subscribers == []


async def _never() -> bool:
    return False


def test_resume_names_the_figure_folder(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    fig = settings.packs / "paper" / "proj" / "figures" / "fig-method"
    fig.mkdir(parents=True)
    (fig / "pack.json").write_text("{}", encoding="utf-8")
    assert (
        client.post("/api/resume", json={"figure": "proj/fig-method"}).status_code
        == 200
    )
    (prompt,) = _sent(tmp_path, "prompt")
    assert prompt["message"] == f"/figo-paper {fig.resolve()}"
    assert client.post("/api/resume", json={"figure": "proj/../x"}).status_code == 404


def test_resume_names_an_edit_or_poster_pack_with_its_own_command(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    edit = settings.packs / "edit" / "e1"
    edit.mkdir(parents=True)
    (edit / "edit.json").write_text("{}", encoding="utf-8")
    poster = settings.packs / "poster" / "p1"
    poster.mkdir(parents=True)
    (poster / "pack.json").write_text('{"kind": "poster"}', encoding="utf-8")
    assert client.post("/api/resume", json={"figure": "edit/e1"}).status_code == 200
    assert client.post("/api/resume", json={"figure": "poster/p1"}).status_code == 200
    sent = [c["message"] for c in _sent(tmp_path, "prompt")][-2:]
    assert sent == [f"/figo-edit {edit.resolve()}", f"/figo-poster {poster.resolve()}"]


def test_a_prompt_to_a_stopped_pi_is_503(isolated_home: Path, tmp_path: Path) -> None:
    settings = Settings.load()
    relay = Relay(PiProcess([sys.executable, "-c", "pass"], cwd=tmp_path))
    relay.start()
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and len(relay.state()["history"]) < 3:
            time.sleep(0.05)  # stopped, restarted, stopped again
        client = TestClient(create_app(settings, relay))
        client.cookies.set("figo_web", settings.token)
        reply = client.post("/api/prompt", json={"text": "hi"})
        assert reply.status_code == 503
        assert "pi is not running" in reply.json()["error"]
    finally:
        relay.stop()


def test_a_note_s_picture_is_served_from_the_packs_or_uploads(
    app, tmp_path: Path
) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    picture = settings.packs / "paper" / "科研" / "c1.png"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(b"png")
    upload = settings.uploads / "a" / "a.pdf"
    upload.parent.mkdir(parents=True)
    upload.write_bytes(b"pdf")
    outside = tmp_path / "secret.png"
    outside.write_bytes(b"no")
    assert client.get("/api/file", params={"path": str(picture)}).content == b"png"
    assert client.get("/api/file", params={"path": str(upload)}).content == b"pdf"
    for bad in (
        str(outside),
        str(settings.packs / ".." / "config.toml"),
        "relative.png",
    ):
        assert client.get("/api/file", params={"path": bad}).status_code == 404, bad


MODELS = [
    {"provider": "deepseek", "id": "deepseek-v4-pro", "name": "DeepSeek V4 Pro"},
    {"provider": "commonstack", "id": "openai/gpt-6.3-astra", "name": "GPT-6.3 Astra"},
]


@pytest.mark.parametrize("scenario", [{
    "data:get_available_models": {"models": MODELS},
    "data:get_state": {"model": MODELS[1], "isStreaming": False},
}])  # fmt: skip
def test_the_page_lists_and_switches_pi_s_model(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    listed = client.get("/api/models").json()
    assert listed["current"] == "commonstack/openai/gpt-6.3-astra"
    assert [m["ref"] for m in listed["models"]] == [
        "deepseek/deepseek-v4-pro", "commonstack/openai/gpt-6.3-astra"]  # fmt: skip
    reply = client.post(
        "/api/model", json={"model": "commonstack/openai/gpt-6.3-astra"}
    )
    assert reply.status_code == 200
    (sent,) = _sent(tmp_path, "set_model")
    # The provider is the part before the first slash; a model id may hold more.
    assert (sent["provider"], sent["modelId"]) == (
        "commonstack",
        "openai/gpt-6.3-astra",
    )


@pytest.mark.parametrize("scenario", [{"fail:set_model": "Model not found: x/y"}])
def test_a_model_pi_refuses_is_400(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    reply = client.post("/api/model", json={"model": "x/y"})
    assert reply.status_code == 400 and "Model not found" in reply.json()["error"]
    assert client.post("/api/model", json={"model": "no-slash"}).status_code == 422


def test_a_pasted_quoted_path_loses_its_quotes(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    assert (
        client.post("/api/new", json={"input": '"/data/科研 项目/a.pdf"'}).status_code
        == 200
    )
    (prompt,) = _sent(tmp_path, "prompt")
    assert prompt["message"] == '/figo-paper "/data/科研 项目/a.pdf"'


def test_pack_files_cannot_run_scripts_on_this_origin(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    fig = settings.packs / "paper" / "proj" / "figures" / "fig-method"
    fig.mkdir(parents=True)
    (fig / "pack.json").write_text("{}", encoding="utf-8")
    (fig / "figure.svg").write_text(
        "<svg><script>alert(1)</script></svg>", encoding="utf-8"
    )
    # A picture a paper planted a script in, opened in its own tab, must not
    # reach the API with the cookie: pi runs with --approve.
    for reply in (
        client.get("/api/figures/proj/fig-method/file", params={"path": "figure.svg"}),
        client.get("/api/file", params={"path": str(fig / "figure.svg")}),
    ):
        assert reply.status_code == 200
        assert reply.headers["content-security-policy"] == "sandbox"
        assert reply.headers["x-content-type-options"] == "nosniff"


def test_progress_assets_never_fail_for_other_packs(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    for pack in (str(settings.packs / "edit" / "e1"), "", "/etc"):
        reply = client.get(
            "/api/progress/assets", params={"pack": pack, "stage": "spec"}
        )
        assert reply.status_code == 200, pack
        assert reply.json() == {"figure": None, "images": [], "text": None}


def test_progress_assets_of_an_edit_pack_are_its_rounds(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    edit = settings.packs / "edit" / "e1"
    (edit / "rounds" / "1").mkdir(parents=True)
    (edit / "edit.json").write_text("{}", encoding="utf-8")
    (edit / "versions").mkdir()
    (edit / "versions" / "v0.png").write_bytes(b"png")
    (edit / "rounds" / "1" / "regions.png").write_bytes(b"png")
    os.utime(edit / "versions" / "v0.png", (100, 100))
    os.utime(edit / "rounds" / "1" / "regions.png", (200, 200))
    reply = client.get(
        "/api/progress/assets", params={"pack": str(edit), "stage": "edit"}
    )
    assert reply.json()["figure"] == "edit/e1"
    assert [Path(p).name for p in reply.json()["images"]] == ["v0.png", "regions.png"]


def test_progress_assets_are_served_by_the_file_route(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    fig = settings.packs / "paper" / "科研" / "figures" / "fig-method"
    (fig / "notes" / "web").mkdir(parents=True)
    (fig / "pack.json").write_text("{}", encoding="utf-8")
    (fig / "notes" / "web" / "a.png").write_bytes(b"png")
    reply = client.get(
        "/api/progress/assets", params={"pack": str(fig), "stage": "spec"}
    )
    assert reply.json()["figure"] == "科研/fig-method"
    (image,) = reply.json()["images"]
    assert client.get("/api/file", params={"path": image}).content == b"png"


PI_COMMANDS = {"commands": [
    {"name": "figo-paper", "description": "Make a method figure", "source": "extension",
     "sourceInfo": {"path": "/x/index.ts"}},
    {"name": "skill:figure-brief", "description": "Plan a figure", "source": "skill"},
]}  # fmt: skip


@pytest.mark.parametrize("scenario", [{"data:get_commands": PI_COMMANDS}])
def test_commands_list_pi_s_and_the_built_ins(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    commands = client.get("/api/commands").json()["commands"]
    assert [(c["name"], c["source"]) for c in commands] == [
        ("figo-paper", "extension"),
        ("skill:figure-brief", "skill"),
        ("new", "pi"),
        ("compact", "pi"),
    ]
    assert all(set(c) == {"name", "description", "source"} for c in commands)


@pytest.mark.parametrize("scenario", [{"fail:get_commands": "busy"}])
def test_commands_survive_a_pi_that_refuses(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    reply = client.get("/api/commands")
    assert reply.status_code == 200
    assert [c["name"] for c in reply.json()["commands"]] == ["new", "compact"]


COMPACTED = {"tokensBefore": 150000, "estimatedTokensAfter": 32000, "summary": "s"}


@pytest.mark.parametrize(
    "scenario",
    [{"data:new_session": {"cancelled": False}, "data:compact": COMPACTED}],
)
def test_new_and_compact_go_to_pi_s_rpc_commands(app) -> None:
    client, settings, _relay, tmp_path = app
    client.cookies.set("figo_web", settings.token)
    assert client.post("/api/prompt", json={"text": "/new"}).json()["ok"] is True
    reply = client.post("/api/prompt", json={"text": "/compact  keep the brief "})
    assert reply.json()["compact"]["tokensBefore"] == 150000
    assert client.post("/api/prompt", json={"text": "/compact"}).status_code == 200
    assert len(_sent(tmp_path, "new_session")) == 1
    first, second = _sent(tmp_path, "compact")
    assert first["customInstructions"] == "keep the brief"
    assert "customInstructions" not in second
    # Neither reached the model as a message; a lookalike still does.
    assert _sent(tmp_path, "prompt") == []
    client.post("/api/prompt", json={"text": "/newer idea"})
    assert [p["message"] for p in _sent(tmp_path, "prompt")] == ["/newer idea"]


@pytest.mark.parametrize("scenario", [{"fail:compact": "Nothing to compact"}])
def test_a_refused_compact_is_400(app) -> None:
    client, settings, *_ = app
    client.cookies.set("figo_web", settings.token)
    reply = client.post("/api/prompt", json={"text": "/compact"})
    assert reply.status_code == 400 and "Nothing to compact" in reply.json()["error"]
