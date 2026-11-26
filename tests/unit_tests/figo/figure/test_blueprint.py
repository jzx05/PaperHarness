"""Candidates, the choice of blueprint, the layout, and its compilation; offline."""

from __future__ import annotations

import io
import json
from typing import Any

import pytest

from figo.ask import DefaultAsker
from figo.canvas.measure import Pixels
from figo.figure.blueprint import (
    REDRAW,
    BlueprintError,
    choose_blueprint,
    compose_prompt,
    make_candidates,
    prompt_record,
    structure_prompt,
    system_prompt,
)
from figo.figure.layout import Layout, layout_problems
from figo.figure.pipeline import ensure_source
from figo.figure.spec import FigureSpec, load_spec
from figo.imagegen import ImageResult, ImageSettings
from figo.ocr import TextBox, read_text
from tests.unit_tests.helpers import DEMO_DIR, Replies, prepare_blueprint

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
DEMO_LAYOUT = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
BLUEPRINT = (DEMO_DIR / "blueprint.png").read_bytes()


def _settings(models: int = 1, directions: int = 1) -> ImageSettings:
    entries = [
        {"base_url": "https://x/v1", "model": f"m{i}", "api_key": "k"}
        for i in range(models)
    ]
    return ImageSettings.from_config(
        {"image": {"directions": directions, "models": entries}}, environ={}
    )


def test_candidates_keep_the_exact_prompt_and_their_screening(
    make_pack, fake_image_model
) -> None:
    spec_data = {
        **DEMO_SPEC,
        "image_prompts": [DEMO_SPEC["image_prompts"][0], "x" * 60],
    }
    pack = make_pack(spec_data, style="muted colors")
    spec = load_spec(pack.spec_path)
    records = make_candidates(pack, spec, _settings(models=2, directions=2))
    assert [r["name"] for r in records] == ["c1", "c2", "c3", "c4"]
    assert [(r["model"], r["direction"]) for r in records] == [
        ("m0", 0), ("m0", 1), ("m1", 0), ("m1", 1),
    ]  # fmt: skip
    sent = {call["prompt"] for call in fake_image_model}
    # Every request carries the fixed system prompt beside its user prompt.
    # This pack has a style note, so the look is the style's: no default look.
    assert {call["system"] for call in fake_image_model} == {system_prompt(styled=True)}
    assert "LESS TEXT, MORE DRAWING" in system_prompt(styled=True)
    assert "DEFAULT LOOK" not in system_prompt(styled=True)
    assert "DEFAULT LOOK" in system_prompt(styled=False)
    # Without a sketch no input image goes along (the client adds a canvas).
    assert all(call["images"] == [] for call in fake_image_model)
    for record in records:
        # The .txt holds exactly what was sent: the system prompt, then the user
        # prompt with the direction and the style.
        text = (pack.root / record["prompt"]).read_text(encoding="utf-8")
        user = text.split("=== USER PROMPT ===\n\n", 1)[1].rstrip("\n")
        assert text == prompt_record(system_prompt(styled=True), user)
        assert user in sent and "Style: muted colors" in user
        assert (pack.root / record["image"]).read_bytes() == BLUEPRINT
    screening = records[0]["screening"]
    # The demo blueprint shows every label of the demo spec.
    assert screening["score"] == 1.0 and screening["missing"] == []
    saved = json.loads((pack.candidates_dir / "c1.json").read_text(encoding="utf-8"))
    assert saved["provenance"]["model"] == "m0" and saved["ocr"]


def test_a_candidate_that_fails_twice_is_recorded_and_none_drawn_stops_the_run(
    make_pack, monkeypatch
) -> None:
    from figo.figure import blueprint

    attempts: list[str] = []

    def failing(prompt: str, **kwargs: Any) -> ImageResult:
        attempts.append(prompt)
        return ImageResult(None, {"error": "HTTP 503: overloaded"})

    monkeypatch.setattr(blueprint, "generate_image", failing)
    pack = make_pack(DEMO_SPEC)
    with pytest.raises(BlueprintError, match="503"):
        make_candidates(pack, load_spec(pack.spec_path), _settings())
    assert len(attempts) == 2  # one retry
    record = pack.meta["blueprint"]["candidates"][0]
    assert record["image"] is None and record["attempts"] == 2
    assert record["fallback"] is None  # no fallback configured
    assert (pack.candidates_dir / "c1.txt").is_file()  # the prompt is kept anyway


def test_a_failing_endpoint_hands_the_candidate_to_the_fallback(
    make_pack, monkeypatch
) -> None:
    from figo.figure import blueprint

    asked: list[str] = []
    real = blueprint.generate_image

    def quota(prompt: str, **kwargs: Any) -> ImageResult:
        asked.append(kwargs["model"].base_url)
        if kwargs["model"].base_url == "https://main/v1":
            return ImageResult(None, {"error": "HTTP 429: Resource exhausted"})
        return real(prompt, **kwargs)

    monkeypatch.setattr(blueprint, "generate_image", quota)
    settings = ImageSettings.from_config(
        {
            "image": {
                "models": [
                    {"base_url": "https://main/v1", "model": "m", "api_key": "k"}
                ],
                "fallbacks": [{"base_url": "https://other/v1", "api_key": "k2"}],
            }
        },
        environ={},
    )
    pack = make_pack(DEMO_SPEC)
    (record,) = make_candidates(pack, load_spec(pack.spec_path), settings)
    # The model's own endpoint is asked ATTEMPTS times, then the fallback.
    assert asked == ["https://main/v1", "https://main/v1", "https://other/v1"]
    assert record["image"] and record["fallback"] == 0 and record["attempts"] == 3
    assert record["error"] is None


def test_drawing_reports_each_attempt_and_each_drawing(make_pack, monkeypatch) -> None:
    from figo.figure import blueprint

    calls = iter([ImageResult(None, {"error": "HTTP 429: busy"}), None])
    real = blueprint.generate_image

    def flaky(prompt: str, **kwargs: Any) -> ImageResult:
        return next(calls, None) or real(prompt, **kwargs)

    monkeypatch.setattr(blueprint, "generate_image", flaky)
    events: list[tuple[str, dict]] = []
    pack = make_pack(DEMO_SPEC)
    make_candidates(
        pack,
        load_spec(pack.spec_path),
        _settings(),
        events=lambda t, d: events.append((t, d)),
    )
    assert events == [
        ("drawing", {"total": 1, "models": ["m0"]}),
        ("candidate", {"name": "c1", "attempt": 1, "error": "HTTP 429: busy"}),
        ("candidate", {"name": "c1", "image": "blueprint/candidates/c1.png"}),
    ]


def test_without_an_asker_the_best_screened_candidate_becomes_the_blueprint(
    make_pack, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    spec = load_spec(pack.spec_path)
    make_candidates(pack, spec, _settings())
    chosen = choose_blueprint(pack, spec, _settings(), DefaultAsker())
    assert chosen["name"] == "c1"
    assert pack.blueprint_path.read_bytes() == BLUEPRINT
    assert pack.meta["blueprint"]["chosen_by"] == "default"
    ocr = json.loads(pack.blueprint_ocr_path.read_text(encoding="utf-8"))
    assert {line["text"] for line in ocr["lines"]} >= {"Encoder", "Planner", "Critic"}


def test_feedback_edits_a_candidate_and_redraw_draws_it_again(
    make_pack, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    spec = load_spec(pack.spec_path)
    settings = _settings()
    make_candidates(pack, spec, settings)
    asker = Replies("c1: make the arrows thinner", 2, 0)
    chosen = choose_blueprint(pack, spec, settings, asker)
    # The edit sent c1's image with the user's words.
    edit = fake_image_model[1]
    assert "make the arrows thinner" in edit["prompt"]
    assert [name for name, _ in edit["images"]] == ["c1.png"]
    # Then the redraw option drew the edit again from the same prompt and input.
    second = asker.questions[1]
    assert second.options[0].startswith("c1-e1:") and second.options[-1] == REDRAW
    redraw = fake_image_model[2]
    assert redraw["prompt"] == edit["prompt"] and redraw["images"] == edit["images"]
    assert (
        chosen["name"] == "c1-e1-r1" and pack.meta["blueprint"]["chosen_by"] == "user"
    )
    rounds = pack.meta["blueprint"]["rounds"]
    assert [list(r)[-1] for r in rounds] == ["feedback", "redraw", "chose"]
    record = (pack.candidates_dir / "c1-e1.txt").read_text(encoding="utf-8")
    assert "=== USER PROMPT ===\n\nEdit this method figure" in record


def test_layout_problems_name_what_is_missing_or_off_the_image() -> None:
    spec = FigureSpec.model_validate(DEMO_SPEC)
    assert layout_problems(Layout.model_validate(DEMO_LAYOUT), spec, (2400, 800)) == []
    broken = json.loads(json.dumps(DEMO_LAYOUT))
    broken["nodes"] = broken["nodes"][1:]
    broken["nodes"][0]["box"] = [2300, 300, 400, 200]
    broken["edges"] = broken["edges"][:-1]
    broken["illustrations"] = [
        {"id": "illus-x", "box": [0, 0, 10, 10], "inside": "node-x"}
    ]
    problems = layout_problems(Layout.model_validate(broken), spec, (2400, 800))
    assert any("node-observation has no entry" in p for p in problems)
    assert any("node-encoder: the box" in p and "leaves" in p for p in problems)
    assert any("node-critic -> node-planner has no edge" in p for p in problems)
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
    assert before == pytest.approx(0.8 * plain.text(lines[:1]).size, rel=0.05)
    assert condensed.text(narrow[:1]).size == pytest.approx(
        plain.text(lines[:1]).size, rel=0.03
    )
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
    ensure_source(pack, FigureSpec.model_validate(DEMO_SPEC))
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
    ensure_source(pack, FigureSpec.model_validate(DEMO_SPEC))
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
    from figo.figure import layout_tools

    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    ensure_source(pack, FigureSpec.model_validate(DEMO_SPEC))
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
    ensure_source(pack, FigureSpec.model_validate(DEMO_SPEC))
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


def test_drift_from_the_layout_is_a_warning(make_pack, figure_toolkit) -> None:
    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    ensure_source(pack, FigureSpec.model_validate(DEMO_SPEC))
    toolkit = figure_toolkit(pack=pack, spec=DEMO_SPEC)
    pack.layout_path.write_text(json.dumps(DEMO_LAYOUT), encoding="utf-8")
    assert not toolkit.execute_tool("submit_layout", {}).is_error
    moved = toolkit.execute_tool(
        "set_attributes",
        {"id": "node-observation", "attributes": {"transform": "translate(0 30)"}},
    )
    report = moved.data["report"]
    drift = [f for f in report["findings"] if f["check"] == "blueprint_fidelity"]
    assert drift and drift[0]["severity"] == "warning" and report["passed"]
    assert "node-observation" in drift[0]["message"]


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


def test_a_user_prompt_holds_the_direction_the_sketch_request_and_the_style() -> None:
    from figo.figure.style import StyleInputs

    prompt = compose_prompt("A diagram.", style=StyleInputs(note="muted"), sketch=True)
    assert prompt.startswith("Redraw the attached sketch")
    assert prompt.endswith("A diagram.\n\nStyle: muted")
    # Text sizes follow the image model; the prompt asks for none.
    assert "font size" not in prompt.casefold()


def test_the_structure_block_names_every_component_once_and_every_connection() -> None:
    spec = FigureSpec.model_validate(DEMO_SPEC)
    block = structure_prompt(spec)
    assert block.startswith("STRUCTURE")
    assert "each label once" in block.casefold()
    for component in spec.components:
        assert f"- {component.label} ({component.kind})" in block
    labels = {item.id: item.label for item in (*spec.components, *spec.groups)}
    for relation in spec.relations:
        assert (
            f"- {labels.get(relation.source, relation.source)} -> "
            f"{labels.get(relation.target, relation.target)}"
        ) in block
    prompt = compose_prompt("A diagram.", structure=block)
    assert prompt.endswith(block)


def test_the_structure_block_leaves_latex_out_of_the_image_prompt() -> None:
    data = json.loads(json.dumps(DEMO_SPEC))
    data["components"][0]["label"] = "Observation $x_t$"
    block = structure_prompt(FigureSpec.model_validate(data))
    assert "Observation" in block
    assert "$" not in block


def test_a_candidate_prompt_ends_with_the_structure_from_its_spec(
    make_pack, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    spec = load_spec(pack.spec_path)
    make_candidates(pack, spec, _settings())
    assert fake_image_model
    assert fake_image_model[0]["prompt"].endswith(structure_prompt(spec))


def test_compiling_skips_labels_the_blueprint_lacks_and_ignores_misread_widths() -> (
    None
):
    from figo.figure.compile import compile_layout

    spec = FigureSpec.model_validate(DEMO_SPEC)
    pixels = Pixels(BLUEPRINT)
    layout = json.loads(json.dumps(DEMO_LAYOUT))
    del layout["edges"][-1]["label_box"]
    # A route drawn straight through the Encoder box reads as a thick line.
    layout["edges"][0]["points"] = [[420, 400], [860, 400]]
    compiled = compile_layout(
        Layout.model_validate(layout),
        spec,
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


def test_an_edited_spec_discards_what_the_old_one_drew(make_pack) -> None:
    from figo.figure.pipeline import adopt_user_spec

    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    ensure_source(pack, FigureSpec.model_validate(DEMO_SPEC))
    pack.layout_path.write_text(json.dumps(DEMO_LAYOUT), encoding="utf-8")
    adopt_user_spec(pack)  # unchanged: nothing is discarded
    assert pack.blueprint_path.is_file() and pack.source_path.is_file()
    pack.spec_path.write_text(json.dumps(DEMO_SPEC, indent=1), encoding="utf-8")
    adopt_user_spec(pack)
    assert pack.intact("spec") and pack.meta["spec"]["by"] == "user"
    assert pack.meta["blueprint"] is None and not pack.blueprint_dir.exists()
    assert not pack.layout_path.exists() and not pack.source_path.exists()
    assert not pack.awaiting_layout


def test_the_inset_direction_wins_a_near_tie() -> None:
    from figo.figure.blueprint import _ranked

    def drawn(name: str, direction: int, score: float) -> dict:
        return {
            "name": name,
            "image": "x",
            "direction": direction,
            "screening": {"score": score},
        }

    panels, inset = drawn("c1", 1, 0.97), drawn("c2", 0, 0.95)
    assert [c["name"] for c in _ranked([panels, inset])] == ["c2", "c1"]
    clearly_better = drawn("c1", 1, 0.99)
    assert _ranked([clearly_better, drawn("c2", 0, 0.80)])[0]["name"] == "c1"

