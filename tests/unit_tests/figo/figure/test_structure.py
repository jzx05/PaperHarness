"""The structure the layout decides, and what the compiler and checks make of it."""

from __future__ import annotations

import io

from figo.canvas.geometry import BBox
from figo.canvas.measure import Pixels
from figo.canvas.regions import differences
from figo.figure.compile import compile_layout
from figo.figure.layout import Layout, layout_problems, structure
from figo.figure.spec import FigureSpec
from figo.figure.structure import Structure
from tests.unit_tests.helpers import edge, node, spec_data, svg_doc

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
SPEC = spec_data(
    components=[
        {"id": "node-input", "label": "Input", "ref": "s1"},
        {"id": "node-part", "label": "Part", "ref": "s1"},
        {"id": "node-out", "label": "Output", "ref": "s1"},
    ],
    relations=[
        {"source": "node-input", "target": "node-part", "ref": "s1"},
        {"source": "node-part", "target": "node-out", "ref": "s1"},
    ],
    groups=[
        {"id": "group-panel", "label": "Stage", "ref": "s1"},
        {"id": "group-inset", "label": "Module", "ref": "s1"},
    ],
)


def test_the_layout_decides_membership_and_insets() -> None:
    found = structure(Layout.model_validate(LAYOUT))
    assert found.parent["node-part"] == "group-inset"
    assert found.parent["group-inset"] == "group-panel"
    assert "node-input" not in found.parent
    assert found.members("group-panel") == {"group-inset", "node-part"}
    # The module and the parts its inset shows are interchangeable ends.
    assert "extra-module" in found.ends("node-part")
    assert "node-part" in found.ends("extra-module")
    wanted = [("node-input", "node-part"), ("node-input", "extra-module")]
    drawn = [("node-input", "extra-module"), ("node-input", "node-part")]
    # Exact pairs first: the second arrow is not spent on the first relation.
    assert found.match(wanted, drawn) == {0: 1, 1: 0}


def test_layout_problems_follow_the_structure() -> None:
    spec = FigureSpec.model_validate(SPEC)
    assert layout_problems(Layout.model_validate(LAYOUT), spec, (1000, 600)) == []
    holds = {**LAYOUT, "groups": [*LAYOUT["groups"][:1], {
        **LAYOUT["groups"][1], "zooms": "node-part"}]}  # fmt: skip
    problems = layout_problems(Layout.model_validate(holds), spec, (1000, 600))
    assert any("zooms into node-part but holds it" in p for p in problems)
    stray = {**LAYOUT, "edges": [*LAYOUT["edges"], {
        "source": "node-out", "target": "node-input", "points": [[800, 90], [100, 90]]}]}  # fmt: skip
    problems = layout_problems(Layout.model_validate(stray), spec, (1000, 600))
    assert problems == [
        "edge node-out -> node-input is no spec relation (mark it extra to keep it)"
    ]
    kept = {**stray, "edges": [*LAYOUT["edges"], {**stray["edges"][-1], "extra": True}]}
    assert layout_problems(Layout.model_validate(kept), spec, (1000, 600)) == []


def test_an_extra_edge_listed_first_shifts_no_match() -> None:
    spec = FigureSpec.model_validate(spec_data(
        components=[{"id": f"node-{n}", "label": n, "ref": "s1"} for n in "abc"],
        relations=[
            {"source": "node-a", "target": "node-b", "ref": "s1"},
            {"source": "node-b", "target": "node-c", "ref": "s1"},
        ],
    ))  # fmt: skip
    layout = Layout.model_validate({
        "nodes": [
            {"id": f"node-{n}", "box": [20 + 300 * i, 40, 100, 60]}
            for i, n in enumerate("abc")
        ],
        "edges": [
            {"source": "node-c", "target": "node-a", "points": [[650, 110], [70, 110]], "extra": True},
            {"source": "node-a", "target": "node-b", "points": [[120, 70], [320, 70]]},
            {"source": "node-b", "target": "node-c", "points": [[420, 70], [620, 70]]},
        ],
    })  # fmt: skip
    assert layout_problems(layout, spec, (1000, 600)) == []


def test_the_gate_reads_membership_and_ends_from_the_layout(figure_toolkit) -> None:
    def figure(part_inside: bool) -> str:
        part = node("node-part", 300, 160, 100, 60, "Part")
        inset = '<g id="group-inset" ph-role="group"><rect x="280" y="140" width="140" height="100"/>'
        inset += (part if part_inside else "") + "</g>"
        return svg_doc(
            node("node-input", 10, 20, 100, 60, "Input")
            + '<g id="extra-module" ph-role="extra"><rect x="200" y="20" width="120" height="60"/></g>'
            + node("node-out", 450, 20, 100, 60, "Output")
            + inset + ("" if part_inside else part)
            + edge("edge-in", "node-input", "extra-module", "M 110 50 L 200 50")
            + edge("edge-out", "extra-module", "node-out", "M 320 50 L 450 50"),
            width=560, height=250,
        )  # fmt: skip

    spec = {**SPEC, "aspect_ratio": 560 / 250, "groups": SPEC["groups"][1:]}
    for part_inside in (True, False):
        toolkit = figure_toolkit(figure(part_inside), spec=spec)
        toolkit.check_context.structure = Structure(
            {"node-part": "group-inset"}, {"group-inset": "extra-module"}
        )
        toolkit.capture("check")  # judged again, now with the layout's structure
        coverage = [
            f["message"]
            for f in toolkit.verdict().findings
            if f["check"] == "spec_coverage"
        ]
        # The arrows into and out of the module stand for the part's relations.
        assert coverage == ([] if part_inside else [
            'node-part sits in group-inset in the layout; put it inside <g id="group-inset">.'
        ])  # fmt: skip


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
    assert trapezoid.shape == "traced" and 4 <= len(trapezoid.outline) <= 6
    assert pixels.frame(BBox(600, 200, 250, 150), shape="auto").shape == "rect"


def test_the_compiler_draws_extras_traced_frames_and_curves() -> None:
    pixels, _ = _picture()
    layout = Layout.model_validate({
        "nodes": [{"id": "node-a", "box": [100, 100, 200, 300]}],
        "extras": [{"id": "extra-box", "box": [600, 200, 250, 150], "lines": ["Overview"]}],
        "edges": [{"source": "extra-box", "target": "node-a", "curve": True,
                   "points": [[600, 275], [450, 450], [300, 250]]}],
    })  # fmt: skip
    spec = FigureSpec.model_validate(spec_data(
        components=[{"id": "node-a", "label": "Encoder", "ref": "s1"}], relations=[]))  # fmt: skip
    svg = compile_layout(layout, spec, pixels, [], canvas=(1000, 600)).svg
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
    spec = FigureSpec.model_validate(spec_data(
        components=[{"id": "node-part", "label": "Part", "ref": "s1"}], relations=[],
        groups=[{"id": "group-inset", "label": "Module", "ref": "s1"}]))  # fmt: skip
    svg = compile_layout(layout, spec, pixels, [], canvas=(1000, 600)).svg
    # Two dashed callouts, as extra edges from the module to the inset.
    assert (
        svg.count('ph-role="extra-edge" ph-from="extra-module" ph-to="group-inset"')
        == 2
    )
    assert 'stroke-dasharray="5 4"' in svg
    assert ">Module<" not in svg  # the blueprint shows no title for it


def test_the_figure_task_must_use_the_roman_face() -> None:
    spec = FigureSpec.model_validate(
        spec_data(
            components=[{"id": "node-a", "label": "A", "ref": "s1"}],
            relations=[],
        )
    )

    def layout(font: str) -> Layout:
        return Layout.model_validate(
            {"nodes": [{"id": "node-a", "box": [10, 10, 100, 50]}], "font": font}
        )

    assert layout_problems(layout("serif"), spec, (1000, 600)) == []
    assert any(
        "serif" in problem
        for problem in layout_problems(layout("sans"), spec, (1000, 600))
    )
    # A reconstruction has no spec: it may use the original's face.
    assert layout_problems(layout("sans"), None, (1000, 600)) == []


IMPLIED_SPEC = spec_data(
    components=[
        {"id": "node-a", "label": "Alpha", "ref": "s1"},
        {"id": "node-b", "label": "Beta", "ref": "s1"},
    ],
    relations=[{"source": "node-a", "target": "node-b", "ref": "s1"}],
)


def test_implied_relations_are_checked_on_the_geometry(figure_toolkit) -> None:
    near = {"nodes": [{"id": "node-a", "box": [100, 100, 200, 150]},
                      {"id": "node-b", "box": [310, 100, 200, 150]}],
            "implied": [{"source": "node-a", "target": "node-b", "by": "adjacent"}]}  # fmt: skip
    spec = FigureSpec.model_validate(IMPLIED_SPEC)
    assert layout_problems(Layout.model_validate(near), spec, (1000, 600)) == []
    far = {
        **near,
        "nodes": [near["nodes"][0], {"id": "node-b", "box": [700, 100, 200, 150]}],
    }
    assert any(
        "not side by side" in p
        for p in layout_problems(Layout.model_validate(far), spec, (1000, 600))
    )
    backwards = {
        **near,
        "implied": [{**near["implied"][0], "source": "node-b", "target": "node-a"}],
    }
    spec_back = FigureSpec.model_validate({**IMPLIED_SPEC, "relations": [
        {"source": "node-b", "target": "node-a", "ref": "s1"}]})  # fmt: skip
    assert any("does not follow" in p for p in layout_problems(
        Layout.model_validate(backwards), spec_back, (1000, 600)))  # fmt: skip

    # The gate checks the drawing: cards side by side pass, apart they fail.
    for gap, ok in ((5, True), (200, False)):
        svg = svg_doc(
            node("node-a", 10, 10, 160, 210, "Alpha")
            + node("node-b", 170 + gap, 10, 160, 210, "Beta"),
            width=600, height=230,
        )  # fmt: skip
        toolkit = figure_toolkit(svg, spec={**IMPLIED_SPEC, "aspect_ratio": 600 / 230})
        toolkit.check_context.implied = [("adjacent", "node-a", "node-b")]
        toolkit.check_context.structure = Structure({}, {})
        toolkit.capture("check")
        coverage = [
            f for f in toolkit.verdict().findings if f["check"] == "spec_coverage"
        ]
        assert (coverage == []) is ok, coverage

