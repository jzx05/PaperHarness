"""The pi bridge, offline: a thread plays the pi extension on a pair of pipes."""

from __future__ import annotations

import base64
import json
import os
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from figo.ask import Brief, Question
from figo.planner import pi
from tests.unit_tests.helpers import GOOD as FIGURE


class FakePi:
    """The extension's side of the protocol: answers figo's requests with
    ``reply(method, params, call)``, where ``call`` sends a request back."""

    def __init__(self, reply: Callable[[str, dict, Callable[..., Any]], Any]) -> None:
        to_figo_r, to_figo_w = os.pipe()
        to_pi_r, to_pi_w = os.pipe()
        self._out = os.fdopen(to_figo_w, "w", encoding="utf-8")
        self._in = os.fdopen(to_pi_r, encoding="utf-8")
        self.bridge = pi.Bridge(
            os.fdopen(to_figo_r, encoding="utf-8"),
            os.fdopen(to_pi_w, "w", encoding="utf-8"),
        )
        self.notes: list[dict] = []
        self._reply = reply
        self._ids = iter(range(1000, 10**6))
        self._answers: dict[int, Any] = {}
        self._lock = threading.Condition()
        threading.Thread(target=self._read, daemon=True).start()

    def close(self) -> None:
        self._out.close()

    def _send(self, message: dict) -> None:
        self._out.write(json.dumps(message) + "\n")
        self._out.flush()

    def call(self, method: str, params: dict) -> Any:
        request_id = next(self._ids)
        self._send({"id": request_id, "method": method, "params": params})
        with self._lock:
            self._lock.wait_for(lambda: request_id in self._answers, timeout=60)
            return self._answers.pop(request_id)

    def _read(self) -> None:
        for line in self._in:
            message = json.loads(line)
            if "method" not in message:
                with self._lock:
                    self._answers[message["id"]] = message
                    self._lock.notify_all()
            elif "id" not in message:
                self.notes.append(message)
            else:
                # figo's requests block until answered, and answering may
                # need calls back into figo: one thread each.
                threading.Thread(
                    target=self._answer, args=(message,), daemon=True
                ).start()

    def _answer(self, message: dict) -> None:
        result = self._reply(message["method"], message["params"], self.call)
        if self._out.closed:
            return
        self._send({"id": message["id"], "result": result})


def _question(**fields: Any) -> Question:
    return Question(
        id="q-style", question="Which style?", options=["flat", "3d"], **fields
    )


def test_requests_and_notifications_cross_the_bridge() -> None:
    fake = FakePi(lambda method, params, call: {"echo": [method, params]})
    fake.bridge.notify("pack", {"pack": "/tmp/p", "path": Path("/x")})
    assert fake.bridge.request("ping", {"n": 1}) == {"echo": ["ping", {"n": 1}]}
    assert fake.notes == [
        {"method": "pack", "params": {"pack": "/tmp/p", "path": str(Path("/x"))}}
    ]


def test_a_request_fails_once_pi_is_gone() -> None:
    fake = FakePi(lambda *_: None)
    fake.close()
    with pytest.raises(pi.BridgeClosed):
        fake.bridge.request("session", {})


def test_pi_answers_figo_requests_only_during_a_session() -> None:
    fake = FakePi(lambda *_: None)
    reply = fake.call("before_stop", {})
    assert "outside an agent session" in reply["error"]


@pytest.mark.parametrize(
    ("reply", "answer", "option", "default"),
    [
        ({"option": 1}, "3d", 1, False),
        ({"option": 0, "default": True}, "flat", 0, True),
        ({"text": " isometric "}, "isometric", None, False),
        ({"text": "done"}, "done", None, False),
    ],
)
def test_asker_reads_pi_replies(monkeypatch, reply, answer, option, default) -> None:
    fake = FakePi(lambda method, params, call: reply)
    monkeypatch.setattr(pi, "_bridge", fake.bridge)
    got = pi.BridgeAsker().ask(_question(), accepted=Brief())
    assert (got.answer, got.option, got.accepted_default) == (answer, option, default)


def test_question_images_reach_pi_but_not_the_agent_schema(monkeypatch) -> None:
    seen: list[dict] = []
    fake = FakePi(lambda method, params, call: seen.append(params) or {"option": 0})
    monkeypatch.setattr(pi, "_bridge", fake.bridge)
    pi.BridgeAsker().ask(_question(images=["/p/c1.png"]), accepted=Brief())
    assert seen[0]["images"] == ["/p/c1.png"]
    assert "images" not in Question.model_json_schema()["properties"]


def test_a_session_runs_tools_hooks_and_the_gate_through_pi(
    monkeypatch, figure_toolkit, tmp_path: Path
) -> None:
    toolkit = figure_toolkit(FIGURE)
    root = Path(toolkit.pack.root)
    calls: dict[str, Any] = {}

    def play(method: str, params: dict, call: Callable[..., Any]) -> Any:
        assert method == "session"
        calls["request"] = params
        calls["render"] = call(
            "call_tool", {"name": "render", "arguments": {"note": "pi"}}
        )
        calls["outside"] = call("guard", {"path": "/etc/passwd", "write": True})
        calls["inside"] = call(
            "guard", {"path": str(root / "figure.svg"), "write": True}
        )
        calls["edited"] = call("after_edit", {"path": str(root / "figure.svg")})
        calls["stop"] = call("before_stop", {})
        return {"model": "faux/m", "turns_used": 2, "total_cost_usd": 0.5, "usage": {}}

    fake = FakePi(play)
    monkeypatch.setattr(pi, "_bridge", fake.bridge)
    planner = pi.PiPlanner(
        cwd=root,
        phase="draw",
        transcript_path=tmp_path / "t.jsonl",
        allow_bash=False,
        allow_web=True,
    )
    result = planner.solve(system_prompt="sys", user_message="go", toolkit=toolkit)

    request = calls["request"]
    assert request["allow_web"] is True
    assert (request["phase"], request["cwd"], request["user_message"]) == (
        "draw",
        str(root),
        "go",
    )
    assert "render" in {tool["name"] for tool in request["tools"]}
    render = calls["render"]["result"]
    assert render["is_error"] is False
    assert render["content"][0]["type"] == "text"
    assert calls["outside"]["result"]["reason"]
    assert calls["inside"]["result"]["reason"] is None
    assert "result" in calls["edited"] and "result" in calls["stop"]
    assert result.error is None
    assert result.stats["model"] == "faux/m"
    assert result.stats["total_cost_usd"] == 0.5
    assert toolkit.tool_counts["render"] == 1


def test_the_visual_review_asks_pi_with_the_files_attached(monkeypatch) -> None:
    seen: list[tuple[str, dict]] = []
    fake = FakePi(
        lambda method, params, call: seen.append((method, params)) or '["Fix x."]'
    )
    monkeypatch.setattr(pi, "_bridge", fake.bridge)
    consult = pi.PiPlanner(
        cwd=Path(), phase="spec", transcript_path=Path("t.jsonl"), allow_bash=False
    ).consultant()
    answer = consult("Review it.", {"render.png": b"\x89PNG", "spec.md": b"# Spec"})
    assert answer == '["Fix x."]'
    method, params = seen[0]
    assert (method, params["prompt"]) == ("consult", "Review it.")
    files = {f["name"]: base64.b64decode(f["data"]) for f in params["files"]}
    assert files == {"render.png": b"\x89PNG", "spec.md": b"# Spec"}


def test_pi_command_prefers_figo_pi(monkeypatch: pytest.MonkeyPatch) -> None:
    from figo.planner import pi as pi_planner

    monkeypatch.setenv("FIGO_PI", r"C:\figo\bin\pi.cmd")
    assert pi_planner.pi_command() == [r"C:\figo\bin\pi.cmd"]
    monkeypatch.delenv("FIGO_PI")
    monkeypatch.setattr(pi_planner.shutil, "which", lambda name: "/opt/bin/pi")
    assert pi_planner.pi_command() == ["/opt/bin/pi"]
    monkeypatch.setattr(pi_planner.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="pi is not on PATH"):
        pi_planner.pi_command()
