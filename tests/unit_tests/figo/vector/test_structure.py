"""The structure the layout decides, and what the compiler and checks make of it."""

from __future__ import annotations

import io

from figo.canvas.geometry import BBox
from figo.canvas.measure import Pixels
from figo.canvas.regions import differences
from figo.vector.compile import compile_layout
from figo.vector.layout import Layout, layout_problems, structure

#: A panel holding an inset that zooms into an overview box drawn beside it.
LAYOUT = {
    "nodes": [
        {"id": "node-input", "box": [20, 40, 80, 60]},
        {"id": "node-part", "box": [400, 330, 120, 80]},
        {"id": "node-out", "box": [800, 40, 120, 60]},
    ],
    "extras": [{"id": "extra-module", "box": [400, 40, 160, 60]}],
    "groups": [
        {"id": "group-panel", "box": [300, 250, 600, 300]},
        {"id": "group-inset", "box": [350, 300, 300, 200], "zooms": "extra-module"},
    ],
    "edges": [
        {"source": "node-input", "target": "extra-module", "points": [[100, 70], [400, 70]]},
        {"source": "extra-module", "target": "node-out", "points": [[560, 70], [800, 70]]},
    ],
}  # fmt: skip


def test_the_layout_decides_membership_and_insets() -> None:
    found = structure(Layout.model_validate(LAYOUT))
    assert found.parent["node-part"] == "group-inset"
    assert found.parent["group-inset"] == "group-panel"
    assert "node-input" not in found.parent
    assert found.members("group-panel") == {"group-inset", "node-part"}
    # The module and the parts its inset shows are interchangeable ends.
    assert "extra-module" in found.ends("node-part")
    assert "node-part" in found.ends("extra-module")


def test_layout_problems_follow_the_structure() -> None:
    assert layout_problems(Layout.model_validate(LAYOUT), (1000, 600)) == []
    holds = {**LAYOUT, "groups": [*LAYOUT["groups"][:1], {
        **LAYOUT["groups"][1], "zooms": "node-part"}]}  # fmt: skip
    problems = layout_problems(Layout.model_validate(holds), (1000, 600))
    assert any("zooms into node-part but holds it" in p for p in problems)
    # Every arrow the blueprint draws is its own: none needs a relation.
    stray = {**LAYOUT, "edges": [*LAYOUT["edges"], {
        "source": "node-out", "target": "node-input", "points": [[800, 90], [100, 90]]}]}  # fmt: skip
    assert layout_problems(Layout.model_validate(stray), (1000, 600)) == []
    off = {
        **LAYOUT,
        "edges": [{**LAYOUT["edges"][0], "points": [[100, 70], [1200, 70]]}],
    }
    assert layout_problems(Layout.model_validate(off), (1000, 600)) == [
        "edge node-input -> extra-module: the point [1200.0, 70.0] leaves the blueprint"
    ]


def _picture() -> tuple[Pixels, bytes]:
    """A trapezoid and a rectangle, outlined, on white."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1000, 600), "white")
    draw = ImageDraw.Draw(image)
    draw.polygon([(100, 100), (300, 160), (300, 340), (100, 400)], fill=(200, 220, 240),
                 outline=(40, 60, 90), width=4)  # fmt: skip
    draw.rectangle(
        (600, 200, 850, 350), fill=(240, 220, 200), outline=(90, 60, 40), width=4
    )
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return Pixels(buffer.getvalue()), buffer.getvalue()


def test_frames_fit_a_regular_shape_or_are_traced() -> None:
    pixels, _ = _picture()
    trapezoid = pixels.frame(BBox(100, 100, 200, 300), shape="auto")
    assert trapezoid.shape == "traced" and trapezoid.outline is not None
    assert 4 <= len(trapezoid.outline) <= 6
    assert pixels.frame(BBox(600, 200, 250, 150), shape="auto").shape == "rect"


def test_the_compiler_draws_extras_traced_frames_and_curves() -> None:
    pixels, _ = _picture()
    layout = Layout.model_validate({
        "nodes": [{"id": "node-a", "box": [100, 100, 200, 300]}],
        "extras": [{"id": "extra-box", "box": [600, 200, 250, 150], "lines": ["Overview"]}],
        "edges": [{"source": "extra-box", "target": "node-a", "curve": True,
                   "points": [[600, 275], [450, 450], [300, 250]]}],
    })  # fmt: skip
    svg = compile_layout(layout, pixels, [], canvas=(1000, 600)).svg
    assert 'id="extra-box" ph-role="extra"' in svg and ">Overview<" in svg
    trapezoid = svg.split('id="node-a"', 1)[1].split("</g>", 1)[0]
    assert "<path" in trapezoid and " Z" in trapezoid
    assert " C " in svg.split('ph-role="edge"', 1)[1]


def test_regions_where_the_figure_lacks_the_blueprints_drawing_are_found() -> None:
    from PIL import Image, ImageDraw

    def picture(with_plot: bool) -> bytes:
        image = Image.new("RGB", (960, 540), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((40, 40, 300, 200), outline="black", width=3)
        if with_plot:  # a dense scatter the figure leaves out
            for i in range(400):
                x, y = 520 + (i * 37) % 300, 260 + (i * 53) % 200
                draw.ellipse((x, y, x + 6, y + 6), fill=(20, 120, 140))
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    blueprint = picture(with_plot=True)
    assert differences(blueprint, blueprint, (1200, 675)) == []
    found = differences(blueprint, picture(with_plot=False), (1200, 675))
    assert [d.kind for d in found] == ["missing"]
    assert found[0].blueprint.covers(670, 360)


def test_an_inset_is_joined_to_its_module_and_untitled_without_a_title_box() -> None:
    pixels, _ = _picture()
    layout = Layout.model_validate({
        "nodes": [{"id": "node-part", "box": [620, 220, 200, 100]}],
        "extras": [{"id": "extra-module", "box": [100, 100, 200, 300]}],
        "groups": [{"id": "group-inset", "box": [580, 180, 300, 200], "zooms": "extra-module"}],
    })  # fmt: skip
    svg = compile_layout(layout, pixels, [], canvas=(1000, 600)).svg
    # Two dashed callouts, as extra edges from the module to the inset.
    assert (
        svg.count('ph-role="extra-edge" ph-from="extra-module" ph-to="group-inset"')
        == 2
    )
    assert 'stroke-dasharray="5 4"' in svg
    assert 'ph-role="title"' not in svg  # the blueprint shows no title for it
