"""The relay between pi and the page: events out, dialogs paired, answers in."""

from __future__ import annotations

import json
import queue
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from figo.web.relay import DialogGone, Relay
from figo.web.rpc import PiProcess

FAKE = Path(__file__).with_name("fake_pi.py")


def note(**data: Any) -> dict:
    return {"type": "entry_appended",
            "entry": {"type": "custom", "customType": "figo-note", "data": data}}  # fmt: skip


def select(id_: str, title: str, options: list[str]) -> dict:
    return {"type": "extension_ui_request", "id": id_, "method": "select",
            "title": title, "options": options}  # fmt: skip


def _relay(tmp_path: Path, scenario: dict, history: int = 500) -> Relay:
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(scenario, ensure_ascii=False), encoding="utf-8")
    pi = PiProcess([sys.executable, str(FAKE), str(path)], cwd=tmp_path,
                   env={"FAKE_PI_LOG": str(tmp_path / "sent.jsonl")})  # fmt: skip
    relay = Relay(pi, history=history)
    relay.start()
    return relay


def _until(items: queue.Queue, kind: str, timeout: float = 5) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            item = items.get(timeout=0.1)
        except queue.Empty:
            continue
        if item["kind"] == kind:
            return item
    raise AssertionError(f"no {kind} item")


def _sent(tmp_path: Path) -> list[dict]:
    path = tmp_path / "sent.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    return [json.loads(line) for line in lines]


QUESTION = [
    note(title="Pick the blueprint", markdown="Three candidates were drawn."),
    note(title="Candidates", images=["/p/c1.png", "/p/c2.png"]),
    select("ui-1", "Pick the blueprint\nThe image model drew three.", ["c1 · gemini", "c2 · gpt"]),
]  # fmt: skip


def test_a_note_with_pictures_joins_the_next_dialog(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"start": QUESTION})
    try:
        items = relay.subscribe()
        dialog = _until(items, "dialog")
        assert dialog["id"] == "ui-1" and dialog["method"] == "select"
        assert dialog["options"] == ["c1 · gemini", "c2 · gpt"]
        assert dialog["question"]["images"] == ["/p/c1.png", "/p/c2.png"]
        assert dialog["question"]["markdown"] == "Three candidates were drawn."
    finally:
        relay.stop()


def test_state_replays_the_open_dialog(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"start": QUESTION})
    try:
        _until(relay.subscribe(), "dialog")
        state = relay.state()
        assert state["dialog"]["id"] == "ui-1"
        assert state["dialog"]["question"]["images"] == ["/p/c1.png", "/p/c2.png"]
        # The notes are in the history too, for a page that reloads.
        assert [i["kind"] for i in state["history"]].count("note") == 2
    finally:
        relay.stop()


def test_an_answer_goes_to_pi_once(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"start": QUESTION})
    try:
        items = relay.subscribe()
        _until(items, "dialog")
        relay.answer("ui-1", value="c2 · gpt")
        assert _until(items, "dialog_closed")["id"] == "ui-1"
        with pytest.raises(DialogGone):
            relay.answer("ui-1", value="c1 · gemini")
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not _sent(tmp_path):
            time.sleep(0.05)
        answers = [c for c in _sent(tmp_path) if c["type"] == "extension_ui_response"]
        assert answers == [
            {"type": "extension_ui_response", "id": "ui-1", "value": "c2 · gpt"}
        ]
        assert relay.state()["dialog"] is None
    finally:
        relay.stop()


def test_a_dialog_without_a_question_note_has_none(tmp_path: Path) -> None:
    # A plain confirm (a command's "Run it?") carries no figo question.
    confirm = {"type": "extension_ui_request", "id": "ui-2", "method": "confirm",
               "title": "Run it?", "message": "figo icons build"}  # fmt: skip
    relay = _relay(tmp_path, {"start": [note(title="Gate passed"), confirm]})
    try:
        dialog = _until(relay.subscribe(), "dialog")
        assert dialog["method"] == "confirm" and dialog["question"] is None
    finally:
        relay.stop()


def test_a_prompt_while_busy_steers(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"start": [{"type": "agent_start"}]})
    try:
        _until(relay.subscribe(), "event")
        assert relay.state()["busy"]
        relay.prompt("draw the encoder smaller")
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not _sent(tmp_path):
            time.sleep(0.05)
        (sent,) = _sent(tmp_path)
        assert sent["type"] == "prompt" and sent["streamingBehavior"] == "steer"
    finally:
        relay.stop()


def test_figo_run_status_and_notifications_are_published(tmp_path: Path) -> None:
    status = {"type": "extension_ui_request", "id": "s", "method": "setStatus",
              "statusKey": "figo-run", "statusText": "figo · spec · 12s · $0.04"}  # fmt: skip
    told = {"type": "extension_ui_request", "id": "n", "method": "notify",
            "message": "No figure packs yet.", "notifyType": "info"}  # fmt: skip
    relay = _relay(tmp_path, {"start": [status, told]})
    try:
        items = relay.subscribe()
        assert _until(items, "status")["text"] == "figo · spec · 12s · $0.04"
        assert _until(items, "notify")["message"] == "No figure packs yet."
        state = relay.state()
        assert state["status"]["figo-run"] == "figo · spec · 12s · $0.04"
        assert state["busy"]  # a figo task is running
    finally:
        relay.stop()


def test_pi_exit_is_published_and_pi_restarts(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"start": QUESTION})
    try:
        items = relay.subscribe()
        _until(items, "dialog")
        relay.pi.send({"type": "exit"})
        assert _until(items, "pi")["state"] == "stopped"
        assert relay.state()["dialog"] is None  # no answer can reach a dead pi
        assert _until(items, "pi")["state"] == "running"
        assert relay.pi.alive
    finally:
        relay.stop()


def test_widgets_are_cleared_when_pi_stops(tmp_path: Path) -> None:
    """A run's progress dies with pi: a page that reconnects after the exit
    must not draw the last snapshot as if the run went on."""
    widget = {"type": "extension_ui_request", "id": "w", "method": "setWidget",
              "widgetKey": "figo-progress", "widgetLines": ['{"v": 1}']}  # fmt: skip
    # Sent on a prompt, not at start: the restarted pi must not send it again.
    relay = _relay(tmp_path, {"prompt": [widget, note(title="shown")]})
    try:
        items = relay.subscribe()
        relay.prompt("go")
        _until(items, "note")
        assert relay.state()["widgets"] == {"figo-progress": ['{"v": 1}']}
        relay.pi.send({"type": "exit"})
        assert _until(items, "pi")["state"] == "stopped"
        assert relay.state()["widgets"] == {}
    finally:
        relay.stop()


def test_a_new_session_clears_the_history(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"start": QUESTION,
                              "data:new_session": {"cancelled": False}})  # fmt: skip
    try:
        items = relay.subscribe()
        _until(items, "dialog")
        assert relay.new_session() is True
        assert _until(items, "session")["state"] == "new"
        state = relay.state()
        assert state["history"] == [] and state["dialog"] is None
    finally:
        relay.stop()


def test_a_cancelled_new_session_keeps_it(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"start": QUESTION,
                              "data:new_session": {"cancelled": True}})  # fmt: skip
    try:
        items = relay.subscribe()
        _until(items, "dialog")
        assert relay.new_session() is False
        assert relay.state()["history"] and relay.state()["dialog"]
    finally:
        relay.stop()


def test_history_is_bounded(tmp_path: Path) -> None:
    records = [note(title=f"n{i}") for i in range(6)]
    relay = _relay(tmp_path, {"start": records}, history=3)
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not any(
            i.get("title") == "n5" for i in relay.state()["history"]
        ):
            time.sleep(0.05)
        history = relay.state()["history"]
        assert [i["title"] for i in history] == ["n3", "n4", "n5"]
        assert [i["seq"] for i in history] == sorted(i["seq"] for i in history)
    finally:
        relay.stop()


def test_status_and_widgets_live_in_the_state_without_colors(tmp_path: Path) -> None:
    colored = "\x1b[38;5;3m⏵⏵ auto mode\x1b[39m"
    ticks = [
        {
            "type": "extension_ui_request",
            "id": f"s{i}",
            "method": "setStatus",
            "statusKey": "figo-run",
            "statusText": f"figo · spec · {i}s",
        }
        for i in range(5)
    ]
    relay = _relay(tmp_path, {"start": [
        *ticks,
        {"type": "extension_ui_request", "id": "m", "method": "setStatus",
         "statusKey": "figo-mode", "statusText": colored},
        {"type": "extension_ui_request", "id": "w", "method": "setWidget",
         "widgetKey": "figo", "widgetLines": [colored]},
        note(title="last"),
    ]})  # fmt: skip
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not relay.state()["history"]:
            time.sleep(0.05)
        state = relay.state()
        assert state["status"] == {
            "figo-run": "figo · spec · 4s",
            "figo-mode": "⏵⏵ auto mode",
        }
        assert state["widgets"] == {"figo": ["⏵⏵ auto mode"]}
        # The status line ticks every second during a run: kept in the
        # history, ten minutes of ticks would push every note out of it.
        assert [h["kind"] for h in state["history"]] == ["note"]
    finally:
        relay.stop()


def test_a_request_returns_pi_s_response(tmp_path: Path) -> None:
    models = [{"provider": "deepseek", "id": "deepseek-v4-pro", "name": "DeepSeek"}]
    relay = _relay(tmp_path, {"data:get_available_models": {"models": models},
                              "fail:set_model": "Model not found"})  # fmt: skip
    try:
        reply = relay.request({"type": "get_available_models"})
        assert reply["models"] == models
        with pytest.raises(RuntimeError, match="Model not found"):
            relay.request({"type": "set_model", "provider": "x", "modelId": "y"})
    finally:
        relay.stop()


def test_stream_deltas_reach_the_page_but_not_the_history(tmp_path: Path) -> None:
    delta = {"type": "message_update",
             "assistantMessageEvent": {"type": "text_delta", "delta": "Hel"}}  # fmt: skip
    partial = {"type": "tool_execution_update", "toolCallId": "t", "partialResult": {}}
    end = {"type": "message_end", "message": {"role": "assistant", "content": []}}
    relay = _relay(tmp_path, {"prompt": [delta, partial, end]})
    try:
        items = relay.subscribe()
        relay.prompt("hi")
        live = [_until(items, "event")["record"]["type"] for _ in range(3)]
        assert live == ["message_update", "tool_execution_update", "message_end"]
        # A page that reloads rebuilds from message_end, which holds the text:
        # the deltas would only push older notes out of the bounded history.
        kept = [
            h["record"]["type"]
            for h in relay.state()["history"]
            if h["kind"] == "event"
        ]
        assert kept == ["message_end"]
    finally:
        relay.stop()


def test_a_summary_note_stays_a_note(tmp_path: Path) -> None:
    summary = note(
        title="Run stopped", kind="summary", tone="error", facts=[["status", "x"]]
    )
    relay = _relay(tmp_path, {"start": [summary]})
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not relay.state()["history"]:
            time.sleep(0.05)
        (item,) = relay.state()["history"]
        assert item["kind"] == "note" and item["note_kind"] == "summary"
        assert item["facts"] == [["status", "x"]]
    finally:
        relay.stop()


def test_only_notes_right_before_a_dialog_are_its_question(tmp_path: Path) -> None:
    tick = {"type": "extension_ui_request", "id": "s", "method": "setStatus",
            "statusKey": "figo-run", "statusText": "figo · asking you"}  # fmt: skip
    confirm = {"type": "extension_ui_request", "id": "c", "method": "confirm",
               "title": "Run figo pack archive?", "message": "Archives the pack."}  # fmt: skip
    tool = {"type": "tool_execution_end", "toolCallId": "t", "toolName": "read",
            "result": {}, "isError": False}  # fmt: skip
    relay = _relay(tmp_path, {"start": [
        # An old answer (/figo-ask) is no part of a confirm that comes later.
        note(title="Answer", markdown="An old answer."), tool, confirm,
    ], "prompt:next": [
        # A status tick between a question's notes and its dialog keeps them.
        note(title="Pick one", markdown="Two were drawn."), tick,
        note(title="Candidates", images=["/p/c1.png"]), select("ui-9", "Pick one", ["c1"]),
    ]})  # fmt: skip
    try:
        items = relay.subscribe()
        first = _until(items, "dialog")
        assert first["id"] == "c" and first["question"] is None
        relay.answer("c", confirmed=True)
        relay.prompt("next")  # the fake pi then plays the picture question
        second = _until(items, "dialog")
        assert second["question"] == {"title": "Pick one", "markdown": "Two were drawn.",
                                      "images": ["/p/c1.png"]}  # fmt: skip
    finally:
        relay.stop()


def test_a_command_pi_refuses_is_told_to_the_page(tmp_path: Path) -> None:
    relay = _relay(tmp_path, {"fail:prompt": "No model selected"})
    try:
        items = relay.subscribe()
        relay.prompt("hello")
        told = _until(items, "notify")
        assert told["level"] == "error" and "No model selected" in told["message"]
    finally:
        relay.stop()
