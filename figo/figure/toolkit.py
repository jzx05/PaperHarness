"""The figure toolkit: the environment the draw session works in.

``FigureToolkit`` turns a pack into an observable, judged environment:

* ``capture`` commits the current source as a revision: the browser renders
  and measures it, the checks run, and the render, ID overlay, scene, and
  report are stored, with the blueprint and the render side by side
  (``compare.png``) once a blueprint was chosen.
* Before the layout is frozen, the draw session reads the blueprint and
  writes ``layout.json`` (:mod:`figo.figure.layout_tools`);
  ``submit_layout`` compiles the first ``figure.svg``, and only then may the
  agent edit it. Every tool that changes the source ends with a capture,
  and so does every edit the agent makes with its own tools (pi's
  ``tool_result`` event calls :meth:`after_edit`), so each step leaves an
  inspectable state.
* A revision stands for the current source only while their hashes match, so
  the toolkit compares hashes before reusing one.
* Each session starts from a baseline revision holding the starting source;
  ``diff_revisions`` compares against it by default.
* ``verdict`` is the hard gate (``docs/design.md`` §8): the scene checks of the
  current revision, including spec coverage and size, plus the export checks
  of its printed PDF. It is kept apart from the agent's ``finish`` claim.
"""

from __future__ import annotations

import uuid
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from figo.assets.icons import IconLibrary
from figo.canvas.checks import (
    SCENE_CHECKS,
    CheckReport,
    run_checks,
)
from figo.canvas.diff import diff_scenes
from figo.canvas.overlay import COMPARE_HEIGHT, overlay_svg, side_by_side
from figo.canvas.render import PdfOutput, Renderer
from figo.canvas.scene import Scene
from figo.canvas.svg import SvgParseError, annotate_indices, parse_svg
from figo.figure.asset_tools import AssetTools
from figo.figure.detail_tools import DetailTools
from figo.figure.gate import (
    SPEC_CHECKS,
    FigureContext,
    export_findings,
    judge,
)
from figo.figure.layout_tools import LayoutTools, bind_frozen_layout
from figo.figure.ops import FigureOps
from figo.figure.parts.tools import PartTools
from figo.figure.prompts import phase_skills
from figo.figure.review import Review, Reviewer
from figo.figure.spec import FigureSpec
from figo.imagegen import ImageModel
from figo.pack import Pack
from figo.session.history import Revision
from figo.skills import SkillTools
from figo.sources.paper import Paper, PaperTools
from figo.tools.base import ToolResult, iter_tools, tool, tool_error
from figo.tools.common import FileAccess
from figo.tools.toolkit import Toolkit, Verdict
from figo.utils.images import scale_png
from figo.utils.logging import get_logger

logger = get_logger("figure_toolkit")

#: Model-facing guides the agent may read.
GUIDES_DIR = Path(__file__).resolve().parent / "guides"


@dataclass
class Measurement:
    """Result of measuring one source state."""

    #: Measured scene; ``None`` when the source could not be measured.
    scene: Scene | None
    #: Render of the source; ``None`` when nothing was rasterized.
    png: bytes | None = None
    #: The render with object IDs and boxes drawn on top.
    overlay_png: bytes | None = None
    #: Why the source could not be measured.
    error: str | None = None
    #: ``parse`` when the source is not well-formed SVG, ``render`` when the
    #: browser failed on it.
    error_kind: str | None = None


class FigureToolkit(Toolkit):
    """Tools and judgement for drawing ``figure.svg`` in a pack."""

    def __init__(
        self,
        *,
        pack: Pack,
        renderer: Renderer,
        spec: FigureSpec | None,
        paper: Paper | None,
        render_scale: float = 2.0,
        trace_path: Path | None = None,
        events: Callable[[str, Any], None] | None = None,
        reviewer: Reviewer | None = None,
        icons: IconLibrary | None = None,
        asset_model: ImageModel | None = None,
        checks: Sequence[str] | None = None,
        check_context: FigureContext | None = None,
    ) -> None:
        access = FileAccess(
            base_dir=pack.root,
            read_roots=(pack.root, GUIDES_DIR),
            write_roots=(pack.root,),
            protected=pack.protected_paths,
        )
        super().__init__(
            access=access,
            variables={"source_name": pack.source_name},
            trace_path=trace_path,
            events=events,
        )
        self.pack = pack
        self.history = pack.history
        self.renderer = renderer
        #: The checks, and what they read: the frozen spec, and the layout's
        #: targets once one is frozen. Another task (``/figo-edit``'s
        #: reconstruction) passes its own, held to another standard.
        self.checks = tuple(checks or (*SCENE_CHECKS, *SPEC_CHECKS))
        self.check_context = check_context or FigureContext(
            base_dir=pack.root, spec=spec
        )
        #: The blueprint scaled for comparisons (:meth:`_compare_blueprint`).
        self._blueprint_view: bytes | None = None
        #: Device pixels per CSS px of stored renders: 2, so the preview the user and
        #: the agent look at shows thin lines and small text as the export will.
        self.render_scale = render_scale
        tools = CanvasTools(self)
        self.add_tools(
            [
                tools.render,
                tools.restore_revision,
                tools.view_revision,
                tools.inspect_objects,
                tools.diff_revisions,
            ]
        )
        ops = FigureOps(self)
        self.add_tools(iter_tools(ops))
        # Icons and generated pictures (M5); without a model configured,
        # generate_asset says so instead of disappearing.
        assets = AssetTools(
            self,
            ops,
            icons=icons or IconLibrary.default(),
            model=asset_model,
        )
        self.add_tools(iter_tools(assets))
        #: Visual review rounds before the agent stops (``answer_review``).
        self.review = Review(pack, reviewer)
        self.add_tools(iter_tools(self.review))
        self.add_tools(iter_tools(SkillTools(phase_skills("draw"))))
        if pack.blueprint_path.is_file():
            layout = LayoutTools(self)
            self.add_tools(iter_tools(layout))
            self.add_tools(iter_tools(DetailTools(self, lambda: layout.pixels)))
            self.add_tools(iter_tools(PartTools(self)))
            bind_frozen_layout(self)
        if paper is not None:
            self.add_tools(iter_tools(PaperTools(paper)))
        #: Revision holding the source this session started from.
        self.baseline = self.sync_baseline()

    # ------------------------------------------------------------------
    # Measurement and revisions
    # ------------------------------------------------------------------

    def measure(self, source: str, *, rasterize: bool, overlay: bool) -> Measurement:
        """Render ``source`` in the browser and build its measured scene.

        A malformed source is reported without opening a page.
        """
        try:
            # The indices map each measurement back to its element; they exist
            # only in the rendered copy, never in the pack's source.
            annotated = annotate_indices(source)
        except SvgParseError as exc:
            return Measurement(scene=None, error=str(exc), error_kind="parse")
        output = self.renderer.render_svg(
            annotated,
            base_dir=self.pack.root,
            scale=self.render_scale,
            rasterize=rasterize,
        )
        if output.error is not None:
            return Measurement(scene=None, error=output.error, error_kind="render")
        scene = parse_svg(source, output.measured)
        overlay_png = None
        if overlay and output.png is not None:
            # The overlay is a second render of the source with ID boxes drawn
            # on top, so it shares the figure's coordinates exactly.
            overlay_png = self.renderer.render_svg(
                overlay_svg(source, scene),
                base_dir=self.pack.root,
                scale=self.render_scale,
                rasterize=True,
            ).png
        return Measurement(scene=scene, png=output.png, overlay_png=overlay_png)

    def capture(
        self,
        action: str,
        command: Mapping[str, Any] | None = None,
        *,
        rasterize: bool = True,
    ) -> Revision:
        """Measure the current source, run checks, and record a revision.

        ``rasterize=False`` skips the render and overlay images, e.g. when only
        the verdict is needed. Measuring is unaffected.
        """
        # The revision keeps the exact bytes (they are hashed); measuring reads
        # a decoded copy.
        source = self.pack.source_bytes()
        measurement = self.measure(
            source.decode("utf-8", errors="replace"),
            rasterize=rasterize,
            overlay=rasterize,
        )
        # Observations and verdicts are rebuilt from these stored files, so the
        # agent sees exactly what the history records.
        report = None
        artifacts: dict[str, Any] = {}
        if measurement.scene is not None:
            # The region comparison reads this capture's render.
            self.check_context.render = measurement.png
            report = run_checks(measurement.scene, self.checks, self.check_context)
            artifacts["scene.json"] = measurement.scene.to_dict()
            artifacts["report.json"] = report.to_dict()
        if measurement.png:
            artifacts["render.png"] = measurement.png
        if measurement.overlay_png:
            artifacts["overlay.png"] = measurement.overlay_png
        if measurement.png and (blueprint := self._compare_blueprint()):
            artifacts["compare.png"] = side_by_side(blueprint, measurement.png)
        # Small status kept in the manifest (see ``RevisionHistory.record``).
        summary = {
            "passed": bool(report and report.passed),
            "counts": report.counts() if report else None,
            "error": measurement.error,
            "error_kind": measurement.error_kind,
            "browser": self.renderer.browser_info,
        }
        revision = self.history.record(
            action=action,
            source_name=self.pack.source_name,
            source=source,
            artifacts=artifacts,
            summary=summary,
            command=dict(command) if command else None,
        )
        if self._events is not None:
            self._events(
                "revision",
                {
                    "action": action,
                    "passed": summary["passed"],
                    "counts": summary["counts"],
                    "error": summary["error"],
                    "has_render": "render.png" in revision.files,
                },
                revision=revision.index,
            )
        return revision

    def _compare_blueprint(self) -> bytes | None:
        """The blueprint at the comparison's height, scaled once per session:
        it never changes once chosen, and every capture shows it."""
        if self._blueprint_view is None and self.pack.blueprint_path.is_file():
            self._blueprint_view = scale_png(
                self.pack.blueprint_path.read_bytes(), height=COMPARE_HEIGHT
            )
        return self._blueprint_view

    def structured(self, revision: Revision, name: str) -> Any | None:
        """Read a JSON artifact (``scene.json``, ``report.json``, ...) of a revision."""
        if name in revision.files:
            return self.history.read_json(revision.index, name)
        return None

    def scene_at(self, index: int) -> Scene | None:
        """Scene of a revision; ``None`` if it has none."""
        data = self.structured(self.history.get(index), "scene.json")
        return Scene.from_dict(data) if data is not None else None

    def current_scene(self) -> Scene | None:
        """Measured scene of the current source; reuses the latest revision when it matches."""
        latest = self._current()
        if latest is not None and (scene := self.scene_at(latest.index)) is not None:
            return scene
        return self.measure(
            self.pack.read_source(), rasterize=False, overlay=False
        ).scene

    def sync_baseline(self) -> int:
        """Return the revision holding the current source, recording a ``baseline`` if none does."""
        latest = self._current()
        if latest is not None:
            return latest.index
        return self.capture("baseline").index

    def _current(self) -> Revision | None:
        """The latest revision if it holds the current source, else ``None``."""
        latest = self.history.latest()
        if latest is not None and latest.source_sha256 == self.pack.source_sha256():
            return latest
        return None

    # ------------------------------------------------------------------
    # Observation and the agent's own edits
    # ------------------------------------------------------------------

    def observe(self, *, command: dict[str, Any], result: ToolResult) -> ToolResult:
        """Record the state after a stateful tool and return what the agent sees.

        A new revision is recorded only when the source changed (or its latest
        revision has no render yet); otherwise the latest one is shown again.
        A failed call that changed nothing returns just its error.
        """
        latest = self._current()
        if latest is not None and "render.png" in latest.files:
            if result.is_error:
                return result
            observation = self._observation(latest)
            if command["tool"] == "render":
                observation.data["note"] = (
                    f"source unchanged since revision {latest.index}"
                )
        else:
            observation = self._observation(self.capture(command["tool"], command))
        # The tool's own data and images come first; the revision's observation
        # is merged after them and wins on conflicting keys.
        observation.data = {**result.data, **observation.data}
        observation.images = result.images + observation.images
        return observation

    def after_edit(self, path: Path) -> str | None:
        """Record a revision after the agent's own tools wrote the figure source."""
        path = path if path.is_absolute() else self.pack.root / path
        if path.resolve() != self.pack.source_path:
            return None
        with self._lock.write():
            latest = self._current()
            if latest is not None and "render.png" in latest.files:
                return None
            revision = self.capture("edit", {"tool": "edit", "path": str(path)})
        report = self.structured(revision, "report.json")
        hints = self.memory_hints(report["findings"]) if report else []
        return "\n".join([feedback_text(revision, report), *hints])

    def _measured(self, revision: Revision) -> bool:
        return "report.json" in revision.files

    def _observation(self, revision: Revision) -> ToolResult:
        """The agent-facing view of a revision, rebuilt from its stored files.

        ``data`` holds the revision index, ``rendered`` or an ``error``, a scene
        summary, and the check report (at most 25 findings, errors first);
        ``images`` holds the blueprint and the render side by side (the render
        alone without a blueprint) and the ID overlay.
        """
        data: dict[str, Any] = {"revision": revision.index}
        scene = self.structured(revision, "scene.json")
        report = self.structured(revision, "report.json")
        if error := revision.summary.get("error"):
            kind = revision.summary.get("error_kind") or "render"
            data["error"] = {"code": f"{kind}_error", "message": error}
        else:
            data["rendered"] = True
        if scene is not None and report is not None:
            roles = Counter(item["role"] for item in scene.get("objects", []))
            data["scene"] = {
                "canvas": scene.get("canvas"),
                "objects_by_role": dict(roles),
            }
            data["report"] = CheckReport.from_dict(report).to_dict(limit=25)
            if hints := self.memory_hints(report["findings"]):
                data["memory"] = hints
        first = "compare.png" if "compare.png" in revision.files else "render.png"
        images = [
            self.history.read_bytes(revision.index, name)
            for name in (first, "overlay.png")
            if name in revision.files
        ]
        return ToolResult(data=data, images=images)

    # ------------------------------------------------------------------
    # The gate
    # ------------------------------------------------------------------

    @property
    def spec(self) -> FigureSpec | None:
        """The frozen spec the figure is judged against; ``None`` before one exists."""
        return self.check_context.spec

    def critique(self) -> str | None:
        """The visual review of the latest render, once the gate has passed."""
        latest = self.history.latest()
        if latest is None or "render.png" not in latest.files:
            return None
        render = self.history.read_bytes(latest.index, "render.png")
        return self.review.critique(render, self.spec, latest.index)

    def verdict(self) -> Verdict:
        """The hard gate on the current source.

        The latest revision is reused when it holds the current source;
        otherwise one is recorded without images, which judging does not need.
        """
        latest = self._current()
        if latest is None or not self._measured(latest):
            latest = self.capture("verdict", rasterize=False)
        return self._judge(latest)

    def final_verdict(self) -> Verdict:
        """The gate on the state a session ends in; its revision has a render."""
        latest = self._current()
        if (
            latest is None
            or not self._measured(latest)
            or "render.png" not in latest.files
        ):
            latest = self.capture("final")
        return self._judge(latest)

    def _judge(self, revision: Revision) -> Verdict:
        """Scene checks of a revision, the spec's integrity, and the export checks
        of the revision's printed PDF."""
        verdict = self._judge_revision(revision)
        if self._events is not None:
            self._events(
                "gate",
                verdict.to_dict(limit=10),
                revision=revision.index,
            )
        return verdict

    def _judge_revision(self, revision: Revision) -> Verdict:
        """The verdict itself; :meth:`_judge` reports it and hands it on."""
        data = self.structured(revision, "report.json")
        if data is None:
            # The source could not be measured; that alone fails every class.
            message = (
                revision.summary.get("error") or "the source could not be measured"
            )
            finding = {"check": "measure", "severity": "error", "message": message}
            return Verdict(
                passed=False,
                counts={"error": 1, "warning": 0, "info": 0},
                findings=[finding],
                revision=revision.index,
                classes={"layout": {"passed": False, "errors": 1, "warnings": 0}},
            )
        # Printing the PDF is the slow part, so its findings are kept with the
        # revision and a revision judged again reads them back.
        exported = self.structured(revision, "export.json")
        if exported is None:
            _, output = self.print_pdf(revision.index)
            exported = [finding.to_dict() for finding in export_findings(output)]
            self.history.amend(revision.index, artifacts={"export.json": exported})
        source = self.history.read_bytes(revision.index, revision.source_name)
        report = judge(
            CheckReport.from_dict(data),
            exported=exported,
            pack=self.pack,
            spec=self.spec,
            source=source.decode("utf-8", errors="replace"),
        )
        return Verdict(
            passed=report.passed,
            counts=report.counts(),
            findings=report.to_dict()["findings"],
            revision=revision.index,
            classes=report.classes(),
        )

    def print_pdf(self, revision: int = -1) -> tuple[Revision, PdfOutput]:
        """Print a revision's source to a one-page PDF of the canvas size.

        The PDF is stored with the revision as ``print.pdf``. Printing works on
        a copy of the revision's snapshot placed beside the pack's source, so
        relative asset links resolve as they do for the live source.
        """
        stored = self.history.get(revision)
        source = self.history.read_bytes(stored.index, stored.source_name)
        temporary = self.pack.source_path.with_name(f".ph-print-{uuid.uuid4().hex}.svg")
        temporary.write_bytes(source)
        try:
            output = self.renderer.print_pdf(temporary)
        finally:
            temporary.unlink(missing_ok=True)
        if output.pdf is not None:
            stored = self.history.amend(
                stored.index, artifacts={"print.pdf": output.pdf}
            )
        return stored, output


def feedback_text(
    revision: Revision, report: dict[str, Any] | None, limit: int = 8
) -> str:
    """A short text summary of a revision, for hook feedback to the agent."""
    if report is None:
        return f"Revision {revision.index}: {revision.summary.get('error')}. Fix the source."
    counts = report["counts"]
    lines = [
        f"Revision {revision.index} recorded: {counts['error']} error(s), "
        f"{counts['warning']} warning(s). Call view_revision to see the render."
    ]
    lines += [
        f"- [{item['severity']}] {item['check']}: {item['message']}"
        for item in report["findings"][:limit]
    ]
    return "\n".join(lines)


class CanvasTools:
    """Rendering, history, and inspection tools bound to a ``FigureToolkit``."""

    def __init__(self, toolkit: FigureToolkit) -> None:
        self._toolkit = toolkit

    @tool
    def render(self, note: str = "") -> ToolResult:
        """Render the current source ({{source_name}}), record it as a new revision, and return the render, the ID overlay, and the check findings.

        Args:
            note: One line describing what changed since the last render.
        """
        # The capture happens in ``FigureToolkit.observe``, which runs after
        # every stateful tool; this tool only passes the note along.
        return ToolResult(data={"note": note} if note else {})

    @tool
    def restore_revision(self, revision: int) -> ToolResult:
        """Restore the source to an earlier revision (undo). The restored state becomes a new revision.

        Args:
            revision: Revision index to restore.
        """
        # History is append-only: the capture after this tool records the
        # restored source as a new revision.
        history = self._toolkit.history
        stored = history.get(revision)
        source = history.read_bytes(stored.index, stored.source_name)
        self._toolkit.pack.write_source(source.decode("utf-8"))
        return ToolResult(data={"restored_from": stored.index})

    @tool(readonly=True)
    def view_revision(
        self, revision: int = -1, overlay: bool = False, compare: bool = False
    ) -> ToolResult:
        """Show the stored render of a revision (default: latest).

        Args:
            revision: Revision index; negative values count from the latest.
            overlay: Show the ID overlay instead of the plain render, if stored.
            compare: Show the blueprint and the render side by side, if stored.
        """
        history = self._toolkit.history
        stored = history.get(revision)
        name = "overlay.png" if overlay else "compare.png" if compare else "render.png"
        if name not in stored.files:
            return tool_error("no_image", f"revision {stored.index} has no {name}")
        return ToolResult(
            data={
                "revision": stored.index,
                "action": stored.action,
                "summary": stored.summary,
            },
            images=[history.read_bytes(stored.index, name)],
        )

    @tool(readonly=True)
    def inspect_objects(
        self, ids: list[str] | None = None, role: str = ""
    ) -> ToolResult:
        """Return object details (role, box, frame, label, texts, edge endpoints) from the latest revision.

        Args:
            ids: Object IDs to show; all objects when omitted.
            role: Only objects with this role, e.g. 'node' or 'edge'.
        """
        toolkit = self._toolkit
        latest = toolkit.history.latest()
        scene = toolkit.scene_at(-1) if latest is not None else None
        if latest is None or scene is None:
            return tool_error("no_scene", "no measured revision yet; call render first")
        objects = [
            obj.to_dict()
            for obj in scene.objects.values()
            if (not ids or obj.id in ids) and (not role or obj.role == role)
        ]
        missing = sorted(set(ids or ()) - set(scene.objects))
        # The listing is capped at 200 objects; ``ids`` and ``role`` narrow it.
        data: dict[str, Any] = {"revision": latest.index, "objects": objects[:200]}
        if missing:
            data["missing_ids"] = missing
        if toolkit.pack.source_sha256() != latest.source_sha256:
            data["stale"] = (
                "the source changed after this revision; call render to refresh"
            )
        return ToolResult(data=data)

    @tool(readonly=True)
    def diff_revisions(self, base: int | None = None, target: int = -1) -> ToolResult:
        """Compare two revisions object by object: added, removed, and changed IDs.

        Args:
            base: Base revision; defaults to the revision this session started from.
            target: Target revision; defaults to the latest.
        """
        toolkit = self._toolkit
        base_index = (
            toolkit.baseline if base is None else toolkit.history.get(base).index
        )
        target_index = toolkit.history.get(target).index
        before, after = toolkit.scene_at(base_index), toolkit.scene_at(target_index)
        if before is None or after is None:
            return tool_error("no_scene", "one of the revisions has no measured scene")
        return ToolResult(
            data={
                "base": base_index,
                "target": target_index,
                **diff_scenes(before, after).to_dict(),
            }
        )
