"""Toolkit base shared by figure and poster tasks.

``CanvasToolkit`` turns the workspace into an observable environment:

* ``capture`` commits the current source as a revision: measure (parse and
  render), run checks, store artifacts. ``render`` and every tool that changes
  the source end with a capture, so each step of the agent leaves an
  inspectable state, and every observation returns the full feedback: the
  render, the ID overlay, the object scene, and the check findings.
* Each session starts from a baseline revision that holds the starting
  source; it is recorded first unless the latest revision already matches.
  ``diff_revisions`` compares against it by default.
* A revision stands for the current source only while their hashes match.
  The agent can also edit the source with its own file tools, which bypass
  capture, so the toolkit compares hashes before reusing a revision.
* ``verdict`` is the environment's judgement of the current source, kept
  apart from the agent's ``finish`` claim; ``final_verdict`` judges the state
  a run ends in.
"""

from __future__ import annotations

import uuid
from abc import abstractmethod
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from paperharness.canvas.checks import CheckContext, CheckReport, run_checks
from paperharness.canvas.diff import diff_scenes
from paperharness.canvas.render import PdfOutput, Renderer
from paperharness.canvas.scene import Scene
from paperharness.canvas.workspace import Workspace
from paperharness.session.history import Revision
from paperharness.sources.paper import Paper, PaperTools
from paperharness.tools.base import ToolResult, iter_tools, tool, tool_error
from paperharness.tools.common import FileAccess
from paperharness.tools.toolkit import Toolkit, Verdict
from paperharness.utils.logging import get_logger

logger = get_logger("canvas_toolkit")


@dataclass
class Measurement:
    """Result of measuring one source state."""

    #: Parsed scene; ``None`` when the source does not parse.
    scene: Scene | None
    #: Render of the source; ``None`` when nothing was rasterized.
    png: bytes | None = None
    #: The render with object IDs and boxes drawn on top.
    overlay_png: bytes | None = None
    #: Parse or render error. The scene may still be set, e.g. parsed from
    #: source when the browser failed.
    error: str | None = None
    #: Name of the renderer that measured the source.
    backend: str = "null"
    #: Panel and column fill (``FillReport.to_dict()``); HTML with a browser only.
    fill: dict[str, Any] | None = None


class CanvasToolkit(Toolkit):
    """Workspace-backed toolkit with revisions, rendering, checks, and diffs."""

    #: Names of checks run on every capture; set by subclasses.
    checks: Sequence[str] = ()

    def __init__(
        self,
        *,
        workspace: Workspace,
        renderer: Renderer,
        check_context: CheckContext,
        access: FileAccess,
        paper: Paper | None = None,
        variables: Mapping[str, Any] | None = None,
        trace_path: Path | None = None,
        render_scale: float = 1.0,
    ) -> None:
        super().__init__(access=access, variables=variables, trace_path=trace_path)
        self.workspace = workspace
        self.history = workspace.history
        self.renderer = renderer
        self.check_context = check_context
        #: Device pixels per CSS px of stored renders.
        self.render_scale = render_scale
        self._register_canvas_tools()
        if paper is not None:
            self.add_tools(iter_tools(PaperTools(paper)))
        #: Revision holding the source this session started from.
        self.baseline = self.sync_baseline()

    # ------------------------------------------------------------------
    # Subclass hooks
    # ------------------------------------------------------------------

    @abstractmethod
    def measure(self, source: str, *, rasterize: bool, overlay: bool) -> Measurement:
        """Parse and render ``source``; geometry is exact when the renderer measures it."""

    def canvas_size(self) -> tuple[int, int] | None:
        """Canvas size in CSS px for printing; ``None`` reads it from the source."""
        return None

    # ------------------------------------------------------------------
    # Revisions
    # ------------------------------------------------------------------

    def capture(
        self,
        action: str,
        command: Mapping[str, Any] | None = None,
        *,
        rasterize: bool = True,
    ) -> tuple[Revision, CheckReport | None, Measurement]:
        """Measure the current source, run checks, and record a revision.

        ``rasterize=False`` skips the render and overlay images, e.g. when only
        the verdict is needed. Measuring is unaffected.
        """
        # The revision keeps the exact bytes (they are hashed); measuring reads
        # a decoded copy.
        source = self.workspace.source_bytes()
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
            report = run_checks(measurement.scene, self.checks, self.check_context)
            artifacts["scene.json"] = measurement.scene.to_dict()
            artifacts["report.json"] = report.to_dict()
        if measurement.fill is not None:
            artifacts["fill.json"] = measurement.fill
        if measurement.png:
            artifacts["render.png"] = measurement.png
        if measurement.overlay_png:
            artifacts["overlay.png"] = measurement.overlay_png
        # Small status kept in the manifest (see ``RevisionHistory.record``).
        summary = {
            "passed": bool(report and report.passed and not measurement.error),
            "counts": report.counts() if report else None,
            "error": measurement.error,
            "renderer": measurement.backend,
            "geometry": measurement.scene.geometry if measurement.scene else None,
        }
        if (browser := self.renderer.browser_info) is not None:
            summary["browser"] = browser
        revision = self.history.record(
            action=action,
            source_name=self.workspace.source_name,
            source=source,
            artifacts=artifacts,
            summary=summary,
            command=command,
        )
        return revision, report, measurement

    def structured(self, revision: Revision, name: str) -> Any | None:
        """Read a JSON artifact (``scene.json``, ``report.json``, ``fill.json``) of a revision."""
        if name in revision.files:
            return self.history.read_json(revision.index, name)
        return None

    def scene_at(self, index: int) -> Scene | None:
        """Scene of a revision; ``None`` if it has none."""
        data = self.structured(self.history.get(index), "scene.json")
        return Scene.from_dict(data) if data is not None else None

    def sync_baseline(self) -> int:
        """Return the revision holding the current source, recording a ``baseline`` if none does."""
        latest = self._source_unchanged()
        if latest is not None:
            return latest.index
        revision, _, _ = self.capture("baseline")
        return revision.index

    def _source_unchanged(self) -> Revision | None:
        """The latest revision if it holds the current source, else ``None``."""
        latest = self.history.latest()
        if (
            latest is not None
            and latest.source_sha256 == self.workspace.source_sha256()
        ):
            return latest
        return None

    # ------------------------------------------------------------------
    # Toolkit hooks
    # ------------------------------------------------------------------

    def observe(self, *, command: dict[str, Any], result: ToolResult) -> ToolResult:
        """Record the state after a stateful tool and return what the agent sees.

        The tool's own data and images come first; the new revision's
        observation is merged after them and wins on conflicting keys.
        """
        unchanged = self._source_unchanged()
        # A failed call leaves nothing new to record while the source still
        # matches the latest revision.
        if result.is_error and unchanged is not None:
            return result
        # Rendering an unchanged, measured source reuses its revision instead of
        # recording a duplicate.
        if (
            unchanged is not None
            and command["tool"] == "render"
            and self.structured(unchanged, "report.json") is not None
        ):
            observation = self._observation(unchanged)
            observation.data["note"] = (
                f"source unchanged since revision {unchanged.index}"
            )
            return observation
        revision, _, _ = self.capture(command["tool"], command)
        observation = self._observation(revision)
        observation.data = {**result.data, **observation.data}
        observation.images = result.images + observation.images
        return observation

    def _observation(self, revision: Revision) -> ToolResult:
        """Build the agent-facing view of a revision from its stored files.

        ``data`` holds the revision index, ``rendered`` or an ``error``, a scene
        summary and the check report (at most 25 findings, errors first), and
        fill counts when measured; ``images`` holds the render and the ID
        overlay when stored.
        """
        data: dict[str, Any] = {"revision": revision.index}
        scene = self.structured(revision, "scene.json")
        report = self.structured(revision, "report.json")
        error = revision.summary.get("error")
        if error:
            # Without a scene the source itself did not parse; with one, it
            # parsed and the browser failed to render it.
            code = "parse_error" if scene is None else "render_error"
            data["error"] = {"code": code, "message": error}
        else:
            data["rendered"] = True
        images: list[bytes] = []
        if scene is not None and report is not None:
            roles = Counter(item["role"] for item in scene.get("objects", []))
            data["scene"] = {
                "kind": scene.get("kind"),
                "canvas": scene.get("canvas"),
                "geometry": scene.get("geometry"),
                "objects_by_role": dict(roles),
            }
            data["report"] = CheckReport.from_dict(report).to_dict(limit=25)
        fill = self.structured(revision, "fill.json")
        if fill is not None:
            data["fill"] = fill.get("counts")
        for name in ("render.png", "overlay.png"):
            if name in revision.files:
                images.append(self.history.read_bytes(revision.index, name))
        return ToolResult(data=data, images=images)

    def verdict(self) -> Verdict:
        """Judge the current source with this task's checks.

        ``finish`` consults this. The latest revision is reused when it holds
        the current source and has a report; otherwise a revision is recorded
        without images, which the judgement does not need.
        """
        latest = self._source_unchanged()
        if latest is None or self.structured(latest, "report.json") is None:
            latest, _, _ = self.capture("verdict", rasterize=False)
        return self._verdict_of(latest)

    def final_verdict(self) -> Verdict:
        """Verdict of the state a run ends in, as reported in the run record.

        Unlike :meth:`verdict`, the judged revision must include a render when a
        browser is available, so the final state can be reviewed.
        """
        latest = self._source_unchanged()
        if (
            latest is None
            or self.structured(latest, "report.json") is None
            or ("render.png" not in latest.files and self.renderer.name != "null")
        ):
            latest, _, _ = self.capture("final", rasterize=True)
        return self._verdict_of(latest)

    def _verdict_of(self, revision: Revision) -> Verdict:
        """Verdict from a revision's stored report and measurement error."""
        data = self.structured(revision, "report.json")
        # No report means the source could not be measured; that alone fails.
        if data is None:
            message = revision.summary.get("error") or "no report"
            return Verdict(
                passed=False,
                counts={"error": 1, "warning": 0, "info": 0},
                findings=[
                    {"check": "measure", "severity": "error", "message": message}
                ],
                revision=revision.index,
            )
        report = CheckReport.from_dict(data)
        error = revision.summary.get("error")
        findings = report.to_dict()["findings"]
        # A render error fails the verdict even when the checks passed on the
        # scene parsed from source.
        if error:
            findings.insert(
                0, {"check": "render", "severity": "error", "message": error}
            )
        return Verdict(
            passed=report.passed and not error,
            counts=report.counts(),
            findings=findings,
            revision=revision.index,
            geometry=report.geometry,
        )

    def print_pdf(self, revision: int = -1) -> tuple[Revision, PdfOutput]:
        """Print a revision's source to a PDF of the canvas size.

        The PDF is stored with the revision as ``print.pdf``, and the page check
        goes into its summary. Printing works on a copy of the revision's
        snapshot placed beside the workspace source, so relative asset links
        resolve as they do for the live source.
        """
        stored = self.history.get(revision)
        source = self.history.read_bytes(stored.index, stored.source_name)
        suffix = Path(stored.source_name).suffix
        temporary = self.workspace.source_path.with_name(
            f".ph-print-{uuid.uuid4().hex}{suffix}"
        )
        temporary.write_bytes(source)
        try:
            size = self.canvas_size()
            output = self.renderer.print_pdf(
                temporary,
                width=size[0] if size else None,
                height=size[1] if size else None,
            )
        finally:
            temporary.unlink(missing_ok=True)
        if output.pdf is not None:
            stored = self.history.amend(
                stored.index,
                artifacts={"print.pdf": output.pdf},
                summary={
                    "print": {
                        "pages": len(output.pages),
                        "fits_canvas": output.fits_canvas(),
                    }
                },
            )
        return stored, output

    # ------------------------------------------------------------------
    # Tool registration
    # ------------------------------------------------------------------

    def _register_canvas_tools(self) -> None:
        tools = CanvasTools(self)
        self.add_tool(tools.render)
        self.add_tool(tools.restore_revision)
        self.add_tool(tools.view_revision)
        self.add_tool(tools.inspect_objects)
        self.add_tool(tools.diff_revisions)


class CanvasTools:
    """Rendering, history, and inspection tools bound to a ``CanvasToolkit``."""

    def __init__(self, toolkit: CanvasToolkit) -> None:
        self._toolkit = toolkit

    @tool
    def render(self, note: str = "") -> ToolResult:
        """Render the current source ({{source_name}}), record it as a new revision, and return the feedback for this session. Call it after every meaningful change.

        Args:
            note: One line describing what changed since the last render.
        """
        # The capture happens in ``CanvasToolkit.observe``, which runs after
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
        self._toolkit.workspace.write_source(source.decode("utf-8"))
        return ToolResult(data={"restored_from": stored.index})

    @tool(readonly=True)
    def view_revision(self, revision: int = -1, overlay: bool = False) -> ToolResult:
        """Show the stored render of a revision (default: latest).

        Args:
            revision: Revision index; negative values count from the latest.
            overlay: Show the ID overlay instead of the plain render, if stored.
        """
        history = self._toolkit.history
        stored = history.get(revision)
        name = "overlay.png" if overlay else "render.png"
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
        """Return object details (role, box, frame, texts, edge endpoints) from the latest revision.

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
        data: dict[str, Any] = {
            "revision": latest.index,
            "geometry": scene.geometry,
            "objects": objects[:200],
        }
        if missing:
            data["missing_ids"] = missing
        # Edits made outside the toolkit, e.g. with the agent's own file tools,
        # are not measured until the next capture; say when the scene lags.
        if toolkit.workspace.source_sha256() != latest.source_sha256:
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
