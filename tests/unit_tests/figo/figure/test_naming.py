"""Where a compiled node's name goes, and text fitted to its frame."""

from __future__ import annotations

from figo.canvas.geometry import BBox
from figo.figure.compile import _break_like
from figo.figure.layout import Layout
from figo.figure.naming import place_name
from figo.ocr import TextBox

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
