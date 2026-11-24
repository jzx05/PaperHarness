"""M4: style inputs of the image requests, and the visual review before stopping."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.figure.blueprint import make_candidates
from figo.figure.review import (
    MAX_REVIEW_ROUNDS,
    REVIEW_PROMPT,
    Point,
    parse_points,
)
from figo.figure.spec import FigureSpec
from figo.figure.style import (
    REFERENCE_PROMPT,
    add_favorite,
    add_reference,
    builtin_styles,
    preferences_dir,
    preferences_text,
    style_inputs,
)
from figo.imagegen import ImageSettings
from tests.unit_tests.helpers import DEMO_DIR, GOOD, make_pdf, make_png

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
SETTINGS = ImageSettings.from_config(
    {"image": {"models": [{"base_url": "https://x/v1", "model": "m", "api_key": "k"}]}},
    environ={},
)


def _png(tmp_path: Path, name: str, color: tuple[int, int, int]) -> Path:
    path = tmp_path / name
    path.write_bytes(make_png(40, 30, color))
    return path


def test_style_comes_from_references_then_favorites_then_a_preset(
    make_pack, tmp_path: Path, isolated_home: Path
) -> None:
    preferences = isolated_home / "preferences"
    preferences.mkdir()
    (preferences / "preferences.md").write_text("No gradients.", encoding="utf-8")
    pack = make_pack(style_preset="line-art", style="muted")
    # Nothing but the preset: its fragment, the standing preferences, the note.
    inputs = style_inputs(pack)
    assert inputs.source == "preset" and not inputs.images
    lines = inputs.lines()
    assert lines[0].startswith("Style (Line Art): No fills")
    assert lines[1:] == [
        "Standing preferences of the user: No gradients.",
        "Style: muted",
    ]
    # A favorite outranks the preset.
    _png(preferences, "kept.png", (200, 0, 0))
    inputs = style_inputs(pack)
    assert inputs.source == "favorites" and inputs.preset is None
    assert inputs.lines()[0] == REFERENCE_PROMPT
    # A reference of the run outranks the favorites; a PDF gives the page asked for.
    pdf = make_pdf(tmp_path / "paper.pdf", ["one", "two"])
    assert add_reference(pack, f"{pdf}#2").name == "ref-1.png"
    add_reference(pack, str(_png(tmp_path, "b.png", (0, 0, 200))))
    inputs = style_inputs(pack)
    assert inputs.source == "references"
    assert [name for name, _ in inputs.images] == ["style-ref-1.png", "style-ref-2.png"]
    for bad, message in (
        (str(tmp_path / "missing.png"), "no such reference"),
        (f"{pdf}#x", "must be a number"),
        (f"{pdf}#9", "no page 9"),
    ):
        with pytest.raises(ValueError, match=message):
            add_reference(pack, bad)
    assert pack.references_dir in pack.protected_paths()


def test_references_go_to_the_image_model_and_into_the_prompt(
    make_pack, tmp_path: Path, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    add_reference(pack, str(_png(tmp_path, "a.png", (0, 120, 0))))
    records = make_candidates(pack, FigureSpec.model_validate(DEMO_SPEC), SETTINGS)
    call = fake_image_model[-1]
    assert [name for name, _ in call["references"]] == ["style-ref-1.png"]
    assert REFERENCE_PROMPT in call["prompt"] and records[0]["style"] == "references"
    text = (pack.candidates_dir / "c1.txt").read_text(encoding="utf-8")
    assert REFERENCE_PROMPT in text


def test_favorites_keep_a_packs_blueprint_or_a_candidate(make_pack) -> None:
    pack = make_pack(DEMO_SPEC)
    with pytest.raises(ValueError, match="no image"):
        add_favorite(pack)
    make_candidates(pack, FigureSpec.model_validate(DEMO_SPEC), SETTINGS)
    kept = add_favorite(pack, "c1")
    assert kept.parent == preferences_dir() and kept.name.endswith("-c1.png")
    assert set(builtin_styles()) >= {"clean-pastel", "line-art"}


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


def test_the_command_line_takes_references_a_preset_and_favorites(
    tmp_path: Path, capsys
) -> None:
    from figo.cli.main import main
    from figo.pack import Pack
    from tests.unit_tests.helpers import TOY_PAPER

    root = tmp_path / "pack"
    reference = _png(tmp_path, "ref.png", (10, 10, 10))
    script = DEMO_DIR / "script.json"
    status = main(
        ["--log-level", "WARNING", "new", str(TOY_PAPER), "--pack", str(root),
         "--ref", str(reference), "--style-preset", "line-art", "--no-ask",
         "--planner", "scripted", "--script", str(script)]
    )  # fmt: skip
    capsys.readouterr()
    pack = Pack.open(root)
    assert status == 0 and pack.options.style_preset == "line-art"
    assert (pack.references_dir / "ref-1.png").is_file()
    assert main(["--json", "favorite", str(root), "c1"]) == 0
    kept = json.loads(capsys.readouterr().out)["data"]["favorite"]
    assert Path(kept).is_file()
    with pytest.raises(SystemExit):
        main(["new", str(TOY_PAPER), "--ref", str(tmp_path / "missing.png"),
              "--planner", "scripted", "--script", str(script)])  # fmt: skip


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


def test_liked_pictures_are_summarized_once_into_preferences(
    isolated_home: Path,
) -> None:
    from figo.figure.liked import refresh_liked_summary

    liked = isolated_home / "preferences" / "liked"
    liked.mkdir(parents=True)
    (liked / "a.png").write_bytes(make_png(40, 30, (200, 220, 240)))
    asked: list[dict] = []

    def consult(prompt: str, files) -> str:
        asked.append(dict(files))
        return "Pale fills.\n  Thick outlines."

    assert refresh_liked_summary(consult) is True
    assert refresh_liked_summary(consult) is False  # unchanged: nothing asked again
    assert len(asked) == 1
    assert preferences_text() == "Pale fills. Thick outlines."

    (liked / "b.png").write_bytes(make_png(40, 30, (240, 200, 200)))
    assert refresh_liked_summary(consult) is True
    assert len(asked[1]) == 2


def test_a_failing_or_missing_consultant_leaves_preferences_alone(
    isolated_home: Path,
) -> None:
    from figo.figure.liked import refresh_liked_summary

    liked = isolated_home / "preferences" / "liked"
    liked.mkdir(parents=True)
    (liked / "a.png").write_bytes(make_png(40, 30, (200, 220, 240)))
    (isolated_home / "preferences" / "preferences.md").write_text("old", "utf-8")

    def broken(prompt: str, files) -> str:
        raise RuntimeError("no model")

    assert refresh_liked_summary(broken) is False
    assert refresh_liked_summary(None) is False
    assert preferences_text() == "old"
