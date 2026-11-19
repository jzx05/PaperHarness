"""FastAPI server for the PaperHarness dashboard.

Four pages share one event stream: New Task creates a pack and runs it, Live
Run follows the run, Results judges the delivered figure, History lists the
packs on disk. A fifth, Library, is where a person reviews the exemplar
library's figures (:mod:`paperharness.library.store`). The stream is the pack's ``.paperharness/events.jsonl``, so a
reloaded page or a restarted dashboard replays the past and follows the
present from the same file (``session.events``).

Everything listens on 127.0.0.1; the file routes serve only files under the
requested pack, so a crafted path cannot reach the rest of the disk.
"""

from __future__ import annotations

import asyncio
import json
import uuid
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from paperharness.dashboard.runner import Task, start_task
from paperharness.figure import pipeline
from paperharness.figure.spec import load_spec, spec_markdown
from paperharness.figure.style import (
    REFERENCE_SUFFIXES,
    add_favorite,
    builtin_styles,
)
from paperharness.library.quality import doubt, flags
from paperharness.library.store import INDEX, Exemplar, Library, Review, library_dir
from paperharness.pack import Pack
from paperharness.session.events import read_events
from paperharness.sources.arxiv import ArxivId
from paperharness.sources.inputs import IDEA_SUFFIXES, LATEX_SUFFIXES
from paperharness.utils.config import load_config, packs_dir
from paperharness.utils.io import read_json
from paperharness.utils.logging import get_logger

logger = get_logger("dashboard")

#: What an upload may be: a paper, an idea, or a LaTeX project as an archive or one file.
UPLOAD_SUFFIXES = (".pdf", *IDEA_SUFFIXES, *LATEX_SUFFIXES)

HOST = "127.0.0.1"
PORT = 8765
#: Seconds between stream keep-alives, so a quiet run does not look dead.
HEARTBEAT_S = 15

#: Tasks started by this process, newest last. Packs on disk fill the rest of
#: History, so a restart loses the in-memory queue, never the record.
TASKS: dict[str, Task] = {}


#: Figures per page of the library review.
LIBRARY_PAGE = 48


class Reviews(BaseModel):
    """The body of ``POST /api/library/review``: a verdict per figure id."""

    reviews: dict[str, Review]


class Favorite(BaseModel):
    """The body of ``POST /api/packs/{name}/favorite``."""

    #: A blueprint candidate; without one the blueprint, else the figure.
    candidate: str | None = None


def create_app() -> FastAPI:
    """Create the FastAPI application."""
    app = FastAPI(title="PaperHarness", version="0.1.0")

    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        html_path = Path(__file__).parent / "templates" / "index.html"
        return html_path.read_text(encoding="utf-8") if html_path.exists() else ""

    # ------------------------------------------------------------------
    # Tasks
    # ------------------------------------------------------------------

    @app.post("/api/tasks")
    async def create_task(
        # FastAPI's file parameters are marker calls, not default values;
        # ruff cannot tell them from a mutable default.
        input_file: UploadFile | None = File(None),  # noqa: B008
        sketch: UploadFile | None = File(None),  # noqa: B008
        references: list[UploadFile] | None = File(None),  # noqa: B008
        style_preset: str = Form(""),
        arxiv: str = Form(""),
        stop_after_spec: bool = Form(False),
        width_cm: float = Form(17.5),
        aspect: float | None = Form(None),
        style: str = Form(""),
        caption: str = Form(""),
        copy_to: str = Form(""),
    ) -> JSONResponse:
        """Upload the inputs and start a run.

        The paper is an uploaded file or an arXiv ID or URL, one of the two. A
        file's kind is read from its suffix: ``.pdf`` is a paper, ``.md`` or
        ``.txt`` an idea, and ``.zip``, ``.tar.gz``, ``.tgz``, or ``.tex`` a LaTeX
        project. ``aspect`` (default ``[image] aspect``) binds the canvas and must
        be one of ``[image] aspects``; ``width_cm`` is recorded for the prompts;
        ``style`` and ``caption`` join the options' style note. ``references``
        are style images (PNG, JPEG, or PDF) and ``style_preset`` names a
        built-in style (``docs/design.md`` §9).
        """
        arxiv = arxiv.strip()
        has_file = input_file is not None and bool(input_file.filename)
        if has_file == bool(arxiv):
            return JSONResponse(
                {"error": "give a paper file or an arXiv ID: one of the two"},
                status_code=400,
            )
        if arxiv and ArxivId.parse(arxiv) is None:
            return JSONResponse(
                {
                    "error": f"not an arXiv ID or URL: {arxiv!r} (for example 2605.11987)"
                },
                status_code=400,
            )
        if has_file:
            suffix = Path(input_file.filename or "").suffix.lower()
            if suffix not in UPLOAD_SUFFIXES:
                return JSONResponse(
                    {
                        "error": "the input must be a PDF, a LaTeX project (.zip, .tar.gz, "
                        ".tgz, or .tex), or an idea as .md or .txt"
                    },
                    status_code=400,
                )
        note = " · ".join(part for part in (style.strip(), caption.strip()) if part)
        try:
            options = pipeline.figure_options(
                load_config(),
                aspect=aspect,
                style_preset=style_preset,
                width_cm=width_cm,
                style=note,
                copy_to=copy_to.strip() or None,
            )
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        uploaded = [
            (item, Path(item.filename).suffix.lower())
            for item in references or []
            if item.filename
        ]
        if any(suffix not in REFERENCE_SUFFIXES for _, suffix in uploaded):
            return JSONResponse(
                {"error": "a style reference must be a PNG, JPEG, or PDF"},
                status_code=400,
            )
        task_id = uuid.uuid4().hex[:8]
        uploads = _uploads_root() / task_id
        uploads.mkdir(parents=True, exist_ok=True)
        source: str | Path = arxiv
        if has_file:
            source = uploads / Path(input_file.filename or "input").name
            source.write_bytes(await input_file.read())
        sketch_path = None
        if sketch is not None and sketch.filename:
            sketch_path = uploads / Path(sketch.filename).name
            sketch_path.write_bytes(await sketch.read())
        reference_paths = []
        for index, (item, suffix) in enumerate(uploaded, 1):
            path = uploads / f"reference-{index}{suffix}"
            path.write_bytes(await item.read())
            reference_paths.append(path)
        task = Task(
            id=task_id,
            source=source,
            sketch_path=sketch_path,
            options=options,
            stop_after_spec=stop_after_spec,
            references=tuple(reference_paths),
        )
        TASKS[task_id] = task
        start_task(task)
        logger.info("task %s started from %s", task_id, task.label)
        return JSONResponse({"task": task.summary()}, status_code=202)

    @app.get("/api/styles")
    async def list_styles() -> JSONResponse:
        """The built-in styles, for the New Task form."""
        return JSONResponse(
            {
                "styles": [
                    {"name": s.name, "title": s.title}
                    for s in builtin_styles().values()
                ]
            }
        )

    @app.post("/api/packs/{name}/favorite")
    async def favorite(name: str, body: Favorite | None = None) -> JSONResponse:
        """Keep a pack's blueprint, or ``{"candidate": "c1"}``, in the favorites."""
        pack = _open_pack(name)
        if pack is None:
            return JSONResponse({"error": "no such pack"}, status_code=404)
        try:
            kept = add_favorite(pack, body.candidate if body else None)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=404)
        return JSONResponse({"favorite": kept.name})

    @app.get("/api/tasks")
    async def list_tasks() -> JSONResponse:
        """In-process tasks, newest first."""
        return JSONResponse({"tasks": [t.summary() for t in reversed(TASKS.values())]})

    @app.get("/api/tasks/{task_id}")
    async def get_task(task_id: str) -> JSONResponse:
        task = TASKS.get(task_id)
        if task is None:
            return JSONResponse({"error": "no such task"}, status_code=404)
        return JSONResponse({"task": task.summary()})

    @app.post("/api/tasks/{task_id}/stop")
    async def stop_task(task_id: str) -> JSONResponse:
        """Ask the run to wind down; tool calls after this are refused."""
        task = TASKS.get(task_id)
        if task is None:
            return JSONResponse({"error": "no such task"}, status_code=404)
        if task.status in ("queued", "running"):
            task.control.stop()
            task.status = "stopping"
        return JSONResponse({"task": task.summary()})

    @app.post("/api/tasks/{task_id}/answer")
    async def answer_task(task_id: str, request: Request) -> JSONResponse:
        """Answer the task's pending question: ``{"id", "option"}`` or ``{"id", "text"}``."""
        task = TASKS.get(task_id)
        if task is None or task.chooser is None:
            return JSONResponse({"error": "no such task"}, status_code=404)
        try:
            body = await request.json()
            option = body.get("option")
            option = int(option) if option is not None else None
        except (ValueError, TypeError, AttributeError):
            return JSONResponse(
                {"error": 'expected {"id", "option"} or {"id", "text"}'},
                status_code=400,
            )
        refused = task.chooser.answer(
            str(body.get("id", "")), option=option, text=str(body.get("text", ""))
        )
        if refused:
            return JSONResponse({"error": refused}, status_code=409)
        return JSONResponse({"task": task.summary()})

    @app.get("/api/tasks/{task_id}/events")
    async def task_events(task_id: str, request: Request) -> EventSourceResponse:
        """Follow one task: replay from ``Last-Event-ID``, then live events.

        The file is the queue, so a reconnect that missed events replays them
        and a second viewer sees the same stream instead of stealing from it.
        """
        task = TASKS.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="no such task")

        async def stream():
            cursor = int(request.headers.get("last-event-id") or 0)
            queue: asyncio.Queue = asyncio.Queue()
            loop = asyncio.get_running_loop()

            def deliver(event: dict[str, Any]) -> None:
                loop.call_soon_threadsafe(queue.put_nowait, event)

            unsubscribe = None
            try:
                while True:
                    path = task.events_path
                    if path is not None:
                        if unsubscribe is None:
                            unsubscribe = _subscribe(task, deliver)
                        for event in read_events(path, after=cursor):
                            cursor = event["seq"]
                            yield _frame(event)
                    if task.status not in ("queued", "running", "stopping"):
                        break
                    try:
                        event = await asyncio.wait_for(queue.get(), HEARTBEAT_S)
                    except TimeoutError:
                        yield {"event": "heartbeat", "data": "{}"}
                        continue
                    if event["seq"] > cursor:
                        cursor = event["seq"]
                        yield _frame(event)
            finally:
                if unsubscribe is not None:
                    unsubscribe()

        return EventSourceResponse(stream())

    # ------------------------------------------------------------------
    # Packs on disk
    # ------------------------------------------------------------------

    @app.get("/api/packs")
    async def list_packs() -> JSONResponse:
        """Every pack under ``packs/``, newest first, readable without a task."""
        return JSONResponse({"packs": [_pack_summary(path) for path in _pack_paths()]})

    @app.get("/api/packs/{name}")
    async def get_pack(name: str) -> JSONResponse:
        """One pack: status, spec, result, report, and its revisions."""
        pack = _open_pack(name)
        if pack is None:
            return JSONResponse({"error": "no such pack"}, status_code=404)
        return JSONResponse(_pack_detail(pack))

    @app.get("/api/packs/{name}/file/{relative:path}")
    async def pack_file(name: str, relative: str) -> Any:
        """A file inside the pack: the render, the exports, the report, the SVG."""
        pack = _open_pack(name)
        if pack is None:
            return JSONResponse({"error": "no such pack"}, status_code=404)
        path = (pack.root / relative).resolve()
        # Serve only what is inside the pack; ``resolve`` defeats ``..``.
        if not path.is_file() or not path.is_relative_to(pack.root):
            return JSONResponse({"error": "no such file"}, status_code=404)
        return FileResponse(path)

    @app.get("/api/packs/{name}/revision/{index}/render")
    async def revision_render(name: str, index: int, overlay: bool = False) -> Any:
        """The render of one revision, or with ``overlay=1`` its object-ID overlay."""
        pack = _open_pack(name)
        if pack is None:
            return JSONResponse({"error": "no such pack"}, status_code=404)
        try:
            revision = pack.history.get(index)
        except (IndexError, KeyError):
            return JSONResponse({"error": "no such revision"}, status_code=404)
        wanted = (
            ("overlay.png", "render.png") if overlay else ("render.png", "overlay.png")
        )
        # The overlay is a second render with ID boxes drawn on top, so it
        # stands in when the plain render is missing; never the reverse.
        for candidate in wanted:
            if candidate in revision.files:
                return FileResponse(pack.history.path(revision.index, candidate))
        return JSONResponse({"error": "that revision has no render"}, status_code=404)

    # ------------------------------------------------------------------
    # Library review
    # ------------------------------------------------------------------

    # Plain functions, not coroutines: FastAPI runs them on its thread pool,
    # so reading the index or an image never blocks the event loop.
    @app.get("/api/library")
    def library_page(
        review: Review = "", source: str = "", offset: int = 0
    ) -> JSONResponse:
        """One page of figures with this review, doubtful ones first."""
        library = _library()
        items = sorted(
            (e for e in library.all() if e.review == review and (not source or e.source == source)),
            key=lambda e: doubt(e.quality),
        )  # fmt: skip
        return JSONResponse({
            "total": len(items),
            "counts": library.review_counts(),
            "sources": sorted({e.source for e in library.all()}),
            "items": [_library_item(e) for e in items[offset : offset + LIBRARY_PAGE]],
        })  # fmt: skip

    @app.get("/api/library/image/{exemplar_id:path}")
    def library_image(exemplar_id: str) -> FileResponse:
        library = _library()
        # Only ids in the index: a crafted id cannot reach another file.
        try:
            library.get(exemplar_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="no such figure") from exc
        return FileResponse(library.image_path(exemplar_id))

    @app.post("/api/library/review")
    def library_review(body: Reviews) -> JSONResponse:
        library = _library()
        library.review(body.reviews)
        return JSONResponse({"counts": library.review_counts()})

    @app.post("/api/packs/{name}/decide")
    async def decide(name: str, request: Request) -> JSONResponse:
        """Accept or reject a delivered figure; accepting may copy it."""
        pack = _open_pack(name)
        if pack is None:
            return JSONResponse({"error": "no such pack"}, status_code=404)
        body = await request.json()
        choice = body.get("choice")
        if choice not in ("accept", "reject"):
            return JSONResponse(
                {"error": "choice must be accept or reject"}, status_code=400
            )
        try:
            copied = pipeline.decide(
                pack,
                choice,
                note=str(body.get("note") or ""),
                copy_to=Path(body["copy_to"]) if body.get("copy_to") else None,
            )
        except (ValueError, OSError) as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        return JSONResponse(
            {"pack": _pack_detail(pack), "copied_to": str(copied) if copied else None}
        )

    return app


#: The library as last read, and the index's modification time then: a page of
#: 48 figures asks for 48 images, and each would otherwise parse the index.
_LIBRARY: dict[str, Any] = {}


def _library() -> Library:
    """The library, read again only when its index changed on disk."""
    root = library_dir()
    index = root / INDEX
    stamp = index.stat().st_mtime_ns if index.is_file() else None
    if _LIBRARY.get("stamp") != stamp or _LIBRARY.get("root") != root:
        _LIBRARY.update(root=root, stamp=stamp, library=Library(root))
    return _LIBRARY["library"]


def _library_item(exemplar: Exemplar) -> dict[str, Any]:
    return {
        "id": exemplar.id,
        "paper": exemplar.paper,
        "caption": exemplar.caption,
        "structure": exemplar.structure,
        "analysis": exemplar.analysis,
        "quality": exemplar.quality,
        "flags": flags(exemplar.quality),
    }


def _frame(event: dict[str, Any]) -> dict[str, Any]:
    """One SSE frame; the event's own type is the SSE event name, its seq the id."""
    return {
        "id": str(event["seq"]),
        "event": str(event.get("type", "message")),
        "data": json.dumps(event, ensure_ascii=False),
    }


def _subscribe(task: Task, deliver: Any) -> Any:
    """Attach a live subscriber once the pack (and its sink) exists."""

    def attach() -> Any:
        if task.sink is None:
            return lambda: None
        return task.sink.subscribe(deliver)

    return attach()


def _pack_paths() -> list[Path]:
    directory = packs_dir()
    if not directory.is_dir():
        return []
    return sorted(
        (path for path in directory.iterdir() if Pack.is_pack(path)),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )


def _pack_summary(root: Path) -> dict[str, Any]:
    try:
        pack = Pack.open(root)
        status = pack.status
    except (OSError, ValueError) as exc:
        logger.debug("unreadable pack %s: %s", root, exc)
        return {
            "name": root.name,
            "status": "unreadable",
            "modified": root.stat().st_mtime,
        }
    return {
        "name": root.name,
        "status": status,
        "modified": root.stat().st_mtime,
        "title": _title(pack),
        "gate_passed": pack.gate_passed,
    }


def _pack_detail(pack: Pack) -> dict[str, Any]:
    meta = pack.meta
    revisions = [
        {
            "index": item.index,
            "action": item.action,
            **{
                key: item.summary.get(key)
                for key in ("passed", "counts", "error")
                if key in item.summary
            },
        }
        for item in pack.history.all()
    ]
    return {
        **_pack_summary(pack.root),
        "inputs": meta["inputs"],
        "options": meta["options"],
        "spec": _spec(pack),
        "blueprint": pack.blueprint or None,
        "sessions": pack.sessions,
        "result": pack.result or None,
        "decision": pack.decision or None,
        "report": _text(pack.report_path),
        "questions": _json(pack.answers_path),
        "revisions": revisions,
        "files": _files(pack),
    }


def _spec(pack: Pack) -> dict[str, Any] | None:
    if not pack.spec_frozen:
        return None
    try:
        spec = load_spec(pack.spec_path)
    except ValueError:
        return None
    return {**spec.model_dump(), "markdown": spec_markdown(spec)}


def _files(pack: Pack) -> dict[str, str | None]:
    """The pack's displayable files, relative to it, or ``None`` where one does
    not exist: the page links these paths and builds none of its own."""
    paths = {
        "source": pack.source_path,
        "render": pack.figure_png_path,
        "pdf": pack.figure_pdf_path,
        "blueprint": pack.blueprint_path,
        "sketch": pack.sketch_path,
        "report": pack.report_path,
    }
    return {
        name: pack.relative(path) if path.is_file() else None
        for name, path in paths.items()
    }


def _title(pack: Pack) -> str:
    try:
        return pack.paper().title
    except (OSError, ValueError):
        return pack.root.name


def _text(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return read_json(path)
    except (OSError, ValueError):
        return None


def _open_pack(name: str) -> Pack | None:
    """A pack by directory name; ``None`` when it is not a pack under ``packs/``."""
    root = packs_dir() / name
    if not name or "/" in name or "\\" in name or not Pack.is_pack(root):
        return None
    try:
        return Pack.open(root)
    except (OSError, ValueError):
        return None


def _uploads_root() -> Path:
    """Where a task's uploaded files wait until ``create_pack`` copies them in."""
    return packs_dir() / ".uploads"


def start_dashboard(port: int = PORT, open_browser: bool = True) -> None:
    """Start the dashboard server; the browser opens once the app is ready.

    Args:
        port: Port to listen on, on 127.0.0.1.
        open_browser: Open the default browser at the dashboard.
    """
    import uvicorn

    url = f"http://{HOST}:{port}"

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # The browser opens after startup, so the first load never races a
        # server that is not listening yet.
        if open_browser:
            webbrowser.open(url)
        logger.info("dashboard listening at %s", url)
        yield

    app = create_app()
    app.router.lifespan_context = lifespan
    uvicorn.run(app, host=HOST, port=port, log_level="warning")
