"""Tracing a layout on the blueprint: its problems, the pixel measurements,
and compiling and submitting it; offline."""

from __future__ import annotations

import io
import json

import pytest

from figo.canvas.measure import Pixels
from figo.figure.spec import FigureSpec
from figo.ocr import TextBox, read_text
from figo.vector.layout import Layout, layout_problems
from figo.vector.pipeline import CANVAS_WIDTH, start_source
from tests.unit_tests.helpers import DEMO_DIR, prepare_blueprint

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
DEMO_LAYOUT = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
BLUEPRINT = (DEMO_DIR / "blueprint.png").read_bytes()


def test_layout_problems_name_what_is_off_the_image_or_points_nowhere() -> None:
    assert layout_problems(Layout.model_validate(DEMO_LAYOUT), (2400, 800)) == []
    broken = json.loads(json.dumps(DEMO_LAYOUT))
    broken["nodes"][1]["box"] = [2300, 300, 400, 200]
    broken["illustrations"] = [
        {"id": "illus-x", "box": [0, 0, 10, 10], "inside": "node-x"}
    ]
    problems = layout_problems(Layout.model_validate(broken), (2400, 800))
    assert any(p.startswith(f"{broken['nodes'][1]['id']}: the box") and "leaves" in p
               for p in problems)  # fmt: skip
    assert any("inside='node-x'" in p for p in problems)


WORDS = ["Encoder", "Streaming flow", "Training data", "Vector field", "Decoder stack"]


def _words(*, squeeze: float = 1.0, stroke: int = 0) -> tuple[Pixels, list[TextBox]]:
    """Five 60 px lines on white with their OCR boxes; ``squeeze`` narrows the
    font as a condensed face would, ``stroke`` thickens it as a bold one would."""
    from PIL import Image, ImageDraw, ImageFont

    from figo.canvas.geometry import BBox

    font = ImageFont.load_default(60)
    image = Image.new("RGB", (1400, 900), "white")
    draw = ImageDraw.Draw(image)
    boxes = []
    for index, word in enumerate(WORDS):
        at = (40, 40 + index * 160)
        draw.text(at, word, fill=(20, 20, 20), font=font, stroke_width=stroke,
                  stroke_fill=(20, 20, 20))  # fmt: skip
        left, top, right, bottom = draw.textbbox(
            at, word, font=font, stroke_width=stroke
        )
        boxes.append(BBox((left - 8) * squeeze, top - 10, (right - left + 16) * squeeze,
                          bottom - top + 20))  # fmt: skip
    image = image.resize((round(image.width * squeeze), image.height))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return Pixels(buffer.getvalue()), [
        TextBox(w, b, 1.0) for w, b in zip(WORDS, boxes, strict=True)
    ]


def test_a_condensed_blueprint_font_reads_at_its_true_size() -> None:
    plain, lines = _words()
    plain.calibrate(lines)
    condensed, narrow = _words(squeeze=0.8)
    before = condensed.text(narrow[:1]).size
    condensed.calibrate(narrow)
    # Uncalibrated, Arial's widths read the narrow font 20% small.
    measured = plain.text(lines[:1]).size
    assert before is not None and measured is not None
    assert before == pytest.approx(0.8 * measured, rel=0.05)
    assert condensed.text(narrow[:1]).size == pytest.approx(measured, rel=0.03)
    # A box that took in a mark above the line (the row above, an icon): the
    # height reads tall, the calibrated width still caps it.
    from figo.canvas.geometry import BBox

    box = narrow[0].box
    taller = TextBox("Encoder", BBox(box.x, 0, box.w, box.y2), 1.0)
    condensed.array[2:6, int(box.x) + 20 : int(box.x) + 60] = 0
    assert condensed.text([taller]).size == pytest.approx(
        condensed.text(narrow[:1]).size, rel=0.05
    )


def test_bold_text_is_measured_bold() -> None:
    for stroke, bold in ((0, False), (3, True)):
        pixels, lines = _words(stroke=stroke)
        pixels.calibrate(lines)
        assert pixels.text(lines).bold is bold


def test_measurements_recover_the_blueprints_own_styles() -> None:
    from figo.canvas.geometry import BBox

    pixels = Pixels(BLUEPRINT)  # v2.svg rendered at 2x: every true value doubles
    group = pixels.frame(BBox(540, 30, 1820, 740), shape="rounded")
    assert group.stroke == "#c3cbd8" and group.stroke_width == pytest.approx(2, abs=0.3)
    assert group.dash == (12.0, 8.0) and group.radius == pytest.approx(32, abs=4)
    node = pixels.frame(BBox(640, 300, 440, 200), shape="rounded")
    assert node.fill == "#e8f0fb" and node.stroke_width == pytest.approx(3, abs=0.3)
    assert node.box.to_list() == pytest.approx([640, 300, 440, 200], abs=1)
    lines = read_text(BLUEPRINT)
    encoder = [line for line in lines if line.text == "Encoder"]
    assert pixels.text(encoder, behind=[232, 240, 251]).size == pytest.approx(
        44, rel=0.08
    )
    # An OCR box that takes in the node's outline above the line: its ink is
    # then 3.5x too tall, but the width still tells the size.
    taller = encoder[0].box
    taller = BBox(taller.x, 296, taller.w, taller.y2 - 296)
    assert pixels.text(
        [TextBox("Encoder", taller, 1.0)], behind=[232, 240, 251]
    ).size == pytest.approx(44, rel=0.12)
    # A formula line beside a label does not set the label's size.
    formula = TextBox("z = f(x)", BBox(taller.x, taller.y, 40, taller.h), 1.0)
    assert pixels.text([*encoder, formula], behind=[232, 240, 251]).size == (
        pixels.text(encoder, behind=[232, 240, 251]).size
    )
    line = pixels.line([(420, 400), (640, 400)])
    assert (
        line is not None
        and line.color == "#4a5568"
        and line.width == pytest.approx(4, abs=0.4)
    )


def test_submit_layout_compiles_a_figure_that_passes_the_gate(
    make_pack, figure_toolkit, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    start_source(pack, FigureSpec.model_validate(DEMO_SPEC).canvas(CANVAS_WIDTH))
    toolkit = figure_toolkit(pack=pack, spec=DEMO_SPEC)
    # Before the layout is frozen the figure is off limits, to every tool.
    refused = toolkit.execute_tool(
        "set_attributes", {"id": "node-encoder", "attributes": {"opacity": "1"}}
    )
    assert refused.is_error and "submit_layout" in json.dumps(refused.data)
    assert toolkit.guard_edit(pack.source_path) is not None
    pack.layout_path.write_text(json.dumps(DEMO_LAYOUT), encoding="utf-8")
    preview = toolkit.execute_tool("preview_layout", {})
    assert not preview.is_error and preview.data["ready"] is True and preview.images
    assert preview.data["compiled"]["errors"] is None  # what submit_layout will give
    result = toolkit.execute_tool("submit_layout", {})
    assert not result.is_error, result.data
    assert pack.layout_frozen and pack.layout_path in pack.protected_paths()
    verdict = toolkit.verdict()
    assert verdict.passed, verdict.findings
    assert verdict.counts["warning"] == 0  # the compiled figure sits on the layout
    latest = toolkit.history.latest()
    assert "compare.png" in latest.files and len(result.images) == 2
    source = pack.read_source()
    assert 'ph-label="Observation"' in source and "stroke-dasharray" in source
    # The text face travels with the pack, and the PDF embeds it (the export
    # class of the gate passed): no Type 3, no system font.
    assert "@font-face" in source and "PH Termes" in source
    assert sorted(p.name for p in (pack.root / "assets" / "fonts").iterdir()) == [
        "texgyretermes-bold.ttf",
        "texgyretermes-regular.ttf",
    ]
    assert toolkit.execute_tool("submit_layout", {}).is_error  # once only
    # The frozen layout is held to its hash, like the spec.
    pack.layout_path.write_text(json.dumps(DEMO_LAYOUT) + "\n", encoding="utf-8")
    findings = toolkit.verdict().findings
    assert any(
        "layout.json changed after it was frozen" in f["message"] for f in findings
    )


def test_preview_lists_the_compiled_figures_errors_and_writes_nothing(
    make_pack, figure_toolkit, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    start_source(pack, FigureSpec.model_validate(DEMO_SPEC).canvas(CANVAS_WIDTH))
    toolkit = figure_toolkit(pack=pack, spec=DEMO_SPEC)
    # The group's box stops short of the critic, which still belongs to it
    # (its center is inside): a mistake in the layout that only shows once
    # compiled, and cannot be fixed once frozen.
    layout = json.loads(json.dumps(DEMO_LAYOUT))
    layout["groups"][0]["box"] = [540, 30, 1580, 740]
    pack.layout_path.write_text(json.dumps(layout), encoding="utf-8")
    source, revisions = pack.source_bytes(), len(toolkit.history)
    preview = toolkit.execute_tool("preview_layout", {})
    assert preview.data["ready"] is True  # nothing blocks the submission itself
    errors = preview.data["compiled"]["errors"]
    assert errors and any("node-critic" in error for error in errors), errors
    # Nothing compiled in memory reaches the pack.
    assert pack.source_bytes() == source and not pack.layout_frozen
    assert not (pack.root / "assets" / "blueprint").exists()
    assert len(toolkit.history) == revisions  # no revision recorded


def test_a_failed_compile_leaves_the_layout_open(
    make_pack, figure_toolkit, monkeypatch
) -> None:
    from figo.vector import layout_tools

    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    start_source(pack, FigureSpec.model_validate(DEMO_SPEC).canvas(CANVAS_WIDTH))
    toolkit = figure_toolkit(pack=pack, spec=DEMO_SPEC)
    pack.layout_path.write_text(json.dumps(DEMO_LAYOUT), encoding="utf-8")

    def broken(*args, **kwargs):
        raise RuntimeError("compile failed")

    monkeypatch.setattr(layout_tools, "compile_layout", broken)
    assert toolkit.execute_tool("submit_layout", {}).is_error
    assert not pack.layout_frozen and pack.awaiting_layout
    monkeypatch.undo()
    assert not toolkit.execute_tool("submit_layout", {}).is_error
    assert pack.layout_frozen


def test_a_crop_keeps_its_picture_and_paints_out_the_text_the_svg_writes(
    make_pack, figure_toolkit
) -> None:
    import numpy as np
    from PIL import Image

    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    start_source(pack, FigureSpec.model_validate(DEMO_SPEC).canvas(CANVAS_WIDTH))
    toolkit = figure_toolkit(pack=pack, spec=DEMO_SPEC)
    crop = [640, 300, 440, 200]  # the whole Encoder card, its label included
    layout = {
        **DEMO_LAYOUT,
        "illustrations": [{"id": "illus-card", "box": crop, "inside": "node-encoder"}],
    }
    pack.layout_path.write_text(json.dumps(layout), encoding="utf-8")
    result = toolkit.execute_tool("submit_layout", {})
    assert not result.is_error, result.data
    picture = np.asarray(Image.open(pack.root / "assets/blueprint/illus-card.png"))
    label = next(line for line in read_text(BLUEPRINT) if line.text == "Encoder").box
    x, y = int(label.x - crop[0]), int(label.y - crop[1])
    painted = picture[y : y + int(label.h), x : x + int(label.w)]
    # The label's letters are gone from the picture: the SVG writes them.
    assert painted.reshape(-1, picture.shape[2]).std(axis=0).max() < 3
    assert ">Encoder<" in pack.read_source()


def test_side_by_side_puts_the_blueprint_left() -> None:

    from PIL import Image

    from figo.canvas.overlay import side_by_side
    from tests.unit_tests.helpers import make_png

    pair = side_by_side(
        make_png(200, 100, (255, 0, 0)), make_png(100, 100, (0, 0, 255))
    )
    with Image.open(io.BytesIO(pair)) as image:
        assert image.height == 720 and image.width == 1440 + 24 + 720
        assert image.getpixel((10, 10)) == (255, 0, 0)
        assert image.getpixel((image.width - 10, 10)) == (0, 0, 255)


def test_compiling_skips_labels_the_blueprint_lacks_and_ignores_misread_widths() -> (
    None
):
    from figo.vector.compile import compile_layout

    pixels = Pixels(BLUEPRINT)
    layout = json.loads(json.dumps(DEMO_LAYOUT))
    del layout["edges"][-1]["label_box"]
    # A route drawn straight through the Encoder box reads as a thick line.
    layout["edges"][0]["points"] = [[420, 400], [860, 400]]
    compiled = compile_layout(
        Layout.model_validate(layout),
        pixels,
        read_text(BLUEPRINT),
        canvas=(1200, 400),
    )
    assert "correction" not in compiled.svg
    widths = [
        style["line"]["width"]
        for name, style in compiled.styles.items()
        if name.startswith("edge-") and style["line"]
    ]
    assert max(widths) > 8  # measured as thick...
    assert compiled.svg.count('stroke-width="2"') >= 4  # ...but drawn at the median
