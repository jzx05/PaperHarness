"""The layout: the blueprint as a scene graph, the target the SVG reproduces.

The agent reads the chosen blueprint (``blueprint/blueprint.png``) and its OCR
lines and writes ``layout.json``: a box for every spec component and group,
the route of every relation, free-standing labels, and the illustrations to
crop from the blueprint. Coordinates are blueprint pixels, ``[x, y, w, h]``
with the origin at the top-left corner and y growing downward, so the agent
can read them straight off the image and the OCR boxes.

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

#: ``[x, y, w, h]`` in blueprint pixels.
Box = Annotated[list[float], Field(min_length=4, max_length=4)]
#: ``[x, y]`` in blueprint pixels.
Point = Annotated[list[float], Field(min_length=2, max_length=2)]


class LayoutNode(Strict):
    """Where one spec component sits in the blueprint, and how it is drawn."""

    id: str = Field(description="The spec component's id.")
    box: Box = Field(description="The component's frame, tight around its outline.")
    shape: Literal["rect", "rounded", "ellipse", "circle", "diamond", "none"] = Field(
        "rounded", description="Frame shape; 'none' for a component without a frame."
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
    shape: Literal["rect", "rounded", "none"] = "rounded"
    title_box: Box | None = Field(None, description="Where the group's title is drawn.")
    title: str | None = Field(
        None, description="Visible title; default the spec label."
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
    label_box: Box | None = Field(None, description="Where the relation's label sits.")


class LayoutLabel(Strict):
    """Free-standing text of the blueprint: a panel title, an annotation."""

    id: str = Field(pattern=r"^label-[a-z0-9][a-z0-9-]*$")
    text: str = Field(min_length=1)
    box: Box


class LayoutIllustration(Strict):
    """A picture cropped from the blueprint and embedded as is."""

    id: str = Field(pattern=r"^illus-[a-z0-9][a-z0-9-]*$")
    box: Box = Field(description="The crop; it must hold no text.")
    inside: str | None = Field(
        None, description="Id of the node or group it belongs to, so it moves with it."
    )


class Layout(Strict):
    nodes: list[LayoutNode] = Field(min_length=1)
    groups: list[LayoutGroup] = Field(default_factory=list)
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

    components = {c.id for c in spec.components}
    groups = {g.id for g in spec.groups}
    seen: dict[str, int] = {}
    for node in layout.nodes:
        seen[node.id] = seen.get(node.id, 0) + 1
        check_box(node.id, node.box)
        if node.id not in components:
            problems.append(f"{node.id} is not a spec component")
    for component in sorted(components):
        if component not in seen:
            problems.append(f"{component} has no node; every spec component needs one")
    problems += [f"{key} appears {n} times" for key, n in seen.items() if n > 1]
    listed = [group.id for group in layout.groups]
    for group in layout.groups:
        check_box(group.id, group.box)
        if group.title_box is not None:
            check_box(f"{group.id} title_box", group.title_box)
        if group.id not in groups:
            problems.append(f"{group.id} is not a spec group")
    for group in sorted(groups - set(listed)):
        problems.append(f"{group} has no entry in groups; every spec group needs one")
    wanted = sorted((r.source, r.target) for r in spec.relations)
    drawn = sorted((e.source, e.target) for e in layout.edges)
    for pair in wanted:
        if pair in drawn:
            drawn.remove(pair)
        else:
            problems.append(f"the relation {pair[0]} -> {pair[1]} has no edge")
    for source, target in drawn:
        problems.append(f"the edge {source} -> {target} is not a spec relation")
    for edge in layout.edges:
        where = f"edge {edge.source} -> {edge.target}"
        for point in edge.points:
            if not (-2 <= point[0] <= width + 2 and -2 <= point[1] <= height + 2):
                problems.append(f"{where}: the point {point} leaves the blueprint")
        if edge.label_box is not None:
            check_box(f"{where} label_box", edge.label_box)
    ids = [*components, *groups]
    for label in layout.labels:
        check_box(label.id, label.box)
    for illustration in layout.illustrations:
        check_box(illustration.id, illustration.box)
        if illustration.inside is not None and illustration.inside not in ids:
            problems.append(
                f"{illustration.id}: inside={illustration.inside!r} is no spec component or group"
            )
    names = [i.id for i in layout.illustrations] + [lab.id for lab in layout.labels]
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
    """Where each node and group should sit on the canvas, from the frozen layout."""
    found = {node.id: scale.box(node.box) for node in layout.nodes}
    found.update({group.id: scale.box(group.box) for group in layout.groups})
    return found
