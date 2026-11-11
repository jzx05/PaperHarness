"""FastAPI server for the PaperHarness dashboard.

Server-Sent Events (SSE) push real-time updates from running tasks.
"""

from __future__ import annotations

import asyncio
import json
import tempfile
import uuid
import webbrowser
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse

from paperharness.pack import Pack
from paperharness.utils.config import packs_dir
from paperharness.utils.logging import get_logger

logger = get_logger("dashboard")

HOST = "127.0.0.1"
PORT = 8765

# Active tasks: {task_id: task_info}
active_tasks: dict[str, dict[str, Any]] = {}


def _emit_event(task_id: str, event_type: str, data: dict[str, Any]) -> None:
    """Add an event to the task's pending events queue."""
    if task_id in active_tasks:
        if "pending_events" not in active_tasks[task_id]:
            active_tasks[task_id]["pending_events"] = []
        active_tasks[task_id]["pending_events"].append({
            "type": event_type,
            "data": data,
        })


async def _run_task_pipeline(task_id: str) -> None:
    """Run the pipeline for a task (placeholder for now)."""
    task = active_tasks[task_id]

    try:
        _emit_event(task_id, "status", {"status": "starting"})
        task["status"] = "running"

        # Simulate pipeline steps
        await asyncio.sleep(2)
        _emit_event(task_id, "log", {"message": "Pipeline integration pending"})

        task["status"] = "complete"
        _emit_event(task_id, "status", {"status": "complete"})

    except Exception as e:
        logger.exception("Task %s failed", task_id)
        task["status"] = "failed"
        _emit_event(task_id, "status", {"status": "failed"})
        _emit_event(task_id, "log", {"message": f"Error: {e}"})


def create_app() -> FastAPI:
    """Create the FastAPI application."""
    app = FastAPI(title="PaperHarness", version="0.1.0")

    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        """Main dashboard page."""
        html_path = Path(__file__).parent / "templates" / "index.html"
        return html_path.read_text(encoding="utf-8") if html_path.exists() else ""

    @app.get("/api/packs")
    async def list_packs() -> dict[str, Any]:
        """List all figure packs."""
        packs_directory = packs_dir()
        if not packs_directory.exists():
            return {"packs": []}

        packs = []
        for pack_dir in sorted(packs_directory.iterdir(), reverse=True):
            if not pack_dir.is_dir() or pack_dir.name.startswith("."):
                continue
            try:
                pack = Pack.open(pack_dir)
                packs.append({
                    "id": pack_dir.name,
                    "name": pack_dir.name,
                    "status": getattr(pack.state, "name", "unknown"),
                    "path": str(pack_dir),
                    "date": pack_dir.stat().st_mtime,
                })
            except Exception as e:
                logger.debug("Skip pack %s: %s", pack_dir.name, e)

        return {"packs": packs}

    @app.post("/api/task/new")
    async def create_task(
        input_file: UploadFile = File(...),
        input_type: str = Form(...),
        sketch: UploadFile | None = File(None),
        stop_after_spec: bool = Form(False),
    ) -> JSONResponse:
        """Create a new figure generation task."""
        task_id = str(uuid.uuid4())[:8]
        temp_dir = Path(tempfile.mkdtemp(prefix=f"ph-{task_id}-"))

        # Save uploaded files
        input_path = temp_dir / input_file.filename
        input_path.write_bytes(await input_file.read())

        sketch_path = None
        if sketch:
            sketch_path = temp_dir / sketch.filename
            sketch_path.write_bytes(await sketch.read())

        active_tasks[task_id] = {
            "id": task_id,
            "status": "queued",
            "input_path": str(input_path),
            "sketch_path": str(sketch_path) if sketch_path else None,
            "stop_after_spec": stop_after_spec,
            "logs": [],
            "pending_events": [],
        }

        logger.info("Created task %s: %s", task_id, input_file.filename)

        # Start pipeline in background
        asyncio.create_task(_run_task_pipeline(task_id))

        return JSONResponse({
            "task_id": task_id,
            "status": "queued",
        })

    @app.post("/api/task/{task_id}/stop")
    async def stop_task(task_id: str) -> JSONResponse:
        """Stop a running task."""
        if task_id not in active_tasks:
            return JSONResponse({"error": "Task not found"}, status_code=404)

        active_tasks[task_id]["status"] = "stopped"
        logger.info("Stopped task %s", task_id)

        return JSONResponse({"task_id": task_id, "status": "stopped"})

    @app.get("/api/task/{task_id}")
    async def get_task(task_id: str) -> JSONResponse:
        """Get task status and logs."""
        if task_id not in active_tasks:
            return JSONResponse({"error": "Task not found"}, status_code=404)
        return JSONResponse(active_tasks[task_id])

    @app.get("/api/events")
    async def events(request: Request) -> EventSourceResponse:
        """SSE endpoint for real-time task updates."""
        async def event_stream():
            try:
                while not await request.is_disconnected():
                    # Push pending events for all tasks
                    for task_id, task in list(active_tasks.items()):
                        if events := task.get("pending_events"):
                            for event in events:
                                yield {
                                    "event": event["type"],
                                    "data": json.dumps(event["data"]),
                                }
                            task["pending_events"] = []

                    await asyncio.sleep(1)
            except asyncio.CancelledError:
                pass

        return EventSourceResponse(event_stream())

    return app


def start_dashboard(port: int = PORT, open_browser: bool = True) -> None:
    """Start the dashboard server.

    Args:
        port: Port to listen on.
        open_browser: Open browser automatically.
    """
    url = f"http://{HOST}:{port}"
    logger.info("Dashboard starting at %s", url)

    if open_browser:
        webbrowser.open(url)

    import uvicorn
    uvicorn.run(create_app(), host=HOST, port=port, log_level="warning")
