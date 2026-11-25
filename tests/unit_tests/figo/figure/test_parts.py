"""Parts besides grids: stacks and cylinders measured from drawn pixels, and
parts in the layout, compiled into the figure."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from figo.canvas.geometry import BBox
from figo.cli.main import main
from figo.figure.layout import Layout, Scale, layout_problems
from figo.figure.parts import PartSpec, draw_part
from figo.figure.parts.cylinder import measure_cylinder
from figo.figure.parts.stack import Geometry, measure_stack
from tests.unit_tests.helpers import DEMO_DIR

BLUES = ["#2f5fa8", "#ffffff", "#9ab8e0", "#ffffff", "#5b86c5"]


@pytest.fixture(autouse=True)
def replay(quiet_asker):
    """Every run here is a replayed figure task: no model, no dialogs."""


def drawn_stack(geometry: Geometry, fills: list[str]) -> Image.Image:
    """``geometry``'s layers drawn back to front, outlined in near-black."""
    image = Image.new("RGB", (240, 220), "#e8eef6")
    draw = ImageDraw.Draw(image)
    for i in range(geometry.n):
        for polygon in geometry.faces(i).values():
            draw.polygon(
                polygon, fill=fills[i % len(fills)], outline="#101820", width=2
            )
    return image


def test_flat_sheets_are_measured_from_their_pixels() -> None:
    truth = Geometry(5, 30, 20, 120, 100, 0, 0, 14, 12)
    stack = measure_stack(
        drawn_stack(truth, BLUES), BBox(20, 10, 200, 170), 5, "sheets"
    )
    g = stack.geometry
    assert g.n == 5 and (g.ox, g.oy) == (0, 0)
    assert abs(g.dx - 14) <= 1.5 and abs(g.dy - 12) <= 1.5
    assert abs(g.w - 120) <= 3 and abs(g.h - 100) <= 3
    # Each layer keeps its own fill, the outline is read apart from them.
    assert stack.fills[0]["front"] == BLUES[0] and stack.fills[4]["front"] == BLUES[4]
    assert stack.stroke is not None and int(stack.stroke[1:3], 16) < 0x40


def test_slices_seen_at_an_angle_are_measured() -> None:
    truth = Geometry(3, 40, 70, 16, 110, 40, -40, 16, 0)
    stack = measure_stack(drawn_stack(truth, ["#c7dcef", "#7fa6d6", "#3f6db0"]),
                          BBox(30, 20, 120, 170), 3, "slices")  # fmt: skip
    g = stack.geometry
    assert abs(g.ox - 40) <= 3 and abs(g.oy + 40) <= 3 and abs(g.dx - g.w) < 0.01
    assert [f["front"] for f in stack.fills] == ["#c7dcef", "#7fa6d6", "#3f6db0"]


def test_a_cylinder_is_measured() -> None:
    image = Image.new("RGB", (200, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 50, 160, 150), fill="#d7e0ea")
    draw.ellipse((40, 130, 160, 170), fill="#d7e0ea", outline="#5d6165", width=3)
    draw.rectangle((40, 50, 160, 150), fill="#d7e0ea")
    draw.line((40, 50, 40, 150), fill="#5d6165", width=3)
    draw.line((159, 50, 159, 150), fill="#5d6165", width=3)
    draw.ellipse((40, 30, 160, 70), fill="#eef2f7", outline="#5d6165", width=3)
    cylinder = measure_cylinder(image, BBox(35, 25, 130, 150))
    assert abs(cylinder.rx - 60) <= 2 and abs(cylinder.ry - 20) <= 3
    assert cylinder.top_fill == "#eef2f7" and cylinder.body_fill == "#d7e0ea"


def test_a_part_names_what_its_kind_needs() -> None:
    layout = Layout.model_validate({
        "nodes": [{"id": "node-a", "box": [10, 10, 100, 60]}],
        "parts": [{"id": "part-tokens", "kind": "grid", "box": [20, 20, 80, 20],
                   "inside": "node-a", "rows": 1},
                  {"id": "part-maps", "kind": "stack", "box": [20, 20, 80, 20], "layers": 3}],
    })  # fmt: skip
    problems = layout_problems(layout, None, (400, 300))
    assert "part-tokens: a grid needs rows and cols, as you count them" in problems
    assert "part-maps: a stack needs layers (as you count them) and style" in problems
    with pytest.raises(ValueError, match="kind is one of"):
        draw_part(Image.new("RGB", (10, 10)), PartSpec("part-x", "cone", BBox(0, 0, 5, 5)),
                  Scale(1, 1))  # fmt: skip


def submitted(tmp_path, capsys, offline, part: dict) -> tuple[ET.Element, str]:
    """The demo reconstructed with ``part`` in its layout: the figure, and
    what ``submit_layout`` answered first."""
    layout = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
    layout.update(implied=[], font="sans", parts=[part])
    script = tmp_path / "s.json"
    script.write_text(json.dumps({"reconstruct": [
        {"tool": "write_text_file", "args": {"path": "layout.json", "content": json.dumps(layout)}},
        {"tool": "submit_layout"},
        {"tool": "finish", "args": {"status": "success", "summary": "done"}},
    ]}), encoding="utf-8")  # fmt: skip
    offline(script)
    main(["--json", "edit", str(DEMO_DIR / "blueprint.png"), "--svg-only"])
    data = json.loads(capsys.readouterr().out.strip().splitlines()[-1])["data"]
    trace = next(Path(data["svg_pack"]).glob(".figo/runs/*/trace.jsonl"))
    first = next(
        json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()
        if json.loads(line).get("tool") == "submit_layout"
    )  # fmt: skip
    return ET.parse(data["figure"]).getroot(), first.get("error") or "ok"


def test_a_layout_part_is_compiled_into_its_node(
    isolated_home, tmp_path, capsys, offline
) -> None:
    part = {"id": "part-observation", "kind": "grid", "box": [40, 300, 380, 200],
            "inside": "node-observation", "rows": 1, "cols": 1}  # fmt: skip
    root, answer = submitted(tmp_path, capsys, offline, part)
    assert answer == "ok"
    node = next(e for e in root.iter() if e.get("id") == "node-observation")
    drawn = next(e for e in node.iter() if e.get("id") == "part-observation")
    assert [e.get("id") for e in drawn] == ["part-observation-r1c1"]


def test_a_part_the_pixels_do_not_show_is_refused(
    isolated_home, tmp_path, capsys, offline
) -> None:
    # One rounded box is no grid of two columns: no boundary between cells.
    part = {"id": "part-observation", "kind": "grid", "box": [40, 300, 380, 200],
            "inside": "node-observation", "rows": 1, "cols": 2}  # fmt: skip
    _, answer = submitted(tmp_path, capsys, offline, part)
    assert answer == "invalid_layout"
