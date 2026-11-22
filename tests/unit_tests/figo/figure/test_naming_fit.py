"""Where a compiled node's name goes, and text fitted to its frame."""

from __future__ import annotations

from figo.canvas.geometry import BBox
from figo.figure.compile import _break_like
from figo.figure.fit import fit_text
from figo.figure.layout import Layout
from figo.figure.naming import place_name
from figo.ocr import TextBox
from tests.unit_tests.helpers import svg_doc

#: Two icon boxes; the blueprint names the first above it.
BOXES = {
    "nodes": [
        {"id": "node-proj", "box": [100, 100, 60, 60]},
        {"id": "node-other", "box": [300, 100, 60, 60]},
    ]
}


def _line(text: str, x: float, y: float, w: float = 80) -> TextBox:
    return TextBox(text, BBox(x, y, w, 20), 1.0)


def _place(ocr: list[TextBox], labels: list[dict] | None = None, inside=()):
    layout = Layout.model_validate({**BOXES, "labels": labels or []})
    return place_name(
        "node-proj", BBox(100, 100, 60, 60), "Projection layer g",
        inside=list(inside), layout=layout, ocr=ocr, taken=[],
    )  # fmt: skip


def test_a_name_set_above_its_box_becomes_its_caption() -> None:
    above = [_line("Projection", 90, 50), _line("layer g", 90, 72)]
    place = _place(above)
    assert not place.inside and place.caption == above
    # Words shared by chance do not name it; text in another box is that box's.
    assert _place([_line("sampled layer", 90, 50)]).inside
    assert _place([_line("Projection layer g", 300, 120)]).inside
    # Text inside the box keeps it there.
    assert _place(above, inside=[_line("Projection layer g", 100, 120)]).inside


def test_a_layout_label_that_writes_the_name_leaves_the_box_bare() -> None:
    label = {"id": "label-proj", "text": "Projection layer g", "box": [90, 50, 90, 40]}
    place = _place([_line("Projection layer g", 90, 60)], labels=[label])
    assert not place.inside and place.caption == []


def test_a_label_is_broken_where_the_blueprint_breaks_it() -> None:
    # The OCR's lines, read out of order: one word on top, two below.
    rows = [_line("conclusion text", 0, 40), _line("Rewritten", 0, 10)]
    assert _break_like("Rewritten conclusion text", rows) == [
        "Rewritten",
        "conclusion text",
    ]
    assert _break_like("sampled answers", [_line("sampled answers", 0, 0)]) == [
        "sampled answers"
    ]
    # Lines whose words do not add up leave the text whole.
    assert _break_like("re-predicted value", rows) == ["re-predicted value"]


def _node_text(width: int, text: str) -> str:
    return svg_doc(
        f'<g id="node-a" ph-role="node"><rect x="10" y="10" width="{width}" '
        'height="60" fill="#eee" stroke="#333"/><text x="60" y="40" font-size="24" '
        f'text-anchor="middle" dominant-baseline="middle">{text}</text></g>'
    )


def test_text_a_little_wider_than_its_frame_is_shrunk_into_it(measure) -> None:
    svg = _node_text(160, "Diffusivity inference")
    wide = measure(svg).texts[0].bbox.w
    assert 160 < wide < 220  # sticks out, by less than the shrink limit allows
    fitted = fit_text(svg, measure(svg))
    scene = measure(fitted)
    frame, ink = scene.objects["node-a"].frame, scene.texts[0].bbox
    assert frame.contains(ink) and scene.texts[0].font_size < 24
    assert fit_text(fitted, scene) == fitted  # text that fits is left alone
    # Text that would need to shrink below MIN_FACTOR is left to the agent.
    tiny = _node_text(60, "Diffusivity inference")
    assert fit_text(tiny, measure(tiny)) == tiny
