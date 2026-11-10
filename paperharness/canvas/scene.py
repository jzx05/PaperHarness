"""The scene: an object-level view of a figure or poster that checks and diffs read.

Objects come from source annotations (``data-ph-role`` and ``id``; see
``docs/representation.md``), so the same scene model serves SVG figures and
HTML posters. Geometry is ``exact`` when a browser measured it, ``approx``
when it was estimated from source (text width is the main approximation), and
``none`` when no layout was available.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from paperharness.canvas.geometry import BBox

#: Roles with layout meaning. Elements with an ``id`` but no role become ``element``.
SEMANTIC_ROLES = (
    "node",
    "edge",
    "group",
    "label",
    "panel",
    "figure",
    "title",
    "legend",
)


@dataclass
class TextRun:
    """One ``<text>`` element of an SVG figure, its ``<tspan>`` lines included.

    HTML scenes have no text runs; their objects carry their text directly.
    """

    #: Whitespace-collapsed text; multiple lines are joined with " / ".
    text: str
    bbox: BBox | None
    #: In canvas units, not points; checks convert with the print width.
    font_size: float | None
    #: Nearest enclosing object with a role and an id.
    owner: str | None
    #: Element index (``data-ph-idx``); not stored in ``scene.json``.
    element_index: int = -1

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "bbox": self.bbox.to_list() if self.bbox else None,
            "font_size": round(self.font_size, 2) if self.font_size else None,
            "owner": self.owner,
        }


@dataclass
class SceneObject:
    """An addressable object: a node, edge, group, label, panel, or plain element."""

    id: str
    role: str
    tag: str
    #: Box in canvas coordinates: the element's measured box with ``exact``
    #: geometry; with ``approx`` geometry the union of the estimated boxes of the
    #: element and its descendants.
    bbox: BBox | None = None
    #: Outline of a node, group, legend, or panel; its text and members must
    #: stay inside it.
    frame: BBox | None = None
    #: ``data-ph-label`` if set, else derived from text (for SVG, the directly
    #: owned text).
    label: str | None = None
    #: Text inside the object in document order (for SVG, nested objects
    #: included).
    texts: list[str] = field(default_factory=list)
    #: Nearest enclosing object with a role and an id.
    parent: str | None = None
    #: ``data-ph-source``: the paper section the object comes from.
    source: str | None = None
    #: ``data-ph-from`` and ``data-ph-to``: the objects an edge connects.
    edge_from: str | None = None
    edge_to: str | None = None
    #: Start and end of an edge in canvas coordinates, from the source even
    #: when geometry is exact.
    endpoints: tuple[tuple[float, float], tuple[float, float]] | None = None
    #: Presentation attributes compared by diffs (``svg.KEPT_ATTRS``).
    attrs: dict[str, str] = field(default_factory=dict)
    #: Smallest font size of text inside the object, in canvas units.
    min_font_size: float | None = None
    #: Measured content overflow (HTML panels); ``None`` when unknown.
    overflow: bool | None = None
    #: Element index (``data-ph-idx``); not stored in ``scene.json``.
    element_index: int = -1

    def to_dict(self) -> dict[str, Any]:
        """Compact JSON form for ``scene.json`` and ``inspect_objects``.

        Empty fields are left out, ``texts`` keeps its first 8 entries, and
        boxes and endpoints are rounded to 0.1 canvas units.
        """
        data: dict[str, Any] = {"id": self.id, "role": self.role, "tag": self.tag}
        if self.label:
            data["label"] = self.label
        if self.texts:
            data["texts"] = self.texts[:8]
        if self.bbox:
            data["bbox"] = self.bbox.to_list()
        if self.frame:
            data["frame"] = self.frame.to_list()
        for key in ("parent", "source", "edge_from", "edge_to", "overflow"):
            if (value := getattr(self, key)) is not None:
                data[key] = value
        if self.endpoints:
            data["endpoints"] = [
                [round(v, 1) for v in point] for point in self.endpoints
            ]
        if self.min_font_size:
            data["min_font_size"] = round(self.min_font_size, 2)
        if self.attrs:
            data["attrs"] = self.attrs
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SceneObject:
        """Read back an object written by :meth:`to_dict`; ``element_index`` is lost."""
        endpoints = data.get("endpoints")
        return cls(
            id=data["id"],
            role=data["role"],
            tag=data.get("tag", ""),
            bbox=BBox.from_list(data["bbox"]) if data.get("bbox") else None,
            frame=BBox.from_list(data["frame"]) if data.get("frame") else None,
            label=data.get("label"),
            texts=list(data.get("texts", [])),
            parent=data.get("parent"),
            source=data.get("source"),
            edge_from=data.get("edge_from"),
            edge_to=data.get("edge_to"),
            endpoints=(tuple(endpoints[0]), tuple(endpoints[1])) if endpoints else None,
            attrs=dict(data.get("attrs", {})),
            min_font_size=data.get("min_font_size"),
            overflow=data.get("overflow"),
        )


@dataclass
class Scene:
    """All objects and text of one artifact, in canvas coordinates."""

    #: ``svg`` or ``html``.
    kind: str
    #: Canvas size: viewBox units for SVG, CSS px for HTML.
    width: float
    height: float
    objects: dict[str, SceneObject] = field(default_factory=dict)
    texts: list[TextRun] = field(default_factory=list)
    #: IDs used by more than one element; the first one defines the object.
    duplicate_ids: list[str] = field(default_factory=list)
    #: Elements carrying ``data-ph-role`` without an ``id``.
    unnamed_semantic: list[str] = field(default_factory=list)
    #: Referenced external files (``<image href>``, ``<img src>``).
    assets: list[str] = field(default_factory=list)
    #: ``exact`` (measured by a browser), ``approx`` (estimated from the
    #: source), or ``none`` (structure only).
    geometry: str = "approx"
    #: Problems met while building the scene, such as an unknown canvas size.
    warnings: list[str] = field(default_factory=list)

    @property
    def canvas(self) -> BBox:
        """The canvas; scene coordinates start at its top-left corner."""
        return BBox(0.0, 0.0, self.width, self.height)

    def semantic(self) -> list[SceneObject]:
        """Objects with a layout role (excludes plain ``element`` objects)."""
        return [obj for obj in self.objects.values() if obj.role != "element"]

    def by_role(self, role: str) -> list[SceneObject]:
        return [obj for obj in self.objects.values() if obj.role == role]

    def ancestors(self, object_id: str) -> list[str]:
        """Return semantic ancestor IDs, nearest first."""
        chain: list[str] = []
        current = self.objects.get(object_id)
        while current is not None and current.parent and current.parent not in chain:
            chain.append(current.parent)
            current = self.objects.get(current.parent)
        return chain

    def summary(self) -> dict[str, Any]:
        """Kind, canvas size, geometry source, object counts by role, run count.

        :meth:`to_dict` starts from these fields and replaces the counts with
        the full object list.
        """
        roles = Counter(obj.role for obj in self.objects.values())
        return {
            "kind": self.kind,
            "canvas": [round(self.width, 1), round(self.height, 1)],
            "geometry": self.geometry,
            "objects": dict(roles),
            "text_runs": len(self.texts),
        }

    def to_dict(self) -> dict[str, Any]:
        """Full JSON form, stored as a revision's ``scene.json``."""
        return {
            **self.summary(),
            "objects": [obj.to_dict() for obj in self.objects.values()],
            "texts": [run.to_dict() for run in self.texts],
            "duplicate_ids": self.duplicate_ids,
            "unnamed_semantic": self.unnamed_semantic,
            "assets": self.assets,
            "warnings": self.warnings,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Scene:
        """Read back a scene written by :meth:`to_dict`; element indices are lost."""
        canvas = data.get("canvas", [0, 0])
        objects = [SceneObject.from_dict(item) for item in data.get("objects", [])]
        texts = [
            TextRun(
                text=item["text"],
                bbox=BBox.from_list(item["bbox"]) if item.get("bbox") else None,
                font_size=item.get("font_size"),
                owner=item.get("owner"),
            )
            for item in data.get("texts", [])
        ]
        return cls(
            kind=data.get("kind", "svg"),
            width=float(canvas[0]),
            height=float(canvas[1]),
            objects={obj.id: obj for obj in objects},
            texts=texts,
            duplicate_ids=list(data.get("duplicate_ids", [])),
            unnamed_semantic=list(data.get("unnamed_semantic", [])),
            assets=list(data.get("assets", [])),
            geometry=data.get("geometry", "approx"),
            warnings=list(data.get("warnings", [])),
        )
