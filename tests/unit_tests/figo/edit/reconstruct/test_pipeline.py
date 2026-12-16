"""The reconstruct stage: the demo blueprint redrawn as SVG with no spec, by
a replay planner, judged by the fidelity checks; the browser renders."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.ask import Answer
from figo.canvas.geometry import BBox
from figo.cli.main import main
from figo.edit import pipeline as edit_flow
from figo.edit.pack import EditPack
from figo.edit.reconstruct import pipeline as reconstruct
from figo.edit.reconstruct import session as reconstruct_session
from figo.edit.reconstruct.gate import (
    corrected,
    distance,
    recall_edits,
    squash,
    within_edits,
)
from figo.ocr import TextBox
from tests.unit_tests.helpers import DEMO_DIR


def layout(**changes) -> dict:
    """The demo's layout, as a reconstruction writes it."""
    value = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
    return {**value, **changes}


def script(path, content: dict):
    path.write_text(json.dumps({"reconstruct": [
        {"tool": "read_skill", "args": {"name": "reconstruct-figure"}},
        {"tool": "write_text_file", "args": {"path": "layout.json", "content": json.dumps(content)}},
        {"tool": "submit_layout"},
        {"tool": "finish", "args": {"status": "success", "summary": "done"}},
    ]}), encoding="utf-8")  # fmt: skip
    return path


def run(tmp_path, content: dict, capsys, offline) -> dict:
    offline(script(tmp_path / "s.json", content))
    code = main(["--json", "edit", str(DEMO_DIR / "blueprint.png"), "--svg-only"])
    data = json.loads(capsys.readouterr().out.strip().splitlines()[-1])["data"]
    return {"code": code, **data}


def test_the_image_is_reconstructed_in_its_own_face(
    isolated_home, tmp_path, capsys, offline
) -> None:
    out = run(tmp_path, layout(font="sans"), capsys, offline)
    assert out["code"] == 0 and out["svg_status"] == "passed"
    assert Path(out["pack"]).parent == isolated_home / "packs" / "edit"
    svg = EditPack.open(Path(out["pack"]))
    root = svg.root / "svg" / "v0"
    assert out["svg_pack"] == str(root)
    # The image is the blueprint; its text, frozen, is what the figure answers to.
    figure = (root / "figure.svg").read_text(encoding="utf-8")
    assert "PH Arimo" in figure and ">TinyLoop<" in figure and ">correction<" in figure
    target = json.loads(
        (root / "blueprint" / "target.json").read_text(encoding="utf-8")
    )
    assert {"Observation", "Critic", "TinyLoop"} <= {
        line["text"] for line in target["lines"]
    }
    assert "fontFamily=Arial" in (root / "exports" / "figure.drawio").read_text(
        encoding="utf-8"
    )
    assert "Image reconstructed as SVG" in (root / "report.md").read_text(
        encoding="utf-8"
    )
    # The run measures its own fidelity, for the report.
    meta = json.loads((root / "pack.json").read_text(encoding="utf-8"))
    measured = meta["fidelity"]
    assert measured["text_recall"] == 1.0 and measured["position"] == 1.0
    assert measured["crops"] == 0
    # Once the gate passed, the residual was measured and recorded.
    assert 0 <= measured["residual_share"] < 1
    assert meta["residual_rounds"][0]["share"] >= measured["residual_share"]
    assert "## Residual rounds" in (root / "report.md").read_text(encoding="utf-8")


def test_a_missing_node_fails_on_its_text_and_region(
    isolated_home, tmp_path, capsys, offline
) -> None:
    content = layout()
    content["nodes"] = [n for n in content["nodes"] if n["id"] != "node-critic"]
    content["edges"] = [
        e for e in content["edges"] if "node-critic" not in (e["source"], e["target"])
    ]
    out = run(tmp_path, content, capsys, offline)
    assert out["code"] == 1 and out["svg_status"] == "needs_decision"
    root = EditPack.open(Path(out["pack"])).root / "svg" / "v0"
    findings = json.loads((root / "pack.json").read_text(encoding="utf-8"))["result"][
        "verdict"
    ]["findings"]
    messages = {f["check"]: f["message"] for f in findings if f["severity"] == "error"}
    assert "'Critic'" in messages["text_recall"]
    assert "the figure lacks" in messages["original_regions"]


def test_the_targets_are_frozen(isolated_home, tmp_path, capsys, offline) -> None:
    out = run(tmp_path, layout(), capsys, offline)
    pack = reconstruct.svg_pack(EditPack.open(Path(out["pack"])))
    path = reconstruct_session.target_path(pack)
    path.write_text(
        path.read_text(encoding="utf-8").replace("Critic", "Judge"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="changed after it was frozen"):
        reconstruct_session.targets(pack)


def test_text_matches_within_one_edit() -> None:
    assert squash("Image  Encoder") == "imageencoder"
    assert within_edits("encoder", "imageencoder", 1)
    assert within_edits("encodr", "imageencoder", 1) and not within_edits(
        "encdr", "imageencoder", 1
    )
    assert within_edits(squash("Top-1 / score"), squash("top-1 score"), 1)


def test_the_mode_is_asked_first() -> None:
    class Asker:
        def ask(self, question, *, accepted):
            self.question = question
            return Answer(question.id, question.options[2], option=2)

    asker = Asker()
    assert edit_flow.ask_mode(asker) == edit_flow.BOTH
    assert asker.question.reply == "options"
    assert edit_flow.ask_mode(None) == edit_flow.EDIT


def test_canvas_keeps_the_image_ratio() -> None:
    assert reconstruct_session.canvas_of((2400, 800)) == (1200, 400)


def test_recall_edits_scales_with_length() -> None:
    assert recall_edits("AB") == 1
    assert recall_edits("Encoder") == 1
    assert recall_edits("A" * 10) == 1
    assert recall_edits("A" * 20) == 2
    assert recall_edits("A" * 50) == 5
    assert recall_edits("A" * 100) == 5


def test_distance_counts_edits() -> None:
    assert distance("encoder", "encoder") == 0
    assert distance("encodr", "encoder") == 1
    assert distance("encoder", "decoder") == 2
    assert distance("", "abc") == 3


SPEC_TEXTS = ["Image Encoder", "Decoder", "Planner", "Planer", "Loss $L_1$"]


def test_a_misspelled_spec_text_is_corrected() -> None:
    assert corrected("Image Encodr", SPEC_TEXTS) == "Image Encoder"
    assert corrected("IMAGE  ENCODER", SPEC_TEXTS) is None  # the same text
    # Another module's name is kept, not pulled to the nearest spec text.
    assert corrected("Encoder", ["Decoder"]) is None
    # Two spec texts are as near: which one is meant is unknown.
    assert corrected("Plamner", SPEC_TEXTS) is None
    # Short marks and texts with inline math are left alone.
    assert corrected("Dx", ["Dc"]) is None
    assert corrected("Loss L1", SPEC_TEXTS) is None


def test_the_targets_take_the_spec_spelling(tmp_path) -> None:
    read = [
        TextBox("Crtic", BBox(0, 0, 50, 10), 0.9),
        TextBox("Observation", BBox(0, 20, 80, 10), 0.9),
    ]
    edit = EditPack.create(DEMO_DIR / "blueprint.png", tmp_path / "packs")
    # Without a spec, every line stays as read.
    assert [line["text"] for line in reconstruct.target_lines(read, edit)] == [
        "Crtic",
        "Observation",
    ]
    # A pack edited from a paper figure carries its spec as context.
    edit.context_dir.mkdir()
    spec = (DEMO_DIR / "spec.json").read_bytes()
    (edit.context_dir / "figure_spec.json").write_bytes(spec)
    lines = reconstruct.target_lines(read, edit)
    assert lines[0]["text"] == "Critic" and lines[0]["ocr"] == "Crtic"
    assert lines[1]["text"] == "Observation" and "ocr" not in lines[1]
