"""The hard gate's figure-specific checks: spec coverage, size, the blueprint
fidelity warnings, and export.

Coverage, size, and fidelity are scene checks registered with
``figo.canvas.checks`` and run on every capture, so the agent sees them
after each edit; they read the frozen spec and layout targets from
``CheckContext`` and stay silent without them. The integrity of the frozen
files, the formulas, the pictures' provenance, and the export checks run when
the gate judges a revision (:func:`judge`); the export prints the source to
PDF and inspects the file.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import reduce
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from figo.assets.provenance import Provenance
from figo.canvas.checks import (
    CheckContext,
    CheckReport,
    Finding,
    register_check,
)
from figo.canvas.geometry import BBox
from figo.canvas.regions import differences
from figo.canvas.render import PdfOutput
from figo.canvas.scene import Scene
from figo.canvas.svg import XLINK_NS, find_by_id, local_name
from figo.figure.implied import implied_problem
from figo.figure.layers import owned
from figo.figure.pack import FROZEN, Pack
from figo.figure.spec import FigureSpec, extract_spec_formulas, load_spec
from figo.figure.structure import Structure
from figo.fonts import (
    FORMULA_ID_PREFIX,
    formula_key,
    normalize_latex,
    tex_available,
)
from figo.memory.evidence import SPEC

#: Allowed relative deviation of the canvas aspect ratio from the spec's.
ASPECT_TOLERANCE = 0.03
#: An image covering more than this share of the page makes the PDF a raster.
RASTER_SHARE = 0.8
#: Checks the figure task adds to the scene checks, in report order.
SPEC_CHECKS = (
    "spec_coverage",
    "aspect_ratio",
    "blueprint_fidelity",
    "blueprint_regions",
)
#: A node or group whose center moved more than this share of the canvas width
#: from its place in the layout, or whose box overlaps its layout box less than
#: FIDELITY_IOU (intersection over union), is reported as drifting.
FIDELITY_OFFSET = 0.03
FIDELITY_IOU = 0.7
#: Most drifting objects one warning lists.
FIDELITY_LIST = 8


def _same_label(drawn: str | None, wanted: str) -> bool:
    """Labels match ignoring case and runs of whitespace."""

    def normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip().casefold()

    return drawn is not None and normalize(drawn) == normalize(wanted)


@dataclass
class FigureContext(CheckContext):
    """What the figure's checks read besides the scene."""

    #: The frozen spec, read by the coverage and size checks; ``None`` before
    #: a spec exists.
    spec: FigureSpec | None = None
    #: Where each node and group sits in the frozen layout, in canvas units
    #: (``figure.layout.targets``); ``None`` before a layout exists.
    targets: dict[str, BBox] | None = None
    #: Which group holds what and which group zooms into which module, from
    #: the frozen layout; before one exists, nothing is nested and relations
    #: are met only by arrows between their own ends.
    structure: Structure = field(default_factory=lambda: Structure({}, {}))
    #: The blueprint once the layout is frozen, and the render being
    #: checked, for the region comparison; ``None`` skips it.
    blueprint: bytes | None = None
    render: bytes | None = None
    #: Relations the frozen layout shows without an arrow: (by, source, target).
    implied: list[tuple[str, str, str]] = field(default_factory=list)


def _figure(context: CheckContext) -> FigureContext:
    """The figure's part of ``context``; empty when another task runs the checks."""
    return context if isinstance(context, FigureContext) else FigureContext()


def replay_context(folder: Path, check: str) -> FigureContext:
    """The figure context for replaying memory evidence at ``folder``.

    The frozen spec is read only for a check that reads it, and only when the
    evidence kept one; an older spec format then fails this replay alone.
    """
    spec = (
        load_spec(folder / SPEC)
        if check in SPEC_CHECKS and (folder / SPEC).is_file()
        else None
    )
    return FigureContext(base_dir=folder, spec=spec)


@register_check("spec_coverage", "coverage")
def _spec_coverage(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    figure = _figure(context)
    spec, structure = figure.spec, figure.structure
    if spec is None:
        return
    for component in spec.components:
        obj = scene.objects.get(component.id)
        if obj is None or obj.role != "node":
            yield Finding(
                "spec_coverage",
                "error",
                f"Spec component {component.id} ({component.label!r}) is missing: draw "
                f'<g id="{component.id}" ph-role="node" ph-label="{component.label}">.',
                (component.id,),
            )
            continue
        if not _same_label(obj.label, component.label):
            yield Finding(
                "spec_coverage",
                "error",
                f"{component.id} is labeled {obj.label!r} but the spec says "
                f'{component.label!r}; set ph-label="{component.label}".',
                (component.id,),
            )
        group = structure.parent.get(component.id)
        if group is not None and group not in scene.ancestors(component.id):
            yield Finding(
                "spec_coverage",
                "error",
                f"{component.id} sits in {group} in the layout; put it inside "
                f'<g id="{group}">.',
                (component.id, group),
            )
    for group in spec.groups:
        obj = scene.objects.get(group.id)
        if obj is None or obj.role != "group":
            yield Finding(
                "spec_coverage",
                "error",
                f'Spec group {group.id} ({group.label!r}) is missing: draw <g id="{group.id}" '
                'ph-role="group"> around its members.',
                (group.id,),
            )
    drawn = [
        (edge.edge_from or "", edge.edge_to or "") for edge in scene.by_role("edge")
    ]
    implied = figure.implied
    shown = drawn + [(source, target) for _, source, target in implied]
    matched = structure.match([(r.source, r.target) for r in spec.relations], shown)
    for index, relation in enumerate(spec.relations):
        if index in matched and matched[index] >= len(drawn):
            # Shown without an arrow: the claim must hold on the drawing.
            by, source, target = implied[matched[index] - len(drawn)]
            if problem := _implied_problem(scene, structure, by, source, target, spec):
                yield Finding(
                    "spec_coverage", "error",
                    f"Spec relation {relation.source} -> {relation.target} is implied "
                    f"by {by}, but {problem}; draw the arrow or restore the layout.",
                    (relation.source, relation.target),
                )  # fmt: skip
        elif index not in matched:
            label = f" ({relation.label!r})" if relation.label else ""
            yield Finding(
                "spec_coverage",
                "error",
                f"Spec relation {relation.source} -> {relation.target}{label} has no edge with "
                f'ph-from="{relation.source}" ph-to="{relation.target}".',
                (relation.source, relation.target),
            )
    wanted = {component.id for component in spec.components}
    extra = sorted(obj.id for obj in scene.by_role("node") if obj.id not in wanted)
    if extra:
        yield Finding(
            "spec_coverage",
            "warning",
            f"Nodes that are not in the spec: {extra[:10]}. Keep them only if they "
            "illustrate a spec component.",
            tuple(extra[:10]),
        )


def _implied_problem(
    scene: Scene,
    structure: Structure,
    by: str,
    source: str,
    target: str,
    spec: FigureSpec,
) -> str | None:
    """:func:`~figo.figure.implied.implied_problem` on the rendered scene."""
    boxes = {
        obj.id: shape
        for obj in scene.objects.values()
        if (shape := obj.shape) is not None
    }
    parents = {
        obj.id: group
        for obj in scene.objects.values()
        if (
            group := next(
                (
                    a
                    for a in scene.ancestors(obj.id)
                    if scene.objects[a].role == "group"
                ),
                None,
            )
        )  # fmt: skip
    }
    callouts = {
        frozenset((edge.edge_from or "", edge.edge_to or ""))
        for edge in scene.by_role("extra-edge")
    }
    return implied_problem(
        by, source, target, boxes=boxes, parents=parents, zooms=structure.zooms,
        callouts=callouts, width=scene.width, direction=spec.reading_direction,
    )  # fmt: skip


@register_check("aspect_ratio", "size")
def _aspect_ratio(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    spec = _figure(context).spec
    if spec is None or scene.width <= 0 or scene.height <= 0:
        return
    actual = scene.width / scene.height
    if abs(actual / spec.aspect_ratio - 1) > ASPECT_TOLERANCE:
        width, height = spec.canvas(round(scene.width))
        yield Finding(
            "aspect_ratio",
            "error",
            f"The canvas is {scene.width:g} x {scene.height:g} ({actual:.2f}:1) but the spec "
            f'asks for {spec.aspect_ratio:.2f}:1; use viewBox="0 0 {width} {height}" with '
            f'width="{width}" height="{height}".',
        )


@register_check("blueprint_regions", "layout")
def _blueprint_regions(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    """Regions where the render looks unlike the blueprint; a warning only.

    It catches what the per-object drift cannot: content the layout never
    named, dropped, flattened, or added (:mod:`figo.canvas.regions`).
    """
    figure = _figure(context)
    if figure.blueprint is None or figure.render is None or scene.width <= 0:
        return
    found = differences(figure.blueprint, figure.render, (scene.width, scene.height))
    if found:
        listed = "; ".join(difference.describe() for difference in found)
        yield Finding(
            "blueprint_regions",
            "warning",
            f"The figure differs from the blueprint in {len(found)} region(s): {listed}. "
            "Compare with compare_region([x, y, w, h]); place what the figure lacks with "
            "place_crop, or redraw it.",
        )


@register_check("blueprint_fidelity", "layout")
def _blueprint_fidelity(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    """How far the figure drifted from the frozen layout; warnings only.

    The figure should look like the blueprint, but the gate judges what is
    right, not what is alike: moving a node to clear a crossing is allowed.
    """
    targets = _figure(context).targets
    if not targets or scene.width <= 0 or scene.height <= 0:
        return
    # Each target's drawn shape: its frame, else its box; objects not drawn
    # are the coverage check's business.
    shapes = {
        object_id: shape
        for object_id in targets
        if (obj := scene.objects.get(object_id)) and (shape := obj.shape)
    }
    drift = []
    for object_id, shape in shapes.items():
        target = targets[object_id]
        offset = math.hypot(shape.cx - target.cx, shape.cy - target.cy) / scene.width
        overlap = shape.iou(target)
        if offset > FIDELITY_OFFSET or overlap < FIDELITY_IOU:
            drift.append((offset, overlap, object_id))
    if drift:
        drift.sort(reverse=True)
        listed = ", ".join(
            f"{name} (moved {offset:.0%} of the width, overlap {overlap:.2f})"
            for offset, overlap, name in drift[:FIDELITY_LIST]
        )
        yield Finding(
            "blueprint_fidelity",
            "warning",
            f"{len(drift)} object(s) drifted from the blueprint's layout: {listed}. Fine "
            "when it clears a gate error; otherwise move them back.",
            tuple(name for _, _, name in drift[:FIDELITY_LIST]),
        )
    if not shapes:
        return
    # The outer box of the content against the layout's, side by side; each
    # gap is a share of the canvas along its axis.
    content = reduce(BBox.union, shapes.values())
    wanted = reduce(BBox.union, targets.values())
    gaps = {
        "left": (content.x - wanted.x) / scene.width,
        "right": (content.x2 - wanted.x2) / scene.width,
        "top": (content.y - wanted.y) / scene.height,
        "bottom": (content.y2 - wanted.y2) / scene.height,
    }
    off = {side: gap for side, gap in gaps.items() if abs(gap) > FIDELITY_OFFSET}
    if off:
        sides = ", ".join(f"{side} {gap:+.0%}" for side, gap in off.items())
        yield Finding(
            "blueprint_fidelity",
            "warning",
            f"The content's outer box differs from the blueprint's ({sides} of the canvas).",
        )


def export_findings(output: PdfOutput) -> list[Finding]:
    """Check a printed PDF: one page of the canvas size, vector, fonts embedded."""
    if output.pdf is None:
        return [Finding("export", "error", f"Printing to PDF failed: {output.error}")]
    findings = []
    if not output.fits_canvas():
        findings.append(
            Finding(
                "export",
                "error",
                f"The PDF has {len(output.pages)} page(s) of {output.pages} pt; it must be "
                f"one page of the canvas size {output.canvas} px.",
            )
        )
    try:
        import pymupdf
    except ImportError:
        return [
            *findings,
            Finding("export", "error", "Inspecting the PDF needs the 'pdf' extra."),
        ]
    with pymupdf.open(stream=output.pdf, filetype="pdf") as document:
        page = document[0]
        area = page.rect.width * page.rect.height
        largest = (
            max(
                (info["bbox"][2] - info["bbox"][0])
                * (info["bbox"][3] - info["bbox"][1])
                for info in page.get_image_info()
            )
            if page.get_image_info()
            else 0.0
        )
        if area and largest / area > RASTER_SHARE:
            findings.append(
                Finding(
                    "export",
                    "error",
                    "The PDF is mostly one raster image; draw shapes and text as SVG "
                    "elements instead of embedding a picture of the figure.",
                )
            )
        missing = sorted(
            {font[3] for font in page.get_fonts(full=True) if font[1] == "n/a"}
        )
        if missing:
            findings.append(
                Finding(
                    "export",
                    "error",
                    f"Fonts are not embedded in the PDF: {missing[:5]}",
                )
            )
    return findings


def formula_findings(
    spec: FigureSpec | None, source: str, font_set: str | None
) -> list[Finding]:
    """Every ``$...$`` of the spec must be typeset by ``place_formulas`` and embedded.

    A component's formulas must belong to its node (inside it, or in the text
    layer with ``ph-owner`` naming it); a relation's, anywhere in the figure. An embedded fragment carries ids that start with
    ``ph-f<key>-``, where the key belongs to the formula and the font set, so a
    formula drawn with ``<text>`` or ``<tspan>`` does not count. Without
    XeLaTeX the check is skipped: ``submit_spec`` refuses formulas on such a
    machine, so the spec cannot require what nobody could draw.
    """
    if spec is None or not tex_available():
        return []
    formulas = extract_spec_formulas(spec)
    if not formulas:
        return []
    try:
        root = ElementTree.fromstring(source)
    except ElementTree.ParseError as exc:
        # The measurement step already reports a source that does not parse, and
        # no formula can be found in one. The finding is repeated here so this
        # check never passes a figure it could not read.
        return [
            Finding(
                "spec_coverage",
                "error",
                f"The figure cannot be read as XML, so its formulas cannot be checked: {exc}.",
            )
        ]

    def embedded(scope: ElementTree.Element) -> set[str]:
        return {item.get("id", "") for item in scope.iter() if item.get("id")}

    everywhere = embedded(root)
    findings = []
    for owner, latexes in formulas.items():
        if "->" in owner:  # a relation's label has no element of its own
            scope, where = everywhere, f"the arrow {owner}"
        else:
            if find_by_id(root, owner) is None:
                continue  # the missing component is reported by the coverage check
            scope = {
                item.get("id", "") for item in owned(root, owner) if item.get("id")
            }
            where = owner
        for latex in dict.fromkeys(normalize_latex(item) for item in latexes):
            marker = f"{FORMULA_ID_PREFIX}{formula_key(latex, font_set)}-"
            if not any(name.startswith(marker) for name in scope):
                findings.append(
                    Finding(
                        "spec_coverage",
                        "error",
                        f"{where}: the formula ${latex}$ of its label is not typeset. Place "
                        f"it with place_formulas, with exactly this LaTeX; text and <tspan> "
                        f"imitations do not count.",
                        (owner,) if "->" not in owner else (),
                    )
                )
    return findings


def integrity_findings(pack: Pack) -> list[Finding]:
    """Every frozen file (the spec, the layout) must still have the bytes it was
    frozen with: the figure is judged against them."""
    return [
        Finding(
            "spec_coverage",
            "error",
            f"{FROZEN[key]} changed after it was frozen; the figure is judged "
            "against the frozen file, which may not be edited during a run.",
        )
        for key in FROZEN
        if pack.frozen(key) and not pack.intact(key)
    ]


def judge(
    report: CheckReport,
    *,
    exported: Iterable[dict[str, Any]],
    pack: Pack,
    spec: FigureSpec | None,
    source: str,
) -> CheckReport:
    """The hard gate on one revision: its scene checks (``report``), then the
    export findings (``export.json``), the frozen files, and the formulas."""
    report.findings.extend(
        Finding(item["check"], item["severity"], item["message"]) for item in exported
    )
    report.findings.extend(integrity_findings(pack))
    report.findings.extend(formula_findings(spec, source, pack.options.font))
    report.findings.extend(provenance_findings(pack, source))
    report.checks.append("export")
    return report


#: Pictures whose source is known without a record: crops of the blueprint
#: (``ph-source`` names the region) and the paper's own figure files.
KNOWN_SOURCES = ("assets/blueprint/", "extracted/figures/")


def provenance_findings(pack: Pack, source: str) -> list[Finding]:
    """Every embedded picture must say where it came from (``docs/design.md`` §6):
    a blueprint crop, a figure of the paper, or a generated picture recorded in
    ``assets/provenance.json``. Anything else (a file the agent made, a data
    URI) could be any picture, so the gate refuses it."""
    try:
        root = ElementTree.fromstring(source)
    except ElementTree.ParseError:
        return []  # formula_findings already reports a source that does not parse
    recorded = Provenance(pack.provenance_path).files()
    findings = []
    for element in root.iter():
        if local_name(element.tag) != "image":
            continue
        href = element.get("href") or element.get(f"{{{XLINK_NS}}}href") or ""
        if href.startswith(KNOWN_SOURCES) or href in recorded:
            continue
        findings.append(
            Finding(
                "assets",
                "error",
                f"<image id={element.get('id')!r}> embeds {href[:60]!r}, whose source "
                "is unknown: crop pictures from the blueprint in layout.json, or draw "
                "them with generate_asset.",
                (element.get("id"),) if element.get("id") else (),
            )
        )
    return findings
