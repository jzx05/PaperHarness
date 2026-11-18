"""The layout: the blueprint as a scene graph, the target the SVG reproduces.

The agent reads the chosen blueprint (``blueprint/blueprint.png``) and its OCR
lines and writes ``layout.json``: a box for every spec component and group,
the boxes the blueprint draws beyond the spec (``extras``), the route of
every relation, free-standing labels, and the illustrations to crop from the
blueprint. Coordinates are blueprint pixels, ``[x, y, w, h]`` with the origin
at the top-left corner and y growing downward, so the agent can read them
straight off the image and the OCR boxes.

The layout also decides the structure the spec leaves open: which group
holds what, and which group zooms into a module (:func:`structure`).

``submit_layout`` validates the file against the spec (:func:`layout_problems`),
freezes it, and compiles the first ``figure.svg`` from it
(:mod:`paperharness.figure.compile`). Frozen, it is also what the fidelity
warnings compare the figure with (:func:`targets`).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from paperharness.canvas.geometry import BBox
from paperharness.figure.spec import FigureSpec, Strict, load_model
from paperharness.figure.structure import Structure

#: ``[x, y, w, h]`` in blueprint pixels.
Box = Annotated[list[float], Field(min_length=4, max_length=4)]
#: ``[x, y]`` in blueprint pixels.
Point = Annotated[list[float], Field(min_length=2, max_length=2)]
#: How a frame is drawn: ``auto`` fits a regular shape to the blueprint's
#: outline and traces it when none fits; ``traced`` always traces it.
Shape = Literal[
    "auto", "rect", "rounded", "ellipse", "circle", "diamond", "traced", "none"
]


class LayoutNode(Strict):
    """Where one spec component sits in the blueprint, and how it is drawn."""

    id: str = Field(description="The spec component's id.")
    box: Box = Field(description="The component's frame, tight around its outline.")
    shape: Shape = Field(
        "auto", description="Frame shape; 'none' for a component without a frame."
    )
    lines: list[str] = Field(
        default_factory=list,
        description="Visible text, one entry per line as the blueprint breaks it; "
        "empty draws the spec label without its formulas on one line.",
    )


class LayoutGroup(Strict):
    """Where one spec group's frame sits, and its title."""

    id: str
    box: Box
    shape: Shape = "auto"
    title_box: Box | None = Field(None, description="Where the group's title is drawn.")
    title: str | None = Field(
        None, description="Visible title; default the spec label."
    )
    zooms: str | None = Field(
        None,
        description="Id of the node or extra this group is a zoom-in inset of; the "
        "module stays where the main flow draws it.",
    )


class LayoutExtra(Strict):
    """A box the blueprint draws that the spec has no component for (an
    overview of a stage, say), kept as drawn with its text."""

    id: str = Field(pattern=r"^extra-[a-z0-9][a-z0-9-]*$")
    box: Box
    shape: Shape = "auto"
    lines: list[str] = Field(
        default_factory=list,
        description="Visible text, one entry per line; empty reads it off the blueprint.",
    )


class LayoutEdge(Strict):
    """The route of one spec relation."""

    source: str
    target: str
    points: list[Point] = Field(
        min_length=2,
        description="The arrow's route from source to target: its start, every bend, "
        "and its tip. The ends are moved onto the frames when compiled.",
    )
    dashed: bool = False
    curve: bool = Field(False, description="Draw a smooth curve through the points.")
    label_box: Box | None = Field(None, description="Where the relation's label sits.")


class LayoutLabel(Strict):
    """Free-standing text of the blueprint: a panel title, an annotation."""

    id: str = Field(pattern=r"^label-[a-z0-9][a-z0-9-]*$")
    text: str = Field(min_length=1)
    box: Box


class LayoutIllustration(Strict):
    """A picture cropped from the blueprint and embedded as is."""

    id: str = Field(pattern=r"^illus-[a-z0-9][a-z0-9-]*$")
    box: Box = Field(
        description="The crop. Text in it that the spec does not name stays in the "
        "picture; spec labels in it are painted over and written as SVG text."
    )
    inside: str | None = Field(
        None,
        description="Id of the node, extra, or group it belongs to, so it moves with it.",
    )


class Layout(Strict):
    nodes: list[LayoutNode] = Field(min_length=1)
    groups: list[LayoutGroup] = Field(default_factory=list)
    extras: list[LayoutExtra] = Field(default_factory=list)
    edges: list[LayoutEdge] = Field(default_factory=list)
    labels: list[LayoutLabel] = Field(default_factory=list)
    illustrations: list[LayoutIllustration] = Field(default_factory=list)


def load_layout(path: Path) -> Layout:
    """Read and validate a layout file against its schema.

    Raises:
        ValueError: With every problem listed.
    """
    return load_model(path, Layout, missing="; write it first")


def box(values: list[float]) -> BBox:
    return BBox.from_list(values)


def structure(layout: Layout) -> Structure:
    """Which group holds what, and which group zooms into which module."""
    boxes = {
        item.id: box(item.box)
        for item in (*layout.nodes, *layout.extras, *layout.groups)
    }
    zooms = {g.id: g.zooms for g in layout.groups if g.zooms}
    return Structure.of(boxes, (g.id for g in layout.groups), zooms)


def layout_problems(
    layout: Layout, spec: FigureSpec, size: tuple[int, int]
) -> list[str]:
    """What keeps a layout from covering the spec on a blueprint of ``size`` pixels."""
    width, height = size
    problems = []

    def check_box(where: str, values: list[float]) -> None:
        item = box(values)
        if item.w <= 0 or item.h <= 0:
            problems.append(f"{where}: the box {values} has no area")
        elif item.x < -2 or item.y < -2 or item.x2 > width + 2 or item.y2 > height + 2:
            problems.append(
                f"{where}: the box {values} leaves the {width} x {height} blueprint"
            )

    def check_entries(kind: str, entries: list, wanted: set[str]) -> None:
        """One entry per spec id of ``kind``, each with a box on the blueprint."""
        listed = [entry.id for entry in entries]
        for entry in entries:
            check_box(entry.id, entry.box)
            if entry.id not in wanted:
                problems.append(f"{entry.id} is not a spec {kind}")
        problems.extend(
            f"{missing} has no entry; every spec {kind} needs one"
            for missing in sorted(wanted - set(listed))
        )

    components, groups = {c.id for c in spec.components}, {g.id for g in spec.groups}
    extras = {extra.id for extra in layout.extras}
    check_entries("component", layout.nodes, components)
    check_entries("group", layout.groups, groups)
    for extra in layout.extras:
        check_box(extra.id, extra.box)
    for group in layout.groups:
        if group.title_box is not None:
            check_box(f"{group.id} title_box", group.title_box)
    layout_structure = structure(layout)
    for inset, module in layout_structure.zooms.items():
        if module not in components | extras:
            problems.append(f"{inset}: zooms={module!r} is no node or extra")
        elif module in layout_structure.members(inset):
            problems.append(
                f"{inset} zooms into {module} but holds it; the module sits outside its inset"
            )
    wanted = [(r.source, r.target) for r in spec.relations]
    drawn = [(e.source, e.target) for e in layout.edges]
    matched = layout_structure.match(wanted, drawn)
    problems.extend(
        f"the relation {source} -> {target} has no edge"
        for index, (source, target) in enumerate(wanted)
        if index not in matched
    )
    used = set(matched.values())
    for index, edge in enumerate(layout.edges):
        where = f"edge {edge.source} -> {edge.target}"
        # Arrows to or from an extra are the blueprint's own; any other edge
        # must stand for a relation.
        if index not in used and not {edge.source, edge.target} & extras:
            problems.append(f"{where} is no spec relation")
        for point in edge.points:
            if not (-2 <= point[0] <= width + 2 and -2 <= point[1] <= height + 2):
                problems.append(f"{where}: the point {point} leaves the blueprint")
        if edge.label_box is not None:
            check_box(f"{where} label_box", edge.label_box)
    owners = components | groups | extras
    for label in layout.labels:
        check_box(label.id, label.box)
    for illustration in layout.illustrations:
        check_box(illustration.id, illustration.box)
        if illustration.inside is not None and illustration.inside not in owners:
            problems.append(
                f"{illustration.id}: inside={illustration.inside!r} is no node, extra, or group"
            )
    names = [
        *(i.id for i in layout.illustrations),
        *(lab.id for lab in layout.labels),
        *(extra.id for extra in layout.extras),
        *(node.id for node in layout.nodes),
    ]
    problems += [
        f"{name} is used twice" for name in sorted(set(names)) if names.count(name) > 1
    ]
    return problems


@dataclass(frozen=True)
class Scale:
    """Blueprint pixels to canvas units, per axis.

    The axes scale separately: a blueprint whose aspect ratio is a little off
    the spec's (a Gemini ratio tier, say) is stretched to the canvas rather
    than letterboxed, so the layout fills the canvas the way it filled the image.
    """

    x: float
    y: float

    @classmethod
    def of(cls, size: tuple[int, int], canvas: tuple[float, float]) -> Scale:
        return cls(canvas[0] / size[0], canvas[1] / size[1])

    def box(self, values: list[float] | BBox) -> BBox:
        item = values if isinstance(values, BBox) else box(values)
        return BBox(item.x * self.x, item.y * self.y, item.w * self.x, item.h * self.y)

    def point(self, values: list[float] | tuple[float, float]) -> tuple[float, float]:
        return (values[0] * self.x, values[1] * self.y)

    @property
    def mean(self) -> float:
        """Scale of lengths that have no direction: font sizes, stroke widths, radii."""
        return (self.x + self.y) / 2


def targets(layout: Layout, scale: Scale) -> dict[str, BBox]:
    """Where each node, extra, and group should sit on the canvas, from the frozen layout."""
    return {
        item.id: scale.box(item.box)
        for item in (*layout.nodes, *layout.extras, *layout.groups)
    }
