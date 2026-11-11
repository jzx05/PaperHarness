"""FastAPI server for the PaperHarness dashboard.

Server-Sent Events (SSE) push real-time updates from running tasks.
All routes serve JSON or HTML; no templating engine needed.
"""

from __future__ import annotations

import asyncio
import webbrowser
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse

from paperharness.utils.logging import get_logger

logger = get_logger("dashboard")

# Dashboard runs on localhost only
HOST = "127.0.0.1"
PORT = 8765


def create_app() -> FastAPI:
    """Create the FastAPI application."""
    app = FastAPI(title="PaperHarness Dashboard", version="0.0.1")

    # Static files (CSS, JS)
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    # Routes
    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        """Main dashboard page."""
        html_path = Path(__file__).parent / "templates" / "index.html"
        if html_path.exists():
            return html_path.read_text(encoding="utf-8")
        return "<h1>PaperHarness Dashboard</h1><p>Welcome</p>"

    @app.get("/api/packs")
    async def list_packs() -> dict[str, Any]:
        """List all figure packs."""
        return {"packs": []}

    @app.get("/api/events")
    async def events(request: Request) -> EventSourceResponse:
        """SSE endpoint for real-time updates."""
        async def event_stream():
            while True:
                if await request.is_disconnected():
                    break
                # Heartbeat every 30 seconds
                yield {"event": "ping", "data": "alive"}
                await asyncio.sleep(30)

        return EventSourceResponse(event_stream())

    return app


def start_dashboard(port: int = PORT, open_browser: bool = True) -> None:
    """Start the dashboard server and optionally open it in a browser.

    Args:
        port: Port to listen on (default 8765).
        open_browser: Open the dashboard in the default browser.
    """
    url = f"http://{HOST}:{port}"
    logger.info("Starting dashboard at %s", url)

    if open_browser:
        webbrowser.open(url)

    import uvicorn
    uvicorn.run(create_app(), host=HOST, port=port, log_level="info")
