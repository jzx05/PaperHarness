"""Deterministic checks over a measured scene, grouped into the gate's classes.

Checks are the environment's own judgement, independent of any model. Every
scene they read was measured by the browser, so geometric findings are exact.
Each check belongs to one class of the hard gate (``docs/design.md`` §8) and
yields findings with a severity:

* ``error``: the figure is not done (dangling edge, text outside its box,
  overlapping nodes, content off the canvas). Errors fail the gate.
* ``warning``: likely a problem worth a look.
* ``info``: context for the agent.

Register a check with :func:`register_check`; the figure task lists the ones it
runs. Checks that need the frozen spec read it from :attr:`CheckContext.spec`.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from paperharness.canvas.geometry import BBox
from paperharness.canvas.scene import SEMANTIC_ROLES, Scene, SceneObject

Severity = Literal["error", "warning", "info"]
#: Sort rank of severities: errors first.
_ORDER = {"error": 0, "warning": 1, "info": 2}
#: Classes of the hard gate, in report order.
GATE_CLASSES = ("coverage", "layout", "legibility", "size", "assets", "export")
#: Printed width of a full-width figure in a two-column paper: 17.5 cm in points.
FULL_WIDTH_PT = 17.5 / 2.54 * 72


@dataclass(frozen=True)
class Finding:
    """One problem or observation about the scene."""

    check: str
    severity: Severity
    message: str
    #: IDs of the objects the finding concerns.
    ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "check": self.check,
            "severity": self.severity,
            "message": self.message,
        }
        if self.ids:
            data["ids"] = list(self.ids)
        return data


@dataclass
class CheckContext:
    """Task options that parameterize checks."""

    #: Width of the figure in print, in points; converts canvas font sizes to pt.
    print_width_pt: float = FULL_WIDTH_PT
    #: Smallest acceptable printed font size, in points.
    min_font_pt: float = 6.0
    #: Allowed slack in canvas units for containment and anchoring.
    tolerance: float = 2.0
    #: Overlap, as a fraction of the smaller box's area, above which two nodes
    #: count as overlapping.
    overlap_ratio: float = 0.02
    #: Fraction of the canvas width and of its height the content must span.
    #: 0.90 is ResearchStudio-Reel's FULL threshold for how much of a panel
    #: its content must fill.
    min_fill: float = 0.90
    #: Directory that relative asset references resolve against.
    base_dir: Path | None = None
    #: The frozen figure spec (``paperharness.figure.spec.FigureSpec``), read by
    #: the coverage and size checks; ``None`` before a spec exists.
    spec: Any = None


@dataclass
class CheckReport:
    """All findings of one check run."""

    findings: list[Finding] = field(default_factory=list)
    #: Names of the checks that ran, in order.
    checks: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(f.severity == "error" for f in self.findings)

    def counts(self) -> dict[str, int]:
        counter = Counter(f.severity for f in self.findings)
        return {
            severity: counter.get(severity, 0)
            for severity in ("error", "warning", "info")
        }

    def classes(self) -> dict[str, dict[str, Any]]:
        """Errors and warnings per gate class of the checks that ran."""
        ran = {gate_class(name) for name in self.checks}
        summary = {
            name: {"passed": True, "errors": 0, "warnings": 0}
            for name in GATE_CLASSES
            if name in ran
        }
        for finding in self.findings:
            entry = summary.setdefault(
                gate_class(finding.check), {"passed": True, "errors": 0, "warnings": 0}
            )
            if finding.severity == "error":
                entry["errors"] += 1
                entry["passed"] = False
            elif finding.severity == "warning":
                entry["warnings"] += 1
        return summary

    def to_dict(self, *, limit: int | None = None) -> dict[str, Any]:
        """Serialize with findings sorted by severity, errors first.

        Args:
            limit: Maximum findings to list; the rest are counted in
                ``omitted_findings``. Counts always cover every finding.
        """
        findings = sorted(self.findings, key=lambda f: _ORDER[f.severity])
        shown = findings if limit is None else findings[:limit]
        data: dict[str, Any] = {
            "passed": self.passed,
            "counts": self.counts(),
            "classes": self.classes(),
            "checks": self.checks,
            "findings": [f.to_dict() for f in shown],
        }
        if limit is not None and len(findings) > limit:
            data["omitted_findings"] = len(findings) - limit
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CheckReport:
        return cls(
            findings=[
                Finding(
                    check=item["check"],
                    severity=item["severity"],
                    message=item["message"],
                    ids=tuple(item.get("ids", ())),
                )
                for item in data.get("findings", [])
            ],
            checks=list(data.get("checks", [])),
        )


#: A check reads the scene and the task options and yields findings. It must not
#: modify the scene, which is stored after the checks run.
Check = Callable[[Scene, CheckContext], Iterable[Finding]]
#: Registered checks by name, with the gate class each belongs to.
CHECKS: dict[str, tuple[str, Check]] = {}

#: Scene checks every figure capture runs, in report order.
FIGURE_CHECKS = (
    "canvas_defined", "duplicate_ids", "semantic_ids", "unknown_roles",
    "annotation_coverage", "edge_references", "edge_anchors", "node_overlap",
    "text_overflow", "text_collision", "group_containment", "canvas_bounds",
    "canvas_fill", "min_font_size", "missing_assets",
)  # fmt: skip


def register_check(name: str, gate: str) -> Callable[[Check], Check]:
    """Register a check under ``name`` in gate class ``gate``."""
    if gate not in GATE_CLASSES:
        raise ValueError(f"unknown gate class {gate!r}")

    def decorate(check: Check) -> Check:
        if name in CHECKS:
            raise ValueError(f"check already registered: {name}")
        CHECKS[name] = (gate, check)
        return check

    return decorate


def gate_class(check: str) -> str:
    """Gate class of a check; findings that come from no registered check
    (the export and measurement steps) carry their class as the check name."""
    return CHECKS[check][0] if check in CHECKS else check


def run_checks(
    scene: Scene, names: Sequence[str], context: CheckContext
) -> CheckReport:
    """Run the named checks and collect their findings."""
    report = CheckReport(checks=list(names))
    for name in names:
        report.findings.extend(CHECKS[name][1](scene, context))
    return report


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------


@register_check("canvas_defined", "layout")
def _canvas_defined(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.width <= 0 or scene.height <= 0:
        yield Finding("canvas_defined", "error", "Canvas size is unknown; set viewBox.")


@register_check("duplicate_ids", "layout")
def _duplicate_ids(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.duplicate_ids:
        yield Finding(
            "duplicate_ids", "error", "IDs must be unique.", tuple(scene.duplicate_ids)
        )


@register_check("semantic_ids", "layout")
def _semantic_ids(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.unnamed_semantic:
        sample = ", ".join(scene.unnamed_semantic[:5])
        yield Finding(
            "semantic_ids", "error", f"Elements with data-ph-role need an id: {sample}"
        )


@register_check("unknown_roles", "layout")
def _unknown_roles(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    unknown = [
        o.id
        for o in scene.objects.values()
        if o.role != "element" and o.role not in SEMANTIC_ROLES
    ]
    if unknown:
        roles = ", ".join(SEMANTIC_ROLES)
        yield Finding(
            "unknown_roles",
            "warning",
            f"Unknown data-ph-role values; use one of: {roles}.",
            tuple(unknown),
        )


@register_check("annotation_coverage", "layout")
def _annotation_coverage(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if not scene.semantic():
        yield Finding(
            "annotation_coverage",
            "warning",
            "No data-ph-role annotations found; structural checks and diffs are limited.",
        )


@register_check("edge_references", "layout")
def _edge_references(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    for edge in scene.by_role("edge"):
        for side, target in (
            ("data-ph-from", edge.edge_from),
            ("data-ph-to", edge.edge_to),
        ):
            if not target:
                yield Finding(
                    "edge_references", "error", f"Edge lacks {side}.", (edge.id,)
                )
            elif target not in scene.objects:
                yield Finding(
                    "edge_references",
                    "error",
                    f"Edge {side}={target!r} names no object.",
                    (edge.id,),
                )


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------


def _shape(obj: SceneObject) -> BBox | None:
    """The object's frame shape when it has one, else its measured box."""
    return obj.frame or obj.bbox


@register_check("node_overlap", "layout")
def _node_overlap(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    boxes = [o for o in scene.by_role("node") if _shape(o)]
    for i, first in enumerate(boxes):
        first_ancestors = set(scene.ancestors(first.id))
        for second in boxes[i + 1 :]:
            # Nesting is not overlap: skip pairs where one is an ancestor of the other.
            if second.id in first_ancestors or first.id in scene.ancestors(second.id):
                continue
            box_a, box_b = _shape(first), _shape(second)
            assert box_a is not None and box_b is not None
            ratio = box_a.overlap_ratio(box_b)
            if ratio > context.overlap_ratio:
                yield Finding(
                    "node_overlap",
                    "error",
                    f"{first.id} and {second.id} overlap ({ratio:.0%} of the smaller one).",
                    (first.id, second.id),
                )


@register_check("text_overflow", "layout")
def _text_overflow(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    for run in scene.texts:
        # Only text owned by a framed node or legend has a box to stay in; the
        # owner is the nearest ancestor with a role and an id.
        owner = scene.objects.get(run.owner) if run.owner else None
        if (
            owner is None
            or owner.role not in ("node", "legend")
            or not owner.frame
            or not run.bbox
        ):
            continue
        if not owner.frame.contains(run.bbox, context.tolerance):
            yield Finding(
                "text_overflow",
                "error",
                f"Text {run.text[:40]!r} extends outside its {owner.role} frame "
                f"by {_overhang(owner.frame, run.bbox):.0f} units.",
                (owner.id,),
            )


def _overhang(outer: BBox, inner: BBox) -> float:
    """How far ``inner`` sticks out of ``outer`` at its worst side."""
    return max(
        outer.x - inner.x,
        inner.x2 - outer.x2,
        outer.y - inner.y,
        inner.y2 - outer.y2,
        0.0,
    )


@register_check("text_collision", "layout")
def _text_collision(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    runs = [run for run in scene.texts if run.bbox]
    for i, first in enumerate(runs):
        for second in runs[i + 1 :]:
            assert first.bbox is not None and second.bbox is not None
            # Texts collide when they share more than 15% of the smaller box.
            if first.bbox.overlap_ratio(second.bbox) > 0.15:
                ids = tuple(sorted({o for o in (first.owner, second.owner) if o}))
                yield Finding(
                    "text_collision",
                    "error",
                    f"Texts {first.text[:25]!r} and {second.text[:25]!r} overlap.",
                    ids,
                )


@register_check("edge_anchors", "layout")
def _edge_anchors(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    # Allowed gap: twice the containment slack, or 0.6% of the canvas's longer
    # side when that is larger, so the slack grows with the canvas.
    tolerance = max(context.tolerance * 2, 0.006 * max(scene.width, scene.height))
    for edge in scene.by_role("edge"):
        source, target = (
            scene.objects.get(edge.edge_from or ""),
            scene.objects.get(edge.edge_to or ""),
        )
        if edge.endpoints is None or source is None or target is None:
            continue
        box_s, box_t = _shape(source), _shape(target)
        if box_s is None or box_t is None:
            continue
        # Offsets are signed distances to each node's shape: positive outside
        # (a gap), negative inside.
        start, end = edge.endpoints
        forward = (box_s.boundary_offset(*start), box_t.boundary_offset(*end))
        backward = (box_t.boundary_offset(*start), box_s.boundary_offset(*end))
        # If the path fits the reversed pairing better by more than the
        # tolerance, it was drawn from target to source: warn about the
        # arrowhead and judge the anchors on the reversed pairing, so the
        # reversal is not also reported as two gaps.
        if max(map(abs, backward)) + tolerance < max(map(abs, forward)):
            yield Finding(
                "edge_anchors",
                "warning",
                f"{edge.id} runs from target to source; its arrowhead may point the wrong way.",
                (edge.id,),
            )
            forward = backward
        for label, offset, node in (
            ("start", forward[0], edge.edge_from),
            ("end", forward[1], edge.edge_to),
        ):
            if offset > tolerance:
                yield Finding(
                    "edge_anchors",
                    "error",
                    f"{edge.id} {label}s {offset:.0f} units away from {node}.",
                    (edge.id,),
                )
            elif offset < -tolerance:
                yield Finding(
                    "edge_anchors",
                    "warning",
                    f"{edge.id} {label}s {-offset:.0f} units inside {node}; the arrowhead may be hidden.",
                    (edge.id,),
                )


@register_check("group_containment", "layout")
def _group_containment(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    for obj in scene.objects.values():
        # ``parent`` is the nearest annotated ancestor, so only direct members
        # of a framed group are checked against it.
        if obj.role not in ("node", "label") or not obj.parent:
            continue
        group = scene.objects.get(obj.parent)
        shape = _shape(obj)
        if group is None or group.role != "group" or not group.frame or shape is None:
            continue
        if not group.frame.contains(shape, context.tolerance):
            yield Finding(
                "group_containment",
                "error",
                f"{obj.id} sticks out of group {group.id} by "
                f"{_overhang(group.frame, shape):.0f} units.",
                (obj.id, group.id),
            )


@register_check("canvas_bounds", "layout")
def _canvas_bounds(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.width <= 0 or scene.height <= 0:
        return
    canvas = scene.canvas
    outside = [
        obj.id
        for obj in scene.semantic()
        if obj.bbox is not None and not canvas.contains(obj.bbox, context.tolerance)
    ]
    if outside:
        yield Finding(
            "canvas_bounds",
            "error",
            "Objects extend beyond the canvas.",
            tuple(outside),
        )
    # Text runs are checked on their own too, which covers text outside any
    # annotated object.
    clipped = [
        run.text[:30]
        for run in scene.texts
        if run.bbox and not canvas.contains(run.bbox, context.tolerance)
    ]
    if clipped:
        yield Finding(
            "canvas_bounds", "error", f"Text extends beyond the canvas: {clipped[:5]}"
        )


@register_check("canvas_fill", "layout")
def _canvas_fill(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    boxes = [obj.bbox for obj in scene.semantic() if obj.bbox is not None]
    if not boxes or scene.width <= 0 or scene.height <= 0:
        return
    content = boxes[0]
    for box in boxes[1:]:
        content = content.union(box)
    # Only annotated objects count as content, so a full-canvas background
    # rectangle cannot fill the canvas on the figure's behalf.
    width, height = content.w / scene.width, content.h / scene.height
    if min(width, height) < context.min_fill:
        yield Finding(
            "canvas_fill",
            "error",
            f"Content spans {width:.0%} of the canvas width and {height:.0%} of its "
            f"height; both must reach {context.min_fill:.0%}. Spread the layout or "
            "enlarge objects along the short side.",
        )


# ---------------------------------------------------------------------------
# Legibility and assets
# ---------------------------------------------------------------------------


@register_check("min_font_size", "legibility")
def _min_font_size(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.width <= 0:
        return
    # Font sizes are in canvas units; printing the canvas ``print_width_pt``
    # wide converts them to points.
    points_per_unit = context.print_width_pt / scene.width
    small = [
        run
        for run in scene.texts
        if run.font_size and run.font_size * points_per_unit < context.min_font_pt
    ]
    if small:
        smallest = min(run.font_size for run in small if run.font_size)
        sample = ", ".join(repr(run.text[:20]) for run in small[:5])
        yield Finding(
            "min_font_size",
            "error",
            f"{len(small)} text(s) print below {context.min_font_pt:.0f} pt at "
            f"{context.print_width_pt / 72 * 2.54:.1f} cm wide; the smallest prints at "
            f"{smallest * points_per_unit:.1f} pt ({smallest:.1f} canvas units). "
            f"Examples: {sample}. The minimum is "
            f"{context.min_font_pt / points_per_unit:.1f} canvas units.",
            tuple(sorted({run.owner for run in small if run.owner})),
        )


@register_check("missing_assets", "assets")
def _missing_assets(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if context.base_dir is None:
        return
    # Data URIs, remote URLs, and same-document references need no file; a
    # fragment after a file name is dropped before the lookup.
    missing = [
        ref
        for ref in scene.assets
        if not ref.startswith(("data:", "http://", "https://", "#"))
        and not (context.base_dir / ref.split("#", 1)[0]).is_file()
    ]
    if missing:
        yield Finding(
            "missing_assets", "error", f"Referenced files do not exist: {missing[:10]}"
        )
