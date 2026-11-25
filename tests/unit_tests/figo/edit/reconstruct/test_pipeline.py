"""The reconstruct stage: the demo blueprint redrawn as SVG with no spec, by
a replay planner, judged by the fidelity checks; the browser renders."""

from __future__ import annotations

import json

import pytest

from figo.ask import Answer
from figo.cli.main import main
from figo.edit import pipeline as edit_flow
from figo.edit.pack import EditPack
from figo.edit.reconstruct import pipeline as reconstruct
from figo.edit.reconstruct import session as reconstruct_session
from figo.edit.reconstruct.gate import squash, within_edits
from tests.unit_tests.helpers import DEMO_DIR


def layout(**changes) -> dict:
    """The demo's layout as a reconstruction writes it: no implied relations."""
    value = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
    value["implied"] = []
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
    svg = EditPack.open(isolated_home / "packs" / out["pack"].split("/")[-1])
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
    # The run measures its own fidelity, for reports and evaluation.
    measured = json.loads((root / "pack.json").read_text(encoding="utf-8"))["fidelity"]
    assert measured["text_recall"] == 1.0 and measured["position"] == 1.0
    assert measured["crops"] == 0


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
    root = (
        EditPack.open(isolated_home / "packs" / out["pack"].split("/")[-1]).root
        / "svg"
        / "v0"
    )
    findings = json.loads((root / "pack.json").read_text(encoding="utf-8"))["result"][
        "verdict"
    ]["findings"]
    messages = {f["check"]: f["message"] for f in findings if f["severity"] == "error"}
    assert "'Critic'" in messages["text_recall"]
    assert "the figure lacks" in messages["original_regions"]


def test_the_targets_are_frozen(isolated_home, tmp_path, capsys, offline) -> None:
    out = run(tmp_path, layout(), capsys, offline)
    pack = reconstruct.svg_pack(
        EditPack.open(isolated_home / "packs" / out["pack"].split("/")[-1])
    )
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
