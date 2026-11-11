"""The hard gate's figure-specific classes: spec coverage, size, and export.

Coverage and size are scene checks registered with ``paperharness.canvas.checks``
and run on every capture, so the agent sees them after each edit; they read
the frozen spec from ``CheckContext.spec`` and stay silent without one. The
spec's integrity, its formulas, and the export checks run when the gate judges
a revision (:func:`spec_integrity_findings`, :func:`formula_findings`,
:func:`export_findings`): the last prints the source to PDF and inspects the file.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any
from xml.etree import ElementTree

from paperharness.canvas.checks import CheckContext, Finding, register_check
from paperharness.canvas.render import PdfOutput
from paperharness.canvas.scene import Scene
from paperharness.figure.spec import FigureSpec, extract_spec_formulas, spec_hash
from paperharness.fonts import (
    FORMULA_ID_PREFIX,
    formula_key,
    normalize_latex,
    tex_available,
)
from paperharness.pack import Pack

#: Allowed relative deviation of the canvas aspect ratio from the spec's.
ASPECT_TOLERANCE = 0.03
#: An image covering more than this share of the page makes the PDF a raster.
RASTER_SHARE = 0.8
#: Checks the figure task adds to the scene checks, in report order.
SPEC_CHECKS = ("spec_coverage", "aspect_ratio")


def _same_label(drawn: str | None, wanted: str) -> bool:
    """Labels match ignoring case and runs of whitespace."""

    def normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip().casefold()

    return drawn is not None and normalize(drawn) == normalize(wanted)


@register_check("spec_coverage", "coverage")
def _spec_coverage(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    spec: FigureSpec | None = context.spec
    if spec is None:
        return
    for component in spec.components:
        obj = scene.objects.get(component.id)
        if obj is None or obj.role != "node":
            yield Finding(
                "spec_coverage",
                "error",
                f"Spec component {component.id} ({component.label!r}) is missing: draw "
                f'<g id="{component.id}" data-ph-role="node" data-ph-label="{component.label}">.',
                (component.id,),
            )
            continue
        if not _same_label(obj.label, component.label):
            yield Finding(
                "spec_coverage",
                "error",
                f"{component.id} is labeled {obj.label!r} but the spec says "
                f'{component.label!r}; set data-ph-label="{component.label}".',
                (component.id,),
            )
        if component.group is not None and component.group not in scene.ancestors(
            component.id
        ):
            yield Finding(
                "spec_coverage",
                "error",
                f"{component.id} must sit inside group {component.group}.",
                (component.id, component.group),
            )
    for group in spec.groups:
        obj = scene.objects.get(group.id)
        if obj is None or obj.role != "group":
            yield Finding(
                "spec_coverage",
                "error",
                f'Spec group {group.id} ({group.label!r}) is missing: draw <g id="{group.id}" '
                'data-ph-role="group"> around its members.',
                (group.id,),
            )
    edges = {(edge.edge_from, edge.edge_to) for edge in scene.by_role("edge")}
    for relation in spec.relations:
        if (relation.source, relation.target) not in edges:
            label = f" ({relation.label!r})" if relation.label else ""
            yield Finding(
                "spec_coverage",
                "error",
                f"Spec relation {relation.source} -> {relation.target}{label} has no edge with "
                f'data-ph-from="{relation.source}" data-ph-to="{relation.target}".',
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


@register_check("aspect_ratio", "size")
def _aspect_ratio(scene: Scene, context: CheckContext) -> Iterable[Finding]:
    spec: FigureSpec | None = context.spec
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
    """Every ``$...$`` of the spec must be typeset by ``render_formula`` and embedded.

    A component's formulas must sit inside its node; a relation's, anywhere in
    the figure. An embedded fragment carries ids that start with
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
            node = next((item for item in root.iter() if item.get("id") == owner), None)
            if node is None:
                continue  # the missing component is reported by the coverage check
            scope, where = embedded(node), owner
        for latex in dict.fromkeys(normalize_latex(item) for item in latexes):
            marker = f"{FORMULA_ID_PREFIX}{formula_key(latex, font_set)}-"
            if not any(name.startswith(marker) for name in scope):
                findings.append(
                    Finding(
                        "spec_coverage",
                        "error",
                        f"{where}: the formula ${latex}$ of its label is not typeset. Call "
                        f"render_formula with exactly this LaTeX and paste the fragment it "
                        f"returns into the figure; text and <tspan> imitations do not count.",
                        (owner,) if "->" not in owner else (),
                    )
                )
    return findings


def spec_integrity_findings(pack: Pack) -> list[Finding]:
    """The spec on disk must be the one frozen before drawing (its hash matches)."""
    frozen = pack.meta.get("spec")
    if frozen is None:
        return []
    if pack.spec_path.is_file() and spec_hash(pack.spec_path) == frozen["sha256"]:
        return []
    return [
        Finding(
            "spec_coverage",
            "error",
            f"{pack.spec_path.name} changed after it was frozen; the figure is judged "
            "against the frozen spec, which may not be edited during a run.",
        )
    ]


def finding_dicts(findings: Iterable[Finding]) -> list[dict[str, Any]]:
    return [finding.to_dict() for finding in findings]
