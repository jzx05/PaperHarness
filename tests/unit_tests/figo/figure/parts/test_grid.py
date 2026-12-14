"""A grid part: cells found and measured from the blueprint, drawn as rects."""

from __future__ import annotations

import json
import pathlib

import pytest
from PIL import Image, ImageDraw

from figo.canvas.geometry import BBox
from figo.cli.main import main
from figo.figure.layout import Scale
from figo.figure.parts.common import Region
from figo.figure.parts.grid import cell_spans, grid_svg, measure_grid
from tests.unit_tests.helpers import DEMO_DIR

DARK, LIGHT, PEACH = (131, 59, 11), (250, 228, 214), (244, 176, 131)


@pytest.fixture(autouse=True)
def replay(quiet_asker):
    """Every run here is a replayed figure task: no model, no dialogs."""


def matrix() -> Image.Image:
    """A 3 x 3 matrix of fills, 30 px cells, black lines 2 px wide, on white."""
    image = Image.new("RGB", (200, 200), "white")
    draw = ImageDraw.Draw(image)
    fills = [DARK, LIGHT, PEACH, LIGHT, DARK, PEACH, PEACH, LIGHT, DARK]
    for n, fill in enumerate(fills):
        x, y = 50 + 30 * (n % 3), 50 + 30 * (n // 3)
        draw.rectangle((x, y, x + 30, y + 30), fill=fill, outline=(0, 0, 0), width=2)
    return image


def tokens() -> Image.Image:
    """Three rounded gray boxes with a blue 3 px outline, 40 px apart."""
    image = Image.new("RGB", (300, 100), "white")
    draw = ImageDraw.Draw(image)
    for x in (20, 120, 220):
        draw.rounded_rectangle((x, 20, x + 59, 79), radius=12, fill=(219, 219, 219),
                               outline=(70, 113, 198), width=3)  # fmt: skip
    return image


def test_a_matrix_keeps_each_fill_and_its_shared_lines() -> None:
    cells = measure_grid(matrix(), BBox(50, 50, 92, 92), 3, 3)
    assert [c.fill for c in cells[0]] == ["#833b0b", "#fae4d6", "#f4b083"]
    assert {c.stroke for row in cells for c in row} == {"#000000"}
    assert 1.5 <= cells[1][1].stroke_width <= 3 and cells[1][1].radius == 0


def test_a_token_row_keeps_its_outline_and_corners() -> None:
    (row,) = measure_grid(tokens(), BBox(20, 20, 260, 60), 1, 3)
    assert [c.box.x for c in row] == [20, 120, 220]
    assert all(c.fill == "#dbdbdb" and c.stroke == "#4671c6" for c in row)
    assert all(c.stroke_width == 3 and 8 <= c.radius <= 16 for c in row)


def test_the_grid_is_one_group_of_rects_on_the_canvas() -> None:
    cells = measure_grid(matrix(), BBox(50, 50, 92, 92), 3, 3)
    svg = grid_svg("grid-sim", cells, Scale.of((200, 200), (100, 100)))
    assert svg.startswith('<g id="grid-sim">') and svg.count("<rect") == 9
    assert 'id="grid-sim-r3c3"' in svg and 'fill="#833b0b"' in svg


def run(
    isolated_home, tmp_path, capsys, offline, layout: dict, after: list[dict]
) -> dict:
    script = tmp_path / "s.json"
    script.write_text(json.dumps({"reconstruct": [
        {"tool": "write_text_file", "args": {"path": "layout.json", "content": json.dumps(layout)}},
        {"tool": "submit_layout"}, *after,
        {"tool": "finish", "args": {"status": "success", "summary": "done"}},
    ]}), encoding="utf-8")  # fmt: skip
    offline(script)
    main(["--json", "edit", str(DEMO_DIR / "blueprint.png"), "--svg-only"])
    return json.loads(capsys.readouterr().out.strip().splitlines()[-1])["data"]


def demo_layout(**changes) -> dict:
    value = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
    return {**value, "implied": [], "font": "sans", **changes}


def test_trace_part_draws_a_grid_into_the_figure(
    isolated_home, tmp_path, capsys, offline
) -> None:
    grid = {"tool": "trace_part", "args": {
        "id": "part-observation", "kind": "grid", "region": [40, 300, 380, 200], "rows": 1, "cols": 1,
        "into": "node-observation"}}  # fmt: skip
    data = run(isolated_home, tmp_path, capsys, offline, demo_layout(), [grid])
    figure = pathlib.Path(data["figure"]).read_text(encoding="utf-8")
    assert '<g id="part-observation"><rect id="part-observation-r1c1"' in figure


def test_a_crop_holding_text_and_arrow_ends_fails(
    isolated_home, tmp_path, capsys, offline
) -> None:
    # Encoder and Planner in one crop, as a part of the encoder (so the layout
    # lets the arrow between them in, as it does a group's crop over its
    # members): the arrow ends in the crop's middle.
    crop = {"id": "illus-encoder", "box": [630, 290, 1060, 220], "inside": "node-encoder"}  # fmt: skip
    data = run(
        isolated_home, tmp_path, capsys, offline, demo_layout(illustrations=[crop]), []
    )
    from pathlib import Path

    findings = json.loads(
        (Path(data["svg_pack"]) / "pack.json").read_text(encoding="utf-8")
    )
    messages = [f["message"] for f in findings["result"]["verdict"]["findings"]
                if f["check"] == "crop_structure"]  # fmt: skip
    assert messages and "illus-encoder holds the ends of" in messages[0]
    assert "'Encoder', 'Planner'" in messages[0]


def test_the_cells_are_found_where_the_pixels_put_them() -> None:
    xs, _ys, gapped = cell_spans(Region.read(matrix(), BBox(50, 50, 92, 92)), 3, 3)
    assert not gapped and [round(a) for a, _ in xs] == [0, 30, 60]
    # Uneven gaps, as an image model draws them: each cell found in place.
    image = Image.new("RGB", (300, 60), "white")
    draw = ImageDraw.Draw(image)
    for x0, x1 in ((10, 70), (78, 140), (160, 220)):
        draw.rectangle((x0, 10, x1 - 1, 49), fill=PEACH)
    xs, _, gapped = cell_spans(Region.read(image, BBox(10, 10, 210, 40)), 1, 3)
    assert gapped and xs == [(0, 60), (68, 130), (150, 210)]


def test_trace_part_draws_the_cells_it_is_told_to_count(
    isolated_home, tmp_path, capsys, offline
) -> None:
    grid = {"tool": "trace_part", "args": {
        "id": "part-observation", "kind": "grid", "region": [40, 300, 380, 200], "into": "node-observation",
        "rows": 1, "cols": 3}}  # fmt: skip
    data = run(isolated_home, tmp_path, capsys, offline, demo_layout(), [grid])
    figure = pathlib.Path(data["figure"]).read_text(encoding="utf-8")
    assert figure.count('id="part-observation-r') == 3
