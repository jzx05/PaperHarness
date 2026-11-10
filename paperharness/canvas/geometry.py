"""Axis-aligned boxes in canvas units, the geometry every check works with."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class BBox:
    """Axis-aligned box in canvas units; ``(x, y)`` is the top-left corner.

    As in SVG, y grows downward.
    """

    x: float
    y: float
    w: float
    h: float

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    @property
    def area(self) -> float:
        return max(self.w, 0.0) * max(self.h, 0.0)

    @classmethod
    def from_list(cls, values: Iterable[float]) -> BBox:
        """Build a box from ``[x, y, w, h]``."""
        x, y, w, h = (float(v) for v in values)
        return cls(x, y, w, h)

    def union(self, other: BBox | None) -> BBox:
        """Return the smallest box containing both boxes."""
        if other is None:
            return self
        x, y = min(self.x, other.x), min(self.y, other.y)
        return BBox(x, y, max(self.x2, other.x2) - x, max(self.y2, other.y2) - y)

    def intersection_area(self, other: BBox) -> float:
        """Return the overlapping area."""
        w = min(self.x2, other.x2) - max(self.x, other.x)
        h = min(self.y2, other.y2) - max(self.y, other.y)
        return w * h if w > 0 and h > 0 else 0.0

    def overlap_ratio(self, other: BBox) -> float:
        """Overlap area divided by the smaller box's area (0 for degenerate boxes)."""
        smaller = min(self.area, other.area)
        return self.intersection_area(other) / smaller if smaller > 0 else 0.0

    def contains(self, other: BBox, tolerance: float = 0.0) -> bool:
        """Whether ``other`` lies inside this box, allowing ``tolerance`` slack."""
        return (
            other.x >= self.x - tolerance
            and other.y >= self.y - tolerance
            and other.x2 <= self.x2 + tolerance
            and other.y2 <= self.y2 + tolerance
        )

    def boundary_offset(self, px: float, py: float) -> float:
        """Signed distance from a point to the box boundary: negative inside, positive outside.

        ``edge_anchors`` uses it to tell a floating arrow end (positive) from
        one buried inside its node (negative).
        """
        dx = max(self.x - px, 0.0, px - self.x2)
        dy = max(self.y - py, 0.0, py - self.y2)
        if dx == 0.0 and dy == 0.0:
            return -min(px - self.x, self.x2 - px, py - self.y, self.y2 - py)
        return math.hypot(dx, dy)

    def to_list(self, digits: int = 1) -> list[float]:
        """Return ``[x, y, w, h]`` rounded to ``digits``."""
        return [
            round(self.x, digits),
            round(self.y, digits),
            round(self.w, digits),
            round(self.h, digits),
        ]
