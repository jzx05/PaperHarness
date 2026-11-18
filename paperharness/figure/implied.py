"""Relations the blueprint shows without an arrow, and whether the drawing shows them.

A blueprint often says "A feeds B" without an arrow: B sits inside the panel
A names, an inset opens a module up, two cards stand side by side in reading
order, or a callout joins them. The layout lists such relations as
``implied``, and :func:`implied_problem` checks the claim on the geometry, in
the layout before it is frozen and on the rendered figure by the gate, so an
arrow cannot be skipped by just calling it implied.
"""

from __future__ import annotations

from collections.abc import Mapping

from paperharness.canvas.geometry import BBox

#: Largest gap between two frames that sit "side by side", as a share of the
#: canvas width.
ADJACENT_GAP = 0.02


def implied_problem(
    by: str,
    source: str,
    target: str,
    *,
    boxes: Mapping[str, BBox],
    parents: Mapping[str, str],
    zooms: Mapping[str, str],
    callouts: set[frozenset[str]],
    width: float,
    direction: str,
) -> str | None:
    """Why the relation ``source -> target`` is not shown ``by`` that way, or ``None``.

    Args:
        boxes: Frames by object id.
        parents: Object id -> id of the group that holds it.
        zooms: Inset group id -> id of the module it opens up.
        callouts: Pairs of ids an extra edge (a callout) joins.
        width: Canvas width, in the units of ``boxes``.
        direction: The spec's reading direction.
    """
    pair = f"{source} -> {target}"
    if by == "group":
        if _within(target, source, parents) or _within(source, target, parents):
            return None
        return f"{pair}: neither end is a group holding the other"
    if by == "inset":
        for inset, module in zooms.items():
            if {source, target} == {inset, module}:
                return None
            for end, other in ((source, target), (target, source)):
                if end == module and _within(other, inset, parents):
                    return None
        return f"{pair}: not a zoom-in inset and the module it opens up"
    if by == "callout":
        if frozenset((source, target)) in callouts:
            return None
        return f"{pair}: no extra edge (callout) joins them"
    first, second = boxes.get(source), boxes.get(target)
    if first is None or second is None:
        return f"{pair}: an end has no frame"
    gap = _gap(first, second)
    if gap > ADJACENT_GAP * width:
        return f"{pair}: the frames are {gap:.0f} apart, not side by side"
    if not _in_order(first, second, direction):
        return f"{pair}: {target} does not follow {source} in the reading direction"
    return None


def _within(item: str, group: str, parents: Mapping[str, str]) -> bool:
    """Whether ``group`` holds ``item``, directly or through nested groups."""
    seen = set()
    while item in parents and item not in seen:
        seen.add(item)
        item = parents[item]
        if item == group:
            return True
    return False


def _gap(a: BBox, b: BBox) -> float:
    """Distance between two boxes; 0 when they touch or overlap."""
    dx = max(0.0, max(a.x, b.x) - min(a.x2, b.x2))
    dy = max(0.0, max(a.y, b.y) - min(a.y2, b.y2))
    return (dx * dx + dy * dy) ** 0.5


def _in_order(first: BBox, second: BBox, direction: str) -> bool:
    """Whether ``second`` comes after ``first`` when reading in ``direction``."""
    return {
        "left-to-right": second.cx >= first.cx,
        "right-to-left": second.cx <= first.cx,
        "top-to-bottom": second.cy >= first.cy,
        "bottom-to-top": second.cy <= first.cy,
    }.get(direction, True)
