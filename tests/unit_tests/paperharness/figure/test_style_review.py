"""M4: style inputs of the image requests, and the visual review before stopping."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from paperharness.figure.blueprint import make_candidates
from paperharness.figure.review import (
    MAX_REVIEW_ROUNDS,
    REVIEW_PROMPT,
    parse_points,
    rounds_of,
)
from paperharness.figure.spec import FigureSpec
from paperharness.figure.style import (
    REFERENCE_PROMPT,
    add_favorite,
    add_reference,
    builtin_styles,
    preferences_dir,
    style_inputs,
)
from paperharness.imagegen import ImageSettings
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
    assert parse_points('Here:\n["Lighten X_K = U(I)[S_K].", " "]') == [
        "Lighten X_K = U(I)[S_K]."
    ]
    assert parse_points("[]") == []
    with pytest.raises(ValueError):
        parse_points("Looks great.")
    assert "JSON array" in REVIEW_PROMPT


def test_a_passing_figure_is_reviewed_before_the_agent_stops(figure_toolkit) -> None:
    calls = []

    def reviewer(render: bytes, spec: FigureSpec) -> list[str]:
        calls.append(len(render))
        return ["The encoder's fill is too dark.", "Arrows are too thin."]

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
    rounds = rounds_of(toolkit.pack.meta)
    assert rounds[0]["answers"][0]["action"] == "declined"
    from paperharness.figure.report import write_report

    write_report(toolkit.pack)
    report = toolkit.pack.report_path.read_text(encoding="utf-8")
    assert "## Visual review" in report and "declined: the blueprint has it" in report


def test_a_failing_reviewer_lets_the_agent_stop(figure_toolkit) -> None:
    def broken(render: bytes, spec: FigureSpec) -> list[str]:
        raise RuntimeError("relay down")

    toolkit = figure_toolkit(GOOD, spec=True, reviewer=broken)
    toolkit.execute_tool("render", {})
    assert toolkit.before_stop() is None
    assert "relay down" in rounds_of(toolkit.pack.meta)[0]["error"]
    assert MAX_REVIEW_ROUNDS == 3


def test_the_command_line_takes_references_a_preset_and_favorites(
    tmp_path: Path, capsys
) -> None:
    from paperharness.cli.main import main
    from paperharness.pack import Pack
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
    assert main(["favorite", str(root), "c1"]) == 0
    kept = json.loads(capsys.readouterr().out)["favorite"]
    assert Path(kept).is_file()
    with pytest.raises(SystemExit):
        main(["new", str(TOY_PAPER), "--ref", str(tmp_path / "missing.png")])


def test_a_reviewer_is_a_fresh_session_of_backends_that_offer_one() -> None:
    from paperharness.figure.pipeline import AgentOptions
    from paperharness.figure.review import ConsultReviewer

    asked = {}

    def consult(prompt: str, files) -> str:
        asked.update(prompt=prompt, files=dict(files))
        return '["Thicker arrows."]'

    spec = FigureSpec.model_validate(DEMO_SPEC)
    assert ConsultReviewer(consult)(b"png", spec) == ["Thicker arrows."]
    assert set(asked["files"]) == {"render.png", "spec.md"}
    assert "render.png" in asked["prompt"]
    assert isinstance(AgentOptions().reviewer(), ConsultReviewer)
    assert AgentOptions(planner="scripted").reviewer() is None
