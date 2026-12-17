"""The web page in a real browser, against a fake pi (``fake_pi.py``).

The server runs in a thread on a free port; Playwright's Chromium loads the
page with the token, as a user opening the URL ``figo web`` prints would.
"""

from __future__ import annotations

import json
import os
import re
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


# -- the look -------------------------------------------------------------------

#: The WCAG 2 contrast ratio of two color tokens, resolved in the page.
CONTRAST_JS = """([fg, bg]) => {
  const rgb = (token) => {
    const probe = document.createElement("div");
    probe.style.color = `var(${token})`;
    document.body.append(probe);
    const parts = getComputedStyle(probe).color.match(/[\\d.]+/g).slice(0, 3).map(Number);
    probe.remove();
    return parts;
  };
  const lum = (c) => {
    const [r, g, b] = c.map((v) => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const [a, b] = [lum(rgb(fg)), lum(rgb(bg))];
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}"""


def _token(page, name: str) -> str:
    return page.evaluate(
        "name => getComputedStyle(document.documentElement).getPropertyValue(name).trim()",
        name,
    )


def test_the_page_wears_the_sunrise_palette(page, live: Live) -> None:
    page.goto(live.url)
    assert _token(page, "--accent") == "#e8590c"
    assert _token(page, "--ask") == "#7c3aed"
    assert _token(page, "--blue") == ""
    ground = page.evaluate(
        "getComputedStyle(document.body, '::before').backgroundImage"
    )
    assert "radial-gradient" in ground
    drift = page.evaluate("getComputedStyle(document.body, '::before').animationName")
    assert drift == "drift"


def test_the_dark_sunrise_keeps_text_readable(page, live: Live) -> None:
    page.emulate_media(color_scheme="dark")
    page.goto(live.url)
    assert _token(page, "--accent") not in ("", "#e8590c")
    assert page.evaluate(CONTRAST_JS, ["--ink", "--paper"]) >= 4.5
    assert page.evaluate(CONTRAST_JS, ["--ink-2", "--paper"]) >= 4.5


def test_reduced_motion_stops_the_drift(page, live: Live) -> None:
    page.emulate_media(reduced_motion="reduce")
    page.goto(live.url)
    name = page.evaluate("getComputedStyle(document.body, '::before').animationName")
    assert name == "none"


def test_toasts_stack_and_wait_while_hovered(page, live: Live) -> None:
    page.clock.install()
    page.goto(live.url)
    page.evaluate(
        "() => { for (const m of ['one', 'two', 'three', 'four']) toast(m); }"
    )
    toasts = page.locator("#toasts .toast")
    sync_api.expect(toasts).to_have_count(4)
    sync_api.expect(page.locator("#toasts .toast[data-depth='0']")).to_have_text("four")
    # Three show, newest in front; the fourth waits behind them, hidden.
    sync_api.expect(page.locator("#toasts .toast[aria-hidden='true']")).to_have_count(1)
    page.locator("#toasts .toast[data-depth='0']").hover()
    sync_api.expect(page.locator("#toasts")).to_have_class(re.compile(r"\bfanned\b"))
    page.clock.run_for(8000)
    sync_api.expect(toasts).to_have_count(4)
    page.mouse.move(0, 0)
    sync_api.expect(page.locator("#toasts")).not_to_have_class(
        re.compile(r"\bfanned\b")
    )
    page.clock.run_for(6000)
    # The three shown are gone; the hidden one only now comes forward, with
    # its whole time still ahead: a burst never loses a message unseen.
    sync_api.expect(toasts).to_have_count(1)
    sync_api.expect(page.locator("#toasts .toast[data-depth='0']")).to_have_text("one")
    page.clock.run_for(6000)
    sync_api.expect(toasts).to_have_count(0)


def test_the_fanned_stack_holds_across_its_gaps(page, live: Live) -> None:
    page.goto(live.url)
    page.evaluate("() => { for (const m of ['one', 'two', 'three']) toast(m); }")
    front = page.locator("#toasts .toast[data-depth='0']")
    front.hover()
    tray = page.locator("#toasts")
    sync_api.expect(tray).to_have_class(re.compile(r"\bfanned\b"))
    page.wait_for_timeout(450)  # the fan-out transition
    a = front.bounding_box()
    b = page.locator("#toasts .toast[data-depth='1']").bounding_box()
    assert a and b and b["y"] + b["height"] < a["y"]
    # Up from the front toast to the next one, through the gap between them.
    page.mouse.move(a["x"] + 30, (b["y"] + b["height"] + a["y"]) / 2)
    page.wait_for_timeout(100)
    sync_api.expect(tray).to_have_class(re.compile(r"\bfanned\b"))


def test_the_light_sunrise_keeps_accent_text_readable(page, live: Live) -> None:
    page.goto(live.url)
    assert page.evaluate(CONTRAST_JS, ["--on-accent", "--accent"]) >= 4.5
    assert page.evaluate(CONTRAST_JS, ["--accent-ink", "--paper"]) >= 4.5
    assert page.evaluate(CONTRAST_JS, ["--success", "--paper"]) >= 4.5
    started = page.evaluate(
        """() => { const e = document.createElement("span"); e.className = "state started";
        document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c; }"""
    )
    ink = page.evaluate(
        """() => { const e = document.createElement("span"); e.style.color = "var(--accent-ink)";
        document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c; }"""
    )
    assert started == ink


# -- the drafting table: the run's progress ----------------------------------

STAGES = ["prepare", "spec", "style", "blueprint", "deliver"]


def _widget(line: str) -> dict:
    return {"type": "extension_ui_request", "id": "w-progress", "method": "setWidget",
            "widgetKey": "figo-progress", "widgetLines": [line]}  # fmt: skip


def _snapshot(**fields) -> dict:
    """The extension's progress widget (pi/figo/progress.ts), with ``fields``
    over a snapshot of a run that has just started."""
    snapshot = {"v": 1, "pack": "", "command": "figo-paper", "stages": [], "step": "",
                "waiting": False, "stopping": False, "elapsed_ms": 0, "cost_usd": 0,
                "drawing": None, "references": [], "chosen": None, **fields}  # fmt: skip
    return _widget(json.dumps(snapshot))


def _stages(current: str, elapsed: dict[str, int] | None = None) -> list[dict]:
    """The plan's stages: those before ``current`` done, the rest pending."""
    at = STAGES.index(current)
    return [
        {"name": name, "state": "done" if i < at else "current" if i == at else "pending",
         "elapsed_ms": (elapsed or {}).get(name)}
        for i, name in enumerate(STAGES)
    ]  # fmt: skip


def _fig(settings: Settings) -> Path:
    return settings.packs / "paper" / "科研" / "figures" / "fig-method"


def _at_spec(settings: Settings) -> dict:
    return {"start": [_snapshot(
        pack=str(_fig(settings)), stages=_stages("spec", {"prepare": 42000, "spec": 5000}),
        step="searching the web", elapsed_ms=47000, cost_usd=0.12)]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_at_spec])
def test_the_board_draws_the_timeline_and_the_now_line(page, live: Live) -> None:
    page.goto(live.url)
    stages = page.locator("#board-timeline li")
    sync_api.expect(stages).to_have_count(5)
    sync_api.expect(page.locator("#board")).not_to_have_class(re.compile("collapsed"))
    sync_api.expect(stages.nth(0)).to_have_class(re.compile(r"\bdone\b"))
    sync_api.expect(stages.nth(0)).to_contain_text("0:42")
    sync_api.expect(stages.nth(1)).to_have_class(re.compile(r"\bnow\b"))
    sync_api.expect(stages.nth(2)).to_have_class(re.compile(r"\bpending\b"))
    sync_api.expect(page.locator("#board-now")).to_contain_text("searching the web")


def _waiting(settings: Settings) -> dict:
    at = _snapshot(pack=str(_fig(settings)), stages=_stages("spec"), waiting=True)
    return {"start": [at]}


def _stopping(settings: Settings) -> dict:
    at = _snapshot(pack=str(_fig(settings)), stages=_stages("spec"), stopping=True)
    return {"start": [at]}


@pytest.mark.parametrize("scenario", [_waiting])
def test_the_users_turn_stands_out_on_the_timeline(page, live: Live) -> None:
    page.goto(live.url)
    now = page.locator("#board-timeline li.now")
    sync_api.expect(now).to_have_class(re.compile(r"\bask\b"))
    sync_api.expect(now.locator(".pill")).to_have_text("Your turn")


@pytest.mark.parametrize("scenario", [_stopping])
def test_a_stopping_run_marks_its_stage(page, live: Live) -> None:
    page.goto(live.url)
    now = page.locator("#board-timeline li.now")
    sync_api.expect(now).to_have_class(re.compile(r"\bstopping\b"))
    sync_api.expect(now.locator(".pill")).to_have_count(0)


def _drawing(settings: Settings) -> dict:
    candidates = _fig(settings) / "blueprint" / "candidates"
    candidates.mkdir(parents=True)
    (candidates / "c1.png").write_bytes(PNG)
    drawing = {"what": "blueprint", "total": 4, "models": ["m1"], "candidates": [
        {"name": "c1", "model": "m1", "direction": 1, "state": "drawn",
         "image": "blueprint/candidates/c1.png"},
        {"name": "c2", "model": "m1", "direction": 2, "state": "retrying", "attempt": 1,
         "error": "HTTP 429 too many requests"},
        {"name": "c3", "model": "m1", "direction": 3, "state": "drawing"},
        {"name": "c4", "model": "m1", "direction": 4, "state": "failed", "error": "HTTP 500"},
    ]}  # fmt: skip
    return {"start": [_snapshot(pack=str(_fig(settings)), stages=_stages("blueprint"),
                                drawing=drawing, step="drawing 1 of 3")]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_drawing])
def test_drawn_candidates_fill_the_strip_and_the_hero(page, live: Live) -> None:
    page.goto(live.url)
    strip = page.locator("#board-strip")
    sync_api.expect(strip.locator("[data-name]")).to_have_count(4)
    sync_api.expect(strip.locator("[data-name=c1] img")).to_have_count(1)
    sync_api.expect(strip.locator("[data-name=c2]")).to_contain_text("retrying")
    sync_api.expect(strip.locator("[data-name=c3]")).to_have_class(
        re.compile(r"\bdrawing\b")
    )
    failed = strip.locator("[data-name=c4]")
    sync_api.expect(failed).to_have_class(re.compile(r"\bfailed\b"))
    sync_api.expect(failed).to_contain_text("HTTP 500")
    # A failed slot is marked by more than its color: a cross on the picture.
    cross = failed.locator(".pic").evaluate(
        "e => getComputedStyle(e, '::before').backgroundImage"
    )
    assert "linear-gradient" in cross
    sync_api.expect(page.locator("#board-hero img")).to_have_attribute(
        "src", re.compile(r"c1\.png$")
    )
    # Pictures stay on white paper, whatever the theme.
    sheet = page.locator("#board-hero .sheet")
    assert sheet.evaluate("e => getComputedStyle(e).backgroundColor") == (
        "rgb(255, 255, 255)"
    )


@pytest.mark.parametrize("scenario", [_at_spec])
def test_the_current_stage_reads_like_the_others(page, live: Live) -> None:
    """The current stage is marked, not shrunk: the live line's style must not
    reach the stage's own row."""
    page.goto(live.url)
    sync_api.expect(page.locator("#board-timeline li")).to_have_count(5)
    size = "e => getComputedStyle(e).fontSize"
    now = page.locator("#board-timeline li.now .label").evaluate(size)
    ahead = page.locator("#board-timeline li.pending .label").first.evaluate(size)
    assert now == ahead


def _drawn(settings: Settings, names: list[str], drawing: list[str]) -> dict:
    candidates = _fig(settings) / "blueprint" / "candidates"
    candidates.mkdir(parents=True, exist_ok=True)
    slots = []
    for name in names:
        (candidates / f"{name}.png").write_bytes(PNG)
        slots.append({"name": name, "model": "m1", "state": "drawn",
                      "image": f"blueprint/candidates/{name}.png"})  # fmt: skip
    slots += [{"name": name, "model": "m1", "state": "drawing"} for name in drawing]
    total = len(slots)
    return _snapshot(pack=str(_fig(settings)), stages=_stages("blueprint"),
                     drawing={"what": "blueprint", "total": total, "models": ["m1"],
                              "candidates": slots})  # fmt: skip


def _two_drawn_then_three(settings: Settings) -> dict:
    return {
        "start": [_drawn(settings, ["c1", "c2"], ["c3"])],
        "prompt": [_drawn(settings, ["c1", "c2", "c3"], [])],
    }


@pytest.mark.parametrize("scenario", [_two_drawn_then_three])
def test_the_hero_follows_the_newest_candidate_after_a_preview(
    page, live: Live
) -> None:
    page.goto(live.url)
    hero = page.locator("#board-hero img")
    sync_api.expect(hero).to_have_attribute("src", re.compile(r"c2\.png$"))
    page.locator("#board-strip [data-name=c1]").hover()
    sync_api.expect(hero).to_have_attribute("src", re.compile(r"c1\.png$"))
    page.fill("#input", "next")  # the fake pi answers a prompt with c3 drawn
    page.press("#input", "Enter")
    sync_api.expect(hero).to_have_attribute("src", re.compile(r"c3\.png$"))


#: How many scripted animations move something now. CSS transitions and
#: animations don't count: a pressed button's own scale is not a morph.
MOVING = """() => document.getAnimations().filter((a) =>
  !(a instanceof CSSTransition) && !(a instanceof CSSAnimation)
  && a.effect?.getKeyframes().some((k) => k.transform && k.transform !== "none")).length"""


#: The ids of the elements scripted animations move now.
MOVING_IDS = """() => document.getAnimations().filter((a) =>
  !(a instanceof CSSTransition) && !(a instanceof CSSAnimation)
  && a.effect?.getKeyframes().some((k) => k.transform && k.transform !== "none"))
  .map((a) => a.effect.target.id)"""


@pytest.mark.parametrize("scenario", [_two_drawn_then_three])
def test_a_clicked_candidate_grows_into_the_hero(page, live: Live) -> None:
    page.goto(live.url)
    hero = page.locator("#board-hero img")
    sync_api.expect(hero).to_have_attribute("src", re.compile(r"c2\.png$"))
    page.locator("#board-strip [data-name=c1]").hover()
    sync_api.expect(hero).to_have_attribute("src", re.compile(r"c1\.png$"))
    assert page.evaluate(MOVING) == 0
    page.locator("#board-strip [data-name=c2]").click()
    assert page.evaluate(MOVING) >= 1
    sync_api.expect(hero).to_have_attribute("src", re.compile(r"c2\.png$"))


@pytest.mark.parametrize("scenario", [_two_drawn_then_three])
def test_reduced_motion_swaps_the_hero_without_moving(page, live: Live) -> None:
    page.emulate_media(reduced_motion="reduce")
    page.goto(live.url)
    page.locator("#board-strip [data-name=c1]").click()
    assert page.evaluate(MOVING) == 0
    sync_api.expect(page.locator("#board-hero img")).to_have_attribute(
        "src", re.compile(r"c1\.png$")
    )


@pytest.mark.parametrize("scenario", [_two_drawn_then_three])
def test_the_lightbox_grows_from_the_hero(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#board-hero img").click()
    sync_api.expect(page.locator("#lightbox")).to_be_visible()
    # The whole dialog grows: an image moved inside it would be clipped by it.
    moving = page.evaluate(MOVING_IDS)
    assert moving == ["lightbox"]


def _drawn_and_a_text_question(settings: Settings) -> dict:
    return {"start": [
        _drawn(settings, ["c1", "c2"], []),
        {"type": "extension_ui_request", "id": "ui-9", "method": "select",
         "title": "Keep the legend?", "options": ["Yes", "No"]},
    ]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_drawn_and_a_text_question])
def test_answering_a_question_leaves_the_strip_usable(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#dialog button", has_text="Yes").click()
    sync_api.expect(page.locator("#dialog")).to_be_hidden()
    sync_api.expect(page.locator("#board-strip [data-name=c1]")).to_be_enabled()
    sync_api.expect(page.locator("#board-strip [data-name=c2]")).to_be_enabled()


def _picture_at_blueprint(settings: Settings) -> dict:
    question = _picture_question(settings)
    at = _snapshot(pack=str(_fig(settings)), stages=_stages("blueprint"), waiting=True)
    return {"start": [at, *question["start"]]}


@pytest.mark.parametrize("scenario", [_picture_at_blueprint])
def test_a_picture_question_is_answered_in_the_board(page, live: Live) -> None:
    page.goto(live.url)
    pictures = page.locator("#board-strip button")
    sync_api.expect(pictures).to_have_count(2)
    sync_api.expect(page.locator("#dialog")).to_be_hidden()
    sync_api.expect(page.locator("#board")).to_contain_text("keeps the inset")
    sync_api.expect(
        page.locator("#board-options button", has_text="Type an answer…")
    ).to_have_count(1)
    pictures.nth(1).click()
    sync_api.expect(pictures).to_have_count(0)
    deadline = time.monotonic() + 5
    while not live.commands("extension_ui_response") and time.monotonic() < deadline:
        time.sleep(0.05)
    assert live.commands("extension_ui_response") == [
        {"type": "extension_ui_response", "id": "ui-7",
         "value": "c2 main flow  (recommended)"}
    ]  # fmt: skip


@pytest.mark.parametrize("scenario", [_picture_question])
def test_a_picture_question_without_a_run_still_opens_the_board(
    page, live: Live
) -> None:
    page.goto(live.url)
    sync_api.expect(page.locator("#board-strip button")).to_have_count(2)
    sync_api.expect(page.locator("#dialog")).to_be_hidden()


@pytest.mark.parametrize("scenario", [_at_spec])
def test_a_reload_redraws_the_board(page, live: Live) -> None:
    page.goto(live.url)
    sync_api.expect(page.locator("#board-timeline li")).to_have_count(5)
    page.reload()
    # No new records come: the board is drawn from the state alone.
    sync_api.expect(page.locator("#board-timeline li")).to_have_count(5)
    sync_api.expect(page.locator("#board-now")).to_contain_text("searching the web")


@pytest.mark.parametrize(
    "scenario",
    [
        lambda _s: {"start": [_widget("not json")]},
        lambda _s: {"start": [_widget(json.dumps({"v": 2, "stages": "new shape"}))]},
    ],
)
def test_a_bad_snapshot_keeps_the_board_collapsed(page, live: Live) -> None:
    page.goto(live.url)
    sync_api.expect(page.locator("#board")).to_have_class(re.compile("collapsed"))
    page.wait_for_timeout(300)
    sync_api.expect(page.locator("#board")).to_have_class(re.compile("collapsed"))


def _edit_pack(settings: Settings) -> dict:
    pack = settings.packs / "edit" / "photo"
    (pack / "versions").mkdir(parents=True)
    (pack / "edit.json").write_text("{}", encoding="utf-8")
    (pack / "versions" / "v0.png").write_bytes(PNG)
    (pack / "rounds" / "1").mkdir(parents=True)
    (pack / "rounds" / "1" / "1.png").write_bytes(PNG)
    os.utime(pack / "versions" / "v0.png", (100, 100))
    os.utime(pack / "rounds" / "1" / "1.png", (200, 200))
    stages = [{"name": "edit", "state": "current", "elapsed_ms": 0}]
    return {"start": [_snapshot(pack=str(pack), command="figo-edit",
                                stages=stages, step="planning the edit")]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_edit_pack])
def test_an_edit_pack_shows_its_versions_and_attempts(page, live: Live) -> None:
    failed: list[str] = []
    page.on("console", lambda m: m.type == "error" and failed.append(m.text))
    page.on("response", lambda r: r.status >= 400 and failed.append(r.url))
    page.goto(live.url)
    sync_api.expect(page.locator("#board-timeline li")).to_have_count(1)
    sync_api.expect(page.locator("#board-timeline li .label")).to_have_text("Edit")
    sync_api.expect(page.locator("#board-now")).to_contain_text("planning the edit")
    sync_api.expect(page.locator("#board-hero img")).to_have_count(1)
    sync_api.expect(page.locator("#board-hero figcaption")).to_contain_text(
        "Round 1, attempt 1"
    )
    sync_api.expect(page.locator("#board-strip button")).to_have_count(2)
    assert failed == []


def _tall_poster(settings: Settings) -> dict:
    from PIL import Image

    pack = settings.packs / "poster" / "tall"
    (pack / "revisions" / "001").mkdir(parents=True)
    Image.new("RGB", (300, 900), "white").save(
        pack / "revisions" / "001" / "poster.png"
    )
    (pack / "pack.json").write_text('{"kind": "poster"}', encoding="utf-8")
    stages = [{"name": "fill", "state": "current", "elapsed_ms": 0}]
    return {"start": [_snapshot(pack=str(pack), command="figo-poster",
                                stages=stages, step="filling")]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_tall_poster])
def test_a_tall_picture_fits_inside_the_hero(page, live: Live) -> None:
    page.goto(live.url)
    sync_api.expect(page.locator("#board-hero img")).to_have_count(1)
    page.wait_for_function(
        "() => document.querySelector('#board-hero img').naturalWidth > 0"
    )
    # A portrait poster: the picture is scaled down into the sheet, not
    # cropped at the sheet's height (the sheet is wider than the picture).
    fits = page.evaluate("""() => {
      const sheet = document.querySelector('#board-hero .sheet').getBoundingClientRect();
      const img = document.querySelector('#board-hero img').getBoundingClientRect();
      return img.top >= sheet.top - 1 && img.bottom <= sheet.bottom + 1
        && img.height <= sheet.height + 1;
    }""")
    assert fits


def _poster_pack(settings: Settings) -> dict:
    pack = settings.packs / "poster" / "paper"
    (pack / "notes").mkdir(parents=True)
    (pack / "notes" / "brief.md").write_text("# Poster brief", encoding="utf-8")
    (pack / "pack.json").write_text('{"kind": "poster"}', encoding="utf-8")
    stages = [{"name": "brief", "state": "current", "elapsed_ms": 0}]
    return {"start": [_snapshot(pack=str(pack), command="figo-poster",
                                stages=stages, step="reading the paper")]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_poster_pack])
def test_a_poster_pack_shows_its_brief_on_the_board(page, live: Live) -> None:
    page.goto(live.url)
    sync_api.expect(page.locator("#board-timeline li .label")).to_have_text("Brief")
    sync_api.expect(page.locator("#board-hero")).to_contain_text("Poster brief")
    sync_api.expect(page.locator("#board-hero figcaption")).to_contain_text(
        "The brief, as it is written"
    )


def _prompts(live: Live) -> list[str]:
    deadline = time.monotonic() + 5
    while not live.commands("prompt") and time.monotonic() < deadline:
        time.sleep(0.05)
    return [c["message"] for c in live.commands("prompt")]


def test_the_new_form_starts_an_edit(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#new-toggle").click()
    page.get_by_role("radio", name="Edit").click()
    sync_api.expect(page.locator("#new-idea")).to_be_hidden()
    sync_api.expect(page.locator("#new-file")).to_have_attribute(
        "accept", ".png,.jpg,.jpeg"
    )
    sync_api.expect(page.locator("#drop-text")).to_contain_text("PNG or JPEG")
    page.locator("#new-input").fill("/data/科研 项目/figure 2.png")
    page.locator("#new-submit").click()
    assert _prompts(live) == ['/figo-edit "/data/科研 项目/figure 2.png"']
    # A started task closes the form and sets it back to a figure.
    sync_api.expect(page.locator("#new-form")).to_be_hidden()
    page.locator("#new-toggle").click()
    sync_api.expect(page.get_by_role("radio", name="Figure")).to_be_checked()
    sync_api.expect(page.locator("#new-idea")).to_be_visible()


def test_a_poster_leaves_out_the_figure_s_fields(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#new-toggle").click()
    page.locator("#new-idea").fill("An idea typed before switching")
    page.get_by_role("radio", name="Poster").click()
    sync_api.expect(page.locator("#new-submit")).to_have_text("Start the poster")
    page.locator("#new-input").fill("2605.11987")
    page.locator("#new-submit").click()
    assert _prompts(live) == ["/figo-poster 2605.11987"]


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


def _three_calls_then_text(_settings: Settings) -> dict:
    calls = []
    for i, name in enumerate(["read_skill", "write_spec", "image_generate"], 1):
        calls += [
            {"type": "tool_execution_start", "toolCallId": f"t{i}", "toolName": name,
             "args": {}},
            {"type": "tool_execution_end", "toolCallId": f"t{i}", "toolName": name,
             "result": {"content": []}, "isError": name == "image_generate",
             "durationMs": 1000},
        ]  # fmt: skip
    text = {
        "type": "message_end",
        "message": {"role": "assistant", "content": "Drawn."},
    }
    return {"start": [*calls, text]}


@pytest.mark.parametrize("scenario", [_three_calls_then_text])
def test_consecutive_tool_calls_fold_into_one_row(page, live: Live) -> None:
    page.goto(live.url)
    group = page.locator("#transcript details.tools")
    sync_api.expect(group).to_have_count(1)
    summary = group.locator(":scope > summary")
    sync_api.expect(summary).to_contain_text("3 tool calls")
    sync_api.expect(summary).to_contain_text("3.0 s")
    sync_api.expect(group).to_have_class(re.compile(r"\bfailed\b"))
    assert group.get_attribute("open") is None
    sync_api.expect(group.locator(".tool")).to_have_count(3)
    sync_api.expect(page.locator("#transcript .msg.assistant")).to_contain_text(
        "Drawn."
    )


@pytest.mark.parametrize("scenario", [_three_calls_then_text])
def test_a_reload_folds_the_same_tool_calls(page, live: Live) -> None:
    page.goto(live.url)
    sync_api.expect(page.locator("#transcript details.tools .tool")).to_have_count(3)
    page.reload()
    sync_api.expect(page.locator("#transcript details.tools")).to_have_count(1)
    sync_api.expect(page.locator("#transcript .tool")).to_have_count(3)


def _two_calls_running(_settings: Settings) -> dict:
    return {"start": [
        {"type": "tool_execution_start", "toolCallId": "t1", "toolName": "read_skill",
         "args": {}},
        {"type": "tool_execution_end", "toolCallId": "t1", "toolName": "read_skill",
         "result": {"content": []}, "isError": False, "durationMs": 500},
        {"type": "tool_execution_start", "toolCallId": "t2", "toolName": "image_generate",
         "args": {}},
    ]}  # fmt: skip


@pytest.mark.parametrize("scenario", [_two_calls_running])
def test_a_group_stays_open_while_a_call_runs(page, live: Live) -> None:
    page.goto(live.url)
    group = page.locator("#transcript details.tools")
    sync_api.expect(group).to_have_count(1)
    sync_api.expect(group).to_have_attribute("open", "")
    sync_api.expect(group.locator(":scope > summary")).to_contain_text("2 tool calls")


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


# -- the command palette ------------------------------------------------------

COMMANDS = {"commands": [
    {"name": "figo-paper", "description": "Make a method figure from a paper", "source": "extension"},
    {"name": "figo-stop", "description": "Stop the running figure task", "source": "extension"},
    {"name": "figo-library", "description": "The exemplar library", "source": "extension"},
    {"name": "skill:figure-brief", "description": "Plan a figure", "source": "skill"},
]}  # fmt: skip


def _commands(_settings: Settings) -> dict:
    return {
        "start": [{"type": "entry_appended", "entry": {"type": "custom",
                   "customType": "figo-note", "data": {"title": "Earlier note"}}}],
        "data:get_commands": COMMANDS,
        "data:new_session": {"cancelled": False},
    }  # fmt: skip


def _names(page) -> list[str]:
    return page.locator("#command-menu [role=option] .cmd").all_inner_texts()


@pytest.mark.parametrize("scenario", [_commands])
def test_slash_opens_the_command_menu(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#input").click()
    page.keyboard.type("/")
    menu = page.locator("#command-menu")
    sync_api.expect(menu).to_be_visible()
    sync_api.expect(page.locator("#input")).to_have_attribute("aria-expanded", "true")
    names = _names(page)
    assert {"/figo-paper", "/skill:figure-brief", "/new", "/compact"} <= set(names)
    page.keyboard.type("fig")
    sync_api.expect(menu.locator("[role=option]")).to_have_count(4)
    names = _names(page)
    assert names[0].startswith("/figo-") and "/new" not in names
    # The typed letters stand out in each name.
    assert menu.locator("[role=option] .cmd b").first.inner_text() == "fig"


@pytest.mark.parametrize("scenario", [_commands])
def test_keys_move_and_complete(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#input").click()
    page.keyboard.type("/figo")
    options = page.locator("#command-menu [role=option]")
    sync_api.expect(options).to_have_count(3)
    sync_api.expect(options.nth(0)).to_have_attribute("aria-selected", "true")
    page.keyboard.press("ArrowDown")
    sync_api.expect(options.nth(1)).to_have_attribute("aria-selected", "true")
    page.keyboard.press("ArrowUp")
    page.keyboard.press("ArrowUp")  # wraps to the last
    sync_api.expect(options.nth(2)).to_have_attribute("aria-selected", "true")
    chosen = options.nth(2).locator(".cmd").inner_text()
    page.keyboard.press("Tab")
    sync_api.expect(page.locator("#input")).to_have_value(f"{chosen} ")
    sync_api.expect(page.locator("#command-menu")).to_be_hidden()
    page.locator("#input").fill("")
    page.keyboard.type("/")
    sync_api.expect(page.locator("#command-menu")).to_be_visible()
    page.keyboard.press("Escape")
    sync_api.expect(page.locator("#command-menu")).to_be_hidden()
    sync_api.expect(page.locator("#input")).to_have_value("/")


@pytest.mark.parametrize("scenario", [_commands])
def test_enter_runs_a_complete_command(page, live: Live) -> None:
    page.goto(live.url)
    sync_api.expect(page.locator(".note")).to_have_count(1)
    page.locator("#input").click()
    page.keyboard.type("/new")
    sync_api.expect(page.locator("#command-menu")).to_be_visible()
    page.keyboard.press("Enter")
    deadline = time.monotonic() + 5
    while not live.commands("new_session") and time.monotonic() < deadline:
        time.sleep(0.05)
    assert live.commands("new_session") and not live.commands("prompt")
    sync_api.expect(page.locator(".note")).to_have_count(0)  # the transcript cleared
    sync_api.expect(page.locator("#input")).to_have_value("")


@pytest.mark.parametrize("scenario", [_commands])
def test_text_with_arguments_closes_the_menu(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#input").click()
    page.keyboard.type("/figo-paper 2401.01234")
    sync_api.expect(page.locator("#command-menu")).to_be_hidden()
    page.keyboard.press("Enter")
    deadline = time.monotonic() + 5
    while not live.commands("prompt") and time.monotonic() < deadline:
        time.sleep(0.05)
    assert [c["message"] for c in live.commands("prompt")] == ["/figo-paper 2401.01234"]


@pytest.mark.parametrize("scenario", [_commands])
def test_a_command_is_recent_before_pi_answers(page, live: Live) -> None:
    """The input clears at once, and the command is recent from then on: a
    slash typed before pi's reply arrives (a slow machine, a busy pi) must
    already find it in the menu."""
    held: list = []
    page.route("**/api/prompt", lambda route: held.append(route))
    page.goto(live.url)
    page.locator("#input").click()
    page.keyboard.type("/figo-stop")
    page.keyboard.press("Enter")
    sync_api.expect(page.locator("#input")).to_have_value("")
    page.keyboard.type("/")
    menu = page.locator("#command-menu")
    sync_api.expect(menu.locator(".group").first).to_have_text("Recent")
    assert _names(page)[0] == "/figo-stop"
    for route in held:
        route.continue_()


@pytest.mark.parametrize("scenario", [_commands])
def test_a_command_run_comes_back_as_recent(page, live: Live) -> None:
    page.goto(live.url)
    page.locator("#input").click()
    page.keyboard.type("/figo-stop")
    page.keyboard.press("Enter")
    sync_api.expect(page.locator("#input")).to_have_value("")
    page.keyboard.type("/")
    menu = page.locator("#command-menu")
    sync_api.expect(menu.locator(".group").first).to_have_text("Recent")
    assert _names(page)[0] == "/figo-stop"
    assert _names(page).count("/figo-stop") == 1
    # Typing ranks by the match alone: no recent group then.
    page.keyboard.type("lib")
    sync_api.expect(menu.locator(".group", has_text="Recent")).to_have_count(0)


@pytest.mark.parametrize("scenario", [_commands])
def test_bad_stored_recents_are_ignored(page, live: Live) -> None:
    page.add_init_script("localStorage.setItem('figo-recent-commands', '{not json')")
    page.goto(live.url)
    page.locator("#input").click()
    page.keyboard.type("/")
    menu = page.locator("#command-menu")
    sync_api.expect(menu.locator("[role=option]").first).to_be_visible()
    sync_api.expect(menu.locator(".group", has_text="Recent")).to_have_count(0)
    page.keyboard.press("Escape")
    page.keyboard.press("Backspace")
    page.evaluate(
        "localStorage.setItem('figo-recent-commands', JSON.stringify(['gone', 'figo-paper']))"
    )
    page.keyboard.type("/")
    sync_api.expect(menu.locator(".group").first).to_have_text("Recent")
    assert _names(page)[0] == "/figo-paper"
    assert "/gone" not in _names(page)


@pytest.mark.parametrize("scenario", [_commands])
def test_ctrl_k_opens_the_menu_from_anywhere(page, live: Live) -> None:
    page.goto(live.url)
    page.locator(".brand").click()
    page.keyboard.press("Control+k")
    sync_api.expect(page.locator("#input")).to_be_focused()
    sync_api.expect(page.locator("#input")).to_have_value("/")
    sync_api.expect(page.locator("#command-menu")).to_be_visible()
    page.keyboard.press("Escape")
    page.locator(".brand").click()
    page.locator("#input").fill("")
    page.locator(".brand").click()
    page.keyboard.press("/")
    sync_api.expect(page.locator("#command-menu")).to_be_visible()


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
