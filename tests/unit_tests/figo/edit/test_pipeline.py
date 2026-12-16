"""The edit flow announces its long steps and says where it ended."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from figo.ask import Answer
from figo.edit import pipeline as edit_flow
from figo.edit.pack import EditPack
from figo.utils.images import encode_png


def _events() -> list[tuple[str, dict]]:
    return []


def stand_in(root: Path) -> EditPack:
    """A fresh edit pack on a small picture, its mode not chosen yet."""
    picture = root / "figure.png"
    picture.write_bytes(encode_png(Image.new("RGB", (80, 40), "white")))
    pack = EditPack.create(picture, root / "packs")
    assert "mode" not in pack.meta
    return pack


def test_reconstruct_announces_its_stage(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def reconstruct(pack, events):
        return {"svg_status": "passed", "report": "r.md"}

    monkeypatch.setattr(edit_flow, "_reconstruct", reconstruct)
    summary = edit_flow.run(
        stand_in(tmp_path),
        asker=None,
        svg_only=True,
        events=lambda kind, data: seen.append((kind, data)),
    )

    assert seen[0] == ("plan", {"stages": ["reconstruct"], "done": []})
    assert seen[1] == ("stage", {"stage": "reconstruct"})
    assert seen[-1] == ("stage", {"stage": "reconstruct", "done": True})
    assert summary["status"] == "passed"


def test_revise_announces_its_stage(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def revise(pack, asker, events, request):
        return {"kept": 1, "image": "rounds/1/1.png"}

    monkeypatch.setattr(edit_flow, "_revise", revise)
    summary = edit_flow.run(
        stand_in(tmp_path),
        asker=None,
        events=lambda kind, data: seen.append((kind, data)),
    )

    assert seen[0] == ("plan", {"stages": ["edit"], "done": []})
    assert seen[1] == ("stage", {"stage": "edit"})
    assert seen[-1] == ("stage", {"stage": "edit", "done": True})
    assert summary["status"] == "edited"


def test_editing_without_an_asker_fails_before_any_request(tmp_path) -> None:
    # Without an asker the flow defaults to editing, whose rounds ask the
    # user; it must stop at once, not crash on the first question.
    with pytest.raises(ValueError, match="needs an asker"):
        edit_flow.run(stand_in(tmp_path), asker=None)


def test_a_failing_stage_is_still_closed(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def reconstruct(pack, events):
        raise RuntimeError("boom")

    monkeypatch.setattr(edit_flow, "_reconstruct", reconstruct)
    with pytest.raises(RuntimeError, match="boom"):
        edit_flow.run(
            stand_in(tmp_path),
            asker=None,
            svg_only=True,
            events=lambda kind, data: seen.append((kind, data)),
        )

    assert ("stage", {"stage": "reconstruct", "done": True}) in seen


def test_an_edit_pack_from_a_figure_carries_the_paper_context(
    make_pack, tmp_path
) -> None:
    from figo.edit.pack import EditPack
    from tests.unit_tests.helpers import prepare_blueprint, spec_data

    pack = make_pack(spec=spec_data())
    prepare_blueprint(pack)
    edit = EditPack.create_from_figure(pack, tmp_path, root=pack.root / "edits")
    assert edit.versions[0]["image"] == "versions/v0.png"
    assert (edit.context_dir / "figure_spec.json").is_file()
    assert (edit.context_dir / "method.md").is_file()
    assert edit.meta["context"]["source_pack"] == str(pack.root)


class OneAnswer:
    """The user: picks ``option`` once; a second question fails the test."""

    def __init__(self, option: int) -> None:
        self.option, self.asked = option, 0

    def ask(self, question, *, accepted):
        self.asked += 1
        assert self.asked == 1, f"asked again: {question.id}"
        return Answer(question.id, question.options[self.option], option=self.option)


def test_the_mode_is_asked_once_and_kept(monkeypatch, tmp_path) -> None:
    from PIL import Image

    image = tmp_path / "figure.png"
    image.write_bytes(encode_png(Image.new("RGB", (40, 20), "white")))
    pack = EditPack.create(image, tmp_path / "packs")
    monkeypatch.setattr(
        edit_flow, "_reconstruct", lambda p, e: {"svg_status": "passed"}
    )
    asker = OneAnswer(option=1)
    edit_flow.run(pack, asker=asker)
    assert EditPack.open(pack.root).meta["mode"] == "svg"
    # A resumed run does the same without asking.
    summary = edit_flow.run(EditPack.open(pack.root), asker=asker)
    assert summary["status"] == "passed" and asker.asked == 1


def _image_pack(tmp_path) -> EditPack:
    from PIL import Image

    image = tmp_path / "figure.png"
    image.write_bytes(encode_png(Image.new("RGB", (40, 20), "white")))
    return EditPack.create(image, tmp_path / "packs")


def test_a_one_off_svg_run_leaves_the_kept_mode(monkeypatch, tmp_path) -> None:
    pack = _image_pack(tmp_path)
    pack.meta["mode"] = "edit"
    pack.save()
    monkeypatch.setattr(
        edit_flow, "_reconstruct", lambda p, e: {"svg_status": "passed"}
    )
    edit_flow.run(pack, asker=None, svg_only=True)
    assert EditPack.open(pack.root).meta["mode"] == "edit"


def test_a_finished_reconstruction_asks_again_what_to_do(monkeypatch, tmp_path) -> None:
    # Reconstructing a version that already passed would redo a whole agent
    # session for nothing: the user is asked again, and the answer is kept.
    import json

    pack = _image_pack(tmp_path)
    pack.meta["mode"] = "svg"
    pack.save()
    svg = pack.svg_dir(pack.version)
    svg.mkdir(parents=True)
    (svg / "pack.json").write_text(json.dumps({"result": {"status": "passed"}}))
    monkeypatch.setattr(edit_flow, "_revise", lambda p, a, e, r: {"kept": 0})
    asker = OneAnswer(option=0)
    edit_flow.run(EditPack.open(pack.root), asker=asker)
    assert asker.asked == 1 and EditPack.open(pack.root).meta["mode"] == "edit"
