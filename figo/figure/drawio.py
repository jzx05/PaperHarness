"""The figure as a draw.io diagram, editable object by object (``docs/drawio.md``).

Every addressable object of the SVG (``docs/representation.md``) becomes a
draw.io cell that keeps its meaning:

* a **group, node, extra, legend, label, or title** is a vertex. Its main
  shape (a rectangle, rounded rectangle, ellipse, or straight-sided polygon)
  becomes the vertex's own editable shape; nested objects are its children,
  so dragging a group drags its members.
* an **edge** is a connector glued to the cells it joins: drag a box and its
  arrows follow. Its waypoints, color, width, dashes, and arrowheads come
  from the SVG. Its label is a text where the figure draws it: draw.io
  routes an edge a little differently, so a label riding on it would land
  off its place.
* a **text** is an editable text cell per line inside its owner, at the
  browser's measured box, in Times New Roman (metric-compatible with the
  figure's Termes, and installed wherever draw.io runs). Sub- and
  superscripts become Unicode's where it has them. Labels are never several
  lines or HTML: either makes draw.io's viewer drop the pictures after them.
* an element with an id that paints a picture (a blueprint crop, an icon) is
  a picture of its own inside its owner, so it can be moved on its own.
* a **formula** is its LaTeX (``ph-formula``) in draw.io's own math, at the
  size it was typeset at, so it can be edited there; draw.io typesets it
  with MathJax, whose glyphs differ a little from the figure's XeLaTeX.

Whatever else an object paints (an anonymous decoration, a shape draw.io
cannot draw) is gathered into one SVG picture inside that object, so the
diagram shows everything the figure does. Geometry comes from the browser's
measurements, never from estimates; pictures are embedded, so the file
opens anywhere.
"""

from __future__ import annotations

import base64
import copy
import html
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from figo.canvas.geometry import BBox
from figo.canvas.render import Measured
from figo.canvas.scene import EDGE_ROLES, Scene, SceneObject
from figo.canvas.svg import (
    FRAME_TAGS,
    SVG_NS,
    XLINK_NS,
    canvas_box,
    local_name,
    owners,
    parse_svg,
    parse_tree,
)

#: The face draw.io writes text in: Termes's metric twin, on every system.
FONT = "Times New Roman"
#: Roles that become vertices; edges become connectors.
VERTEX_ROLES = ("group", "node", "extra", "legend", "label", "title")
#: A painted shape counts as an object's main shape when it covers at least
#: this share of the object's box: smaller ones are decorations.
MAIN_SHARE = 0.5
#: Tags that paint a picture as a whole: never taken apart.
PICTURE_TAGS = {"image", "svg", "use"}
#: Tags that paint a shape.
SHAPES = FRAME_TAGS | {"line", "polyline"}
#: Attributes a picture inherits from the groups around it.
INHERITED = (
    "fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-linecap",
    "stroke-linejoin", "opacity", "fill-opacity", "stroke-opacity", "font-family",
    "font-size", "font-weight", "font-style", "transform", "style",
)  # fmt: skip
_POLYGON_PATH = re.compile(
    r"^\s*M[\d\s.,eE+-]+(?:L[\d\s.,eE+-]+)+Z?\s*$", re.IGNORECASE
)
_NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
#: A typeset formula's height as a share of its font size.
TYPESET_HEIGHT = 0.9
#: SVG's ``text-anchor`` as draw.io's ``align``.
ALIGN = {"start": "left", "middle": "center", "end": "right"}


def to_drawio(source: str, measured: Mapping[int, Measured], base_dir: Path) -> str:
    """The figure ``source`` as a draw.io file.

    Args:
        measured: The browser's measurements of ``source``
            (:meth:`figo.canvas.render.Renderer.render_svg`).
        base_dir: Where the figure's relative pictures (``assets/...``) live.

    Raises:
        ValueError: Without measurements: the geometry is never guessed.
    """
    if not measured:
        raise ValueError("the figure was not measured; render it first")
    return _Builder(source, measured, base_dir).build()


@dataclass
class _Cell:
    id: str
    parent: str
    style: str
    #: Absolute canvas box; written relative to the parent's.
    box: BBox | None = None
    value: str = ""
    edge: bool = False
    source: str | None = None
    target: str | None = None
    points: list[tuple[float, float]] = field(default_factory=list)
    #: Where it stacks: the document position of the first element it draws.
    #: SVG paints in document order, so draw.io stacks the cells that way too;
    #: an owner precedes what it owns, so a parent is written before its children.
    order: float = 0.0


class _Builder:
    def __init__(self, source: str, measured: Mapping[int, Measured], base: Path):
        self.root = parse_tree(source)
        self.scene: Scene = parse_svg(source, measured)
        canvas, _ = canvas_box(self.root)
        #: Measurements are in root user units; the scene puts the viewBox at 0, 0.
        self.origin = (canvas.x, canvas.y)
        self.base = base
        self.owned = owners(self.root)
        self.index = {id(e): i for i, (e, _) in self.owned.items()}
        self.parents = {child: el for el in self.root.iter() for child in el}
        self.boxes = {
            i: BBox(m.box.x - canvas.x, m.box.y - canvas.y, m.box.w, m.box.h)
            for i, m in measured.items()
            if m.box is not None
        }
        self.paints = {i: m.paint for i, m in measured.items()}
        self.cells: list[_Cell] = []
        self.done: set[int] = set()  # element indices already drawn by a cell
        self.background = "#ffffff"

    # ------------------------------------------------------------------

    def build(self) -> str:
        objects = self.scene.objects
        placed: dict[str, _Cell] = {}
        for obj in objects.values():  # document order: parents come first
            if obj.role in VERTEX_ROLES:
                placed[obj.id] = self._vertex(obj, placed)
        for obj in objects.values():
            if obj.role in EDGE_ROLES:
                placed[obj.id] = self._edge(obj, placed)
        self._texts(placed)
        self._pictures(placed)
        self._leftovers(placed)
        return self._xml()

    def _vertex(self, obj: SceneObject, placed: Mapping[str, _Cell]) -> _Cell:
        parent = placed.get(obj.parent or "")
        main = self._main_shape(obj)
        if main is not None:
            index, element = main
            style = self._shape_style(element)
            box = self.boxes[index]
            self.done.add(index)
        else:
            style = "rounded=0;fillColor=none;strokeColor=none;"
            box = obj.frame or obj.bbox or BBox(0, 0, 1, 1)
        cell = _Cell(obj.id, parent.id if parent else "1", style + "container=1;"
                     "collapsible=0;recursiveResize=0;", box,
                     order=obj.element_index)  # fmt: skip
        self.cells.append(cell)
        return cell

    def _main_shape(self, obj: SceneObject) -> tuple[int, ET.Element] | None:
        """The object's largest own painted shape, if draw.io can draw it and it
        covers most of the object; ``None`` leaves the object a frame of its parts."""
        box = obj.frame or obj.bbox
        if box is None or box.w * box.h <= 0:
            return None
        shapes = [
            (i, el) for i, (el, owner) in self.owned.items()
            if owner == obj.id and local_name(el.tag) in FRAME_TAGS
            and self.paints.get(i) and i in self.boxes and _drawable(el)
            and not self._transformed(el)
        ]  # fmt: skip
        if not shapes:
            return None
        index, element = max(shapes, key=lambda s: self.boxes[s[0]].area)
        if self.boxes[index].area < MAIN_SHARE * box.w * box.h:
            return None
        return index, element

    def _edge(self, obj: SceneObject, placed: Mapping[str, _Cell]) -> _Cell:
        line = next(
            (
                (i, el) for i, (el, owner) in self.owned.items()
                if owner == obj.id and local_name(el.tag) in ("line", "polyline", "path")
            ),
            None,
        )  # fmt: skip
        style = "edgeStyle=none;html=1;rounded=0;endArrow=none;startArrow=none;"
        if line is not None:
            index, element = line
            self.done.add(index)
            style += self._line_style(element)
        route = [(x, y) for x, y in obj.route] or list(obj.endpoints or ())
        source, target = placed.get(obj.edge_from or ""), placed.get(obj.edge_to or "")
        cell = _Cell(obj.id, "1", style, edge=True,
                     source=source.id if source else None,
                     target=target.id if target else None, points=route,
                     order=obj.element_index)  # fmt: skip
        if route:
            cell.style += _anchor("exit", route[0], source) + _anchor(
                "entry", route[-1], target
            )
        self.cells.append(cell)
        return cell

    def _texts(self, placed: Mapping[str, _Cell]) -> None:
        """Each line of each text as an editable text cell inside its owner."""
        for run in self.scene.texts:
            if run.bbox is None:
                continue
            element = self.owned[run.element_index][0]
            self._mark(element)
            owner = placed.get(run.owner or "")
            weight = self._inherited(element, "font-weight") or ""
            italic = (self._inherited(element, "font-style") or "") == "italic"
            bold = weight == "bold" or (weight.isdigit() and int(weight) >= 600)
            anchor = self._inherited(element, "text-anchor") or "start"
            # The text's own size: the measured one is its smallest run's, a
            # subscript's when it has one.
            size = _number(self._inherited(element, "font-size")) or run.font_size or 12
            style = (
                "text;html=0;whiteSpace=nowrap;spacing=0;verticalAlign=middle;"
                f"fontFamily={FONT};fontSize={_round(size)};"
                f"fontColor={_color(self._inherited(element, 'fill')) or '#000000'};"
                f"fontStyle={int(bold) + 2 * int(italic)};"
                f"align={ALIGN.get(anchor, 'left')};"
            )
            # One cell per line, as the SVG draws its lines: a label of several
            # lines makes draw.io's viewer drop every picture after it.
            lines = _lines(element)
            height = run.bbox.h / len(lines)
            for n, line in enumerate(lines):
                box = BBox(run.bbox.x, run.bbox.y + n * height, run.bbox.w, height)
                # An edge's label stays where the figure draws it: draw.io
                # routes an edge a little differently, so a label riding on it
                # would land up to tens of units off.
                parent = owner.id if owner is not None and not owner.edge else "1"
                cell_id = f"text-{run.element_index}" + (f"-{n + 1}" if n else "")
                self.cells.append(_Cell(cell_id, parent, style, box, line,
                                        order=run.element_index + n / 100))  # fmt: skip

    def _pictures(self, placed: Mapping[str, _Cell]) -> None:
        """Each named picture (a crop, an icon) as a cell of its own, and each
        typeset formula as draw.io math."""
        for i, (element, owner) in self.owned.items():
            if i in self.done or i not in self.boxes or self._nested(element):
                continue
            latex = element.get("ph-formula")
            if local_name(element.tag) not in PICTURE_TAGS or not (
                element.get("id") or latex is not None
            ):
                continue
            box = self.boxes[i]
            if box.w <= 0 or box.h <= 0:
                continue
            parent = placed.get(owner or "")
            if latex is not None:
                self._formula(latex, element, i, parent, box)
            else:
                self._picture(element.get("id") or f"pic-{i}", parent, [element], box)

    def _formula(
        self, latex: str, element: ET.Element, index: int, parent: _Cell | None,
        box: BBox,
    ) -> None:  # fmt: skip
        """A formula as draw.io math, at the size it was typeset at."""
        self._mark(element)
        # A typeset formula's box spans its glyphs' height and depth, about
        # 0.9 of the size it was set at (an "f": 17.6 units tall at size 20).
        size = box.h / TYPESET_HEIGHT
        color = self._paint(element, "fill") or "#000000"
        style = (
            "text;html=1;whiteSpace=nowrap;spacing=0;align=center;verticalAlign=middle;"
            f"fontFamily={FONT};fontSize={_round(size)};fontColor={color};"
        )
        # An HTML label: its value is markup, so the LaTeX is escaped once.
        value = html.escape(f"\\({latex}\\)", quote=False)
        self.cells.append(_Cell(f"formula-{index}", parent.id if parent else "1",
                                style, box, value, order=index))  # fmt: skip

    def _leftovers(self, placed: Mapping[str, _Cell]) -> None:
        """Whatever an object paints that no cell drew, as pictures inside it:
        one per run of it that no other cell interrupts in paint order."""
        rest: dict[str | None, list[ET.Element]] = {}
        for i, (element, owner) in self.owned.items():
            tag = local_name(element.tag)
            if i in self.done or self._nested(element) or i not in self.boxes:
                continue
            # Shapes count when they paint; a picture always does.
            if tag not in PICTURE_TAGS and not (tag in SHAPES and self.paints.get(i)):
                continue
            if owner is None and self._page_background(element):
                self.background = (
                    _color(self._inherited(element, "fill")) or self.background
                )
                self.done.add(i)
                continue
            rest.setdefault(owner, []).append(element)
        # A run of leftovers that another cell interrupts in document order
        # stacks on both sides of it, so each run is a picture of its own.
        starts = sorted(cell.order for cell in self.cells)
        for owner, elements in rest.items():
            runs: list[list[ET.Element]] = []
            for element in elements:
                index = self.index[id(element)]
                previous = self.index[id(runs[-1][-1])] if runs else None
                if previous is None or any(previous < o < index for o in starts):
                    runs.append([])
                runs[-1].append(element)
            parent = placed.get(owner or "")
            for n, run in enumerate(runs):
                box = self.boxes[self.index[id(run[0])]]
                for other in run[1:]:
                    box = box.union(self.boxes[self.index[id(other)]])
                name = f"art-{owner or 'page'}" + (f"-{n + 1}" if n else "")
                self._picture(name, parent, run, box)

    def _picture(
        self, cell_id: str, parent: _Cell | None, elements: list[ET.Element], box: BBox
    ) -> None:
        svg = self._snippet(elements, box)
        data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
        style = (
            f"shape=image;imageAspect=0;aspect=fixed;image=data:image/svg+xml,{data};"
        )
        for element in elements:
            self._mark(element)
        order = min(self.index[id(e)] for e in elements)
        self.cells.append(
            _Cell(cell_id, parent.id if parent else "1", style, box, order=order)
        )

    # ------------------------------------------------------------------
    # SVG pieces

    def _snippet(self, elements: Iterable[ET.Element], box: BBox) -> str:
        """A standalone SVG of ``elements`` cropped to ``box`` (canvas units),
        with the figure's definitions and every inherited attribute."""
        x, y = box.x + self.origin[0], box.y + self.origin[1]
        out = ET.Element(f"{{{SVG_NS}}}svg", {
            "viewBox": f"{_round(x)} {_round(y)} {_round(box.w)} {_round(box.h)}",
            "width": _round(box.w), "height": _round(box.h), "overflow": "visible",
        })  # fmt: skip
        for defs in self.root.iter(f"{{{SVG_NS}}}defs"):
            kept = copy.deepcopy(defs)
            for style in kept.findall(f"{{{SVG_NS}}}style"):
                kept.remove(style)  # the fonts' relative URLs cannot travel
            out.append(kept)
        for element in elements:
            holder = out
            for ancestor in self._ancestors(element):
                attrs = {k: v for k in INHERITED if (v := ancestor.get(k)) is not None}
                holder = ET.SubElement(holder, f"{{{SVG_NS}}}g", attrs)
            holder.append(self._inline(copy.deepcopy(element)))
        return ET.tostring(out, encoding="unicode")

    def _inline(self, element: ET.Element) -> ET.Element:
        """``element`` with its relative pictures embedded as data URIs."""
        for node in element.iter():
            for key in ("href", f"{{{XLINK_NS}}}href"):
                href = node.get(key)
                if href and not href.startswith(("data:", "#", "http:", "https:")):
                    path = (self.base / urllib.parse.unquote(href)).resolve()
                    if path.is_file():
                        mime = "image/svg+xml" if path.suffix == ".svg" else (
                            "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg")
                            else "image/png")  # fmt: skip
                        data = base64.b64encode(path.read_bytes()).decode("ascii")
                        node.set(key, f"data:{mime};base64,{data}")
            for key in list(node.attrib):
                if key.startswith("ph-"):
                    del node.attrib[key]
        return element

    def _mark(self, element: ET.Element) -> None:
        """Record ``element`` and everything in it as drawn by a cell."""
        self.done.update(
            self.index[id(e)] for e in element.iter() if id(e) in self.index
        )

    def _ancestors(self, element: ET.Element) -> list[ET.Element]:
        """The groups around ``element``, outermost first, the root excluded."""
        chain = []
        node = self.parents.get(element)
        while node is not None and node is not self.root:
            chain.append(node)
            node = self.parents.get(node)
        return chain[::-1]

    def _nested(self, element: ET.Element) -> bool:
        """Whether ``element`` is part of a picture (an icon's path, a formula's
        glyph): it is drawn with that picture, never on its own."""
        return any(local_name(a.tag) in PICTURE_TAGS for a in self._ancestors(element))

    def _transformed(self, element: ET.Element) -> bool:
        return any(e.get("transform") for e in (element, *self._ancestors(element)))

    def _inherited(self, element: ET.Element, name: str) -> str | None:
        for node in (element, *reversed(self._ancestors(element)), self.root):
            if (value := _attribute(node, name)) is not None:
                return value
        return None

    def _page_background(self, element: ET.Element) -> bool:
        """A plain rectangle under everything, as large as the canvas."""
        box = self.boxes.get(self.index[id(element)])
        return (
            local_name(element.tag) == "rect"
            and box is not None
            and box.w >= self.scene.width - 1
            and box.h >= self.scene.height - 1
        )

    # ------------------------------------------------------------------
    # Styles

    def _paint(self, element: ET.Element, name: str) -> str | None:
        value = self._inherited(element, name)
        if value and value.startswith("url("):
            stops = self._gradient(value)
            return stops[0] if stops else None
        return _color(value)

    def _gradient(self, reference: str) -> list[str]:
        target = reference[reference.find("#") + 1 : reference.rfind(")")]
        for element in self.root.iter():
            if element.get("id") == target:
                return [
                    c for stop in element.iter(f"{{{SVG_NS}}}stop")
                    if (c := _color(_attribute(stop, "stop-color")))
                ]  # fmt: skip
        return []

    def _shape_style(self, element: ET.Element) -> str:
        tag = local_name(element.tag)
        if tag == "rect":
            radius = float(_attribute(element, "rx") or _attribute(element, "ry") or 0)
            shape = (
                f"rounded=1;absoluteArcSize=1;arcSize={_round(2 * radius)};"
                if radius
                else "rounded=0;"
            )
        elif tag in ("ellipse", "circle"):
            shape = "ellipse;"
        else:
            shape = f"shape=stencil({_stencil(element, self.boxes[self.index[id(element)]], self.origin)});"
        fill = self._paint(element, "fill")
        if fill is None and self._inherited(element, "fill") is None:
            fill = "#000000"  # SVG's default fill
        style = shape + f"html=1;fillColor={fill or 'none'};"
        fill_ref = self._inherited(element, "fill") or ""
        if fill_ref.startswith("url("):
            stops = self._gradient(fill_ref)
            if len(stops) > 1:
                style += f"gradientColor={stops[-1]};gradientDirection=south;"
        return style + self._stroke_style(element)

    def _line_style(self, element: ET.Element) -> str:
        style = self._stroke_style(element)
        d = element.get("d") or ""
        if re.search(r"[CcQqSsTtAa]", d):
            style += "curved=1;"
        for end, key in (("end", "marker-end"), ("start", "marker-start")):
            marker = self._inherited(element, key)
            if marker and marker.startswith("url("):
                size = self._marker_size(marker, element)
                style += f"{end}Arrow=block;{end}Fill=1;{end}Size={_round(size)};"
        return style

    def _stroke_style(self, element: ET.Element) -> str:
        stroke = self._paint(element, "stroke")
        width = float(self._inherited(element, "stroke-width") or 1)
        style = f"strokeColor={stroke or 'none'};strokeWidth={_round(width)};"
        dash = self._inherited(element, "stroke-dasharray")
        if dash and dash != "none":
            numbers = [float(n) / max(width, 0.1) for n in _NUMBER.findall(dash)]
            if numbers:
                style += f"dashed=1;dashPattern={' '.join(_round(n) for n in numbers)};"
        opacity = float(self._inherited(element, "opacity") or 1)
        if opacity < 1:
            style += f"opacity={_round(opacity * 100)};"
        return style

    def _marker_size(self, reference: str, line: ET.Element) -> float:
        """draw.io's size for an arrowhead drawn by an SVG marker. A marker is
        sized in the line's widths unless it says ``userSpaceOnUse``; draw.io's
        block head looks alike at about 0.6 of the marker's box."""
        target = reference[reference.find("#") + 1 : reference.rfind(")")]
        for marker in self.root.iter(f"{{{SVG_NS}}}marker"):
            if marker.get("id") == target:
                size = float(marker.get("markerWidth") or 3)  # SVG's default
                if marker.get("markerUnits") != "userSpaceOnUse":
                    size *= float(self._inherited(line, "stroke-width") or 1)
                return size * 0.6
        return 6.0

    # ------------------------------------------------------------------

    def _xml(self) -> str:
        width, height = self.scene.width, self.scene.height
        by_id = {c.id: c for c in self.cells}
        self.cells.sort(key=lambda c: c.order)
        lines = [
            '<mxfile host="figo">',
            '<diagram id="figo" name="Figure">',
            f'<mxGraphModel dx="{_round(width)}" dy="{_round(height)}" grid="0" '
            f'guides="1" page="1" pageScale="1" pageWidth="{_round(width)}" '
            # Math on: formulas are draw.io's own, typeset when opened.
            f'pageHeight="{_round(height)}" background="{self.background}" math="1">',
            "<root>",
            '<mxCell id="0"/>',
            '<mxCell id="1" parent="0"/>',
        ]
        for cell in self.cells:
            lines.append(_cell_xml(cell, by_id.get(cell.parent)))
        lines += ["</root>", "</mxGraphModel>", "</diagram>", "</mxfile>"]
        return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Helpers


def _cell_xml(cell: _Cell, parent: _Cell | None) -> str:
    attrs = {
        "id": cell.id,
        "value": cell.value,
        "style": cell.style,
        "parent": cell.parent,
    }
    if cell.edge:
        attrs["edge"] = "1"
        attrs.update(
            {k: v for k, v in (("source", cell.source), ("target", cell.target)) if v}
        )
        points = "".join(
            f'<mxPoint x="{_round(x)}" y="{_round(y)}"/>' for x, y in cell.points[1:-1]
        )
        ends = ""
        if cell.points:
            (sx, sy), (tx, ty) = cell.points[0], cell.points[-1]
            ends = (f'<mxPoint x="{_round(sx)}" y="{_round(sy)}" as="sourcePoint"/>'
                    f'<mxPoint x="{_round(tx)}" y="{_round(ty)}" as="targetPoint"/>')  # fmt: skip
        inner = f'<mxGeometry relative="1" as="geometry">{ends}<Array as="points">{points}</Array></mxGeometry>'
        return f"<mxCell {_attrs(attrs)}>{inner}</mxCell>"
    attrs["vertex"] = "1"
    box = cell.box or BBox(0, 0, 1, 1)
    # A child's box is relative to its parent vertex's; edges' children are labels.
    ox, oy = (
        (parent.box.x, parent.box.y)
        if parent and parent.box and not parent.edge
        else (0, 0)
    )
    geometry = (f'<mxGeometry x="{_round(box.x - ox)}" y="{_round(box.y - oy)}" '
                f'width="{_round(box.w)}" height="{_round(box.h)}" as="geometry"/>')  # fmt: skip
    return f"<mxCell {_attrs(attrs)}>{geometry}</mxCell>"


def _attrs(attrs: Mapping[str, str]) -> str:
    return " ".join(f'{k}="{html.escape(v, quote=True)}"' for k, v in attrs.items())


def _anchor(kind: str, point: tuple[float, float], cell: _Cell | None) -> str:
    """Where an edge leaves or enters ``cell``, as draw.io's relative 0..1
    point on the cell's box, so the arrow keeps its blueprint position."""
    if cell is None or cell.box is None or cell.box.w <= 0 or cell.box.h <= 0:
        return ""
    box = cell.box
    rx = min(1.0, max(0.0, (point[0] - box.x) / box.w))
    ry = min(1.0, max(0.0, (point[1] - box.y) / box.h))
    return f"{kind}X={_round(rx)};{kind}Y={_round(ry)};{kind}Perimeter=0;"


def _drawable(element: ET.Element) -> bool:
    """Whether draw.io can draw this shape as an editable shape of its own."""
    tag = local_name(element.tag)
    if tag in ("rect", "ellipse", "circle"):
        return True
    if tag == "polygon":
        return True
    return tag == "path" and bool(_POLYGON_PATH.match(element.get("d") or ""))


def _stencil(element: ET.Element, box: BBox, origin: tuple[float, float]) -> str:
    """A straight-sided shape as a draw.io stencil, in the units of its box."""
    if local_name(element.tag) == "polygon":
        numbers = [float(n) for n in _NUMBER.findall(element.get("points") or "")]
    else:
        numbers = [float(n) for n in _NUMBER.findall(element.get("d") or "")]
    points = list(zip(numbers[0::2], numbers[1::2], strict=False))
    x0, y0 = box.x + origin[0], box.y + origin[1]
    w, h = max(box.w, 1e-6), max(box.h, 1e-6)
    steps = "".join(
        f'<{"move" if n == 0 else "line"} x="{_round(x - x0)}" y="{_round(y - y0)}"/>'
        for n, (x, y) in enumerate(points)
    )
    xml = (f'<shape w="{_round(w)}" h="{_round(h)}" aspect="variable" strokewidth="inherit">'
           f"<foreground><path>{steps}<close/></path><fillstroke/></foreground></shape>")  # fmt: skip
    # draw.io's own encoding: raw deflate of the URI-encoded XML, in base64.
    compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = compressor.compress(urllib.parse.quote(xml, safe="-_.!~*'()").encode("ascii"))
    return base64.b64encode(raw + compressor.flush()).decode("ascii")


#: Unicode sub- and superscripts, for a ``<tspan>`` shifted down or up.
_SUB = str.maketrans("0123456789+-=()aehijklmnoprstuvx",
                     "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")  # fmt: skip
_SUP = str.maketrans("0123456789+-=()abdeghijklmnoprstuvwxyzT",
                     "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ᵃᵇᵈᵉᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻᵀ")  # fmt: skip


def _lines(text: ET.Element) -> list[str]:
    """The lines of a ``<text>``: a ``<tspan>`` placed with ``x`` or ``y``
    starts a line; one shifted with ``dy`` alone is a sub- or superscript,
    written with Unicode's sub- and superscript letters where they exist."""
    lines = [text.text or ""]
    for span in text:
        if not isinstance(span.tag, str):
            continue
        content = "".join(span.itertext())
        if span.get("x") is not None or span.get("y") is not None:
            lines.append(content)
        else:
            shift = _number(span.get("dy")) or 0
            table = _SUB if shift > 0 else _SUP if shift < 0 else None
            lines[-1] += content.translate(table) if table else content
        lines[-1] += span.tail or ""
    return [" ".join(line.split()) for line in lines if line.strip()] or [""]


def _number(value: str | None) -> float | None:
    """The number an attribute starts with (``"13"``, ``"13px"``), or ``None``."""
    found = _NUMBER.match(value.strip()) if value else None
    return float(found.group(0)) if found else None


def _attribute(element: ET.Element, name: str) -> str | None:
    """A presentation attribute, from ``style`` first, as CSS ranks it."""
    for item in (element.get("style") or "").split(";"):
        key, _, value = item.partition(":")
        if key.strip() == name and value.strip():
            return value.strip()
    return element.get(name)


def _color(value: str | None) -> str | None:
    """A draw.io color for an SVG paint, or ``None`` for none."""
    if value is None:
        return None
    value = value.strip()
    if value in ("none", "transparent", "") or value.startswith("url("):
        return None
    if re.fullmatch(r"#[0-9a-fA-F]{3}", value):
        return "#" + "".join(c * 2 for c in value[1:])
    return value


def _round(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")
