"""M4: style inputs of the image requests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.figure.blueprint import make_candidates
from figo.figure.spec import FigureSpec
from figo.figure.style import (
    PREFERENCES_HEADING,
    REFERENCE_PROMPT,
    add_favorite,
    add_reference,
    builtin_styles,
    preferences_dir,
    preferences_text,
    style_inputs,
)
from figo.imagegen import ImageSettings
from tests.unit_tests.helpers import DEMO_DIR, make_pdf, make_png

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
SETTINGS = ImageSettings.from_config(
    {"image": {"models": [{"base_url": "https://x/v1", "model": "m", "api_key": "k"}]}},
    environ={},
)


@pytest.fixture(autouse=True)
def replay(quiet_asker):
    """Every run here is a replayed figure task: no model, no dialogs."""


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
    # Nothing but the preset: its fragment and the standing preferences.
    inputs = style_inputs(pack)
    assert inputs.source == "preset" and not inputs.images
    lines = inputs.lines()
    assert lines[0].startswith("Style (Line Art): No fills")
    assert lines[1:] == [
        f"{PREFERENCES_HEADING}\n\nNo gradients.",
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
    # Once chosen, the candidate's image is blueprint.png; it is still kept
    # under the candidate's name.
    from figo.ask import DefaultAsker
    from figo.figure.blueprint import choose_blueprint

    choose_blueprint(
        pack, FigureSpec.model_validate(DEMO_SPEC), SETTINGS, DefaultAsker()
    )
    kept.unlink()
    again = add_favorite(pack, "c1")
    assert again.name.endswith("-c1.png") and again.read_bytes() == (
        pack.blueprint_path.read_bytes()
    )
    assert set(builtin_styles()) >= {"clean-pastel", "line-art"}


def test_the_command_line_takes_references_a_preset_and_favorites(
    tmp_path: Path, capsys, offline
) -> None:
    from figo.cli.main import main
    from figo.figure.pack import Pack
    from tests.unit_tests.helpers import TOY_PAPER

    root = tmp_path / "pack"
    reference = _png(tmp_path, "ref.png", (10, 10, 10))
    offline(DEMO_DIR / "script.json")
    status = main(
        ["--log-level", "WARNING", "new", str(TOY_PAPER), "--pack", str(root),
         "--ref", str(reference), "--style-preset", "line-art", "--no-ask"]
    )  # fmt: skip
    capsys.readouterr()
    pack = Pack.open(root)
    assert status == 0 and pack.options.style_preset == "line-art"
    assert (pack.references_dir / "ref-1.png").is_file()
    assert main(["--json", "favorite", str(root), "c1"]) == 0
    kept = json.loads(capsys.readouterr().out)["data"]["favorite"]
    assert Path(kept).is_file()
    with pytest.raises(SystemExit):
        main(["new", str(TOY_PAPER), "--ref", str(tmp_path / "missing.png")])


def test_preferences_are_one_hand_written_file(isolated_home: Path) -> None:
    folder = isolated_home / "preferences"
    folder.mkdir()
    assert preferences_text() == ""
    (folder / "preferences.md").write_text(
        "Palette: #BEA5CC #9BB2DE #99CBC1.\n", encoding="utf-8"
    )
    assert preferences_text() == "Palette: #BEA5CC #9BB2DE #99CBC1."
    # A leftover note from the old two-file layout is not read.
    (folder / "note.md").write_text("Different hues.", encoding="utf-8")
    assert preferences_text() == "Palette: #BEA5CC #9BB2DE #99CBC1."


def test_the_excluded_looks_name_a_finish_not_a_topic() -> None:
    from figo.figure.style import look_violations

    asked = look_violations("soft drop shadows, a 3D block, a glowing card")
    assert [item.split(" (")[0] for item in asked] == [
        "a shadow", "a 3D block", "a glossy or glowing finish",
    ]  # fmt: skip
    # Fills, corners, and the arrows' course are the style's to decide.
    assert (
        look_violations(
            "each stage sits in a pale tinted band; rounded cards with a soft "
            "gradient fill; a curved arrow back to the planner"
        )
        == []
    )
    # Content that shares a word with a look is not a look.
    assert (
        look_violations(
            "a 3D point cloud as input; dashed arrows carry gradients back; a "
            "loss curve as a small chart"
        )
        == []
    )
