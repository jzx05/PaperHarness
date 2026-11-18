"""Compile the frozen layout into the first ``figure.svg``.

Deterministic: the same blueprint, layout, and spec always give the same
source. The agent refines the result; it does not write the first draft.

What comes from where:

* structure (which node, extra, group, edge, label, and illustration; their
  ids and ``ph-*`` annotations; which group holds what) from the layout and
  the spec, following the representation contract (``docs/representation.md``);
* positions from the layout, scaled from blueprint pixels to canvas units
  (:class:`~paperharness.figure.layout.Scale`);
* fills, outlines, shapes, radii, text sizes and colors, arrow colors and
  widths from the blueprint's pixels (:mod:`paperharness.figure.measure`);
* visible text from the layout's ``lines``, else the spec label. Formulas
  (``$...$``) are left out of the text: the agent typesets them with
  ``place_formulas``, which the gate checks.

Illustrations are cropped from the blueprint into ``assets/blueprint/`` and
embedded with their source region recorded in ``ph-source``. A crop keeps the
text the SVG does not write (a plot's axes, a legend); the OCR lines the SVG
writes as text are painted out of it, so no text shows twice.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median_high
from typing import Any

from paperharness.canvas.geometry import BBox
from paperharness.canvas.svg import SVG_NS, serialize, sub_element
from paperharness.figure.arial import ink_width_em
from paperharness.figure.layout import Layout, Scale, box, structure
from paperharness.figure.measure import (
    CAP_EM,
    FrameStyle,
    LineStyle,
    Pixels,
    TextStyle,
    hex_color,
    rgb_color,
)
from paperharness.figure.spec import FigureSpec
from paperharness.fonts.files import CAP_EM as TERMES_CAP_EM
from paperharness.fonts.files import FONT_FAMILY, font_face_css
from paperharness.ocr import FORMULA, TextBox, words
from paperharness.utils.io import write_bytes_atomic

#: Where crops of illustrations go, relative to the pack.
ASSET_DIR = "assets/blueprint"
#: Arrow color when no line could be measured along a route.
DEFAULT_LINE = "#4a5568"

Point = tuple[float, float]


@dataclass
class Compiled:
    """The compiled source, the crops it references, and what was measured."""

    svg: str
    #: Pack-relative path -> PNG bytes, to be written next to the source.
    assets: dict[str, bytes] = field(default_factory=dict)
    #: Measured styles per object, kept as ``blueprint/style.json``.
    styles: dict[str, Any] = field(default_factory=dict)


def plain_label(label: str) -> str:
    """A label without its formulas, which ``place_formulas`` adds."""
    return re.sub(r"\s+", " ", FORMULA.sub(" ", label)).strip()


def compile_layout(
    layout: Layout,
    spec: FigureSpec,
    pixels: Pixels,
    ocr: list[TextBox],
    *,
    canvas: tuple[int, int],
) -> Compiled:
    """Build the first ``figure.svg`` from the layout.

    Args:
        layout: The frozen layout, in blueprint pixels.
        spec: The frozen spec: labels, groups, relations.
        pixels: The blueprint.
        ocr: The blueprint's OCR lines.
        canvas: Canvas size in units.
    """
    return _Compiler(layout, spec, pixels, ocr, canvas).run()


def write_assets(compiled: Compiled, pack_root: Path) -> None:
    for relative, data in compiled.assets.items():
        write_bytes_atomic(pack_root / relative, data)


class _Compiler:
    """One compilation: the SVG tree under construction and what it has placed."""

    def __init__(
        self,
        layout: Layout,
        spec: FigureSpec,
        pixels: Pixels,
        ocr: list[TextBox],
        canvas: tuple[int, int],
    ) -> None:
        self.layout, self.spec, self.pixels, self.ocr = layout, spec, pixels, ocr
        pixels.calibrate(ocr)
        self.scale = Scale.of(pixels.size, canvas)
        #: Size of text the OCR did not read: about 1/80 of the canvas width.
        self.base = canvas[0] / 80
        self.labels = {c.id: c.label for c in spec.components} | {
            g.id: g.label for g in spec.groups
        }
        self.out = Compiled(svg="")
        #: Placed frames by object id, in canvas units; edges snap onto them.
        self.frames: dict[str, BBox] = {}
        self.markers: dict[tuple[str, float], str] = {}
        self.crops = [box(i.box) for i in layout.illustrations]
        self.structure = structure(layout)
        #: Blueprint boxes of the OCR lines written as SVG text, painted out
        #: of the crops that hold them.
        self.written: list[BBox] = []
        #: Crops placed so far (asset path, region); their pixels are cut
        #: once all text is written, so they know which lines to paint out.
        self.pending: list[tuple[str, BBox]] = []
        width, height = canvas
        self.root = ET.Element(
            f"{{{SVG_NS}}}svg",
            {
                "viewBox": f"0 0 {width} {height}",
                "width": str(width),
                "height": str(height),
                "font-family": FONT_FAMILY,
            },
        )
        self.defs = sub_element(self.root, "defs")
        sub_element(self.defs, "style").text = font_face_css()
        sub_element(
            self.root, "rect", x=0, y=0, width=width, height=height,
            fill=hex_color(pixels.background),
        )  # fmt: skip

    def run(self) -> Compiled:
        # Groups first: their frames are backgrounds, and their member nodes
        # must sit inside their elements for the coverage check. Edges come
        # after the nodes, so arrows draw over group backgrounds.
        # Largest first, so a group nested in another finds its parent placed.
        groups: dict[str, ET.Element] = {}
        for group in sorted(self.layout.groups, key=lambda g: -box(g.box).area):
            groups[group.id] = self._group(group, self._parent(group.id, groups))
        for node in self.layout.nodes:
            self._node(node, self._parent(node.id, groups))
        for extra in self.layout.extras:
            self._extra(extra, self._parent(extra.id, groups))
        for group in self.layout.groups:
            if group.zooms:
                self._callout(group.id, group.zooms)
        self._edges()
        for label in self.layout.labels:
            self._label(label)
        self._illustrations(self.root, None)
        for path, crop in self.pending:
            erase = [line for line in self.written if crop.covers(line.cx, line.cy)]
            self.out.assets[path] = self.pixels.crop_png(crop, erase=erase)
        if not self.markers:
            self._marker(DEFAULT_LINE, 2.0)  # the default arrowhead the guides name
        ET.indent(self.root, space="  ")
        self.out.svg = serialize(self.root)
        return self.out

    # ------------------------------------------------------------------
    # Objects
    # ------------------------------------------------------------------

    def _parent(self, object_id: str, groups: dict[str, ET.Element]) -> ET.Element:
        """The element of the group the layout puts ``object_id`` in, else the root."""
        return groups.get(self.structure.parent.get(object_id, ""), self.root)

    def _group(self, group: Any, parent: ET.Element) -> ET.Element:
        style = self.pixels.frame(box(group.box), shape=group.shape)
        placed = self._place_frame(group.id, style)
        element = sub_element(parent, "g", id=group.id, ph_role="group")
        _frame(element, placed, style, self.scale)
        title = (
            group.title
            if group.title is not None
            else plain_label(self.labels[group.id])
        )
        # A title is drawn only where the blueprint shows one: a title box
        # with text in it. An untitled inset or panel stays untitled.
        if title and group.title_box and self._has_text(box(group.title_box)):
            label = sub_element(
                element,
                "g",
                id=f"label-{group.id.removeprefix('group-')}",
                ph_role="label",
            )
            self._text_in(
                label, [title], box(group.title_box), fallback=max(self.base, 0.06 * placed.h),
                align="start", behind=style.fill,
            )  # fmt: skip
        self._illustrations(element, group.id)
        self.out.styles[group.id] = style.to_dict()
        return element

    def _node(self, node: Any, parent: ET.Element) -> None:
        style = self.pixels.frame(box(node.box), shape=node.shape)
        placed = self._place_frame(node.id, style)
        element = sub_element(
            parent, "g", id=node.id, ph_role="node", ph_label=self.labels[node.id]
        )
        _frame(element, placed, style, self.scale)
        self._illustrations(element, node.id)
        label = plain_label(self.labels[node.id])
        found = self._lines_for(style.box, " ".join(node.lines) or label)
        text = self.pixels.text(found, behind=rgb_color(style.fill))
        size = self._font(text, max(self.base, min(placed.h * 0.28, 22.0)))
        lines = node.lines or _default_lines(label, placed.w, size)
        if lines:
            # Centered on the blueprint's text block, else on the frame.
            block = self.scale.box(text.block) if text.block else placed
            _text(
                element, lines, block.cx, block.cy, size, text.color, "middle",
                bold=text.bold,
            )  # fmt: skip
        self.out.styles[node.id] = {**style.to_dict(), "text": text.to_dict()}

    def _extra(self, extra: Any, parent: ET.Element) -> None:
        """A box the blueprint draws beyond the spec, with its own text."""
        style = self.pixels.frame(box(extra.box), shape=extra.shape)
        placed = self._place_frame(extra.id, style)
        element = sub_element(parent, "g", id=extra.id, ph_role="extra")
        _frame(element, placed, style, self.scale)
        self._illustrations(element, extra.id)
        found = (
            self._lines_for(style.box, " ".join(extra.lines))
            if extra.lines
            else self._lines_for(style.box, None)
        )
        text = self.pixels.text(found, behind=rgb_color(style.fill))
        lines = extra.lines or [line.text for line in found]
        if lines:
            block = self.scale.box(text.block) if text.block else placed
            _text(
                element, lines, block.cx, block.cy,
                self._font(text, max(self.base, min(placed.h * 0.28, 22.0))),
                text.color, "middle", bold=text.bold,
            )  # fmt: skip
        self.out.styles[extra.id] = {**style.to_dict(), "text": text.to_dict()}

    def _callout(self, inset: str, module: str) -> None:
        """Two dashed lines from the module to the inset that opens it up,
        joining the module's side that faces the inset to the inset's
        corners on that side, as zoom-in callouts are drawn."""
        source, target = self.frames.get(module), self.frames.get(inset)
        if source is None or target is None:
            return
        element = sub_element(
            self.root, "g", id=f"callout-{inset.removeprefix('group-')}"
        )
        color = self.out.styles[inset].get("stroke") or DEFAULT_LINE
        for start, end in _callout_lines(source, target):
            sub_element(
                element, "line", x1=_n(start[0]), y1=_n(start[1]), x2=_n(end[0]),
                y2=_n(end[1]), stroke=color, stroke_width="1.2", stroke_dasharray="5 4",
            )  # fmt: skip

    def _edges(self) -> None:
        edges = self.layout.edges
        routes = [[(p[0], p[1]) for p in edge.points] for edge in edges]
        lines = [self.pixels.line(route) for route in routes]
        # A route drawn across a photo or a dark frame reads as a thick line,
        # so a width over twice the median of the figure's arrows counts as a
        # misreading and takes the median.
        widths = [line.width for line in lines if line is not None]
        typical = median_high(widths) if widths else 2 / self.scale.mean
        relations = self.spec.relations
        matched = self.structure.match(
            [(r.source, r.target) for r in relations],
            [(e.source, e.target) for e in edges],
        )
        relation_of = {edge: relations[relation] for relation, edge in matched.items()}
        for index, (edge, route, measured) in enumerate(
            zip(edges, routes, lines, strict=True)
        ):
            element = self._edge(
                edge, self._edge_name(edge, index), route, measured, typical
            )
            # A relation's label is drawn only where the blueprint shows one
            # (``label_box``): a label the blueprint has no room for lands on
            # top of other things.
            relation = relation_of.get(index)
            text = plain_label(relation.label) if relation else ""
            if text and edge.label_box:
                self._text_in(
                    element,
                    [text],
                    box(edge.label_box),
                    fallback=self.base,
                    align="middle",
                )

    def _edge(
        self,
        edge: Any,
        name: str,
        route: list[Point],
        measured: LineStyle | None,
        typical: float,
    ) -> ET.Element:
        color = measured.color if measured else DEFAULT_LINE
        width = measured.width if measured else typical
        stroke = max(
            1.0, round((typical if width > 2 * typical else width) * self.scale.mean, 2)
        )
        points = _snap(
            [self.scale.point(p) for p in route],
            self.frames.get(edge.source),
            self.frames.get(edge.target),
        )
        element = sub_element(
            self.root,
            "g",
            id=name,
            ph_role="edge",
            ph_from=edge.source,
            ph_to=edge.target,
        )
        path: dict[str, Any] = {
            "d": _path(points, curve=edge.curve),
            "fill": "none",
            "stroke": color,
            "stroke_width": _n(stroke),
            "marker_end": f"url(#{self._marker(color, stroke)})",
        }
        if edge.dashed:
            path["stroke_dasharray"] = f"{_n(stroke * 3)} {_n(stroke * 2)}"
        sub_element(element, "path", **path)
        self.out.styles[name] = {
            "line": measured.to_dict() if measured else None,
            "points": [[round(v, 1) for v in p] for p in points],
        }
        return element

    def _edge_name(self, edge: Any, index: int) -> str:
        """``edge-<source>-<target>`` without the ``node-``/``group-`` prefixes;
        a second edge between the same ends gets its index appended."""
        stem = f"{edge.source.split('-', 1)[1]}-{edge.target.split('-', 1)[1]}"
        return (
            f"edge-{stem}"
            if f"edge-{stem}" not in self.out.styles
            else f"edge-{stem}-{index}"
        )

    def _label(self, label: Any) -> None:
        region = box(label.box)
        element = sub_element(self.root, "g", id=label.id, ph_role="label")
        style = self._text_in(
            element, label.text.split("\n"), region,
            fallback=max(self.base, self.scale.box(region).h * 0.7), align="start",
        )  # fmt: skip
        self.out.styles[label.id] = style.to_dict()

    def _illustrations(self, parent: ET.Element, owner: str | None) -> None:
        for item in self.layout.illustrations:
            if item.inside != owner:
                continue
            crop = box(item.box)
            path = f"{ASSET_DIR}/{item.id}.png"
            self.pending.append((path, crop))
            placed = self.scale.box(crop)
            region = ",".join(str(round(v)) for v in crop.to_list(0))
            sub_element(
                parent, "image", id=item.id, href=path, x=_n(placed.x), y=_n(placed.y),
                width=_n(placed.w), height=_n(placed.h), preserveAspectRatio="none",
                ph_source=f"blueprint/blueprint.png#xywh={region}",
            )  # fmt: skip

    # ------------------------------------------------------------------
    # Shared pieces
    # ------------------------------------------------------------------

    def _place_frame(self, object_id: str, style: FrameStyle) -> BBox:
        placed = self.scale.box(style.box)
        self.frames[object_id] = placed
        return placed

    def _has_text(self, region: BBox) -> bool:
        return any(region.covers(line.box.cx, line.box.cy) for line in self.ocr)

    def _lines_for(self, region: BBox, text: str | None) -> list[TextBox]:
        """The OCR lines in ``region`` that show ``text``, which the SVG writes.

        A line is ``text``'s when most of its words are ``text``'s, so a
        legend that shares one word with a label stays the legend's. Without such a line
        (the OCR misread it, or ``text`` is ``None``: take what is there) the
        lines outside crops count, since a crop's own text (a plot's axes, a
        legend) belongs to the picture. The lines taken are painted out of
        the crops that hold them.
        """
        inside = [line for line in self.ocr if region.covers(line.box.cx, line.box.cy)]
        wanted = set(words(text or ""))
        found = [line for line in inside if _share(line.text, wanted) > 0.5]
        if not found:
            found = [
                line
                for line in inside
                if not any(crop.covers(line.box.cx, line.box.cy) for crop in self.crops)
            ]
        self.written += [line.box for line in found]
        return found

    def _font(self, style: TextStyle, fallback: float) -> float:
        """The blueprint's measured size in canvas units, for Termes; ``fallback``
        for text the OCR did not read. There is no minimum: text follows the
        blueprint.

        The measured size is in the blueprint's sans-serif; Termes has smaller
        capitals per em, so the size is scaled until the capitals are as tall
        as the blueprint's.
        """
        if not style.size:
            return round(fallback, 1)
        size = style.size * self.scale.mean * CAP_EM / TERMES_CAP_EM
        return round(size, 1)

    def _text_in(
        self,
        parent: ET.Element,
        lines: list[str],
        region: BBox,
        *,
        fallback: float,
        align: str,
        behind: str | None = None,
    ) -> TextStyle:
        """Write ``lines`` where the blueprint shows text inside ``region``.

        The block sits on the OCR lines found there, else on the region: its
        left edge for ``start``, its center for ``middle``; vertically centered.
        """
        style = self.pixels.text(
            self._lines_for(region, " ".join(lines)),
            behind=rgb_color(behind) if behind else None,
        )
        anchor = self.scale.box(style.block or region)
        x = anchor.x if align == "start" else anchor.cx
        _text(
            parent, lines, x, anchor.cy, self._font(style, fallback), style.color,
            align, bold=style.bold,
        )  # fmt: skip
        return style

    def _marker(self, color: str, stroke: float) -> str:
        """The id of an arrowhead for this color and line width, defined once."""
        # Arrowheads are sized in canvas units, about six line widths long,
        # instead of the default stroke-width units, which make a thick line's
        # head huge.
        size = round(min(max(stroke * 6.0, 10.0), 28.0), 1)
        if (color, size) not in self.markers:
            name = (
                "ph-arrow" if not self.markers else f"ph-arrow-{len(self.markers) + 1}"
            )
            self.markers[(color, size)] = name
            element = sub_element(
                self.defs, "marker", id=name, viewBox="0 0 10 10", refX=10, refY=5,
                markerUnits="userSpaceOnUse", markerWidth=_n(size), markerHeight=_n(size),
                orient="auto-start-reverse",
            )  # fmt: skip
            sub_element(element, "path", d="M 0 0 L 10 5 L 0 10 z", fill=color)
        return self.markers[(color, size)]


# ---------------------------------------------------------------------------
# Elements
# ---------------------------------------------------------------------------


def _n(value: float) -> str:
    """A coordinate with at most one decimal."""
    return f"{round(value, 1):g}"


def _frame(parent: ET.Element, placed: BBox, style: FrameStyle, scale: Scale) -> None:
    """The frame shape, first in its object as the contract asks."""
    shape = style.shape
    paint: dict[str, Any] = {"fill": "none" if shape == "none" else style.fill}
    if style.stroke and shape != "none":
        paint["stroke"] = style.stroke
        paint["stroke_width"] = _n(max(0.5, style.stroke_width * scale.mean))
        if style.dash:
            dash, gap = (value * scale.mean for value in style.dash)
            paint["stroke_dasharray"] = f"{_n(dash)} {_n(gap)}"
    else:
        paint["stroke"] = "none"
    if shape in ("ellipse", "circle"):
        sub_element(
            parent, "ellipse", cx=_n(placed.cx), cy=_n(placed.cy),
            rx=_n(placed.w / 2), ry=_n(placed.h / 2), **paint,
        )  # fmt: skip
    elif shape == "diamond":
        corners = [
            (placed.cx, placed.y), (placed.x2, placed.cy),
            (placed.cx, placed.y2), (placed.x, placed.cy),
        ]  # fmt: skip
        points = " ".join(f"{_n(x)},{_n(y)}" for x, y in corners)
        sub_element(parent, "polygon", points=points, **paint)
    elif shape == "traced" and style.outline:
        corners = [scale.point(point) for point in style.outline]
        sub_element(parent, "path", d=_path(corners) + " Z", **paint)
    else:
        radius = style.radius * scale.mean if shape == "rounded" else 0
        rounded = {"rx": _n(radius)} if radius else {}
        sub_element(
            parent, "rect", x=_n(placed.x), y=_n(placed.y), width=_n(placed.w),
            height=_n(placed.h), **rounded, **paint,
        )  # fmt: skip


def _text(
    parent: ET.Element,
    lines: list[str],
    x: float,
    y: float,
    size: float,
    color: str,
    anchor: str,
    *,
    bold: bool = False,
) -> None:
    """A ``<text>`` whose lines are centered as a block on ``y``."""
    # Lines are 1.2 em apart; the first baseline sits so the block's middle is y.
    first = y - (len(lines) - 1) * 0.6 * size
    attributes = {
        "x": _n(x),
        "y": _n(first),
        "font_size": _n(size),
        "fill": color,
        "dominant_baseline": "middle",
    }
    if anchor != "start":
        attributes["text_anchor"] = anchor
    if bold:
        attributes["font_weight"] = "bold"
    element = sub_element(parent, "text", **attributes)
    if len(lines) == 1:
        element.text = lines[0]
        return
    for index, line in enumerate(lines):
        span = sub_element(element, "tspan", x=_n(x), dy="0" if index == 0 else "1.2em")
        span.text = line


def _callout_lines(module: BBox, inset: BBox) -> list[tuple[Point, Point]]:
    """Corner-to-corner lines between the facing sides of ``module`` and ``inset``."""
    dx, dy = inset.cx - module.cx, inset.cy - module.cy
    if abs(dy) * module.w >= abs(dx) * module.h:  # the inset lies above or below
        my, iy = (module.y2, inset.y) if dy > 0 else (module.y, inset.y2)
        return [((module.x, my), (inset.x, iy)), ((module.x2, my), (inset.x2, iy))]
    mx, ix = (module.x2, inset.x) if dx > 0 else (module.x, inset.x2)
    return [((mx, module.y), (ix, inset.y)), ((mx, module.y2), (ix, inset.y2))]


def _share(line: str, wanted: set[str]) -> float:
    """The share of an OCR line's words that are in ``wanted``."""
    found = words(line)
    return sum(word in wanted for word in found) / len(found) if found else 0.0


def _path(points: list[Point], *, curve: bool = False) -> str:
    """Path data through ``points``: straight segments, or with ``curve`` a
    smooth curve through every point (Catmull-Rom, as cubic Béziers)."""
    start = f"M {_n(points[0][0])} {_n(points[0][1])}"
    if not curve or len(points) < 3:
        return start + "".join(f" L {_n(x)} {_n(y)}" for x, y in points[1:])
    # Each piece runs from p1 to p2; its handles follow the tangent through
    # the neighbors p0 and p3 (the ends repeat themselves as neighbors).
    padded = [points[0], *points, points[-1]]
    pieces = []
    for p0, p1, p2, p3 in zip(padded, padded[1:], padded[2:], padded[3:], strict=False):
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        pieces.append(" C " + " ".join(f"{_n(x)} {_n(y)}" for x, y in (c1, c2, p2)))
    return start + "".join(pieces)


def _default_lines(label: str, width: float, size: float) -> list[str]:
    """The label on one line, or split in two at its most balanced space when
    one line would not fit the frame."""
    if not label:
        return []
    if ink_width_em(label) * size <= width * 0.9 or " " not in label:
        return [label]
    words = label.split(" ")
    best = min(
        range(1, len(words)),
        key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))),
    )
    return [" ".join(words[:best]), " ".join(words[best:])]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


def _snap(points: list[Point], source: BBox | None, target: BBox | None) -> list[Point]:
    """Move the route's ends onto the frames' outlines.

    The start moves to where the first segment, followed backwards, leaves
    the source frame; the tip to where the last segment enters the target
    frame. A segment that does not meet its frame ends at the nearest point
    of the outline instead.
    """
    points = list(points)
    if source is not None:
        points[0] = _onto(source, points[1], points[0])
    if target is not None:
        points[-1] = _onto(target, points[-2], points[-1])
    return points


def _onto(frame: BBox, outside: Point, end: Point) -> Point:
    """Where the segment from ``outside`` toward ``end`` first meets ``frame``."""
    hit = _entry(frame, outside, end)
    if hit is not None:
        return hit
    # No crossing: clamp onto the nearest side of the outline.
    x = min(max(end[0], frame.x), frame.x2)
    y = min(max(end[1], frame.y), frame.y2)
    candidates = [
        (abs(x - frame.x), (frame.x, y)),
        (abs(frame.x2 - x), (frame.x2, y)),
        (abs(y - frame.y), (x, frame.y)),
        (abs(frame.y2 - y), (x, frame.y2)),
    ]
    return min(candidates, key=lambda item: item[0])[1]


def _entry(frame: BBox, start: Point, end: Point) -> Point | None:
    """First point on the box of the line from ``start`` through ``end``, by slab clipping.

    The parameter may run past ``end`` (an arrow drawn short of its frame is
    extended), but not behind ``start``.
    """
    dx, dy = end[0] - start[0], end[1] - start[1]
    if math.hypot(dx, dy) < 1e-9 or frame.covers(*start):
        return None
    low, high = 0.0, math.inf
    for origin, delta, lo, hi in (
        (start[0], dx, frame.x, frame.x2),
        (start[1], dy, frame.y, frame.y2),
    ):
        if abs(delta) < 1e-9:
            if not lo <= origin <= hi:
                return None
            continue
        t0, t1 = (lo - origin) / delta, (hi - origin) / delta
        low, high = max(low, min(t0, t1)), min(high, max(t0, t1))
    if low > high or low == math.inf:
        return None
    return start[0] + dx * low, start[1] + dy * low
