"""Planar geometry for scene measurement: boxes and SVG affine transforms."""

from __future__ import annotations

import math
import re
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
    def from_points(cls, points: Iterable[tuple[float, float]]) -> BBox | None:
        """Return the box enclosing ``points``, or ``None`` when empty."""
        xs, ys = [], []
        for x, y in points:
            xs.append(x)
            ys.append(y)
        if not xs:
            return None
        return cls(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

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


@dataclass(frozen=True)
class Affine:
    """SVG matrix ``(a b c d e f)`` mapping ``(x, y)`` to ``(a x + c y + e, b x + d y + f)``."""

    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    def __matmul__(self, other: Affine) -> Affine:
        """Compose so that ``other`` applies first, then ``self``."""
        return Affine(
            a=self.a * other.a + self.c * other.b,
            b=self.b * other.a + self.d * other.b,
            c=self.a * other.c + self.c * other.d,
            d=self.b * other.c + self.d * other.d,
            e=self.a * other.e + self.c * other.f + self.e,
            f=self.b * other.e + self.d * other.f + self.f,
        )

    def apply(self, x: float, y: float) -> tuple[float, float]:
        """Transform one point."""
        return (self.a * x + self.c * y + self.e, self.b * x + self.d * y + self.f)

    def apply_box(self, box: BBox) -> BBox:
        """Transform a box's corners and return their enclosing box.

        Under rotation or skew the result is larger than the transformed shape.
        """
        corners = [
            self.apply(box.x, box.y),
            self.apply(box.x2, box.y),
            self.apply(box.x, box.y2),
            self.apply(box.x2, box.y2),
        ]
        result = BBox.from_points(corners)
        assert result is not None
        return result

    @property
    def scale_factor(self) -> float:
        """Geometric mean of the axis scales, used to scale font sizes.

        A degenerate matrix (zero determinant) gives 1.
        """
        return math.sqrt(abs(self.a * self.d - self.b * self.c)) or 1.0


_TRANSFORM = re.compile(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)")
_NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


def parse_transform(text: str | None) -> Affine:
    """Parse an SVG ``transform`` attribute. Unknown parts are ignored.

    Functions compose left to right, so the rightmost one applies to points
    first, as SVG specifies.
    """
    result = Affine()
    if not text:
        return result
    for name, raw in _TRANSFORM.findall(text):
        values = [float(v) for v in _NUMBER.findall(raw)]
        result = result @ _transform_matrix(name, values)
    return result


def _transform_matrix(name: str, v: list[float]) -> Affine:
    """Matrix of one transform function.

    Optional arguments take their SVG defaults; a function missing its required
    arguments, or an unknown one, is the identity.
    """
    if name == "matrix" and len(v) == 6:
        return Affine(*v)
    if name == "translate" and v:
        return Affine(e=v[0], f=v[1] if len(v) > 1 else 0.0)
    if name == "scale" and v:
        return Affine(a=v[0], d=v[1] if len(v) > 1 else v[0])
    if name == "rotate" and v:
        angle = math.radians(v[0])
        rotation = Affine(
            a=math.cos(angle), b=math.sin(angle), c=-math.sin(angle), d=math.cos(angle)
        )
        if len(v) == 3:
            cx, cy = v[1], v[2]
            return Affine(e=cx, f=cy) @ rotation @ Affine(e=-cx, f=-cy)
        return rotation
    if name == "skewX" and v:
        return Affine(c=math.tan(math.radians(v[0])))
    if name == "skewY" and v:
        return Affine(b=math.tan(math.radians(v[0])))
    return Affine()
