"""M4: style inputs of the image requests, and the visual review before stopping."""

from __future__ import annotations

import json

import pytest

from figo.figure.review import (
    MAX_REVIEW_ROUNDS,
    REVIEW_PROMPT,
    Point,
    parse_points,
)
from figo.figure.spec import FigureSpec
from figo.imagegen import ImageSettings
from tests.unit_tests.helpers import DEMO_DIR, GOOD

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
SETTINGS = ImageSettings.from_config(
    {"image": {"models": [{"base_url": "https://x/v1", "model": "m", "api_key": "k"}]}},
    environ={},
)


def test_review_points_are_read_from_the_reviewers_answer() -> None:
    answer = (
        'Here:\n[{"severity": "minor", "point": "Lighten X_K = U(I)[S_K]."},'
        ' {"severity": "major", "point": "The arrow points back."},'
        ' {"severity": "minor", "point": " "}]'
    )
    assert parse_points(answer) == [
        Point("Lighten X_K = U(I)[S_K].", major=False),
        Point("The arrow points back.", major=True),
    ]
    # A bare string or an unknown rating never lets a point slip past the agent.
    assert parse_points('["Fix it.", {"severity": "big", "point": "And it."}]') == [
        Point("Fix it.", major=True),
        Point("And it.", major=True),
    ]
    assert parse_points("[]") == []
    with pytest.raises(ValueError):
        parse_points("Looks great.")
    assert "JSON array" in REVIEW_PROMPT and '"minor"' in REVIEW_PROMPT


def test_a_passing_figure_is_reviewed_before_the_agent_stops(figure_toolkit) -> None:
    calls = []

    def reviewer(render: bytes, spec: FigureSpec) -> list[Point]:
        calls.append(len(render))
        return [
            Point("The encoder's arrow points the wrong way.", major=True),
            Point("The decoder's label is unreadable.", major=True),
        ]

    toolkit = figure_toolkit(GOOD, spec=True, reviewer=reviewer)
    toolkit.execute_tool("render", {})
    refused = toolkit.execute_tool("finish", {"status": "success", "summary": "done"})
    assert refused.is_error and refused.data["error"]["code"] == "review"
    assert "round 1 of 3" in refused.data["error"]["message"] and calls
    # Every point needs an answer, and a declined one its reason.
    assert "answer_review" in toolkit.before_stop()
    bad = toolkit.execute_tool(
        "answer_review", {"answers": [{"point": 3, "action": "fixed"}]}
    )
    assert bad.is_error and "2 point(s)" in json.dumps(bad.data)
    bad = toolkit.execute_tool(
        "answer_review", {"answers": [{"point": 1, "action": "declined"}]}
    )
    assert bad.is_error and "say why" in json.dumps(bad.data)
    answered = toolkit.execute_tool(
        "answer_review",
        {
            "answers": [
                {"point": 1, "action": "declined", "reason": "the blueprint has it"},
                {"point": 2, "action": "fixed", "reason": "2 px"},
            ]
        },
    )
    assert answered.data["unanswered"] == []
    # The same revision is not reviewed twice: the agent may stop.
    assert toolkit.before_stop() is None and len(calls) == 1
    rounds = toolkit.pack.review_rounds
    assert rounds[0]["answers"][0]["action"] == "declined"
    from figo.figure.report import write_report

    write_report(toolkit.pack)
    report = toolkit.pack.report_path.read_text(encoding="utf-8")
    assert "## Visual review" in report and "declined: the blueprint has it" in report


def test_minor_points_go_to_the_report_and_never_hold_the_agent(
    figure_toolkit,
) -> None:
    def reviewer(render: bytes, spec: FigureSpec) -> list[Point]:
        return [
            Point("The arrow into the decoder points backwards.", major=True),
            Point("Tighten the gap under the legend.", major=False),
        ]

    toolkit = figure_toolkit(GOOD, spec=True, reviewer=reviewer)
    toolkit.execute_tool("render", {})
    message = toolkit.before_stop()
    assert "points backwards" in message and "legend" not in message
    assert "1 minor point(s)" in message
    toolkit.execute_tool(
        "answer_review",
        {"answers": [{"point": 1, "action": "fixed", "reason": "flipped"}]},
    )
    assert toolkit.before_stop() is None
    entry = toolkit.pack.review_rounds[0]
    assert entry["points"] == ["The arrow into the decoder points backwards."]
    assert entry["notes"] == ["Tighten the gap under the legend."]
    from figo.figure.report import write_report

    write_report(toolkit.pack)
    report = toolkit.pack.report_path.read_text(encoding="utf-8")
    assert "Minor points, left for you" in report and "under the legend" in report


def test_a_round_of_only_minor_points_lets_the_agent_stop(figure_toolkit) -> None:
    toolkit = figure_toolkit(
        GOOD, spec=True, reviewer=lambda render, spec: [Point("Polish.", major=False)]
    )
    toolkit.execute_tool("render", {})
    assert toolkit.before_stop() is None
    assert toolkit.pack.review_rounds[0]["notes"] == ["Polish."]


def test_a_failing_reviewer_lets_the_agent_stop(figure_toolkit) -> None:
    def broken(render: bytes, spec: FigureSpec) -> list[Point]:
        raise RuntimeError("relay down")

    toolkit = figure_toolkit(GOOD, spec=True, reviewer=broken)
    toolkit.execute_tool("render", {})
    assert toolkit.before_stop() is None
    assert "relay down" in toolkit.pack.review_rounds[0]["error"]
    assert MAX_REVIEW_ROUNDS == 3


def test_a_reviewer_is_a_fresh_session_of_backends_that_offer_one() -> None:
    from figo.figure.pipeline import AgentOptions
    from figo.figure.review import ConsultReviewer

    asked = {}

    def consult(prompt: str, files) -> str:
        asked.update(prompt=prompt, files=dict(files))
        return '[{"severity": "minor", "point": "Thicker arrows."}]'

    spec = FigureSpec.model_validate(DEMO_SPEC)
    assert ConsultReviewer(consult)(b"png", spec) == [
        Point("Thicker arrows.", major=False)
    ]
    assert set(asked["files"]) == {"render.png", "spec.md"}
    assert "render.png" in asked["prompt"]
    assert isinstance(AgentOptions().reviewer(), ConsultReviewer)
    assert AgentOptions(planner="scripted").reviewer() is None
