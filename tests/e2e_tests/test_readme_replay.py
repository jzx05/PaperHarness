"""The README's replay: ``figo web`` plays the showcase run's scenario
(``examples/scripts/readme_replay``) on the fake pi, as ``record.py`` does
for the GIF. If the page or the progress snapshot changes shape, the replay
would show an empty board; this catches it."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from tests.e2e_tests.test_web import FAKE, Live, _free_port

sync_api = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "docs" / "assets" / "showcase"
RUN = json.loads((ASSETS / "run.json").read_text(encoding="utf-8"))


@pytest.fixture
def live(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Live, Callable[[], None]]]:
    """The server on the replay, and a callable that finishes its pack."""
    import uvicorn

    from examples.scripts.readme_replay.scenario import (
        finish_pack,
        scenario,
        stage_pack,
    )
    from figo.web.relay import Relay
    from figo.web.rpc import PiProcess
    from figo.web.server import create_app
    from figo.web.settings import Settings

    home = tmp_path / "home"
    monkeypatch.setenv("FIGO_HOME", str(home))
    settings = Settings.load(port=_free_port())
    path = tmp_path / "scenario.json"
    figure = stage_pack(RUN, ASSETS, home)
    path.write_text(
        json.dumps(scenario(RUN, figure), ensure_ascii=False), encoding="utf-8"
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
        yield Live(settings, relay, sent), lambda: finish_pack(RUN, figure)
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        relay.stop()


@pytest.fixture
def page() -> Iterator:
    """Chromium at the GIF's viewport; an error on the page fails the test."""
    with sync_api.sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        yield page
        browser.close()
        assert errors == [], errors


def test_the_replay_plays_the_showcase_run_on_the_board(
    page, live: tuple[Live, Callable[[], None]]
) -> None:
    server, finish = live
    page.goto(server.url)
    # The side panel must not give the ending away before the pick: wait
    # until it has drawn the figure's candidates tab, then look.
    sync_api.expect(page.locator("#figure-title")).to_have_text("Method figure")
    sync_api.expect(page.locator("#panel")).to_contain_text(
        "No blueprint candidates yet"
    )
    sync_api.expect(page.locator("#panel")).not_to_contain_text("chosen")
    sync_api.expect(page.locator("#board-timeline li")).to_have_count(
        len(RUN["stages"])
    )
    for n in range(1, 6):
        page.evaluate("t => api('/api/prompt', {text: t})", f"step-{n}")
    strip = page.locator("#board-strip button")
    sync_api.expect(strip).to_have_count(3)
    recommended = next(c["name"] for c in RUN["candidates"] if c["recommended"])
    chosen = next(c["name"] for c in RUN["candidates"] if c["chosen"])
    sync_api.expect(
        page.locator(f"#board-strip [data-name={recommended}]")
    ).to_contain_text("Recommended")
    # The run's real pictures, served from the staged pack, not empty slots.
    hero = page.locator("#board-hero img")
    sync_api.expect(hero).to_have_attribute("src", re.compile(rf"{recommended}\.png$"))
    page.wait_for_function(
        "() => document.querySelector('#board-hero img').naturalWidth > 0"
    )
    finish()
    page.locator(f"#board-strip [data-name={chosen}]").click()
    # The fake pi answers with the final snapshot and the result.
    sync_api.expect(page.locator("#transcript")).to_contain_text("Blueprint ready")
    page.locator(".tabs button[data-tab=candidates]").click()
    sync_api.expect(page.locator("#panel")).to_contain_text(f"{chosen}, chosen")
    assert server.commands("extension_ui_response")[0]["value"] == chosen
