"""Background task runner for dashboard.

Integrates the figure pipeline with the dashboard's async event system.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Callable

from paperharness.figure import pipeline
from paperharness.pack import FigureOptions, Pack
from paperharness.utils.logging import get_logger

logger = get_logger("dashboard.runner")


async def run_pipeline_task(
    task_id: str,
    input_path: Path,
    sketch_path: Path | None,
    stop_after_spec: bool,
    event_callback: Callable[[str, str, dict[str, Any]], None],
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
        emit("log", {"message": f"Processing {input_path.name}"})

        # Create pack
        figure_opts = FigureOptions(
            target_width_cm=17.5,
            sketch=sketch_path,
            stop_after_spec=stop_after_spec,
        )

        emit("log", {"message": "Creating pack..."})
        pack = Pack.create_figure(input_path, options=figure_opts)
        emit("log", {"message": f"Pack created: {pack.root.name}"})

        # Run pipeline in executor
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            _run_sync_pipeline,
            pack,
            stop_after_spec,
            emit,
        )

        emit("status", {"status": "complete"})
        emit("complete", {
            "pack_path": str(pack.root),
            "pack_name": pack.root.name,
        })

        return result

    except Exception as e:
        logger.exception("Pipeline failed for task %s", task_id)
        emit("status", {"status": "failed"})
        emit("log", {"message": f"Error: {str(e)}"})
        return {"status": "failed", "error": str(e)}


def _run_sync_pipeline(
    pack: Pack,
    stop_after_spec: bool,
    emit: Callable[[str, dict[str, Any]], None],
) -> dict[str, Any]:
    """Run the synchronous pipeline (called in executor)."""

    try:
        # Extract content
        if not pack.extracted:
            emit("log", {"message": "Extracting content from input..."})
            emit("status", {"status": "extracting"})
            pipeline.extract(pack)
            emit("log", {"message": f"Extracted: {len(pack.extraction.text)} chars"})

        # For MVP, extraction is enough to demonstrate
        emit("log", {"message": "Content extraction complete"})

        if stop_after_spec:
            emit("log", {"message": "Stopping after extraction (spec mode)"})
        else:
            emit("log", {"message": "Full pipeline ready"})
            emit("log", {"message": "Note: Spec and figure generation need agent integration"})

        return {
            "status": "complete",
            "pack_path": str(pack.root),
        }

    except Exception as e:
        logger.exception("Sync pipeline failed")
        emit("log", {"message": f"Pipeline error: {str(e)}"})
        raise
