"""Semantic edit operations on stable object IDs.

Each operation parses the SVG source, changes only the elements it addresses
(``connect`` also adds the shared arrowhead marker when it is missing), and
writes the tree back. Everything else comes out as a parse-and-serialize round
trip leaves it: element order, attribute order, and comments survive; the XML
declaration, DOCTYPE, and processing instructions are dropped, and quoting,
attribute spacing, and character references are normalized. The toolkit
renders and checks the result like any other edit. Agents use them for local
edits and keep editing the file directly for anything they cannot express.

Elements created here follow the representation contract
(``docs/representation.md``): a node is a ``data-ph-role="node"`` group with
its frame shape before its text, and an edge names its endpoints in
``data-ph-from`` and ``data-ph-to``. No operation renames an object.
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from typing import TYPE_CHECKING

from paperharness.canvas.geometry import BBox
from paperharness.canvas.svg import (
    ROLE_ATTR,
    canvas_box,
    find_by_id,
    iter_elements,
    local_name,
    parse_svg,
    parse_tree,
    serialize,
)
from paperharness.tools.base import ToolResult, tool, tool_error

if TYPE_CHECKING:
    from tasks.figure.toolkit import FigureToolkit

#: ID of the shared arrowhead marker; the blank figure template defines it too.
ARROW_MARKER = "ph-arrow"
#: Attributes ``set_attributes`` refuses: ``id`` is the object's identity across
#: revisions, and ``data-ph-idx`` is reserved for mapping browser measurements
#: back to elements.
PROTECTED_ATTRIBUTES = {"id", "data-ph-idx"}


def _tag(root: ET.Element, name: str) -> str:
    """Create tags in the document's namespace (or none for bare SVG)."""
    if root.tag.startswith("{"):
        namespace = root.tag[1:].split("}", 1)[0]
        return "{" + namespace + "}" + name
    return name


class FigureOps:
    """Edit operations bound to a figure toolkit's workspace."""

    def __init__(self, toolkit: FigureToolkit) -> None:
        self._toolkit = toolkit

    def _load(self) -> ET.Element:
        return parse_tree(self._toolkit.workspace.read_source())

    def _save(self, root: ET.Element) -> None:
        self._toolkit.workspace.write_source(serialize(root))

    @tool
    def set_text(self, id: str, text: str) -> ToolResult:
        """Replace the text of an object (its first <text> element). Use a newline for multi-line labels.

        Args:
            id: Object ID, or the ID of a <text> element.
            text: New text; each line becomes a <tspan>.
        """
        root = self._load()
        element = find_by_id(root, id)
        if element is None:
            return tool_error("unknown_id", f"no element with id {id!r}")
        target = (
            element
            if local_name(element.tag) == "text"
            else next(
                (
                    e
                    for e in element.iter()
                    if isinstance(e.tag, str) and local_name(e.tag) == "text"
                ),
                None,
            )
        )
        if target is None:
            return tool_error("no_text", f"{id!r} contains no <text> element")
        # Replace the content (text and any <tspan> children) but keep the
        # element and its attributes. With several lines, every line becomes a
        # <tspan> at the element's x, so text-anchor aligns each line; the first
        # stays on the original baseline and the rest stack 1.2em apart below
        # it, so the block is not re-centered on its node.
        for child in list(target):
            target.remove(child)
        lines = text.split("\n")
        if len(lines) == 1:
            target.text = lines[0]
        else:
            target.text = None
            x = target.get("x", "0")
            for index, line in enumerate(lines):
                span = ET.SubElement(
                    target,
                    _tag(root, "tspan"),
                    {"x": x, "dy": "0" if index == 0 else "1.2em"},
                )
                span.text = line
        self._save(root)
        return ToolResult(data={"changed": [id]})

    @tool
    def set_attributes(self, id: str, attributes: dict[str, str]) -> ToolResult:
        """Set SVG attributes on an object (empty value removes the attribute), e.g. fill, stroke, font-size, transform.

        Args:
            id: Object ID.
            attributes: Attribute names to values; 'id' cannot be changed.
        """
        if blocked := PROTECTED_ATTRIBUTES & set(attributes):
            return tool_error("protected_attribute", f"cannot set {sorted(blocked)}")
        root = self._load()
        element = find_by_id(root, id)
        if element is None:
            return tool_error("unknown_id", f"no element with id {id!r}")
        for name, value in attributes.items():
            if value == "":
                element.attrib.pop(name, None)
            else:
                element.set(name, value)
        self._save(root)
        return ToolResult(data={"changed": [id]})

    @tool
    def move_objects(self, ids: list[str], dx: float, dy: float) -> ToolResult:
        """Translate objects by (dx, dy) canvas units. Attached edges are not re-routed; check edge anchors after moving.

        Args:
            ids: Object IDs to move.
            dx: Horizontal offset.
            dy: Vertical offset.
        """
        root = self._load()
        missing = [i for i in ids if find_by_id(root, i) is None]
        if missing:
            return tool_error("unknown_id", f"no elements with ids {missing}")
        for object_id in ids:
            element = find_by_id(root, object_id)
            assert element is not None
            # Prepending applies the shift after the element's own transform, so
            # (dx, dy) are in the parent's units even if the element is scaled.
            existing = element.get("transform", "")
            element.set("transform", f"translate({dx:g} {dy:g}) {existing}".strip())
        self._save(root)
        return ToolResult(data={"changed": ids})

    @tool
    def delete_objects(self, ids: list[str], cascade_edges: bool = True) -> ToolResult:
        """Delete objects. With cascade_edges, also delete edges attached to deleted objects.

        Args:
            ids: Object IDs to delete.
            cascade_edges: Also delete edges whose data-ph-from/to names a deleted object.
        """
        root = self._load()
        doomed = set(ids)
        # The cascade follows only the IDs passed in: an edge attached to a node
        # nested inside a deleted group stays, and edge_references then reports
        # it as dangling.
        if cascade_edges:
            doomed |= {
                e.get("id", "")
                for e in iter_elements(root)
                if e.get(ROLE_ATTR) == "edge"
                and ({e.get("data-ph-from"), e.get("data-ph-to")} & set(ids))
            }
        # ElementTree has no parent links; map every child to its parent once.
        parents = {child: parent for parent in root.iter() for child in parent}
        removed = []
        for element in list(iter_elements(root)):
            if element.get("id") in doomed and element in parents:
                parents[element].remove(element)
                removed.append(element.get("id"))
        if not removed:
            return tool_error("unknown_id", f"no elements with ids {sorted(ids)}")
        self._save(root)
        return ToolResult(data={"removed": removed})

    @tool
    def add_node(
        self,
        id: str,
        label: str,
        x: float,
        y: float,
        width: float,
        height: float,
        fill: str = "#e8f0fb",
        parent: str = "",
    ) -> ToolResult:
        """Add a rounded rectangular node with a centered label. Coordinates are in the parent's coordinate system (canvas units at the root).

        Args:
            id: New unique ID, e.g. 'node-decoder'.
            label: Node label.
            x: Left edge.
            y: Top edge.
            width: Width.
            height: Height.
            fill: Fill color.
            parent: ID of a group to insert into; the root when empty.
        """
        root = self._load()
        if find_by_id(root, id) is not None:
            return tool_error("duplicate_id", f"id {id!r} already exists")
        container = find_by_id(root, parent) if parent else root
        if container is None:
            return tool_error("unknown_id", f"no parent with id {parent!r}")
        # The contract's node shape: a group with the role and canonical label,
        # its frame rect first (the first unannotated shape it owns), then the
        # text. Layout checks (overlap, text overflow, edge anchors,
        # containment) measure against that frame.
        node = ET.SubElement(
            container,
            _tag(root, "g"),
            {"id": id, ROLE_ATTR: "node", "data-ph-label": label},
        )
        ET.SubElement(node, _tag(root, "rect"), {
            "x": f"{x:g}", "y": f"{y:g}", "width": f"{width:g}", "height": f"{height:g}",
            "rx": "8", "fill": fill, "stroke": "#4a5568", "stroke-width": "1.5",
        })  # fmt: skip
        # The label is centered in the frame; its size follows the node height,
        # clamped to 12-20 units.
        text = ET.SubElement(node, _tag(root, "text"), {
            "x": f"{x + width / 2:g}", "y": f"{y + height / 2:g}", "text-anchor": "middle",
            "dominant-baseline": "middle", "font-size": f"{max(12, min(20, round(height * 0.28)))}",
        })  # fmt: skip
        text.text = label
        self._save(root)
        return ToolResult(data={"added": [id]})

    @tool
    def connect(
        self, id: str, source: str, target: str, label: str = "", dashed: bool = False
    ) -> ToolResult:
        """Add a straight arrow from source to target, attached to their frame boundaries.

        Args:
            id: New unique edge ID, e.g. 'edge-encoder-decoder'.
            source: Source object ID.
            target: Target object ID.
            label: Optional text placed beside the arrow's midpoint.
            dashed: Draw a dashed line.
        """
        text = self._toolkit.workspace.read_source()
        scene = parse_svg(text)
        root = parse_tree(text)
        if find_by_id(root, id) is not None:
            return tool_error("duplicate_id", f"id {id!r} already exists")
        # Boxes come from source geometry (no browser): frame shapes are exact up
        # to stroke width; an object without a frame falls back to its estimated
        # bounding box.
        boxes = {}
        for name in (source, target):
            obj = scene.objects.get(name)
            box = (obj.frame or obj.bbox) if obj else None
            if box is None:
                return tool_error(
                    "unknown_id", f"no measurable object with id {name!r}"
                )
            boxes[name] = box
        # Each end sits where the line between the two centers leaves that
        # object's box. Scene boxes are in canvas coordinates (origin at the
        # viewBox origin); the path lives in the root's user units.
        start = _boundary_point(boxes[source], boxes[target].cx, boxes[target].cy)
        end = _boundary_point(boxes[target], boxes[source].cx, boxes[source].cy)
        canvas, _ = canvas_box(root)
        sx, sy, ex, ey = (
            start[0] + canvas.x,
            start[1] + canvas.y,
            end[0] + canvas.x,
            end[1] + canvas.y,
        )
        _ensure_marker(root)
        # Appended to the root, so the edge paints above existing content.
        edge = ET.SubElement(root, _tag(root, "g"), {
            "id": id, ROLE_ATTR: "edge", "data-ph-from": source, "data-ph-to": target,
        })  # fmt: skip
        path = {
            "d": f"M {sx:.1f} {sy:.1f} L {ex:.1f} {ey:.1f}", "fill": "none", "stroke": "#4a5568",
            "stroke-width": "2", "marker-end": f"url(#{ARROW_MARKER})",
        }  # fmt: skip
        if dashed:
            path["stroke-dasharray"] = "6 4"
        ET.SubElement(edge, _tag(root, "path"), path)
        if label:
            caption = ET.SubElement(edge, _tag(root, "text"), {
                "x": f"{(sx + ex) / 2:.1f}", "y": f"{(sy + ey) / 2 - 8:.1f}",
                "text-anchor": "middle", "font-size": "13",
            })  # fmt: skip
            caption.text = label
        self._save(root)
        return ToolResult(data={"added": [id]})


def _boundary_point(box: BBox, toward_x: float, toward_y: float) -> tuple[float, float]:
    """Point where the ray from the box center toward (x, y) leaves the box."""
    dx, dy = toward_x - box.cx, toward_y - box.cy
    if dx == 0 and dy == 0:
        return box.cx, box.cy
    scale = min(
        (box.w / 2) / abs(dx) if dx else math.inf,
        (box.h / 2) / abs(dy) if dy else math.inf,
    )
    return box.cx + dx * scale, box.cy + dy * scale


def _ensure_marker(root: ET.Element) -> None:
    """Add the shared arrowhead marker to ``<defs>`` unless an element has its ID."""
    if find_by_id(root, ARROW_MARKER) is not None:
        return
    defs = next(
        (e for e in root if isinstance(e.tag, str) and local_name(e.tag) == "defs"),
        None,
    )
    if defs is None:
        defs = ET.Element(_tag(root, "defs"))
        root.insert(0, defs)
    # refX/refY put the tip of the arrowhead on the end of the path, which
    # ``connect`` places on the target's frame.
    marker = ET.SubElement(defs, _tag(root, "marker"), {
        "id": ARROW_MARKER, "viewBox": "0 0 10 10", "refX": "10", "refY": "5",
        "markerWidth": "7", "markerHeight": "7", "orient": "auto-start-reverse",
    })  # fmt: skip
    ET.SubElement(
        marker, _tag(root, "path"), {"d": "M 0 0 L 10 5 L 0 10 z", "fill": "#4a5568"}
    )
