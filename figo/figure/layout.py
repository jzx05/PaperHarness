"""The layout: the blueprint as a scene graph, the target the SVG reproduces.

The agent reads the chosen blueprint (``blueprint/blueprint.png``) and its OCR
lines and writes ``layout.json``: a box for every spec component and group,
the boxes the blueprint draws beyond the spec (``extras``), the route of
every relation, free-standing labels, the illustrations to crop from the
blueprint, and the parts to draw from its pixels (grids, stacks, cylinders).
Coordinates are blueprint pixels, ``[x, y, w, h]`` with the origin
at the top-left corner and y growing downward, so the agent can read them
straight off the image and the OCR boxes.

The layout also decides the structure the spec leaves open: which group
holds what, and which group zooms into a module (:func:`structure`).

``submit_layout`` validates the file against the spec (:func:`layout_problems`),
freezes it, and compiles the first ``figure.svg`` from it
(:mod:`figo.figure.compile`). Frozen, it is also what the fidelity
warnings compare the figure with (:func:`targets`).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from figo.canvas.geometry import BBox, length_inside
from figo.figure.implied import implied_problem
from figo.figure.parts import PartSpec
from figo.figure.spec import FigureSpec, Strict, load_model
from figo.figure.structure import Structure

#: ``[x, y, w, h]`` in blueprint pixels.
Box = Annotated[list[float], Field(min_length=4, max_length=4)]
#: ``[x, y]`` in blueprint pixels.
Point = Annotated[list[float], Field(min_length=2, max_length=2)]
#: Pixels a route may graze a crop's edge, and the crop's border it may run
#: in, before it counts as crossing the picture.
CROP_MARGIN = 6.0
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
    """An arrow of the blueprint: a spec relation, or with ``extra`` one the
    spec has no relation for."""

    source: str
    target: str
    points: list[Point] = Field(
        min_length=2,
        description="The arrow's route from source to target: its start, every bend, "
        "and its tip, at any angle. The ends are moved onto the frames when compiled.",
    )
    curve: bool = Field(False, description="Draw a smooth curve through the points.")
    head: Literal["filled", "open", "none"] = "filled"
    both: bool = Field(False, description="A head at the start too.")
    block: bool = Field(
        False, description="A broad filled arrow, traced from the blueprint as drawn."
    )
    dashed: bool | None = Field(None, description="Override the measured dashes.")
    extra: bool = Field(False, description="An arrow the spec has no relation for.")
    label_box: Box | None = Field(None, description="Where the relation's label sits.")


class LayoutImplied(Strict):
    """A spec relation the blueprint shows without an arrow."""

    source: str
    target: str
    by: Literal["group", "inset", "adjacent", "callout"] = Field(
        description="How the blueprint shows it: one end is a group holding the other, "
        "a zoom-in inset and its module, two frames side by side in reading order, or "
        "a callout (an extra edge) between them."
    )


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


class LayoutPart(Strict):
    """A part made of flat shapes, measured from the blueprint and drawn as
    vectors (:mod:`figo.figure.parts`): you say what it is and count it; the
    compiler measures the rest."""

    id: str = Field(pattern=r"^part-[a-z0-9][a-z0-9-]*$")
    kind: Literal["grid", "stack", "cylinder"] = Field(
        description="grid: rows and columns of boxes (token rows, matrices, heatmaps, "
        "color bars, legend swatches); stack: layers stacked with an offset; cylinder: "
        "a database."
    )
    box: Box = Field(description="The whole part, its outline included.")
    inside: str | None = Field(
        None,
        description="Id of the node, extra, or group it belongs to, so it moves with it.",
    )
    rows: int | None = Field(
        None, ge=1, description="grid: rows of cells, as you count them."
    )
    cols: int | None = Field(
        None, ge=1, description="grid: columns of cells, as you count them."
    )
    layers: int | None = Field(None, ge=1, description="stack: how many layers.")
    style: Literal["sheets", "slices"] | None = Field(
        None,
        description="stack: sheets (flat layers, each shifted from the one behind) or "
        "slices (a block cut into slices, seen at an angle).",
    )


class Layout(Strict):
    nodes: list[LayoutNode] = Field(min_length=1)
    groups: list[LayoutGroup] = Field(default_factory=list)
    extras: list[LayoutExtra] = Field(default_factory=list)
    edges: list[LayoutEdge] = Field(default_factory=list)
    implied: list[LayoutImplied] = Field(default_factory=list)
    labels: list[LayoutLabel] = Field(default_factory=list)
    illustrations: list[LayoutIllustration] = Field(default_factory=list)
    parts: list[LayoutPart] = Field(default_factory=list)
    font: Literal[
        "serif", "latin-modern", "sans", "dejavu-sans", "carlito", "sans-modern"
    ] = Field(
        "serif",
        description="The face of all text: serif (Termes, Times-like), latin-modern "
        "(Computer Modern), sans (Arimo, Arial-like), dejavu-sans (matplotlib's "
        "default), carlito (Calibri-like), or sans-modern (Inter). The figure task "
        "must keep serif; only a reconstruction chooses another face.",
    )


def load_layout(path: Path) -> Layout:
    """Read and validate a layout file against its schema.

    Raises:
        ValueError: With every problem listed.
    """
    return load_model(path, Layout, missing="; write it first")


def box(values: list[float]) -> BBox:
    return BBox.from_list(values)


def part_spec(part: LayoutPart) -> PartSpec:
    """The layout's part as :func:`~figo.figure.parts.draw_part` takes it."""
    return PartSpec(
        part.id, part.kind, box(part.box), part.rows, part.cols, part.layers, part.style
    )


def shown(layout: Layout) -> list[tuple[str, str]]:
    """The relations the layout shows, by arrows (``extra`` ones aside) and
    then as implied; :meth:`Structure.match` pairs the spec's with them."""
    return [
        *((e.source, e.target) for e in layout.edges if not e.extra),
        *((i.source, i.target) for i in layout.implied),
    ]


def structure(layout: Layout) -> Structure:
    """Which group holds what, and which group zooms into which module."""
    boxes = {
        item.id: box(item.box)
        for item in (*layout.nodes, *layout.extras, *layout.groups)
    }
    zooms = {g.id: g.zooms for g in layout.groups if g.zooms}
    return Structure.of(boxes, (g.id for g in layout.groups), zooms)


def layout_problems(
    layout: Layout, spec: FigureSpec | None, size: tuple[int, int]
) -> list[str]:
    """What keeps a layout from covering the spec on a blueprint of ``size`` pixels.

    Without a spec (``/figo-edit``'s reconstruction) the layout is the blueprint's
    own: its nodes and groups need no spec entry, and every edge is its own arrow.
    """
    width, height = size
    problems = []
    # The figure task's labels are the Roman face (Termes) by definition; only
    # a reconstruction (no spec) chooses the face closest to its original's.
    if spec is not None and layout.font != "serif":
        problems.append(
            f"the figure task sets every label in serif (Termes, the Roman face); "
            f"font is {layout.font!r}, not 'serif'"
        )

    def check_box(where: str, values: list[float]) -> None:
        item = box(values)
        if item.w <= 0 or item.h <= 0:
            problems.append(f"{where}: the box {values} has no area")
        elif item.x < -2 or item.y < -2 or item.x2 > width + 2 or item.y2 > height + 2:
            problems.append(
                f"{where}: the box {values} leaves the {width} x {height} blueprint"
            )

    def check_entries(kind: str, entries: list, wanted: set[str] | None) -> None:
        """One entry per spec id of ``kind``, each with a box on the blueprint."""
        listed = [entry.id for entry in entries]
        for entry in entries:
            check_box(entry.id, entry.box)
            if wanted is None:
                continue
            if entry.id not in wanted:
                problems.append(f"{entry.id} is not a spec {kind}")
        problems.extend(
            f"{missing} has no entry; every spec {kind} needs one"
            for missing in sorted((wanted or set()) - set(listed))
        )

    extras = {extra.id for extra in layout.extras}
    nodes = {node.id for node in layout.nodes}
    check_entries(
        "component", layout.nodes, {c.id for c in spec.components} if spec else None
    )
    check_entries("group", layout.groups, {g.id for g in spec.groups} if spec else None)
    components = {c.id for c in spec.components} if spec else nodes
    groups = {g.id for g in spec.groups} if spec else {g.id for g in layout.groups}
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
    wanted = [(r.source, r.target) for r in spec.relations] if spec else []
    matched = layout_structure.match(wanted, shown(layout))
    problems.extend(
        f"the relation {source} -> {target} has no edge"
        for index, (source, target) in enumerate(wanted)
        if index not in matched
    )
    boxes = {
        item.id: box(item.box)
        for item in (*layout.nodes, *layout.extras, *layout.groups)
    }
    if spec is None and layout.implied:
        problems.append("implied: there is no spec, so there are no relations to imply")
    if spec is not None:
        for entry in layout.implied:
            problem = implied_problem(
                entry.by, entry.source, entry.target, boxes=boxes,
                parents=layout_structure.parent, zooms=layout_structure.zooms,
                callouts={frozenset((e.source, e.target)) for e in layout.edges if e.extra},
                width=width, direction=spec.reading_direction,
            )  # fmt: skip
            if problem:
                problems.append(f"implied {problem}")
    # ``shown`` lists the non-extra edges first; map its indices back to
    # ``layout.edges``, where an extra edge earlier in the list shifts them.
    arrows_of = [i for i, edge in enumerate(layout.edges) if not edge.extra]
    used = {arrows_of[k] for k in matched.values() if k < len(arrows_of)}
    crops = [(item, box(item.box)) for item in layout.illustrations]
    for index, edge in enumerate(layout.edges):
        where = f"edge {edge.source} -> {edge.target}"
        # Extra arrows and arrows to or from an extra are the blueprint's
        # own; any other edge must stand for a relation.
        if (
            spec is not None
            and not edge.extra
            and index not in used
            and not {edge.source, edge.target} & extras
        ):
            problems.append(f"{where} is no spec relation (mark it extra to keep it)")
        # A picture is drawn over by no arrow except its own object's: what
        # the blueprint shows there is the picture, and the arrow would cut it.
        ends = layout_structure.ends(edge.source) | layout_structure.ends(edge.target)
        for crop, item in crops:
            if (
                crop.inside not in ends
                and length_inside(
                    [(p[0], p[1]) for p in edge.points], item.inset(CROP_MARGIN)
                )
                > CROP_MARGIN
            ):
                problems.append(
                    f"{where} crosses the picture {crop.id}; route it around the crop, "
                    "or tighten the crop"
                )
        problems.extend(
            f"{where}: the point {point} leaves the blueprint"
            for point in edge.points
            if not (-2 <= point[0] <= width + 2 and -2 <= point[1] <= height + 2)
        )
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
    for part in layout.parts:
        check_box(part.id, part.box)
        if part.inside is not None and part.inside not in owners:
            problems.append(
                f"{part.id}: inside={part.inside!r} is no node, extra, or group"
            )
        if problem := part_spec(part).problem():
            problems.append(problem)
    names = [
        *(p.id for p in layout.parts),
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
