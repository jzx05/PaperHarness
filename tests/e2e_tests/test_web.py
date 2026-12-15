"""The web page in a real browser, against a fake pi (``fake_pi.py``).

The server runs in a thread on a free port; Playwright's Chromium loads the
page with the token, as a user opening the URL ``figo web`` prints would.
"""

from __future__ import annotations

import json
import socket
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from figo.web.relay import Relay
from figo.web.rpc import PiProcess
from figo.web.settings import Settings

pytest.importorskip("fastapi")
sync_api = pytest.importorskip("playwright.sync_api")

FAKE = (
    Path(__file__).resolve().parents[1] / "unit_tests" / "figo" / "web" / "fake_pi.py"
)
#: A 2×2 PNG, red and blue: a candidate the browser can decode.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000020000000208020000"
    "00fdd49a730000001649444154789c63f8cfc0f01f0418181800002a"
    "0603fd5e3b6e0e0000000049454e44ae426082"
)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Live:
    def __init__(self, settings: Settings, relay: Relay, sent: Path) -> None:
        self.settings, self.relay, self.sent = settings, relay, sent

    @property
    def url(self) -> str:
        from figo.web.server import url

        return url(self.settings)

    def commands(self, kind: str) -> list[dict]:
        if not self.sent.exists():
            return []
        lines = self.sent.read_text(encoding="utf-8").splitlines()
        return [c for c in map(json.loads, lines) if c["type"] == kind]


@pytest.fixture
def scenario():
    """What the fake pi writes at start, as a function of the settings;
    a test parametrizes it."""
    return lambda _settings: {}


@pytest.fixture
def live(scenario, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Live]:
    """The server on a fake pi that plays ``scenario``, with figo's home in
    ``tmp_path``."""
    import uvicorn

    from figo.web.server import create_app

    monkeypatch.setenv("FIGO_HOME", str(tmp_path / "home"))
    settings = Settings.load(port=_free_port())
    path = tmp_path / "scenario.json"
    path.write_text(
        json.dumps(scenario(settings), ensure_ascii=False), encoding="utf-8"
    )
    sent = tmp_path / "sent.jsonl"
    pi = PiProcess([sys.executable, str(FAKE), str(path)], cwd=tmp_path,
                   env={"FAKE_PI_LOG": str(sent)})  # fmt: skip
    relay = Relay(pi)
    relay.start()
    config = uvicorn.Config(create_app(settings, relay), host=settings.host,
                            port=settings.port, log_level="warning")  # fmt: skip
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)
    try:
        yield Live(settings, relay, sent)
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        relay.stop()


@pytest.fixture
def page() -> Iterator:
    with sync_api.sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        yield page
        browser.close()
        assert errors == [], errors


def _picture_question(settings: Settings) -> dict:
    blueprint = (
        settings.packs / "paper" / "科研" / "figures" / "fig-method" / "blueprint"
    )
    blueprint.mkdir(parents=True)
    images = []
    for name in ("c1", "c2"):
        (blueprint / f"{name}.png").write_bytes(PNG)
        images.append(str(blueprint / f"{name}.png"))

    def note(**data) -> dict:
        return {"type": "entry_appended",
                "entry": {"type": "custom", "customType": "figo-note", "data": data}}  # fmt: skip

    return {"start": [
        note(title="Which blueprint should the figure follow?",
             markdown="Two candidates were drawn. **c2** keeps the inset."),
        note(title="Candidates", images=images),
        {"type": "extension_ui_request", "id": "ui-7", "method": "select",
         "title": "Which blueprint should the figure follow?",
         "options": ["c1 two rows", "c2 main flow  (recommended)", "Type an answer…"]},
    ]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_picture_question])
def test_answer_a_picture_question_by_clicking(page, live: Live) -> None:
    page.goto(live.url)
    pictures = page.locator("#dialog .pictures button")
    sync_api.expect(pictures).to_have_count(2)
    sync_api.expect(page.locator("#dialog .question")).to_contain_text(
        "keeps the inset"
    )
    pictures.nth(1).click()
    sync_api.expect(page.locator("#dialog")).to_be_hidden()
    deadline = time.monotonic() + 5
    while not live.commands("extension_ui_response") and time.monotonic() < deadline:
        time.sleep(0.05)
    assert live.commands("extension_ui_response") == [
        {"type": "extension_ui_response", "id": "ui-7",
         "value": "c2 main flow  (recommended)"}
    ]  # fmt: skip


def _tool_call(_settings: Settings) -> dict:
    args = {"name": "intent"}
    return {"start": [
        {"type": "tool_execution_start", "toolCallId": "t1", "toolName": "read_skill",
         "args": args},
        {"type": "tool_execution_end", "toolCallId": "t1", "toolName": "read_skill",
         "result": {"content": [{"type": "text", "text": "How to ask about intent."}]},
         "isError": False},
    ]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_tool_call])
def test_a_tool_call_opens_to_its_arguments(page, live: Live) -> None:
    page.goto(live.url)
    row = page.locator(".tool", has_text="read_skill")
    sync_api.expect(row).to_have_count(1)
    sync_api.expect(row.locator(".args")).to_be_hidden()
    row.locator("summary").click()
    sync_api.expect(row.locator(".args")).to_contain_text('"intent"')
    sync_api.expect(row.locator(".result")).to_contain_text("How to ask about intent.")


def _two_models(_settings: Settings) -> dict:
    models = [
        {"provider": "deepseek", "id": "deepseek-v4-pro", "name": "DeepSeek V4 Pro"},
        {
            "provider": "commonstack",
            "id": "openai/gpt-6.3-astra",
            "name": "GPT-6.3 Astra",
        },
    ]
    return {"data:get_available_models": {"models": models},
            "data:get_state": {"model": models[0]}}  # fmt: skip


@pytest.mark.parametrize("scenario", [_two_models])
def test_the_model_menu_switches_pi_s_model(page, live: Live) -> None:
    page.goto(live.url)
    menu = page.locator("#model")
    sync_api.expect(menu).to_have_value("deepseek/deepseek-v4-pro")
    menu.select_option("commonstack/openai/gpt-6.3-astra")
    deadline = time.monotonic() + 5
    while not live.commands("set_model") and time.monotonic() < deadline:
        time.sleep(0.05)
    (sent,) = live.commands("set_model")
    assert (sent["provider"], sent["modelId"]) == (
        "commonstack",
        "openai/gpt-6.3-astra",
    )


# -- the real pi -------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "tests" / "fixtures" / "pi_scripted_model.ts"
IDEA = ROOT / "examples" / "papers" / "tinyloop.md"
REAL_TIMEOUT_S = 120


def _scripted_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, delay_ms: int = 0
) -> tuple[list[dict], list]:
    """Run the toy idea's spec phase in the real pi with the scripted model,
    behind the server; return every item the page would get and the project
    list afterwards. ``delay_ms`` makes each model reply wait that long."""
    import shutil

    from fastapi.testclient import TestClient

    from figo.web.rpc import pi_argv
    from figo.web.server import create_app
    from tests.unit_tests.conftest import TEST_CONFIG

    if shutil.which("pi") is None:
        pytest.skip("pi is not installed")
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.toml").write_text(TEST_CONFIG, encoding="utf-8")
    monkeypatch.setenv("FIGO_HOME", str(home))
    settings = Settings.load()
    argv = [
        *pi_argv(settings),
        "-e",
        str(MODEL),
        "--provider",
        "faux",
        "--model",
        "script",
    ]
    env = {"FIGO_FAUX_DELAY_MS": str(delay_ms)} if delay_ms else None
    relay = Relay(
        PiProcess(argv, cwd=settings.checkout, env=env, log=tmp_path / "pi.log")
    )
    relay.start()
    items = relay.subscribe()
    try:
        client = TestClient(create_app(settings, relay))
        client.cookies.set("figo_web", settings.token)
        command = f"/figo-paper {IDEA} --no-ask --stop-after-spec"
        assert client.post("/api/prompt", json={"text": command}).status_code == 200
        seen: list[dict] = []
        ran, ended = False, None
        deadline = time.monotonic() + REAL_TIMEOUT_S
        # Read until figo is gone (the extension clears its status line), then
        # a moment longer for what the extension sends as the task ends.
        while time.monotonic() < (deadline if ended is None else ended + 1.0):
            try:
                item = items.get(timeout=0.2)
            except Exception:  # queue.Empty
                continue
            seen.append(item)
            if item["kind"] == "status" and item["key"] == "figo-run":
                ran = ran or item["text"] is not None
                if ran and item["text"] is None and ended is None:
                    ended = time.monotonic()
        if ended is None:
            raise AssertionError(f"figo did not finish; last items: {seen[-5:]}")
        return seen, client.get("/api/projects").json()
    finally:
        relay.stop()


def test_a_figure_runs_in_the_real_pi_and_reaches_the_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The real pi and the real extension behind the server, with the scripted
    model: what the page receives is what a run really sends."""
    seen, projects = _scripted_run(tmp_path, monkeypatch)
    tools = [i["record"]["toolName"] for i in seen
             if i["kind"] == "event" and i["record"]["type"] == "tool_execution_end"]  # fmt: skip
    assert "confirm_brief" in tools
    # The run's outcome is a summary note: it reaches the page as a note.
    summaries = [
        i for i in seen if i["kind"] == "note" and i.get("note_kind") == "summary"
    ]
    assert summaries and summaries[0]["facts"], [i["kind"] for i in seen]
    # The page's project list sees the pack the run made.
    (project,) = projects
    assert project["figures"] and project["figures"][0]["state"] != "new"


def test_the_run_sends_its_progress_to_the_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """In RPC mode the extension sends the run's progress as the widget
    figo-progress: one JSON snapshot, cleared when the task ends. The model
    waits a little on each reply, as a real one does: sends are throttled to
    one per 250 ms, and an instant run would show no stage in progress."""
    seen, _ = _scripted_run(tmp_path, monkeypatch, delay_ms=600)
    progress = [
        i for i in seen if i["kind"] == "widget" and i["key"] == "figo-progress"
    ]
    snapshots = [json.loads(i["lines"][0]) for i in progress if i["lines"]]
    assert snapshots, [i["kind"] for i in seen]
    assert all(s["v"] == 1 for s in snapshots)
    assert [s["name"] for s in snapshots[-1]["stages"]][:2] == ["prepare", "spec"]
    assert any(s["state"] == "current" for snap in snapshots for s in snap["stages"])
    assert snapshots[-1]["pack"].rstrip("/").endswith("fig-method")
    assert progress[-1]["lines"] is None  # cleared once the task ended
