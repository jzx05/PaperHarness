"""compare_region and measure_region: one region of the blueprint and the
figure zoomed side by side, and the blueprint's pixels measured in canvas
units; the browser renders."""

from __future__ import annotations

import json

import numpy as np
import pytest

from figo.figure.spec import FigureSpec
from figo.utils.images import open_rgb
from figo.vector.detail_tools import colors
from figo.vector.pipeline import CANVAS_WIDTH, start_source
from tests.unit_tests.helpers import DEMO_DIR, prepare_blueprint

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
DEMO_LAYOUT = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
OBSERVATION = [40, 300, 380, 200]


@pytest.fixture
def toolkit(make_pack, figure_toolkit, fake_image_model):
    """A draw session on the demo blueprint, its layout not yet submitted."""
    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    start_source(pack, FigureSpec.model_validate(DEMO_SPEC).canvas(CANVAS_WIDTH))
    pack.layout_path.write_text(json.dumps(DEMO_LAYOUT), encoding="utf-8")
    return figure_toolkit(pack=pack, spec=DEMO_SPEC)


def test_a_region_is_compared_zoomed_with_the_objects_in_it(toolkit) -> None:
    assert not toolkit.execute_tool("submit_layout", {}).is_error
    result = toolkit.execute_tool("compare_region", {"region": [0, 250, 1100, 300]})
    assert not result.is_error, result.data
    # The blueprint is 2400 x 800 on a 1200 x 400 canvas.
    assert result.data["canvas_region"] == [0, 125, 550, 150]
    ids = {obj["id"] for obj in result.data["objects"]}
    assert {"node-observation", "node-encoder"} <= ids and "node-critic" not in ids
    # A wide region: the original above the figure, both filling the width.
    view = open_rgb(result.images[0])
    assert view.width == 1600 and view.height < view.width


def test_a_region_outside_the_blueprint_is_refused(toolkit) -> None:
    result = toolkit.execute_tool("measure_region", {"region": [3000, 0, 50, 50]})
    assert result.is_error and "no area inside the blueprint" in json.dumps(result.data)


def test_a_frame_its_text_and_an_arrow_measure_as_the_compiler_draws_them(
    toolkit,
) -> None:
    assert not toolkit.execute_tool("submit_layout", {}).is_error
    route = DEMO_LAYOUT["edges"][0]["points"]
    result = toolkit.execute_tool(
        "measure_region", {"region": OBSERVATION, "route": route}
    )
    assert not result.is_error, result.data
    data = result.data
    frame, text, line = data["frame"], data["text"], data["line"]
    assert frame["stroke"] and frame["stroke_width"] > 0 and frame["radius"] > 0
    assert data["colors"][0]["color"] == frame["fill"]
    assert "Observation" in text["lines"] and text["face"] == "serif"
    assert 0 < text["cap_height"] < text["font_size"]
    # The head ends on the encoder's frame, drawn in the line's color.
    assert line["head"] and line["head"][1] > 5 * line["width"]
    # The numbers are the ones the compiler measured and wrote: the node's
    # rect and the arrow's path in the compiled figure.
    source = toolkit.pack.read_source()
    rect = f'fill="{frame["fill"]}" stroke="{frame["stroke"]}" stroke-width="{frame["stroke_width"]:g}"'
    assert f'rx="{frame["radius"]:g}" {rect}' in source
    assert f'stroke="{line["color"]}" stroke-width="{line["width"]:g}"' in source


def test_colors_are_named_largest_first_down_to_three_percent() -> None:
    region = np.array(
        [[255, 255, 255]] * 70 + [[200, 30, 30]] * 28 + [[0, 0, 0]] * 2,
        dtype=np.float32,
    )
    assert colors(region) == [
        {"color": "#ffffff", "share": 0.7},
        {"color": "#c81e1e", "share": 0.28},
    ]


def test_the_difference_shows_where_the_render_diverges(toolkit) -> None:
    assert not toolkit.execute_tool("submit_layout", {}).is_error
    result = toolkit.execute_tool("diff_region", {"region": OBSERVATION})
    assert not result.is_error and result.images
    assert 0 <= result.data["changed"] < 0.5
    assert open_rgb(result.images[0]).size == (380, 200)
