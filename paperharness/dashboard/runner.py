"""Background task runner for dashboard.

Integrates the figure pipeline with the dashboard's async event system.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from paperharness.canvas.render import Renderer, open_renderer
from paperharness.figure import pipeline
from paperharness.figure.pipeline import AgentOptions
from paperharness.pack import FigureOptions, Pack
from paperharness.utils.logging import get_logger

logger = get_logger("dashboard.runner")


async def run_pipeline(
    task_id: str,
    input_path: Path,
    sketch_path: Path | None,
    stop_after_spec: bool,
    event_callback: callable,
) -> dict[str, Any]:
    """Run the figure generation pipeline.

    Args:
        task_id: Unique task identifier.
        input_path: Path to input PDF or markdown.
        sketch_path: Optional sketch image.
        stop_after_spec: Stop after spec generation.
        event_callback: Function to call with events.

    Returns:
        Task result with status and pack path.
    """

    def emit(event_type: str, data: dict[str, Any]) -> None:
        """Emit an event to the dashboard."""
        event_callback(task_id, event_type, data)

    try:
        emit("status", {"status": "initializing"})

        # Create pack
        figure_opts = FigureOptions(
            target_width_cm=17.5,
            sketch=sketch_path,
            stop_after_spec=stop_after_spec,
        )

        pack = Pack.create_figure(input_path, options=figure_opts)
        emit("log", {"message": f"Created pack: {pack.root.name}"})

        # Run pipeline
        agent_opts = AgentOptions(
            planner="claude_code",
            stop_after_spec=stop_after_spec,
        )

        with open_renderer() as renderer:
            emit("status", {"status": "running"})

            # This will be synchronous - wrap in executor
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                _run_sync_pipeline,
                pack,
                agent_opts,
                renderer,
                emit,
            )

        emit("status", {"status": "complete"})
        emit("complete", {
            "pack_path": str(pack.root),
            "pack_name": pack.root.name,
        })

        return {
            "status": "complete",
            "pack_path": str(pack.root),
        }

    except Exception as e:
        logger.exception("Pipeline failed for task %s", task_id)
        emit("status", {"status": "failed"})
        emit("log", {"message": f"Error: {e}"})
        return {
            "status": "failed",
            "error": str(e),
        }


def _run_sync_pipeline(
    pack: Pack,
    agent_opts: AgentOptions,
    renderer: Renderer,
    emit: callable,
) -> None:
    """Run the synchronous pipeline (called in executor)."""

    # Extract if needed
    if not pack.extracted:
        emit("log", {"message": "Extracting content..."})
        pipeline.extract(pack)

    # Generate spec
    if not pack.spec_frozen:
        emit("log", {"message": "Generating spec..."})
        emit("status", {"status": "generating_spec"})
        # TODO: Run spec session
        # spec_result = pipeline.run_spec_session(pack, agent_opts)

    # Generate figure
    if pack.spec_frozen and not agent_opts.stop_after_spec:
        emit("log", {"message": "Drawing figure..."})
        emit("status", {"status": "drawing"})
        # TODO: Run figure session
        # figure_result = pipeline.run_figure_session(pack, agent_opts, renderer)

    emit("log", {"message": "Pipeline complete"})
