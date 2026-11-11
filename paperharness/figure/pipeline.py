"""The figure pipeline: from the user's inputs to a delivered, judged figure.

Each stage leaves its outcome in ``pack.json``, so ``resume`` continues where
a run stopped (``docs/design.md`` §5):

1. :func:`create_pack` copies the inputs and extracts the paper once.
   Evaluation runs mask the paper's own method figure first.
2. :func:`write_spec`: the first agent session writes the spec, which is
   frozen once accepted. A spec the user gives or edits is validated and
   frozen instead (:func:`adopt_user_spec`).
3. :func:`make_draft`: the image model draws the quick version from the
   spec's prompt, with the sketch as its input image. A failure is recorded
   and the run goes on without it; resuming tries it again.
4. :func:`draw`: the second agent session draws ``figure.svg`` under the gate.
5. :func:`deliver` writes the exports, the report, and the result; a figure
   that passed is copied into the paper project. Otherwise the user decides
   (:func:`decide`).
"""

from __future__ import annotations

import math
import shutil
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from paperharness.canvas.render import Renderer
from paperharness.evaluation.result import RunRecord
from paperharness.figure.intent import Asker
from paperharness.figure.prompts import draw_prompts, spec_prompts
from paperharness.figure.report import write_report
from paperharness.figure.spec import FigureSpec, load_spec, spec_hash
from paperharness.figure.spec_toolkit import SpecToolkit
from paperharness.figure.toolkit import GUIDES_DIR, FigureToolkit
from paperharness.fonts import tex_available
from paperharness.imagegen import generate_image
from paperharness.pack import FigureOptions, Pack, new_pack_dir
from paperharness.planner.base import Planner, build_planner
from paperharness.session.control import RunControl
from paperharness.session.history import sha256
from paperharness.session.runner import run_session
from paperharness.sources.paper import Mask, extract_pdf, load_idea, pdf_title
from paperharness.tools.common import IMAGE_SUFFIXES, png_bytes
from paperharness.utils.config import packs_dir
from paperharness.utils.io import (
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)
from paperharness.utils.logging import get_logger
from paperharness.utils.templates import substitute_text

logger = get_logger("pipeline")

TEMPLATE = Path(__file__).resolve().parent / "templates" / "blank.svg"
#: Canvas width in SVG units; the height follows the spec's aspect ratio.
#: Legibility depends only on font size relative to this width, so any width
#: works; 1200 gives the agent room for detail.
CANVAS_WIDTH = 1200
#: Device pixels per canvas unit of ``exports/figure.png``.
EXPORT_SCALE = 2.0
#: Files ``--copy-to`` can produce, by suffix of the target.
COPY_FORMATS = (".pdf", ".png", ".svg")


#: A live event channel (``session.events.EventSink``): ``emit(type, data, **fields)``.
Emit = Callable[[str, Any], None]


@dataclass(frozen=True)
class AgentOptions:
    """Which agent runs the sessions, and how; from the command line."""

    planner: str = "claude_code"
    model: str | None = None
    effort: str | None = None
    allow_bash: bool = False
    #: Tool-call script for the ``scripted`` planner.
    script: Path | None = None
    #: Backend-specific settings (``--planner-option KEY=VALUE``).
    planner_options: Mapping[str, str] = field(default_factory=dict)
    #: Who answers the spec session's clarifying questions; ``None`` runs
    #: without the ``ask_user`` tool. A live object (it may read a terminal),
    #: so it is not a command-line value.
    asker: Asker | None = field(default=None, compare=False)

    def planner_for(
        self, pack: Pack, run_dir: Path, phase: str, extra_dirs: tuple[Path, ...] = ()
    ) -> Planner:
        return build_planner(
            self.planner,
            cwd=pack.root,
            run_dir=run_dir,
            phase=phase,
            extra_dirs=extra_dirs,
            model=self.model,
            effort=self.effort,
            allow_bash=self.allow_bash,
            script=self.script,
            options=self.planner_options,
        )


# ---------------------------------------------------------------------------
# 1. The pack
# ---------------------------------------------------------------------------


def create_pack(
    source: Path,
    *,
    options: FigureOptions,
    sketch: Path | None = None,
    sketch_figure: str | None = None,
    spec: Path | None = None,
    mask: Mask | None = None,
    root: Path | None = None,
) -> Pack:
    """Create a pack from a paper PDF or an idea, and extract it once.

    Args:
        source: A paper PDF, or an idea as Markdown or plain text.
        options: What the user asked for.
        sketch: The user's preliminary drawing as a PNG or JPEG file.
        sketch_figure: The sketch is this figure of the paper, e.g. 'Fig. 2';
            the spec session finds and crops it.
        spec: A spec the user wrote; it is frozen at once and no spec session runs.
        mask: Region of the paper to remove before anyone sees it (evaluation).
        root: Pack directory; defaults to a new one under ``packs_dir()``.

    Raises:
        ValueError: If the inputs do not fit together or the spec is invalid.
    """
    source = source.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"no such file: {source}")
    kind = "pdf" if source.suffix.lower() == ".pdf" else "idea"
    if kind == "idea" and source.suffix.lower() not in (".md", ".txt"):
        raise ValueError(
            f"the input must be a PDF, or an idea as .md or .txt: {source.name}"
        )
    if kind == "idea" and (mask is not None or sketch_figure):
        raise ValueError("--mask and --sketch-figure need a paper PDF")
    if sketch is not None and sketch_figure:
        raise ValueError("give --sketch or --sketch-figure, not both")
    if spec is not None and sketch_figure:
        # Without a spec session, nobody would find and crop the figure.
        raise ValueError(
            "--sketch-figure needs the spec session; give the sketch with --sketch"
        )
    if sketch is not None and (
        sketch.suffix.lower() not in IMAGE_SUFFIXES or not sketch.is_file()
    ):
        raise ValueError(f"the sketch must be a PNG or JPEG file: {sketch}")
    name = (pdf_title(source) if kind == "pdf" else "") or source.stem
    root = (root or new_pack_dir(packs_dir(), name)).resolve()
    sketch_meta = None
    if sketch is not None:
        sketch_meta = {"kind": "image", "source": str(sketch.resolve())}
    elif sketch_figure:
        sketch_meta = {"kind": "paper_figure", "hint": sketch_figure}
    inputs = {
        "kind": kind,
        "source": str(source),
        "sha256": sha256(source.read_bytes()),
        "mask": {"page": mask.page, "box": list(mask.box)}
        if mask is not None
        else None,
        "sketch": sketch_meta,
    }
    pack = Pack.create(root, inputs=inputs, options=options)
    logger.info("extracting %s into %s", source.name, root)
    if kind == "pdf":
        # With a mask, only the redacted copy enters the pack.
        paper = extract_pdf(
            source, out_pdf=pack.pdf_path, out_dir=pack.extracted_dir, mask=mask
        )
    else:
        shutil.copyfile(source, pack.idea_path)
        paper = load_idea(pack.idea_path)
    write_json_atomic(pack.sections_path, paper.to_dict())
    write_text_atomic(pack.paper_path, paper.to_markdown())
    if sketch is not None:
        write_bytes_atomic(pack.sketch_path, png_bytes(sketch))
    pack.save()
    if spec is not None:
        shutil.copyfile(spec, pack.spec_path)
        adopt_user_spec(pack)
    return pack


# ---------------------------------------------------------------------------
# 2-5. The run
# ---------------------------------------------------------------------------


def _enter(stage: str, events: Emit | None, control: RunControl | None) -> None:
    """Start a stage: leave the run if it was stopped, and say the stage began."""
    if control is not None:
        control.raise_if_stopped()
    if events is not None:
        events("stage", {"stage": stage})


def _end(stage: str, events: Emit | None) -> None:
    if events is not None:
        events("stage", {"stage": stage, "done": True})


def run(
    pack: Pack,
    agent: AgentOptions,
    *,
    renderer: Renderer,
    stop_after_spec: bool = False,
    events: Emit | None = None,
    control: RunControl | None = None,
) -> str:
    """Take a pack from where it stands to delivery, and return its status.

    The run stops early at ``new`` when the spec session ends without a frozen
    spec, and at ``spec_ready`` with ``stop_after_spec``.

    Raises:
        ValueError: If the figure was already delivered, or a spec the user
            edited is invalid.
    """
    if pack.meta["result"] is not None:
        raise ValueError(
            f"{pack.root.name} was already delivered ({pack.status}); record your "
            "decision with `paperharness decide`"
        )
    _enter("run", events, control)
    if pack.spec_frozen:
        adopt_user_spec(pack)
    else:
        write_spec(pack, agent, events=events, control=control)
        if not pack.spec_frozen:
            return pack.status
    if stop_after_spec:
        _end("spec", events)
        return pack.status
    spec = load_spec(pack.spec_path)
    _end("spec", events)
    # A quick version that failed is tried again: the endpoint may have been
    # down or misconfigured.
    if (pack.meta["draft"] or {}).get("status") in (None, "failed"):
        _enter("draft", events, control)
        make_draft(pack, spec)
        _end("draft", events)
    record = draw(pack, spec, agent, renderer, events=events, control=control)
    _enter("deliver", events, control)
    deliver(pack, renderer, record)
    _end("deliver", events)
    if events is not None:
        result = pack.meta["result"] or {}
        events(
            "result",
            {
                "status": result.get("status"),
                "revision": result.get("revision"),
                "exports": result.get("exports"),
                "gate_passed": (result.get("verdict") or {}).get("passed"),
                "copied_to": result.get("copied_to"),
            },
        )
    return pack.status


def adopt_user_spec(pack: Pack) -> None:
    """Validate and freeze a spec the user wrote or edited; an unchanged frozen spec stays.

    A changed spec also voids the quick version, which was drawn from the old one.

    Raises:
        ValueError: With every problem listed, if the spec is missing or invalid.
    """
    frozen = pack.meta["spec"]
    if (
        frozen is not None
        and pack.spec_path.is_file()
        and spec_hash(pack.spec_path) == frozen["sha256"]
    ):
        return
    load_spec(pack.spec_path)
    pack.freeze_spec(by="user")
    pack.update(draft=None)
    logger.info("froze the spec the user gave")


def write_spec(
    pack: Pack,
    agent: AgentOptions,
    *,
    events: Emit | None = None,
    control: RunControl | None = None,
) -> RunRecord:
    """The spec session: the agent reads the inputs, asks what only you know, and submits the spec."""
    paper = pack.paper()
    run_dir = pack.new_run_dir("spec")
    toolkit = SpecToolkit(
        pack=pack,
        paper=paper,
        asker=agent.asker,
        trace_path=run_dir / "trace.jsonl",
        events=events,
        control=control,
    )
    try:
        system, user = spec_prompts(
            pack, paper, may_ask=agent.asker is not None, formulas=tex_available()
        )
        record = run_session(
            phase="spec",
            pack=pack,
            run_dir=run_dir,
            toolkit=toolkit,
            planner=agent.planner_for(pack, run_dir, "spec"),
            system_prompt=system,
            user_message=user,
            model=agent.model,
            events=events,
        )
    finally:
        toolkit.close()
    _record_session(pack, record)
    return record


def make_draft(
    pack: Pack, spec: FigureSpec, *, transport: httpx.BaseTransport | None = None
) -> dict[str, Any]:
    """Ask the image model for the quick version; the outcome goes into ``pack.json``.

    The quick version is delivered with the figure but never judged by the
    gate. Without it, the draw session works from the spec and the sketch.
    """
    if not pack.options.draft:
        pack.update(draft={"status": "off"})
        return pack.meta["draft"]
    images = (
        [("sketch.png", pack.sketch_path.read_bytes())]
        if pack.sketch_path.is_file()
        else []
    )
    logger.info("asking the image model for the quick version")
    result = generate_image(
        spec.image_prompt,
        aspect_ratio=spec.aspect_ratio,
        images=images,
        transport=transport,
    )
    # The full provenance, prompt included, stays next to the image.
    write_json_atomic(pack.draft_dir / "draft.json", result.provenance)
    if result.png is not None:
        write_bytes_atomic(pack.draft_path, result.png)
    else:
        logger.warning("no quick version: %s", result.error)
    keys = ("model", "endpoint", "size", "quality", "elapsed_s", "error")
    summary = {
        "status": "ok" if result.png is not None else "failed",
        **{key: result.provenance.get(key) for key in keys},
    }
    pack.update(draft=summary)
    return summary


def ensure_source(pack: Pack, spec: FigureSpec) -> None:
    """Start ``figure.svg`` from the blank template at the spec's aspect ratio."""
    if pack.source_path.is_file():
        return
    width, height = spec.canvas(CANVAS_WIDTH)
    template = TEMPLATE.read_text(encoding="utf-8")
    pack.write_source(
        substitute_text(
            template, {"canvas_width": width, "canvas_height": height}, strict=True
        )
    )


def figure_toolkit(
    pack: Pack,
    spec: FigureSpec | None,
    renderer: Renderer,
    *,
    trace_path: Path | None = None,
    events: Emit | None = None,
    control: RunControl | None = None,
) -> FigureToolkit:
    """The drawing environment of a pack: tools, checks, and the gate.

    With a spec, a pack without ``figure.svg`` starts from the blank template.
    """
    if spec is not None:
        ensure_source(pack, spec)
    return FigureToolkit(
        pack=pack,
        renderer=renderer,
        spec=spec,
        paper=pack.paper(),
        print_width_pt=pack.options.print_width_pt,
        trace_path=trace_path,
        events=events,
        control=control,
    )


def draw(
    pack: Pack,
    spec: FigureSpec,
    agent: AgentOptions,
    renderer: Renderer,
    *,
    events: Emit | None = None,
    control: RunControl | None = None,
) -> RunRecord:
    """The draw session: the agent draws ``figure.svg`` until the gate lets it stop."""
    run_dir = pack.new_run_dir("draw")
    toolkit = figure_toolkit(
        pack,
        spec,
        renderer,
        trace_path=run_dir / "trace.jsonl",
        events=events,
        control=control,
    )
    try:
        width, height = spec.canvas(CANVAS_WIDTH)
        # The smallest font size, in canvas units, that prints at the minimum.
        # Rounded up to a tenth, so the size the prompt states passes the check.
        exact = toolkit.check_context.min_font_pt * width / pack.options.print_width_pt
        min_font = math.ceil(exact * 10) / 10
        system, user = draw_prompts(
            pack,
            pack.paper(),
            spec,
            canvas=(width, height),
            min_font_units=min_font,
            guides_dir=str(GUIDES_DIR),
        )
        record = run_session(
            phase="draw",
            pack=pack,
            run_dir=run_dir,
            toolkit=toolkit,
            planner=agent.planner_for(pack, run_dir, "draw", extra_dirs=(GUIDES_DIR,)),
            system_prompt=system,
            user_message=user,
            model=agent.model,
            events=events,
        )
    finally:
        toolkit.close()
    _record_session(pack, record)
    return record


def _record_session(pack: Pack, record: RunRecord) -> None:
    """Keep a one-line summary of the session in ``pack.json`` for the report."""
    verdict = record.verdict or {}
    summary = {
        "phase": record.phase,
        "run_id": record.run_id,
        "planner": record.planner,
        # The model asked for, else the one the agent reported using.
        "model": record.model or record.planner_stats.get("model"),
        "elapsed_s": record.elapsed_s,
        "agent": (record.agent_finish or {}).get("status"),
        "agent_error": record.agent_error,
        "gate_passed": verdict.get("passed"),
        "gate_refusals": record.gate_refusals,
        "cost_usd": record.planner_stats.get("total_cost_usd"),
    }
    pack.update(sessions=[*pack.meta["sessions"], summary])


# ---------------------------------------------------------------------------
# Delivery and decision
# ---------------------------------------------------------------------------


def deliver(pack: Pack, renderer: Renderer, record: RunRecord) -> None:
    """Export the judged revision, record the result, write the report, and copy if passed."""
    verdict = record.verdict or {"passed": False, "revision": None}
    exports = export_figure(pack, renderer, verdict["revision"])
    passed = bool(verdict["passed"])
    result: dict[str, Any] = {
        "status": "passed" if passed else "needs_decision",
        "revision": verdict["revision"],
        "verdict": verdict,
        "agent_finish": record.agent_finish,
        "agent_error": record.agent_error,
        "gate_refusals": record.gate_refusals,
        "exports": exports,
        "copied_to": None,
        "delivered_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    # Only a figure the gate passed goes into the paper project unasked; any
    # other waits for the user's decision.
    if passed and pack.options.copy_to:
        result["copied_to"] = str(copy_into_project(pack, Path(pack.options.copy_to)))
    pack.update(result=result)
    write_report(pack)


def export_figure(pack: Pack, renderer: Renderer, revision: int | None) -> list[str]:
    """Write ``exports/figure.pdf`` (the gate's print) and ``exports/figure.png`` (a 2x render).

    Returns:
        The pack-relative paths written; a source that could not be measured
        has no exports.
    """
    if revision is None:
        return []
    history = pack.history
    stored = history.get(revision)
    if "scene.json" not in stored.files:
        return []
    pack.exports_dir.mkdir(parents=True, exist_ok=True)
    written = []
    if "print.pdf" in stored.files:
        shutil.copyfile(
            history.path(revision, "print.pdf"), pack.exports_dir / "figure.pdf"
        )
        written.append("exports/figure.pdf")
    source = history.read_bytes(revision, stored.source_name).decode(
        "utf-8", errors="replace"
    )
    output = renderer.render_svg(source, base_dir=pack.root, scale=EXPORT_SCALE)
    if output.png is not None:
        write_bytes_atomic(pack.exports_dir / "figure.png", output.png)
        written.append("exports/figure.png")
    return written


def copy_into_project(pack: Pack, target: Path) -> Path:
    """Copy the delivered figure to ``target``; its suffix picks the file.

    Raises:
        ValueError: If the suffix is not one of :data:`COPY_FORMATS`.
        FileNotFoundError: If that file was not exported.
    """
    sources = {
        ".pdf": pack.exports_dir / "figure.pdf",
        ".png": pack.exports_dir / "figure.png",
        ".svg": pack.source_path,
    }
    source = sources.get(target.suffix.lower())
    if source is None:
        raise ValueError(
            f"the copy target must end in {', '.join(COPY_FORMATS)}: {target}"
        )
    if not source.is_file():
        raise FileNotFoundError(
            f"{source.name} was not exported, so it cannot be copied"
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    logger.info("copied %s to %s", source.name, target)
    return target.resolve()


def decide(
    pack: Pack, choice: str, *, note: str = "", copy_to: Path | None = None
) -> Path | None:
    """Record the user's decision on a delivered figure; accepting copies it into the paper project.

    Returns:
        Where the figure was copied, if it was.

    Raises:
        ValueError: If nothing was delivered yet.
    """
    if pack.meta["result"] is None:
        raise ValueError(f"{pack.root.name} has no delivered figure to decide on yet")
    target = copy_to or (Path(pack.options.copy_to) if pack.options.copy_to else None)
    copied = copy_into_project(pack, target) if choice == "accept" and target else None
    pack.update(
        decision={
            "choice": choice,
            "note": note,
            "copied_to": str(copied) if copied else None,
            "decided_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
    )
    write_report(pack)
    return copied
