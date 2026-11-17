"""Tools of the draw session's first step: read the blueprint, write and submit the layout.

The agent studies ``blueprint/blueprint.png`` (``read_blueprint`` zooms into a
region and lists the OCR lines in it), writes ``layout.json``, checks it
drawn over the blueprint (``preview_layout``), and submits it
(``submit_layout``). Submitting validates the layout against the spec,
refuses illustration crops that hold text, freezes the file, measures the
styles, and compiles the first ``figure.svg``; from then on the agent refines
that source.
"""

from __future__ import annotations

import base64
import xml.etree.ElementTree as ET
from typing import TYPE_CHECKING

from paperharness.canvas.geometry import BBox
from paperharness.canvas.svg import (
    SVG_NS,
    canvas_box,
    parse_tree,
    serialize,
    sub_element,
)
from paperharness.figure.compile import compile_layout, write_assets
from paperharness.figure.layout import (
    Layout,
    Scale,
    box,
    layout_problems,
    load_layout,
    targets,
)
from paperharness.figure.measure import Pixels
from paperharness.ocr import load_ocr, read_text, words
from paperharness.tools.base import ToolResult, tool, tool_error
from paperharness.utils.images import image_size, scale_png
from paperharness.utils.io import write_json_atomic

if TYPE_CHECKING:
    from paperharness.figure.toolkit import FigureToolkit

#: Longest side, in pixels, of the images these tools return.
VIEW_SIZE = 1600
#: OCR lines in an illustration crop that count as text: confident and at
#: least two letters or digits, so a stray glyph-like shape does not.
CROP_TEXT_SCORE = 0.8
#: Colors of the layout preview, per kind (Tableau 10, as the ID overlay).
PREVIEW_COLORS = {
    "node": "#1f77b4",
    "group": "#2ca02c",
    "edge": "#ff7f0e",
    "label": "#9467bd",
    "illustration": "#d62728",
}


def layout_scale(toolkit: FigureToolkit, size: tuple[int, int]) -> Scale:
    """Blueprint pixels to the canvas of the current source."""
    canvas, _ = canvas_box(parse_tree(toolkit.pack.read_source()))
    return Scale.of(size, (canvas.w, canvas.h))


def frozen_targets(toolkit: FigureToolkit) -> dict[str, BBox] | None:
    """Canvas boxes of the frozen layout, for the fidelity warnings."""
    pack = toolkit.pack
    if not pack.layout_frozen or not pack.blueprint_path.is_file():
        return None
    scale = layout_scale(toolkit, image_size(pack.blueprint_path))
    return targets(load_layout(pack.layout_path), scale)


class LayoutTools:
    """The blueprint and layout tools bound to a figure toolkit."""

    def __init__(self, toolkit: FigureToolkit) -> None:
        self._toolkit = toolkit
        self._pixels: Pixels | None = None

    @property
    def pixels(self) -> Pixels:
        if self._pixels is None:
            self._pixels = Pixels(self._toolkit.pack.blueprint_path.read_bytes())
        return self._pixels

    @tool(readonly=True)
    def read_blueprint(self, region: list[float] | None = None) -> ToolResult:
        """Show the blueprint (blueprint/blueprint.png), or a zoomed region of it, with the OCR text lines inside. Coordinates are blueprint pixels [x, y, w, h].

        Args:
            region: [x, y, w, h] to zoom into; the whole blueprint when omitted.
        """
        pixels = self.pixels
        area = BBox(0, 0, pixels.width, pixels.height)
        if region is not None:
            if len(region) != 4:
                return tool_error("bad_region", "region is [x, y, w, h]")
            area = BBox.from_list(region)
            if area.w <= 1 or area.h <= 1:
                return tool_error("bad_region", f"the region {region} has no area")
        image = scale_png(pixels.crop_png(area), max_side=VIEW_SIZE)
        lines = [
            line.to_dict()
            for line in load_ocr(self._toolkit.pack.blueprint_ocr_path)
            if area.covers(line.box.cx, line.box.cy)
        ]
        return ToolResult(
            data={
                "size": [pixels.width, pixels.height],
                "region": area.to_list(),
                "text_lines": lines,
            },
            images=[image],
        )

    @tool(readonly=True)
    def preview_layout(self) -> ToolResult:
        """Draw layout.json over the blueprint (nodes blue, groups green, edges orange, labels purple, illustrations red) and list what keeps it from being submitted."""
        toolkit = self._toolkit
        try:
            layout = load_layout(toolkit.pack.layout_path)
        except ValueError as exc:
            return tool_error("invalid_layout", str(exc))
        problems = self._problems(layout, crops=False)
        svg = _preview_svg(
            toolkit.pack.blueprint_path.read_bytes(), self.pixels.size, layout
        )
        # The page is the blueprint's full size; a device scale below 1 takes
        # the screenshot at VIEW_SIZE directly instead of shrinking it after.
        scale = min(1.0, VIEW_SIZE / max(self.pixels.size))
        output = toolkit.renderer.render_svg(
            svg, base_dir=toolkit.pack.root, scale=scale
        )
        if output.error or output.png is None:
            return tool_error("render_failed", output.error or "no image")
        return ToolResult(
            data={"problems": problems or None, "ready": not problems},
            images=[output.png],
        )

    # Stateful: it freezes the layout and writes the figure.
    @tool
    def submit_layout(self) -> ToolResult:
        """Validate layout.json against the spec, freeze it, and compile the first figure.svg from it with styles measured from the blueprint's pixels. Fix every reported problem and submit again."""
        toolkit = self._toolkit
        pack = toolkit.pack
        if pack.layout_frozen:
            return tool_error(
                "layout_frozen", "The layout is already frozen; refine figure.svg."
            )
        try:
            layout = load_layout(pack.layout_path)
        except ValueError as exc:
            return tool_error("invalid_layout", str(exc))
        problems = self._problems(layout, crops=True)
        if problems:
            return tool_error("invalid_layout", "\n".join(problems))
        canvas, _ = canvas_box(parse_tree(pack.read_source()))
        context = toolkit.check_context
        compiled = compile_layout(
            layout,
            context.spec,
            self.pixels,
            load_ocr(pack.blueprint_ocr_path),
            canvas=(round(canvas.w), round(canvas.h)),
        )
        # Frozen only once compiled: if compiling fails, the agent can fix the
        # layout and submit again instead of refining a blank template.
        write_assets(compiled, pack.root)
        write_json_atomic(pack.blueprint_dir / "style.json", compiled.styles)
        pack.write_source(compiled.svg)
        pack.freeze_layout()
        context.targets = targets(
            layout, Scale.of(self.pixels.size, (canvas.w, canvas.h))
        )
        return ToolResult(
            data={
                "frozen": True,
                "compiled": {
                    "nodes": len(layout.nodes),
                    "groups": len(layout.groups),
                    "edges": len(layout.edges),
                    "labels": len(layout.labels),
                    "illustrations": len(layout.illustrations),
                },
                "styles": "blueprint/style.json",
                "next": "figure.svg now holds the compiled figure: compare it with the "
                "blueprint, typeset formulas, and fix the findings.",
            }
        )

    def _problems(self, layout: Layout, *, crops: bool) -> list[str]:
        spec = self._toolkit.check_context.spec
        problems = layout_problems(layout, spec, self.pixels.size)
        if crops:
            for illustration in layout.illustrations:
                crop = self.pixels.crop_png(box(illustration.box))
                text = [
                    line.text
                    for line in read_text(crop)
                    if line.score >= CROP_TEXT_SCORE
                    and len("".join(words(line.text))) >= 2
                ]
                if text:
                    problems.append(
                        f"{illustration.id} holds text {text[:3]}; the figure writes all text "
                        "as SVG text, so tighten the crop to leave it out"
                    )
        return problems


def _preview_svg(png: bytes, size: tuple[int, int], layout: Layout) -> str:
    """The blueprint with every layout entry outlined and tagged, as SVG in blueprint pixels."""
    width, height = size
    root = ET.Element(
        f"{{{SVG_NS}}}svg",
        {
            "viewBox": f"0 0 {width} {height}",
            "width": str(width),
            "height": str(height),
        },
    )
    data = base64.b64encode(png).decode()
    sub_element(
        root,
        "image",
        href=f"data:image/png;base64,{data}",
        x=0,
        y=0,
        width=width,
        height=height,
    )
    # A light veil makes the outlines stand out on busy blueprints.
    sub_element(
        root, "rect", x=0, y=0, width=width, height=height, fill="#ffffff", opacity=0.35
    )
    stroke = max(2.0, width / 600)
    font = max(12.0, width / 110)

    def outline(kind: str, name: str, values: list[float]) -> None:
        item = box(values)
        color = PREVIEW_COLORS[kind]
        sub_element(
            root, "rect", x=item.x, y=item.y, width=item.w, height=item.h, fill="none",
            stroke=color, stroke_width=stroke, stroke_dasharray=f"{stroke * 4} {stroke * 2}",
        )  # fmt: skip
        tag = sub_element(
            root, "text", x=item.x + stroke, y=item.y - stroke, fill=color,
            font_size=font, font_family="monospace", font_weight="bold",
        )  # fmt: skip
        tag.text = name

    for group in layout.groups:
        outline("group", group.id, group.box)
        if group.title_box:
            outline("label", f"{group.id} title", group.title_box)
    for node in layout.nodes:
        outline("node", node.id, node.box)
    for label in layout.labels:
        outline("label", label.id, label.box)
    for illustration in layout.illustrations:
        outline("illustration", illustration.id, illustration.box)
    for edge in layout.edges:
        points = " ".join(f"{x},{y}" for x, y in edge.points)
        color = PREVIEW_COLORS["edge"]
        sub_element(
            root, "polyline", points=points, fill="none", stroke=color,
            stroke_width=stroke * 1.5,
        )  # fmt: skip
        for x, y in edge.points:
            sub_element(root, "circle", cx=x, cy=y, r=stroke * 2.5, fill=color)
        if edge.label_box:
            outline("label", f"{edge.source}->{edge.target} label", edge.label_box)
    return serialize(root)
