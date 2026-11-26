"""M4: style inputs of the image requests, and the visual review before stopping."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.figure.blueprint import make_candidates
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


def test_liked_pictures_are_summarized_once_into_preferences(
    isolated_home: Path,
) -> None:
    from figo.figure.preferences import refresh_liked_summary

    liked = isolated_home / "preferences" / "liked"
    liked.mkdir(parents=True)
    (liked / "a.png").write_bytes(make_png(40, 30, (200, 220, 240)))
    asked: list[dict] = []
    titles: list[str | None] = []

    def consult(prompt: str, files, *, title=None) -> str:
        asked.append(dict(files))
        titles.append(title)
        return "Pale fills.\n  Thick outlines."

    assert refresh_liked_summary(consult) is True
    assert refresh_liked_summary(consult) is False  # unchanged: nothing asked again
    assert len(asked) == 1
    assert titles == ["Style preferences"]
    assert preferences_text() == "Pale fills. Thick outlines."

    (liked / "b.png").write_bytes(make_png(40, 30, (240, 200, 200)))
    assert refresh_liked_summary(consult) is True
    assert len(asked[1]) == 2


def test_a_failing_or_missing_consultant_leaves_preferences_alone(
    isolated_home: Path,
) -> None:
    from figo.figure.preferences import refresh_liked_summary

    liked = isolated_home / "preferences" / "liked"
    liked.mkdir(parents=True)
    (liked / "a.png").write_bytes(make_png(40, 30, (200, 220, 240)))
    (isolated_home / "preferences" / "preferences.md").write_text("old", "utf-8")

    def broken(prompt: str, files, *, title=None) -> str:
        raise RuntimeError("no model")

    assert refresh_liked_summary(broken) is False
    assert refresh_liked_summary(None) is False
    assert preferences_text() == "old"


def test_the_users_own_note_is_a_standing_preference_too(isolated_home: Path) -> None:
    from figo.figure.style import preferences_text

    folder = isolated_home / "preferences"
    folder.mkdir()
    (folder / "note.md").write_text(
        "Different hues for neighboring modules.\n", encoding="utf-8"
    )
    # The note carries without a generated summary...
    assert preferences_text() == "Different hues for neighboring modules."
    # ...and follows one, which keeps its generated hash line out of the text.
    (folder / "preferences.md").write_text(
        "<!-- liked: abc -->\nPale fills.", encoding="utf-8"
    )
    assert preferences_text() == "Pale fills. Different hues for neighboring modules."
