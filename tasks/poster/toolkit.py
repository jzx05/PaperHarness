"""Poster toolkit: HTML measurement, panel fill, and figure reuse across workspaces.

Frozen while paper2poster is paused (docs/design.md §1): keep it working, don't
extend it.
"""

from __future__ import annotations

import re
import time
from typing import Any

from paperharness.canvas.checks import POSTER_CHECKS
from paperharness.canvas.fill import FillReport, element_sources, fill_report
from paperharness.canvas.html import parse_html_structure, scene_from_probe
from paperharness.canvas.svg import SvgParseError, parse_svg
from paperharness.canvas.toolkit import CanvasToolkit, Measurement
from paperharness.canvas.workspace import Workspace
from paperharness.session.history import sha256
from paperharness.tools.base import ToolResult, tool, tool_error
from paperharness.utils.io import write_bytes_atomic, write_json_atomic


class PosterToolkit(CanvasToolkit):
    """Toolkit for ``poster.html`` workspaces."""

    checks = POSTER_CHECKS

    def __init__(self, *, page_size: tuple[int, int], **kwargs: Any) -> None:
        # Set before the base class records the baseline revision.
        self.page_size = page_size
        super().__init__(**kwargs)
        tools = PosterTools(self)
        self.add_tool(tools.import_figure)
        self.add_tool(tools.measure_fill)

    def canvas_size(self) -> tuple[int, int]:
        return self.page_size

    def measure(self, source: str, *, rasterize: bool, overlay: bool) -> Measurement:
        width, height = self.page_size
        output = self.renderer.render_html(
            self.workspace.source_path,
            width=width,
            height=height,
            scale=self.render_scale,
            rasterize=rasterize,
            overlay=overlay,
        )
        if output.probe is not None:
            return Measurement(
                scene=scene_from_probe(output.probe),
                png=output.png,
                overlay_png=output.overlay_png,
                error=output.error,
                backend=output.backend,
                fill=fill_report(output.fill).to_dict() if output.fill else None,
            )
        # Without a browser only structure is available; that is a limitation
        # of the environment, not an error in the poster.
        scene = parse_html_structure(source)
        scene.width, scene.height = float(width), float(height)
        if output.error:
            scene.warnings.append(output.error)
        return Measurement(scene=scene, backend=output.backend)


class PosterTools:
    """Poster-specific tools."""

    def __init__(self, toolkit: PosterToolkit) -> None:
        self._toolkit = toolkit

    @tool(readonly=True)
    def import_figure(self, workspace: str, name: str = "") -> ToolResult:
        """Copy the current figure of a figure workspace into this poster's assets, recording where it came from, and return markup to place it.

        Args:
            workspace: Path to a PaperHarness figure workspace.
            name: Asset file stem; defaults to the workspace directory name.
        """
        root = self._toolkit.workspace.root.joinpath(workspace).resolve()
        if not Workspace.is_workspace(root):
            return tool_error(
                "not_a_workspace", f"{root} is not a PaperHarness workspace"
            )
        source = Workspace.open(root)
        if source.task != "figure":
            return tool_error("wrong_task", f"{root} is a {source.task!r} workspace")
        stem = re.sub(r"[^A-Za-z0-9_-]+", "-", name or root.name).strip("-") or "figure"
        data = source.source_bytes()
        latest = source.history.latest()
        provenance = {
            "workspace": str(root),
            "source_sha256": sha256(data),
            "latest_revision": latest.index if latest else None,
            "matches_latest_revision": bool(
                latest and latest.source_sha256 == sha256(data)
            ),
            "imported_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        assets = self._toolkit.workspace.assets_dir
        write_bytes_atomic(assets / f"{stem}.svg", data)
        write_json_atomic(assets / f"{stem}.source.json", provenance)
        try:
            labels = [
                o.label
                for o in parse_svg(data.decode("utf-8")).by_role("node")
                if o.label
            ]
        except SvgParseError:
            labels = []
        markup = (
            f'<figure id="figure-{stem}" data-ph-role="figure" data-ph-source="{root.name}">'
            f'<img src="assets/{stem}.svg" alt="{stem}"><figcaption>...</figcaption></figure>'
        )
        return ToolResult(
            data={
                "asset": f"assets/{stem}.svg",
                "provenance": provenance,
                "node_labels": labels,
                "markup": markup,
            }
        )

    @tool(readonly=True)
    def measure_fill(self, revision: int = -1) -> ToolResult:
        """Show how full the panels and columns of a revision are (default: latest). Lists only those outside the target band (content using 90-100% of the height), each with the signed px of content to add (+) or remove (-), and returns the exact source of the panels to edit.

        Args:
            revision: Revision index; negative values count from the latest.
        """
        toolkit = self._toolkit
        stored = toolkit.history.get(revision)
        data = toolkit.structured(stored, "fill.json")
        if data is None:
            return tool_error(
                "no_fill",
                f"revision {stored.index} has no fill measurement; it needs a browser renderer",
            )
        report = FillReport.from_dict(data)
        entries = report.off_band()
        source = toolkit.history.read_bytes(stored.index, stored.source_name)
        targets = [entry["edit"] for entry in entries if entry.get("edit")]
        result: dict[str, Any] = {
            "revision": stored.index,
            "target": "content uses 90-100% of each panel's and each column's height",
            "counts": report.counts(),
            "off_band": entries,
            "sources": element_sources(
                source.decode("utf-8", errors="replace"), targets
            ),
        }
        if not entries:
            result["all_full"] = True
        if toolkit.workspace.source_sha256() != stored.source_sha256:
            result["stale"] = (
                "the source changed after this revision; call render to measure it"
            )
        return ToolResult(data=result)
