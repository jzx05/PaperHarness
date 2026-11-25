"""The reconstruction's gate: the figure held to the image it reproduces.

The figure task's scene checks (overlaps, overflow, arrow ends, ...) hold as
they are; three checks replace the blueprint's warnings (``docs/edit.md``):

- **text_recall**: every line of the original (``blueprint/target.json``,
  frozen OCR) is written as SVG ``<text>`` near where the original shows it,
  to within :data:`RECALL_EDITS` characters. Text in a crop is no ``<text>``,
  so cropping a labelled region does not pass.
- **original_position**: each node and group of the frozen layout has every
  edge within :data:`EDGE` of the canvas of its place in the original.
- **original_regions**: no region the original draws is missing from the
  figure, past :data:`MISSING` of the canvas.
- **crop_structure**: a crop of the original holds a picture, not the
  figure's structure: no arrow ends in it, no line of its text lies in it.

All four are errors: a reconstruction is judged by fidelity, not taste.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from figo.canvas.checks import CheckContext, Finding, register_check
from figo.canvas.geometry import BBox
from figo.canvas.regions import differences
from figo.canvas.scene import Scene
from figo.figure.gate import FigureContext

#: Share of the canvas's width or height each edge of an object, and each line
#: of text, may lie off its place in the original.
EDGE = 0.02
#: Share of the canvas a region the original draws and the figure lacks may cover.
MISSING = 0.005
#: Characters a line of the original may differ by from the SVG text that
#: writes it: the OCR misreads a letter now and then.
RECALL_EDITS = 1
#: Lines one finding lists.
LISTED = 12
#: Share of a crop's shorter side its rim is, where an arrow ending at its
#: frame or text beside it may reach without counting as inside.
CROP_EDGE = 0.1


@dataclass
class ReconstructContext(FigureContext):
    """The figure's check context, with the original's text lines in canvas units."""

    lines: list[tuple[str, BBox]] | None = None


def _lines(context: CheckContext) -> list[tuple[str, BBox]] | None:
    return context.lines if isinstance(context, ReconstructContext) else None


@register_check("text_recall", "coverage")
def _text_recall(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    lines = _lines(context)
    if lines is None or scene.width <= 0:
        return
    reach = EDGE * max(scene.width, scene.height)
    runs = [(squash(run.text), run.bbox) for run in scene.texts if run.bbox]
    lost = []
    for text, where in lines:
        wanted = squash(text)
        if len(wanted) < 2:
            continue  # a stray mark the OCR read as a letter
        near = [t for t, box in runs if box.inset(-reach).intersection_area(where) > 0]
        if not any(within_edits(wanted, t, RECALL_EDITS) for t in near):
            lost.append(text)
    if lost:
        listed = ", ".join(f"'{t}'" for t in lost[:LISTED])
        more = " ..." if len(lost) > LISTED else ""
        yield Finding(
            "text_recall",
            "error",
            f"{len(lost)} line(s) of the original are not written as SVG text where "
            f"it shows them: {listed}{more}. Write each as <text> near its place; "
            "text inside a crop does not count.",
        )


@register_check("original_position", "layout")
def _original_position(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    figure = context if isinstance(context, ReconstructContext) else None
    if figure is None or not figure.targets or scene.width <= 0:
        return
    for object_id, target in figure.targets.items():
        obj = scene.objects.get(object_id)
        shape = obj.shape if obj else None
        if shape is None:
            continue  # not drawn: the text and region checks say what is missing
        off = {
            "left": (shape.x - target.x) / scene.width,
            "right": (shape.x2 - target.x2) / scene.width,
            "top": (shape.y - target.y) / scene.height,
            "bottom": (shape.y2 - target.y2) / scene.height,
        }
        bad = {side: gap for side, gap in off.items() if abs(gap) > EDGE}
        if bad:
            sides = ", ".join(f"{side} {gap:+.1%}" for side, gap in bad.items())
            yield Finding(
                "original_position",
                "error",
                f"{object_id} is off its place in the original ({sides} of the "
                f"canvas; at most {EDGE:.0%} per edge).",
                (object_id,),
            )


@register_check("original_regions", "layout")
def _original_regions(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    figure = context if isinstance(context, ReconstructContext) else None
    if figure is None or figure.blueprint is None or figure.render is None:
        return
    area = scene.width * scene.height
    if area <= 0:
        return
    found = differences(
        figure.blueprint, figure.render, (scene.width, scene.height), limit=8
    )
    lacking = [
        d for d in found if d.kind == "missing" and d.canvas.area > MISSING * area
    ]
    if lacking:
        listed = "; ".join(
            f"{d.describe()} ({d.canvas.area / area:.1%} of the canvas)"
            for d in lacking
        )
        yield Finding(
            "original_regions",
            "error",
            f"The original draws {len(lacking)} region(s) the figure lacks: {listed}. "
            "Compare with compare_region([x, y, w, h]); draw it, or place_crop it if it "
            "is a picture.",
        )


@register_check("crop_structure", "layout")
def _crop_structure(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    """A crop of the original holds a picture, not the figure's structure: no
    arrow ends in it and no line of the original's text lies in it. Arrows
    are drawn over pictures, so ones that end inside a crop cross what it
    shows; and what an arrow ends at is a box the figure should draw."""
    lines = _lines(context)
    if lines is None:
        return
    ends = [
        point
        for obj in scene.objects.values()
        if obj.endpoints
        for point in obj.endpoints
    ]
    for obj in scene.objects.values():
        if obj.tag != "image" or obj.bbox is None:
            continue
        if not (obj.source or "").startswith("blueprint/"):
            continue  # icons and generated pictures are not the original's
        # The edge of a crop may meet an arrow that ends at its frame.
        inner = obj.bbox.inset(min(obj.bbox.w, obj.bbox.h) * CROP_EDGE)
        arrows = sum(inner.boundary_offset(x, y) < 0 for x, y in ends)
        texts = [t for t, box in lines if inner.boundary_offset(box.cx, box.cy) < 0]
        if arrows or texts:
            held = ", ".join(filter(None, [
                f"the ends of {arrows} arrow(s)" if arrows else "",
                "the text " + ", ".join(f"'{t}'" for t in texts[:4]) if texts else "",
            ]))  # fmt: skip
            yield Finding(
                "crop_structure",
                "error",
                f"The crop {obj.id} holds {held}: draw what it shows as shapes and "
                "text (trace_part for grids, stacks, and cylinders); crop only pictures.",
                (obj.id,),
            )


def measures(scene: Scene, context: CheckContext) -> dict[str, float | int | None]:
    """How faithful a figure is, as shares for a report (not the gate's verdict):
    lines of the original written near their place, objects within EDGE of
    theirs, and the crops of the original, by count and share of the canvas."""
    figure = context if isinstance(context, ReconstructContext) else None
    lines = figure.lines if figure else None
    out: dict[str, float | int | None] = {"text_recall": None, "position": None}
    if lines:
        reach = EDGE * max(scene.width, scene.height)
        runs = [(squash(run.text), run.bbox) for run in scene.texts if run.bbox]
        counted = [(squash(t), box) for t, box in lines if len(squash(t)) >= 2]
        found = sum(
            any(within_edits(wanted, t, RECALL_EDITS)
                for t, box in runs if box.inset(-reach).intersection_area(where) > 0)
            for wanted, where in counted
        )  # fmt: skip
        out["text_recall"] = round(found / len(counted), 3) if counted else None
    if figure and figure.targets and scene.width > 0:
        within = 0
        for object_id, target in figure.targets.items():
            obj = scene.objects.get(object_id)
            shape = obj.shape if obj else None
            if shape is not None and max(
                abs(shape.x - target.x) / scene.width, abs(shape.x2 - target.x2) / scene.width,
                abs(shape.y - target.y) / scene.height, abs(shape.y2 - target.y2) / scene.height,
            ) <= EDGE:  # fmt: skip
                within += 1
        out["position"] = round(within / len(figure.targets), 3)
    crops = [
        o.bbox for o in scene.objects.values()
        if o.tag == "image" and o.bbox and (o.source or "").startswith("blueprint/")
    ]  # fmt: skip
    area = scene.width * scene.height
    out["crops"] = len(crops)
    out["crop_share"] = (
        round(sum(b.area for b in crops) / area, 3) if area > 0 else None
    )
    return out


def squash(text: str) -> str:
    """Text without case, spaces, or the line breaks a run joins with " / "."""
    return re.sub(r"\s+", "", text.replace(" / ", " ").casefold())


def within_edits(needle: str, hay: str, limit: int) -> bool:
    """Whether ``needle`` occurs in ``hay`` with at most ``limit`` edits
    (insertions, deletions, substitutions; Sellers' approximate substring match)."""
    if needle in hay:
        return True
    previous = [0] * (len(hay) + 1)  # a match may start anywhere in hay
    for i, char in enumerate(needle, 1):
        current = [i] + [0] * len(hay)
        for j, other in enumerate(hay, 1):
            current[j] = min(
                previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (char != other)
            )
        previous = current
    return min(previous) <= limit
