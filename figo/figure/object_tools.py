"""Edit operations on stable object IDs: attributes, formulas, and arrows.

Each operation parses the SVG source, changes only the elements it addresses,
and writes the tree back. Everything else comes out as a parse-and-serialize
round trip leaves it: element order, attribute order, and comments survive;
the XML declaration, DOCTYPE, and processing instructions are dropped, and
quoting, attribute spacing, and character references are normalized. The
toolkit renders and checks the result like any other edit. The agent edits
the file directly for everything else: since the compiler writes the first
draft, object-by-object construction tools went unused and were removed
(2026-11-18).
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from itertools import pairwise
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, Field

from figo.canvas.scene import EDGE_ROLES
from figo.canvas.svg import (
    OWNER_ATTR,
    ROLE_ATTR,
    XLINK_NS,
    find_by_id,
    local_name,
    parse_tree,
    serialize,
    sub_element,
)
from figo.figure.arrows import DEFAULT_LINE, Arrow, Markers, draw, head_size, snap
from figo.figure.layers import TEXT_LAYER, text_layer
from figo.fonts import (
    get_font_set,
    normalize_latex,
    place_formula,
    render_formulas,
)
from figo.tools.base import ToolResult, tool, tool_error

if TYPE_CHECKING:
    from figo.figure.toolkit import FigureToolkit

#: Attributes ``set_attributes`` refuses: ``id`` is the object's identity across
#: revisions, and ``ph-idx`` is reserved for mapping browser measurements
#: back to elements.
PROTECTED_ATTRIBUTES = {"id", "ph-idx"}
#: Roles an arrow may have: a spec relation, or one the spec lacks.
ARROW_ROLES = frozenset(EDGE_ROLES)
#: Kinds ``arrows.draw`` knows.
HEAD_KINDS = frozenset(("filled", "open", "none"))
#: Elements that draw an edge's line, and are replaced when it is redrawn.
LINE_TAGS = frozenset(("path", "line", "polyline"))


def _tag(element: ET.Element) -> str:
    """An element's local tag; empty for comments and processing instructions."""
    return local_name(element.tag) if isinstance(element.tag, str) else ""


def _defs(root: ET.Element) -> ET.Element:
    """The document's ``<defs>``, made first if missing; new markers go there."""
    for child in root:
        if _tag(child) == "defs":
            return child
    defs = sub_element(root, "defs")
    root.remove(defs)
    root.insert(0, defs)
    return defs


def _below_text(root: ET.Element, element: ET.Element) -> None:
    """Insert ``element`` in the drawing layers, under the text layer."""
    index = next(
        (i for i, child in enumerate(root) if child.get("id") == TEXT_LAYER),
        len(root),
    )
    root.insert(index, element)


def _line_shape(group: ET.Element) -> ET.Element | None:
    """The first line-like child of an edge group."""
    return next((child for child in group if _tag(child) in LINE_TAGS), None)


def _number(value: str | None, default: float) -> float:
    try:
        return float(value) if value is not None else default
    except ValueError:
        return default


def _marker_head(root: ET.Element, marker: str | None) -> str:
    """The kind of head a marker URL draws; ``none`` without a marker."""
    if not marker:
        return "none"
    marker = marker.strip().removeprefix("url(#").removesuffix(")")
    definition = find_by_id(root, marker)
    if definition is None:
        return "filled"
    shape = next((child for child in definition.iter() if _tag(child) == "path"), None)
    return "open" if shape is not None and shape.get("fill") == "none" else "filled"


def _dash(path: ET.Element | None, width: float) -> tuple[float, float] | None:
    """The dash and gap of an existing path, else a dash proportional to the line."""
    values = (path.get("stroke-dasharray") if path is not None else None) or ""
    parts = [part for part in values.replace(",", " ").split() if part]
    try:
        if len(parts) >= 2:
            return float(parts[0]), float(parts[1])
        if len(parts) == 1:
            return float(parts[0]), float(parts[0])
    except ValueError:
        pass
    return (width * 3, width * 2)


def _route(points: list[list[float]]) -> list[tuple[float, float]]:
    """Validate points from JSON as ``(x, y)`` canvas coordinates."""
    if len(points) < 2:
        raise ValueError("give at least two points, from the start to the tip")
    route: list[tuple[float, float]] = []
    for point in points:
        if len(point) != 2:
            raise ValueError("each point is [x, y]")
        x, y = point
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("points must be finite")
        route.append((x, y))
    return route


class FormulaPlacement(BaseModel):
    """Where one formula goes, for :meth:`ObjectTools.place_formulas`."""

    model_config = ConfigDict(extra="forbid")

    latex: str = Field(
        min_length=1,
        description="The LaTeX exactly as written in the spec label, without the "
        "dollars, e.g. `\\hat{x}_t`.",
    )
    into: str = Field(
        description="Id of the element it goes into: the component's node group, "
        "or for a relation's formula the edge or a label group."
    )
    font_size: float = Field(
        gt=0,
        description="Font size, in canvas units, of the text beside it; the formula "
        "is scaled so its letters and strokes match that text.",
    )
    x: float = Field(description="Left edge, in canvas units.")
    y: float = Field(description="Top edge, in canvas units.")


def _namespace(root: ET.Element) -> str:
    """The document's namespace, or ``""`` for bare SVG; new elements join it."""
    return root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""


def parse_fragment(root: ET.Element, text: str) -> ET.Element:
    """Parse one SVG element (a formula, an icon) into the document's namespace."""
    namespace = _namespace(root)
    default = f' xmlns="{namespace}"' if namespace else ""
    wrapper = f'<svg{default} xmlns:xlink="{XLINK_NS}">{text}</svg>'
    return ET.fromstring(wrapper)[0]


class ObjectTools:
    """Edit operations on the source of a figure toolkit's pack."""

    def __init__(self, toolkit: FigureToolkit) -> None:
        self._toolkit = toolkit

    def load(self) -> ET.Element:
        """The source as a tree; refused while the layout awaits its compile."""
        pack = self._toolkit.pack
        if pack.awaiting_layout:
            # Edits now would be overwritten by the compiled figure.svg.
            # ``PermissionError`` becomes a structured tool error, as for
            # protected files.
            raise PermissionError(
                "submit layout.json first: submit_layout writes figure.svg"
            )
        return parse_tree(pack.read_source())

    def save(self, root: ET.Element) -> None:
        self._toolkit.pack.write_source(serialize(root))

    @tool
    def set_attributes(self, id: str, attributes: dict[str, str]) -> ToolResult:
        """Set SVG attributes on an object (empty value removes the attribute), e.g. fill, stroke, font-size, transform.

        Args:
            id: Object ID.
            attributes: Attribute names to values; 'id' cannot be changed.
        """
        if blocked := PROTECTED_ATTRIBUTES & set(attributes):
            return tool_error("protected_attribute", f"cannot set {sorted(blocked)}")
        root = self.load()
        element = find_by_id(root, id)
        if element is None:
            return tool_error("unknown_id", f"no element with id {id!r}")
        for name, value in attributes.items():
            if value == "":
                element.attrib.pop(name, None)
            else:
                element.set(name, value)
        self.save(root)
        return ToolResult(data={"changed": [id]})

    @tool
    def draw_arrow(
        self,
        id: str,
        source: str,
        target: str,
        points: list[list[float]] | None = None,
        role: str | None = None,
        color: str | None = None,
        width: float | None = None,
        head: str | None = None,
        both: bool | None = None,
        curve: bool | None = None,
        dashed: bool | None = None,
    ) -> ToolResult:
        """Draw or redraw an arrow between two objects, with the compiler's line and head proportions.

        The ends are snapped to the source and target frames; a new arrow is an `extra-edge` unless you name it `edge`. Reusing an id redraws that arrow and keeps its color, width, head, ends, curve, and dashes unless you give them. The head is sized from the line width; never write an arrow marker by hand.

        Args:
            id: Edge id; reuse an existing edge id to redraw it.
            source: Id of the object the arrow starts on.
            target: Id of the object the arrow ends on.
            points: [x, y] points from start through bends to tip, in canvas units; a straight line between the frames when omitted.
            role: `extra-edge` (default for a new arrow) or `edge` for a spec relation; an existing arrow keeps its role.
            color: Stroke color; an existing arrow keeps its color.
            width: Stroke width in canvas units; an existing arrow keeps its width. The head is about five times this long and wide (never under 6 units, over 28, or over half the arrow).
            head: `filled`, `open`, or `none`; an existing arrow keeps its head.
            both: A head at the start too; an existing arrow keeps its setting.
            curve: A smooth curve through the points; an existing arrow keeps its setting.
            dashed: A dashed line; an existing arrow keeps its setting.
        """
        if not id or not source or not target:
            return tool_error("bad_arrow", "id, source, and target are required")
        if role is not None and role not in ARROW_ROLES:
            return tool_error("bad_role", f"role must be one of {sorted(ARROW_ROLES)}")
        if head is not None and head not in HEAD_KINDS:
            return tool_error("bad_head", f"head must be one of {sorted(HEAD_KINDS)}")
        if width is not None and width <= 0:
            return tool_error("bad_width", "width must be positive")
        root = self.load()
        existing = find_by_id(root, id)
        line = None
        if existing is not None:
            if local_name(existing.tag) != "g":
                return tool_error("not_an_edge", f"{id!r} is not an edge group")
            old_role = existing.get(ROLE_ATTR)
            if old_role not in ARROW_ROLES:
                return tool_error("not_an_edge", f"{id!r} is not an edge")
            line = _line_shape(existing)
            if line is not None and line.get("fill") not in (None, "none"):
                return tool_error(
                    "block_arrow",
                    f"{id!r} is a filled block arrow; edit its path directly",
                )
            role = role or old_role
        else:
            role = role or "extra-edge"
        # The scene gives the frames the ends snap to. It is read before the
        # tree changes, so it describes the same source the route was drawn on.
        scene = self._toolkit.current_scene()
        if scene is None:
            return tool_error(
                "unmeasurable", "the current figure could not be measured"
            )
        source_object = scene.objects.get(source)
        target_object = scene.objects.get(target)
        if source_object is None or source_object.shape is None:
            return tool_error("bad_source", f"{source!r} is not an object with a frame")
        if target_object is None or target_object.shape is None:
            return tool_error("bad_target", f"{target!r} is not an object with a frame")
        if source == target:
            return tool_error("bad_arrow", "source and target are the same object")
        try:
            route = (
                _route(points)
                if points is not None
                else [
                    (source_object.shape.cx, source_object.shape.cy),
                    (target_object.shape.cx, target_object.shape.cy),
                ]
            )
        except ValueError as exc:
            return tool_error("bad_arrow", str(exc))
        if not any(math.dist(a, b) > 1e-6 for a, b in pairwise(route)):
            return tool_error("bad_arrow", "the arrow has no length")
        color = (
            color or (line.get("stroke") if line is not None else None) or DEFAULT_LINE
        )
        width = (
            width
            if width is not None
            else _number(line.get("stroke-width") if line is not None else None, 2.0)
        )
        if width <= 0:
            return tool_error("bad_width", "width must be positive")
        if head is None:
            head = (
                _marker_head(root, line.get("marker-end"))
                if line is not None
                else "filled"
            )
        if both is None:
            both = bool(line is not None and line.get("marker-start"))
        if curve is None:
            curve = bool(line is not None and "C" in (line.get("d") or ""))
        if dashed is None:
            dashed = bool(line is not None and line.get("stroke-dasharray"))
        arrow = Arrow(
            snap(route, source_object.shape, target_object.shape),
            color,
            width,
            dash=_dash(line, width) if dashed else None,
            head=head,
            both=both,
            curve=curve,
        )
        markers = Markers(_defs(root))
        if existing is None:
            element = sub_element(
                root, "g", id=id, ph_role=role, ph_from=source, ph_to=target
            )
            _below_text(root, element)
        else:
            element = existing
            for child in list(element):
                if _tag(child) in LINE_TAGS:
                    element.remove(child)
            element.set(ROLE_ATTR, role)
            element.set("ph-from", source)
            element.set("ph-to", target)
        path = draw(element, arrow, markers)
        self.save(root)
        return ToolResult(
            data={
                "id": id,
                "role": role,
                "points": [[round(x, 1), round(y, 1)] for x, y in arrow.points],
                "width": round(width, 1),
                "head": [round(value, 1) for value in head_size(arrow)],
                "marker": path.get("marker-end"),
            }
        )

    @tool
    def place_formulas(self, formulas: list[FormulaPlacement]) -> ToolResult:
        """Typeset formulas of the spec's labels in the figure's font and put each into its element as a vector fragment.

        Write the figure's shapes and words first, then place every `$...$` of the spec with one call; the fragments go straight into figure.svg, so never copy them by hand. Placing a formula again in the same element replaces it: call again with new `x` and `y` to move it. Keep the fragments (nested `<svg ph-formula=...>`) when you edit the file, and never edit their paths or ids: the gate finds each formula by its ids, so math drawn with `<text>` does not count. If you rewrite the whole file, place the formulas again.

        Args:
            formulas: The formulas to place, in one call.
        """
        pack = self._toolkit.pack
        root = self.load()
        font = get_font_set(pack.options.font).name
        # All or nothing: a typo in one formula must not leave the others half placed.
        problems: list[str] = []
        placements: list[tuple[ET.Element, ET.Element]] = []
        report: list[dict[str, Any]] = []
        results = render_formulas(
            (item.latex for item in formulas),
            font_set=font,
            cache_dir=pack.formula_cache_dir,
        )
        for item in formulas:
            target = find_by_id(root, item.into)
            if target is None:
                problems.append(f"{item.latex}: no element with id {item.into!r}")
                continue
            result = results[normalize_latex(item.latex)]
            if result.error:
                problems.append(f"{item.latex}: {result.error}")
                continue
            fragment, width, height = place_formula(
                result, latex=item.latex, font_size=item.font_size, x=item.x, y=item.y
            )
            placements.append((target, parse_fragment(root, fragment)))
            report.append(
                {
                    "latex": item.latex,
                    "into": item.into,
                    "width": width,
                    "height": height,
                }
            )
        if problems:
            return tool_error("place_failed", "; ".join(problems))
        layer = text_layer(root)
        for target, element in placements:
            # Formulas are text: they go in the top layer, owned by their
            # element. ``ph-formula`` holds the normalized LaTeX, so the same
            # formula placed again for one element replaces the earlier copy.
            owner, key = target.get("id"), element.get("ph-formula")
            assert owner is not None  # the target was found by its id
            for child in list(layer):
                if child.get(OWNER_ATTR) == owner and child.get("ph-formula") == key:
                    layer.remove(child)
            element.set(OWNER_ATTR, owner)
            layer.append(element)
        self.save(root)
        return ToolResult(data={"placed": report, "font": font})
