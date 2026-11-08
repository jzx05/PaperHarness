"""Toolkit base shared by figure and poster tasks.

``CanvasToolkit`` turns the workspace into an observable environment:

* ``capture`` commits the current source as a revision: measure (parse and
  render), run checks, store artifacts. ``render`` and every editing tool end
  with a capture, so each step of the agent leaves an inspectable state.
* Observations are filtered by the harness profile; the stored revision and
  the verdict are not, which keeps profiles comparable.
* Sessions start by syncing a baseline: if the source changed since the last
  revision (a manual edit, another tool), that state is recorded first, so
  agents always edit on top of what the person actually has.
"""

from __future__ import annotations

from abc import abstractmethod
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from paperharness.canvas.checks import CheckContext, CheckReport, run_checks
from paperharness.canvas.diff import diff_scenes
from paperharness.canvas.render import Renderer
from paperharness.canvas.scene import Scene
from paperharness.canvas.workspace import Workspace
from paperharness.session.history import Revision
from paperharness.sources.paper import Paper, PaperTools
from paperharness.tools.base import ToolResult, iter_tools, tool, tool_error
from paperharness.tools.common import FileAccess
from paperharness.tools.profile import HarnessProfile
from paperharness.tools.toolkit import Toolkit, Verdict
from paperharness.utils.logging import get_logger

logger = get_logger("canvas_toolkit")


@dataclass
class Measurement:
    """Result of measuring one source state."""

    scene: Scene | None
    png: bytes | None = None
    overlay_png: bytes | None = None
    error: str | None = None
    backend: str = "null"


class CanvasToolkit(Toolkit):
    """Workspace-backed toolkit with revisions, rendering, checks, and diffs."""

    #: Names of checks run on every capture; set by subclasses.
    checks: Sequence[str] = ()

    def __init__(
        self,
        *,
        workspace: Workspace,
        renderer: Renderer,
        profile: HarnessProfile,
        check_context: CheckContext,
        access: FileAccess,
        paper: Paper | None = None,
        variables: Mapping[str, Any] | None = None,
        trace_path: Path | None = None,
        render_scale: float = 1.0,
    ) -> None:
        super().__init__(
            access=access, profile=profile, variables=variables, trace_path=trace_path
        )
        self.workspace = workspace
        self.history = workspace.history
        self.renderer = renderer
        self.check_context = check_context
        self.render_scale = render_scale
        #: Scenes and reports held back from disk while the profile hides them.
        self._deferred: dict[int, dict[str, Any]] = {}
        self._register_canvas_tools()
        if paper is not None:
            self.add_tools(iter_tools(PaperTools(paper)))
        self.session_baseline = self.sync_baseline()
        self.round_baseline = self.session_baseline
        self.round_instruction: str | None = None

    # ------------------------------------------------------------------
    # Subclass hooks
    # ------------------------------------------------------------------

    @abstractmethod
    def measure(self, source: str, *, rasterize: bool, overlay: bool) -> Measurement:
        """Parse and render ``source``; geometry is exact when the renderer measures it."""

    # ------------------------------------------------------------------
    # Revisions
    # ------------------------------------------------------------------

    def capture(
        self,
        action: str,
        command: Mapping[str, Any] | None = None,
        *,
        rasterize: bool | None = None,
    ) -> tuple[Revision, CheckReport | None, Measurement]:
        """Measure the current source, run checks, and record a revision."""
        source = self.workspace.source_bytes()
        if rasterize is None:
            rasterize = self.profile.render_image or self.profile.overlay
        measurement = self.measure(
            source.decode("utf-8", errors="replace"),
            rasterize=rasterize,
            overlay=self.profile.overlay and rasterize,
        )
        report = None
        if measurement.scene is not None:
            report = run_checks(measurement.scene, self.checks, self.check_context)
        structured: dict[str, Any] = {}
        if measurement.scene is not None:
            structured["scene.json"] = measurement.scene.to_dict()
        if report is not None:
            structured["report.json"] = report.to_dict()
        summary = {
            "passed": bool(report and report.passed and not measurement.error),
            "counts": report.counts() if report else None,
            "error": measurement.error,
            "renderer": measurement.backend,
            "geometry": measurement.scene.geometry if measurement.scene else None,
        }
        # Profiles that hide structured feedback must not leave it where the
        # agent's own file tools can read it: hold it back until the session ends.
        hide = not self.profile.structured_report
        artifacts: dict[str, Any] = {} if hide else dict(structured)
        if measurement.png:
            artifacts["render.png"] = measurement.png
        if measurement.overlay_png:
            artifacts["overlay.png"] = measurement.overlay_png
        visible = (
            {k: summary[k] for k in ("error", "renderer", "geometry")}
            if hide
            else summary
        )
        revision = self.history.record(
            action=action,
            source_name=self.workspace.source_name,
            source=source,
            artifacts=artifacts,
            summary=visible,
            command=command,
        )
        if hide:
            self._deferred[revision.index] = {
                "artifacts": structured,
                "summary": summary,
            }
        return revision, report, measurement

    def structured(self, revision: Revision, name: str) -> Any | None:
        """Read ``scene.json`` or ``report.json`` of a revision, including held-back results."""
        if name in revision.files:
            return self.history.read_json(revision.index, name)
        held = self._deferred.get(revision.index)
        return held["artifacts"].get(name) if held else None

    def flush_deferred(self) -> None:
        """Write held-back scenes, reports, and summaries into their revisions."""
        for index, held in sorted(self._deferred.items()):
            self.history.amend(
                index, artifacts=held["artifacts"], summary=held["summary"]
            )
        self._deferred.clear()

    def close(self) -> None:
        """Persist held-back results so the history is complete after the session."""
        self.flush_deferred()
        super().close()

    def sync_baseline(self) -> int:
        """Record the current source if it differs from the latest revision; return its index."""
        latest = self.history.latest()
        if (
            latest is not None
            and latest.source_sha256 == self.workspace.source_sha256()
        ):
            return latest.index
        action = "baseline" if latest is None else "manual_edit"
        revision, _, _ = self.capture(action)
        return revision.index

    def _source_unchanged(self) -> Revision | None:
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
        unchanged = self._source_unchanged()
        if result.is_error and unchanged is not None:
            return result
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
        """Build the agent-facing view of a revision under the active profile."""
        data: dict[str, Any] = {"revision": revision.index}
        error = revision.summary.get("error")
        if error:
            code = "parse_error" if "parse" in error.lower() else "render_error"
            data["error"] = {"code": code, "message": error}
        else:
            data["rendered"] = True
        images: list[bytes] = []
        scene = self.structured(revision, "scene.json")
        report = self.structured(revision, "report.json")
        if self.profile.structured_report and scene is not None and report is not None:
            roles = Counter(item["role"] for item in scene.get("objects", []))
            data["scene"] = {
                "kind": scene.get("kind"),
                "canvas": scene.get("canvas"),
                "geometry": scene.get("geometry"),
                "objects_by_role": dict(roles),
            }
            data["report"] = CheckReport.from_dict(report).to_dict(limit=25)
        if self.profile.render_image and "render.png" in revision.files:
            images.append(self.history.read_bytes(revision.index, "render.png"))
        if self.profile.overlay and "overlay.png" in revision.files:
            images.append(self.history.read_bytes(revision.index, "overlay.png"))
        return ToolResult(data=data, images=images)

    def verdict(self) -> Verdict:
        """Judge the current source with this task's checks."""
        latest = self._source_unchanged()
        if latest is None or self.structured(latest, "report.json") is None:
            latest, _, _ = self.capture("verdict", rasterize=False)
        return self._verdict_of(latest)

    def final_verdict(self) -> Verdict:
        """Verdict of the final state, recording a rasterized revision for review."""
        latest = self._source_unchanged()
        if (
            latest is None
            or self.structured(latest, "report.json") is None
            or ("render.png" not in latest.files and self.renderer.name != "null")
        ):
            latest, _, _ = self.capture("final", rasterize=True)
        return self._verdict_of(latest)

    def _verdict_of(self, revision: Revision) -> Verdict:
        data = self.structured(revision, "report.json")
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

    # ------------------------------------------------------------------
    # Rounds (continuous editing)
    # ------------------------------------------------------------------

    def begin_round(self, instruction: str) -> None:
        """Start a new instruction round, picking up edits made in between."""
        self.reset_finish()
        self.round_baseline = self.sync_baseline()
        self.round_instruction = instruction

    def scene_at(self, index: int) -> Scene | None:
        data = self.structured(self.history.get(index), "scene.json")
        return Scene.from_dict(data) if data is not None else None

    def edit_metrics(self, base: int, *, targets: Sequence[str] = ()) -> dict[str, Any]:
        """Diff the latest revision against ``base``."""
        latest = self.history.latest()
        before, after = self.scene_at(base), self.scene_at(-1)
        if latest is None or before is None or after is None:
            return {"available": False}
        diff = diff_scenes(before, after)
        return {
            "base_revision": base,
            "final_revision": latest.index,
            **diff.to_dict(targets=targets),
        }

    # ------------------------------------------------------------------
    # Tool registration
    # ------------------------------------------------------------------

    def _register_canvas_tools(self) -> None:
        tools = CanvasTools(self)
        self.add_tool(tools.render)
        self.add_tool(tools.restore_revision)
        if self.profile.render_image:
            self.add_tool(tools.view_revision)
        if self.profile.structured_report:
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
        return ToolResult(data={"note": note} if note else {})

    @tool
    def restore_revision(self, revision: int) -> ToolResult:
        """Restore the source to an earlier revision (undo). The restored state becomes a new revision.

        Args:
            revision: Revision index to restore.
        """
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
        data: dict[str, Any] = {
            "revision": latest.index,
            "geometry": scene.geometry,
            "objects": objects[:200],
        }
        if missing:
            data["missing_ids"] = missing
        if toolkit.workspace.source_sha256() != latest.source_sha256:
            data["stale"] = (
                "the source changed after this revision; call render to refresh"
            )
        return ToolResult(data=data)

    @tool(readonly=True)
    def diff_revisions(self, base: int | None = None, target: int = -1) -> ToolResult:
        """Compare two revisions object by object: added, removed, and changed IDs.

        Args:
            base: Base revision; defaults to the revision this instruction started from.
            target: Target revision; defaults to the latest.
        """
        toolkit = self._toolkit
        base_index = (
            toolkit.round_baseline if base is None else toolkit.history.get(base).index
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
