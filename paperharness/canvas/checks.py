"""Deterministic checks over a scene.

Checks are the environment's own judgement, independent of any model. Each
check yields findings with a severity:

* ``error``: the artifact is broken (dangling edge, text outside its box,
  overlapping nodes, content off the canvas). Errors fail the verdict.
* ``warning``: likely a problem, or a geometric finding under approximate
  geometry where false positives are possible.
* ``info``: context for the agent.

Add a check with :func:`register_check`; tasks choose which checks run.
"""

from __future__ import annotations

import re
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
    print_width_pt: float = 400.0
    #: Smallest acceptable printed font size, in points.
    min_font_pt: float = 6.0
    #: Labels that must appear in the artifact (e.g. from a benchmark item).
    required_labels: Sequence[str] = ()
    #: Allowed slack in canvas units for containment and anchoring.
    tolerance: float = 2.0
    #: Overlap, as a fraction of the smaller box's area, above which two nodes
    #: or panels count as overlapping.
    overlap_ratio: float = 0.02
    #: Directory that relative asset references resolve against.
    base_dir: Path | None = None


@dataclass
class CheckReport:
    """All findings of one check run."""

    findings: list[Finding] = field(default_factory=list)
    #: Names of the checks that ran, in order.
    checks: list[str] = field(default_factory=list)
    #: Geometry source of the checked scene: ``exact``, ``approx``, or ``none``.
    geometry: str = "approx"

    @property
    def passed(self) -> bool:
        return not any(f.severity == "error" for f in self.findings)

    def counts(self) -> dict[str, int]:
        counter = Counter(f.severity for f in self.findings)
        return {
            severity: counter.get(severity, 0)
            for severity in ("error", "warning", "info")
        }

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
            "geometry": self.geometry,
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
            geometry=data.get("geometry", "approx"),
        )


#: A check reads the scene and the task options and yields findings. It must not
#: modify the scene, which is stored after the checks run.
Check = Callable[[Scene, CheckContext], Iterable[Finding]]
#: Registered checks by name; each task lists the ones it runs.
CHECKS: dict[str, Check] = {}

#: Checks applied to SVG figures by default.
FIGURE_CHECKS = (
    "canvas_defined", "duplicate_ids", "semantic_ids", "unknown_roles",
    "edge_references", "edge_anchors", "node_overlap", "text_overflow",
    "text_collision", "group_containment", "canvas_bounds", "min_font_size",
    "missing_assets", "required_labels", "annotation_coverage",
)  # fmt: skip
#: Checks applied to HTML posters by default.
POSTER_CHECKS = (
    "canvas_defined", "duplicate_ids", "semantic_ids", "unknown_roles",
    "panel_overflow", "node_overlap", "canvas_bounds", "min_font_size",
    "missing_assets", "required_labels", "annotation_coverage",
)  # fmt: skip


def register_check(name: str) -> Callable[[Check], Check]:
    """Register a check under ``name``."""

    def decorate(check: Check) -> Check:
        if name in CHECKS:
            raise ValueError(f"check already registered: {name}")
        CHECKS[name] = check
        return check

    return decorate


def run_checks(
    scene: Scene, names: Sequence[str], context: CheckContext
) -> CheckReport:
    """Run the named checks and collect their findings."""
    report = CheckReport(checks=list(names), geometry=scene.geometry)
    for name in names:
        report.findings.extend(CHECKS[name](scene, context))
    return report


def _geometric(scene: Scene) -> Severity:
    """Severity for findings that depend on text geometry.

    Under ``approx`` geometry text boxes are estimated from character classes,
    so such findings are errors only when a browser measured the scene.
    """
    return "error" if scene.geometry == "exact" else "warning"


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------


@register_check("canvas_defined")
def _canvas_defined(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.width <= 0 or scene.height <= 0:
        yield Finding(
            "canvas_defined",
            "error",
            "Canvas size is unknown; set viewBox (or the page size).",
        )


@register_check("duplicate_ids")
def _duplicate_ids(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.duplicate_ids:
        yield Finding(
            "duplicate_ids", "error", "IDs must be unique.", tuple(scene.duplicate_ids)
        )


@register_check("semantic_ids")
def _semantic_ids(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.unnamed_semantic:
        sample = ", ".join(scene.unnamed_semantic[:5])
        yield Finding(
            "semantic_ids", "error", f"Elements with data-ph-role need an id: {sample}"
        )


@register_check("unknown_roles")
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


@register_check("annotation_coverage")
def _annotation_coverage(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if not scene.semantic():
        yield Finding(
            "annotation_coverage",
            "warning",
            "No data-ph-role annotations found; structural checks and diffs are limited.",
        )


@register_check("edge_references")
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


@register_check("required_labels")
def _required_labels(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if not context.required_labels:
        return
    # Labels match anywhere in the figure's text, ignoring case and runs of
    # whitespace. The lines of one SVG <text> are joined with " / " (see
    # ``svg._text_geometry``), so a label wrapped with <tspan> lines matches
    # only through its ``data-ph-label``, as the SVG conventions ask.
    corpus = _normalize(
        " ".join(
            " ".join([obj.label or "", *obj.texts]) for obj in scene.objects.values()
        )
        + " "
        + " ".join(run.text for run in scene.texts)
    )
    missing = [
        label for label in context.required_labels if _normalize(label) not in corpus
    ]
    if missing:
        yield Finding("required_labels", "error", f"Missing required labels: {missing}")


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------


def _shape(obj: SceneObject) -> BBox | None:
    """The object's frame shape when it has one, else the box of its content."""
    return obj.frame or obj.bbox


@register_check("node_overlap")
def _node_overlap(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    boxes = [
        o for o in scene.objects.values() if o.role in ("node", "panel") and _shape(o)
    ]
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
                # Frames are shape geometry, reliable in either mode. A frameless
                # box may include estimated text, so it is an error only when
                # measured.
                exact_shapes = first.frame is not None and second.frame is not None
                severity: Severity = (
                    "error" if exact_shapes or scene.geometry == "exact" else "warning"
                )
                yield Finding(
                    "node_overlap",
                    severity,
                    f"{first.role.title()}s overlap ({ratio:.0%} of the smaller one).",
                    (first.id, second.id),
                )


@register_check("text_overflow")
def _text_overflow(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    for run in scene.texts:
        # Only text owned by a framed node, panel, or legend has a box to stay in;
        # the owner is the nearest ancestor with a role and an id.
        owner = scene.objects.get(run.owner) if run.owner else None
        if (
            owner is None
            or owner.role not in ("node", "panel", "legend")
            or not owner.frame
            or not run.bbox
        ):
            continue
        if not owner.frame.contains(run.bbox, context.tolerance):
            yield Finding(
                "text_overflow",
                _geometric(scene),
                f"Text {run.text[:40]!r} extends outside its {owner.role} frame.",
                (owner.id,),
            )


@register_check("text_collision")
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
                    _geometric(scene),
                    f"Texts {first.text[:25]!r} and {second.text[:25]!r} overlap.",
                    ids,
                )


@register_check("edge_anchors")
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
                "Edge path runs from target to source; arrowhead may point the wrong way.",
                (edge.id,),
            )
            forward = backward
        for label, offset, node in (
            ("start", forward[0], edge.edge_from),
            ("end", forward[1], edge.edge_to),
        ):
            if offset > tolerance:
                # Endpoints and frames come from source coordinates, so a gap is
                # a real defect in either geometry mode: the arrow floats.
                yield Finding(
                    "edge_anchors",
                    "error",
                    f"Edge {label} is {offset:.0f} units away from {node}.",
                    (edge.id,),
                )
            elif offset < -tolerance:
                yield Finding(
                    "edge_anchors",
                    "warning",
                    f"Edge {label} lies {-offset:.0f} units inside {node}; the arrowhead may be hidden.",
                    (edge.id,),
                )


@register_check("group_containment")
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
                _geometric(scene),
                f"{obj.id} sticks out of group {group.id}.",
                (obj.id, group.id),
            )


@register_check("canvas_bounds")
def _canvas_bounds(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.width <= 0 or scene.height <= 0:
        return
    canvas = scene.canvas
    outside = [
        obj.id
        for obj in scene.objects.values()
        if obj.bbox is not None
        and obj.role != "element"
        and not canvas.contains(obj.bbox, context.tolerance)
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
            "canvas_bounds",
            _geometric(scene),
            f"Text extends beyond the canvas: {clipped[:5]}",
        )


@register_check("min_font_size")
def _min_font_size(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    if scene.width <= 0:
        return
    # Font sizes are in canvas units with transforms applied; printing the
    # canvas ``print_width_pt`` wide converts them to points.
    points_per_unit = context.print_width_pt / scene.width
    sizes = [run.font_size for run in scene.texts if run.font_size]
    # HTML scenes have no text runs; the browser's smallest font per object
    # stands in for them.
    sizes += [
        o.min_font_size
        for o in scene.objects.values()
        if scene.kind == "html" and o.min_font_size
    ]
    if not sizes:
        return
    smallest = min(sizes) * points_per_unit
    if smallest < context.min_font_pt:
        yield Finding(
            "min_font_size",
            "warning",
            f"Smallest text prints at {smallest:.1f} pt at {context.print_width_pt:.0f} pt wide "
            f"(minimum {context.min_font_pt:.0f} pt).",
        )


@register_check("panel_overflow")
def _panel_overflow(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    overflowing = [o.id for o in scene.objects.values() if o.overflow]
    if overflowing:
        yield Finding(
            "panel_overflow",
            "error",
            "Content overflows its container.",
            tuple(overflowing),
        )


@register_check("missing_assets")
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
