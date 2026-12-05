"""The figure pipeline: from the user's inputs to a chosen blueprint.

Each stage leaves its outcome in ``pack.json``, so ``resume`` continues where
a run stopped (``docs/design.md`` §5):

1. :func:`create_pack` creates a paper project, copies its shared paper and
   extracts it once; :func:`add_figure` adds another figure to that project
   without fetching or extracting again. Evaluation runs mask the paper's own
   method figure first.
2. :func:`write_spec`: the first agent session writes the spec, which is
   frozen once accepted. A spec the user gives or edits is validated and
   frozen instead (:func:`adopt_user_spec`). :func:`write_style` then
   chooses each direction's set of library figures and the style it shares
   (:mod:`figo.figure.exemplars`), when the library holds reviewed figures.
3. :func:`make_blueprint`: every configured image model draws every layout
   direction of the spec (with the sketch as input image, if any); OCR
   screens the candidates, and the user picks one or asks for edits
   (:mod:`figo.figure.blueprint`). The run stops if nothing could
   be drawn.
4. :func:`deliver_blueprint` records the chosen blueprint and writes the
   report; the paper line stops there. Editable SVG is made by ``/figo-edit``'s
   reconstruction, which reuses :func:`deliver` and the canvas gate.
"""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from figo.ask import Asker
from figo.canvas.render import Renderer
from figo.figure.blueprint import choose_blueprint, make_candidates
from figo.figure.exemplars import choose_references, styles_missing
from figo.figure.export import copy_into_project, export_figure
from figo.figure.pack import FigureOptions, Pack, Project, figure_dir_name
from figo.figure.prompts import (
    draw_prompts,
    spec_prompts,
    style_prompts,
    with_skills,
)
from figo.figure.report import write_blueprint_report, write_report
from figo.figure.review import ConsultReviewer, Reviewer
from figo.figure.spec import FigureSpec, load_spec
from figo.figure.spec_tools import SpecTools
from figo.figure.style import add_reference, parse_reference, preset
from figo.figure.style_tools import StyleTools
from figo.figure.toolkit import GUIDES_DIR, FigureToolkit
from figo.fonts import get_font_set, tex_available
from figo.fonts.faces import FONT_FAMILY, font_face_css, install_fonts
from figo.imagegen import ImageSettings
from figo.library.store import Library
from figo.memory.keys import layout_of, paper_of
from figo.memory.store import Memory, MemoryStore
from figo.memory.tools import memory_section, select
from figo.planner.base import Consult, Planner, build_planner
from figo.session.events import enter, leave
from figo.session.run_record import RunRecord
from figo.session.runner import run_session
from figo.sources.acquire import Acquired, acquire
from figo.sources.arxiv import ArxivClient
from figo.sources.inputs import PaperInput, classify_input
from figo.sources.latex_pack import render_figures
from figo.sources.paper import Mask, Paper, PaperAuthor, extract_pdf, load_idea
from figo.tools.file_tools import IMAGE_SUFFIXES, png_bytes
from figo.utils.clock import now
from figo.utils.config import get_font_set_name, memory_dir, packs_dir
from figo.utils.images import image_size
from figo.utils.io import (
    fresh_dir,
    read_json,
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)
from figo.utils.logging import get_logger
from figo.utils.placeholders import substitute_text

logger = get_logger("pipeline")

TEMPLATE = Path(__file__).resolve().parent / "templates" / "blank.svg"
#: Canvas width in SVG units; the height follows the spec's aspect ratio.
#: Only proportions matter (the figure is scaled to its printed width), so
#: any width works; 1200 gives the agent room for detail.
CANVAS_WIDTH = 1200


#: A live event channel: ``emit(type, data, **fields)``; under pi, the bridge's.
Emit = Callable[[str, Any], None]


@dataclass(frozen=True)
class AgentOptions:
    """How the sessions run; from the command line."""

    #: Give the agent a shell (``--allow-bash``); the harness cannot guard it.
    allow_bash: bool = False
    #: Who answers the spec session's clarifying questions and picks the
    #: blueprint; ``None`` runs without the ``ask_user`` tool and takes the
    #: best-screened candidate. A live object, so not a command-line value.
    asker: Asker | None = field(default=None, compare=False)
    #: The memory folder the draw session reads; ``None`` is the live one,
    #: ``<home>/memory``, which a passed run also learns into. An evaluation
    #: passes a frozen copy, read only, so its runs stay comparable.
    memory: Path | None = None

    def memories(self, pack: Pack) -> list[Memory]:
        """The records a draw session on ``pack`` may read (``memory.tools.select``)."""
        store = MemoryStore(self.memory or memory_dir())
        return select(store, layout_of(pack), paper_of(pack))

    @property
    def learns(self) -> bool:
        """Whether a passed run merges what it taught into memory."""
        return self.memory is None

    def reviewer(self) -> Reviewer | None:
        """The visual reviewer: a fresh session of the same agent, for backends
        that offer one (:meth:`~figo.planner.base.Planner.consultant`)."""
        consult = self.consultant()
        return ConsultReviewer(consult) if consult is not None else None

    def consultant(self) -> Consult | None:
        from figo.planner.pi import PiPlanner

        return PiPlanner.consultant()

    def planner_for(self, pack: Pack, run_dir: Path, phase: str) -> Planner:
        # The spec and style sessions research the web (the `web-research`
        # skill): related papers and their figures show how to draw the method.
        # Their own tools are guarded; the spec session's shell is not, and the
        # spec's freeze hash still catches a rewrite.
        return build_planner(
            cwd=pack.root,
            run_dir=run_dir,
            phase=phase,
            allow_bash=self.allow_bash or phase == "spec",
            allow_web=phase in ("spec", "style"),
        )


# ---------------------------------------------------------------------------
# 1. The pack
# ---------------------------------------------------------------------------


def figure_options(
    config: Mapping[str, Any],
    *,
    aspect: float | None = None,
    font: str | None = None,
    style_preset: str | None = None,
    **given: Any,
) -> FigureOptions:
    """What the user asked for, completed from ``config.toml`` and checked, so a
    typo fails before any paid session: the aspect ratio (else ``[image]
    aspect``), the font set (else ``[font] set``), and the built-in style.

    Raises:
        ValueError: If one of them is not allowed or does not exist.
    """
    font = font or get_font_set_name(config)
    get_font_set(font)
    if style_preset:
        preset(style_preset)
    return FigureOptions(
        aspect_ratio=ImageSettings.from_config(config).resolve_aspect(aspect),
        font=font,
        style_preset=style_preset or None,
        **given,
    )


def create_pack(
    source: Path | str,
    *,
    options: FigureOptions,
    sketch: Path | None = None,
    sketch_figure: str | None = None,
    spec: Path | None = None,
    mask: Mask | None = None,
    root: Path | None = None,
    arxiv: ArxivClient | None = None,
    references: Sequence[str] = (),
) -> Pack:
    """Create a pack from a paper or an idea, and extract it once.

    Args:
        source: A paper PDF, an arXiv ID or URL, a LaTeX project (a folder, an
            archive, or a ``.tex`` file), or an idea as Markdown or plain text.
        options: What the user asked for.
        sketch: The user's preliminary drawing as a PNG or JPEG file.
        sketch_figure: The sketch is this figure of the paper, e.g. 'Fig. 2';
            the spec session finds and crops it.
        spec: A spec the user wrote; it is frozen at once and no spec session runs.
        mask: Region of the paper to remove before anyone sees it (evaluation).
        root: Pack directory; defaults to a new project under ``packs/paper``.
        arxiv: The arXiv client; tests pass one with a mock transport.
        references: Style reference images (:func:`~figo.figure.style.add_reference`).

    Raises:
        ValueError: If the inputs do not fit together or the spec is invalid.
        ArxivError: If arXiv has no such paper or cannot be reached.
        LatexSourceError: If a LaTeX project has no readable paper in it.
    """
    paper_input = classify_input(source)
    _check_inputs(
        paper_input, sketch=sketch, sketch_figure=sketch_figure, spec=spec, mask=mask
    )
    for given in references:
        parse_reference(given)  # a typo fails before anything is fetched
    with tempfile.TemporaryDirectory(prefix="figo-") as scratch:
        # Everything that can fail or wait on the network happens before the
        # pack directory exists.
        acquired = acquire(paper_input, Path(scratch), client=arxiv)
        project: Project | None = None
        figure_id: str | None = None
        if root is None:
            project = Project.create(
                fresh_dir(packs_dir("paper"), acquired.name),
                source={"kind": acquired.kind, **acquired.meta},
            )
            figure_id = figure_dir_name("method")
            root = project.figures_dir / figure_id
        else:
            root = root.resolve()
        sketch_meta = None
        if sketch is not None:
            sketch_meta = {"kind": "image", "source": str(sketch.resolve())}
        elif sketch_figure:
            sketch_meta = {"kind": "paper_figure", "hint": sketch_figure}
        inputs = {
            "kind": acquired.kind,
            **acquired.meta,
            "mask": {"page": mask.page, "box": list(mask.box)}
            if mask is not None
            else None,
            "sketch": sketch_meta,
        }
        pack = Pack.create(
            root,
            inputs=inputs,
            options=options,
            project_root=project.root if project is not None else None,
        )
        logger.info("extracting %s into %s", acquired.meta["source"], root)
        paper = _extract(pack, acquired, mask)
    write_json_atomic(pack.sections_path, paper.to_dict())
    write_text_atomic(pack.paper_path, paper.to_markdown())
    if sketch is not None:
        write_bytes_atomic(pack.sketch_path, png_bytes(sketch))
    for given in references:
        add_reference(pack, given)
    pack.save()
    if project is not None and figure_id is not None:
        project.add_figure(pack.root, figure_id=figure_id, title=paper.title)
    if spec is not None:
        shutil.copyfile(spec, pack.spec_path)
        adopt_user_spec(pack)
    return pack


def add_figure(
    project: Project,
    *,
    figure: str,
    options: FigureOptions,
    sketch: Path | None = None,
    sketch_figure: str | None = None,
    spec: Path | None = None,
    references: Sequence[str] = (),
) -> Pack:
    """Add another figure to an existing project, reusing its paper and extraction.

    The project root owns ``input/paper.pdf`` (or ``idea.md``) and ``extracted/``;
    the new pack gets its own ``input/`` for the sketch and brief. Nothing is
    fetched or extracted again.

    Raises:
        ValueError: If the project has no extraction, the figure name is empty,
            or the sketch/spec inputs do not fit together.
    """
    title = figure.strip()
    if not title:
        raise ValueError("give the new figure a name, e.g. --figure 'training loop'")
    source = project.meta.get("source") or {}
    kind = source.get("kind", "pdf")
    _check_inputs(
        PaperInput(kind, path=None),
        sketch=sketch,
        sketch_figure=sketch_figure,
        spec=spec,
        mask=None,
    )
    for given in references:
        parse_reference(given)
    sections = project.extracted_dir / "sections.json"
    if not sections.is_file():
        raise ValueError(
            f"the project has no shared extraction: {project.extracted_dir}"
        )
    paper = Paper.from_dict(read_json(sections))
    figure_id = _unique_figure_id(project, figure_dir_name(title))
    root = project.figures_dir / figure_id
    sketch_meta = None
    if sketch is not None:
        sketch_meta = {"kind": "image", "source": str(sketch.resolve())}
    elif sketch_figure:
        sketch_meta = {"kind": "paper_figure", "hint": sketch_figure}
    inputs = {
        **source,
        "kind": kind,
        "mask": None,
        "sketch": sketch_meta,
        "title": paper.title,
    }
    pack = Pack.create(
        root,
        inputs=inputs,
        options=options,
        project_root=project.root,
    )
    logger.info("adding figure %s to %s", figure_id, project.root)
    if sketch is not None:
        write_bytes_atomic(pack.sketch_path, png_bytes(sketch))
    for given in references:
        add_reference(pack, given)
    pack.save()
    project.add_figure(pack.root, figure_id=figure_id, title=title)
    if spec is not None:
        shutil.copyfile(spec, pack.spec_path)
        adopt_user_spec(pack)
    return pack


def _unique_figure_id(project: Project, base: str) -> str:
    """A free ``fig-<slug>`` id, with a numeric suffix if the slug is taken."""
    used = {item["id"] for item in project.figures}
    candidate, index = base, 2
    while candidate in used or (project.figures_dir / candidate).exists():
        candidate = f"{base}-{index}"
        index += 1
    return candidate


def _check_inputs(
    paper_input: PaperInput,
    *,
    sketch: Path | None,
    sketch_figure: str | None,
    spec: Path | None,
    mask: Mask | None,
) -> None:
    """Refuse inputs that do not fit together, before anything is fetched or written."""
    if paper_input.kind in ("idea", "latex") and (mask is not None or sketch_figure):
        what = "an idea" if paper_input.kind == "idea" else "a LaTeX project"
        raise ValueError(
            f"--mask and --sketch-figure need a paper PDF, and {what} has none: "
            "give an arXiv ID or the paper's PDF"
        )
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


def _extract(pack: Pack, acquired: Acquired, mask: Mask | None) -> Paper:
    """Write the acquired paper into the pack's ``input/`` and ``extracted/``."""
    if acquired.idea is not None:
        shutil.copyfile(acquired.idea, pack.idea_path)
        return load_idea(pack.idea_path)
    latex = acquired.latex
    if acquired.pdf is not None:
        # With a mask, only the redacted copy enters the pack. A paper whose text
        # comes from LaTeX needs the PDF for its page images only.
        pdf_paper = extract_pdf(
            acquired.pdf,
            out_pdf=pack.pdf_path,
            out_dir=pack.extracted_dir,
            mask=mask,
            with_text=latex is None,
        )
        paper = latex[0] if latex else pdf_paper
        paper.pages = pdf_paper.pages
        if acquired.record is not None:
            paper.title = acquired.record.title
            if not paper.authors:
                paper.authors = [PaperAuthor(name) for name in acquired.record.authors]
    else:
        assert latex is not None
        paper = latex[0]
    if latex:
        # The paper's own figures are not kept for an evaluation run: the method
        # figure is the answer, and a file in the pack is a file the agent can read.
        render_figures(paper, latex[1], pack.figures_dir, render=mask is None)
    return paper


# ---------------------------------------------------------------------------
# 2-5. The run
# ---------------------------------------------------------------------------


def run(
    pack: Pack,
    agent: AgentOptions,
    *,
    renderer: Renderer,
    stop_after_spec: bool = False,
    stop_after_style: bool = False,
    events: Emit | None = None,
    images: ImageSettings | None = None,
) -> str:
    """Take a pack from where it stands to delivery, and return its status.

    The run stops early at ``new`` when the spec session ends without a frozen
    spec, and at ``spec_ready`` with ``stop_after_spec``, when the style
    session ends without every direction's set, or with ``stop_after_style``.

    Args:
        images: The image models; read from ``config.toml`` when omitted.

    Raises:
        ValueError: If the figure was already delivered, a spec the user
            edited is invalid, or no image model is configured.
        BlueprintError: If no candidate could be drawn.
    """
    if pack.result:
        raise ValueError(
            f"{pack.root.name} was already delivered ({pack.status}); record your "
            "decision with `figo decide`"
        )
    # A missing or broken image configuration fails before any paid session.
    images = images or ImageSettings.from_config()
    enter(events, "prepare")
    if pack.spec_frozen:
        adopt_user_spec(pack)
    else:
        enter(events, "spec")
        write_spec(pack, agent, images, events=events)
        if not pack.spec_frozen:
            leave(events, "spec")
            return pack.status
    if stop_after_spec:
        leave(events, "spec")
        return pack.status
    spec = load_spec(pack.spec_path)
    leave(events, "spec")
    if pack.chosen is None:
        if _needs_style(pack, images.directions):
            enter(events, "style")
            write_style(pack, spec, agent, images, events=events)
            if styles_missing(pack, images.directions):
                return pack.status
            leave(events, "style")
        if stop_after_style:
            return pack.status
        # The user's pick of each direction's reference picture, once per set.
        choose_references(pack, agent.asker, events)
    if pack.chosen is None:
        enter(events, "blueprint")
        make_blueprint(pack, spec, images, agent.asker, events=events)
        leave(events, "blueprint")
    enter(events, "deliver")
    deliver_blueprint(pack)
    leave(events, "deliver")
    if events is not None:
        result = pack.result
        events("result", {"status": result.get("status")})
    return pack.status


def progress(pack: Pack) -> dict[str, Any]:
    """Where a pack stands, for a front end that resumes it: what is done,
    the files that show it, and what the run does next."""
    latest = pack.history.latest()
    render = (
        pack.history.path(latest.index, "render.png")
        if latest is not None and "render.png" in latest.files
        else None
    )
    if pack.result.get("status") == "blueprint_ready":
        upcoming = "the SVG reconstruction: `/figo-edit` on this project"
    elif pack.result:
        upcoming = "nothing: the figure was delivered"
    elif not pack.spec_frozen:
        upcoming = "the spec session"
    elif pack.chosen is None and _needs_style(
        pack, ImageSettings.from_config().directions
    ):
        upcoming = "the style session"
    elif pack.chosen is None:
        upcoming = "the blueprint candidates"
    else:
        upcoming = "the SVG reconstruction: `/figo-edit` on this project"
    shown = {
        "brief": pack.summary_path,
        "blueprint": pack.blueprint_path,
        "render": render,
    }
    return {
        "status": pack.status,
        "next": upcoming,
        **{name: str(path) for name, path in shown.items() if path and path.is_file()},
        "sessions": [
            {
                key: session.get(key)
                for key in ("phase", "elapsed_s", "gate_passed", "cost_usd")
            }
            for session in pack.sessions
        ],
    }


def adopt_user_spec(pack: Pack) -> None:
    """Validate and freeze a spec the user wrote or edited; an unchanged frozen spec stays.

    A changed spec also discards what was drawn from the old one: the
    candidates and blueprint, the layout, and the figure compiled from it
    (earlier revisions stay in the history). ``figure.svg`` restarts from the
    template, so its canvas follows the new spec's aspect ratio.

    Raises:
        ValueError: With every problem listed, if the spec is missing or invalid.
    """
    if pack.spec_frozen and pack.intact("spec"):
        return
    load_spec(pack.spec_path)
    pack.freeze_spec(by="user")
    shutil.rmtree(pack.blueprint_dir, ignore_errors=True)
    pack.layout_path.unlink(missing_ok=True)
    pack.source_path.unlink(missing_ok=True)
    pack.update(blueprint=None, layout=None)
    logger.info("froze the spec the user gave")


def write_spec(
    pack: Pack,
    agent: AgentOptions,
    images: ImageSettings,
    *,
    events: Emit | None = None,
) -> RunRecord:
    """The spec session: the agent reads the inputs, asks what only you know, and submits the spec."""
    paper = pack.paper()
    run_dir = pack.new_run_dir("spec")
    toolkit = SpecTools(
        pack=pack,
        paper=paper,
        asker=agent.asker,
        images=images,
        trace_path=run_dir / "trace.jsonl",
        events=events,
    )
    try:
        system, user = spec_prompts(
            pack,
            paper,
            may_ask=agent.asker is not None,
            formulas=tex_available(),
            images=images,
        )
        planner = agent.planner_for(pack, run_dir, "spec")
        record = run_session(
            phase="spec",
            workdir=pack.root,
            history=pack.history,
            run_dir=run_dir,
            toolkit=toolkit,
            planner=planner,
            system_prompt=with_skills(system, "spec"),
            user_message=user,
            events=events,
        )
    finally:
        toolkit.close()
    record_session(pack, record)
    return record


def _needs_style(pack: Pack, directions: int) -> bool:
    """Whether the style session has work: a direction without its set, and
    reviewed figures in the library to choose from."""
    return bool(styles_missing(pack, directions)) and bool(Library.default().usable())


def write_style(
    pack: Pack,
    spec: FigureSpec,
    agent: AgentOptions,
    images: ImageSettings,
    *,
    events: Emit | None = None,
) -> RunRecord:
    """The style session: each direction's set of library figures and the style it shares."""
    run_dir = pack.new_run_dir("style")
    toolkit = StyleTools(
        pack=pack,
        library=Library.default(),
        own_paper=pack.paper().title,
        directions=images.directions,
        trace_path=run_dir / "trace.jsonl",
        events=events,
    )
    try:
        system, user = style_prompts(pack, spec, directions=images.directions)
        record = run_session(
            phase="style",
            workdir=pack.root,
            history=pack.history,
            run_dir=run_dir,
            toolkit=toolkit,
            planner=agent.planner_for(pack, run_dir, "style"),
            system_prompt=with_skills(system, "style"),
            user_message=user,
            events=events,
        )
    finally:
        toolkit.close()
    record_session(pack, record)
    return record


def make_blueprint(
    pack: Pack,
    spec: FigureSpec,
    images: ImageSettings,
    asker: Asker | None,
    *,
    events: Emit | None = None,
) -> dict[str, Any]:
    """Draw the candidates (unless a previous run did) and have the user choose the blueprint.

    Raises:
        BlueprintError: If no candidate could be drawn.
    """
    if not any(c.get("image") for c in pack.blueprint.get("candidates", [])):
        make_candidates(pack, spec, images, events=events)
    if events is not None:
        events("candidates", {"candidates": pack.blueprint["candidates"]})
    chosen = choose_blueprint(pack, spec, images, asker)
    if events is not None:
        events("blueprint", {"chosen": chosen["name"], "image": chosen["image"]})
    return chosen


def ensure_source(pack: Pack, spec: FigureSpec) -> None:
    """Start ``figure.svg`` from the blank template at the spec's aspect ratio,
    with the text face installed in the pack."""
    start_source(pack, spec.canvas(CANVAS_WIDTH))


def start_source(pack: Pack, canvas: tuple[int, int]) -> None:
    """Start ``figure.svg`` from the blank template on a ``canvas`` of
    (width, height) units, unless it exists, with the text face installed."""
    install_fonts(pack.root)
    if pack.source_path.is_file():
        return
    width, height = canvas
    values = {
        "canvas_width": width,
        "canvas_height": height,
        "font_family": FONT_FAMILY,
        "font_face": font_face_css(),
    }
    template = TEMPLATE.read_text(encoding="utf-8")
    pack.write_source(substitute_text(template, values, strict=True))


def figure_toolkit(
    pack: Pack,
    spec: FigureSpec | None,
    renderer: Renderer,
    *,
    trace_path: Path | None = None,
    events: Emit | None = None,
    reviewer: Reviewer | None = None,
    images: ImageSettings | None = None,
    memory: Sequence[Memory] = (),
) -> FigureToolkit:
    """The drawing environment of a pack: tools, checks, and the gate.

    With a spec, a pack without ``figure.svg`` starts from the blank template.
    """
    if spec is not None:
        ensure_source(pack, spec)
    toolkit = FigureToolkit(
        pack=pack,
        renderer=renderer,
        spec=spec,
        paper=pack.paper(),
        trace_path=trace_path,
        events=events,
        reviewer=reviewer,
        asset_model=images.models[0] if images and images.models else None,
    )
    toolkit.use_memory(memory)
    return toolkit


def draw(
    pack: Pack,
    spec: FigureSpec,
    agent: AgentOptions,
    renderer: Renderer,
    *,
    events: Emit | None = None,
    images: ImageSettings | None = None,
) -> RunRecord:
    """The draw session: the agent draws ``figure.svg`` until the gate lets it stop."""
    run_dir = pack.new_run_dir("draw")
    toolkit = figure_toolkit(
        pack,
        spec,
        renderer,
        trace_path=run_dir / "trace.jsonl",
        events=events,
        reviewer=agent.reviewer(),
        images=images,
        memory=agent.memories(pack),
    )
    try:
        width, height = spec.canvas(CANVAS_WIDTH)
        system, user = draw_prompts(
            pack,
            spec,
            canvas=(width, height),
            guides_dir=str(GUIDES_DIR),
            blueprint_size=image_size(pack.blueprint_path),
        )
        planner = agent.planner_for(pack, run_dir, "draw")
        record = run_session(
            phase="draw",
            workdir=pack.root,
            history=pack.history,
            run_dir=run_dir,
            toolkit=toolkit,
            planner=planner,
            system_prompt=with_skills(system + memory_section(toolkit.memory), "draw"),
            user_message=user,
            events=events,
        )
    finally:
        toolkit.close()
    record_session(pack, record)
    return record


def record_session(pack: Pack, record: RunRecord) -> None:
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
        "code": record.code,
    }
    pack.update(sessions=[*pack.sessions, summary])


# ---------------------------------------------------------------------------
# Delivery and decision
# ---------------------------------------------------------------------------


def deliver_blueprint(pack: Pack) -> dict[str, Any]:
    """Stop a paper run at its chosen blueprint: record it and write the report."""
    chosen = pack.blueprint.get("chosen")
    if not chosen:
        raise ValueError("no blueprint was chosen")
    result = {
        "status": "blueprint_ready",
        "blueprint": chosen,
        "image": pack.relative(pack.blueprint_path),
        "verdict": None,
        "exports": [],
        "copied_to": None,
        "delivered_at": now(),
    }
    pack.update(result=result)
    write_blueprint_report(pack)
    return result


def deliver(pack: Pack, renderer: Renderer, record: RunRecord) -> None:
    """Export the judged revision, record the result, write the report, and copy if passed."""
    verdict = record.verdict or {"passed": False, "revision": None}
    exports, drawio_warnings = export_figure(pack, renderer, verdict["revision"])
    passed = bool(verdict["passed"])
    result: dict[str, Any] = {
        "status": "passed" if passed else "needs_decision",
        "revision": verdict["revision"],
        "verdict": verdict,
        "agent_finish": record.agent_finish,
        "agent_error": record.agent_error,
        "gate_refusals": record.gate_refusals,
        "exports": exports,
        "drawio_warnings": drawio_warnings,
        "copied_to": None,
        "delivered_at": now(),
    }
    # Only a figure the gate passed goes into the paper project unasked; any
    # other waits for the user's decision.
    if passed and pack.options.copy_to:
        result["copied_to"] = str(copy_into_project(pack, Path(pack.options.copy_to)))
    pack.update(result=result)
    slim_revisions(pack, verdict["revision"])
    write_report(pack)


#: Images a revision stores that its source renders again on demand.
REVISION_IMAGES = {"render.png", "overlay.png", "compare.png"}


def slim_revisions(pack: Pack, delivered: int | None) -> None:
    """Keep the images of the revisions worth looking back at, and drop the rest.

    A session records a revision for every edit, each with three images
    (about 1.5 MB): a run of 30 edits left 50 MB. The images serve the agent
    while it works; afterwards only a few states matter: the session's start,
    the compiled layout, each state the visual review saw, and the delivered
    and final ones. Every revision keeps its source, scene, and report.
    """
    history = pack.history
    revisions = history.all()
    if not revisions:
        return
    keep = {revisions[0].index, revisions[-1].index}
    keep |= {r.index for r in revisions if r.action in ("baseline", "submit_layout")}
    keep |= {entry["revision"] for entry in pack.review_rounds}
    if delivered is not None:
        keep.add(delivered)
    freed = history.prune(REVISION_IMAGES, keep=keep)
    logger.info("kept the images of %d of %d revisions (%.0f MB freed)",
                len(keep), len(revisions), freed / 1e6)  # fmt: skip


def decide(
    pack: Pack, choice: str, *, note: str = "", copy_to: Path | None = None
) -> Path | None:
    """Record the user's decision on a delivered figure; accepting copies it into the paper project.

    Returns:
        Where the figure was copied, if it was.

    Raises:
        ValueError: If nothing was delivered yet.
    """
    if not pack.result:
        raise ValueError(f"{pack.root.name} has no delivered figure to decide on yet")
    target = copy_to or (Path(pack.options.copy_to) if pack.options.copy_to else None)
    copied = copy_into_project(pack, target) if choice == "accept" and target else None
    pack.update(
        decision={
            "choice": choice,
            "note": note,
            "copied_to": str(copied) if copied else None,
            "decided_at": now(),
        }
    )
    write_report(pack)
    return copied
