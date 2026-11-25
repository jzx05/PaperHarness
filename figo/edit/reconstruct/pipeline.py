"""The reconstruct stage: an image redrawn as an editable SVG (``docs/edit.md``).

The image becomes the blueprint of a figure pack of its own,
``<edit pack>/svg/v<N>/`` for version N, and the figure task's draw machinery
reproduces it with no spec: the agent traces it into ``layout.json``, the
compiler measures the pixels and writes ``figure.svg``, and the agent refines
it. What differs from a figure task is what the figure answers to:

- ``blueprint/target.json``: the image's text lines as the OCR reads them,
  frozen when the pack is made (its hash is in ``pack.json``);
- the gate: the figure task's scene checks plus :mod:`figo.edit.fidelity`
  (every line written, every object in its place, no region missing);
- no visual review: the original, not a reviewer's taste, is the standard;
- the skills listed for the ``reconstruct`` phase, here and in the figure task.

It asks the user nothing: the image decides every question.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from figo.canvas.checks import SCENE_CHECKS
from figo.canvas.render import Renderer
from figo.edit import SKILLS_DIR
from figo.edit.pack import EditPack
from figo.edit.reconstruct import PHASE
from figo.edit.reconstruct.gate import ReconstructContext, measures
from figo.edit.reconstruct.prompts import prompts
from figo.evaluation.result import RunRecord
from figo.figure.layout import Scale
from figo.figure.pipeline import (
    CANVAS_WIDTH,
    AgentOptions,
    Emit,
    deliver,
    record_session,
    start_source,
)
from figo.figure.toolkit import FigureToolkit
from figo.ocr import TextBox, load_ocr, read_text
from figo.pack import FigureOptions, Pack
from figo.session.history import sha256
from figo.session.runner import run_session
from figo.skills import SkillTools, catalog, phase_skills
from figo.sources.paper import Paper
from figo.utils.images import image_size
from figo.utils.io import write_json_atomic, write_text_atomic

#: The figure task's scene checks, then the fidelity checks; the blueprint's
#: region warnings stay, as hints of what else looks unlike the original.
CHECKS = (
    *SCENE_CHECKS,
    "text_recall",
    "original_position",
    "original_regions",
    "crop_structure",
    "blueprint_regions",
)


def skills() -> list[Any]:
    """The skills a reconstruction lists: the shared ones and its own."""
    return phase_skills(SKILLS_DIR, PHASE)


def svg_pack(edit: EditPack) -> Pack:
    """The figure pack reconstructing the edit pack's current version; made on
    first use, with the image as blueprint and its text frozen as the targets."""
    version = len(edit.versions) - 1
    root = edit.root / "svg" / f"v{version}"
    if Pack.is_pack(root):
        return Pack.open(root)
    png = edit.current.read_bytes()
    width, height = image_size(edit.current)
    pack = Pack.create(
        root,
        inputs={
            "kind": "image",
            "source": edit.relative(edit.current),
            "version": version,
        },
        options=FigureOptions(aspect_ratio=width / height),
    )
    # The report and the toolkit read the pack's "paper"; an image has none.
    paper = Paper(title=f"{edit.root.name} v{version}")
    write_json_atomic(pack.sections_path, paper.to_dict())
    write_text_atomic(pack.paper_path, paper.to_markdown())
    pack.blueprint_dir.mkdir(parents=True, exist_ok=True)
    pack.blueprint_path.write_bytes(png)
    lines = {
        "blueprint": "original",
        "lines": [line.to_dict() for line in read_text(png)],
    }
    write_json_atomic(pack.blueprint_ocr_path, lines)
    target = write_json_atomic(target_path(pack), lines)
    pack.update(target={"sha256": sha256(target.read_bytes())})
    start_source(pack, canvas_of((width, height)))
    return pack


def target_path(pack: Pack) -> Path:
    return pack.blueprint_dir / "target.json"


def canvas_of(size: tuple[int, int]) -> tuple[int, int]:
    """The canvas, in units, of an image of ``size`` pixels: its aspect ratio."""
    width, height = size
    return CANVAS_WIDTH, max(1, round(CANVAS_WIDTH * height / width))


def toolkit_for(
    pack: Pack,
    renderer: Renderer,
    *,
    trace_path: Path | None = None,
    events: Emit | None = None,
) -> FigureToolkit:
    """The figure toolkit, held to the original instead of a spec."""
    size = image_size(pack.blueprint_path)
    scale = Scale.of(size, canvas_of(size))
    lines = [(line.text, scale.box(line.box)) for line in targets(pack)]
    toolkit = FigureToolkit(
        pack=pack, renderer=renderer, spec=None, paper=None,
        trace_path=trace_path, events=events, checks=CHECKS,
        check_context=ReconstructContext(base_dir=pack.root, lines=lines),
    )  # fmt: skip
    toolkit.add_tool(SkillTools(skills()).read_skill, replace_existing=True)
    # No visual review: the original is the standard.
    toolkit.remove_tools(["answer_review"])
    return toolkit


def targets(pack: Pack) -> list[TextBox]:
    """The frozen target lines.

    Raises:
        ValueError: If ``target.json`` changed since the pack was made.
    """
    path = target_path(pack)
    if sha256(path.read_bytes()) != pack.meta.get("target", {}).get("sha256"):
        raise ValueError(f"{path} changed after it was frozen")
    return load_ocr(path)


def reconstruct(
    pack: Pack,
    agent: AgentOptions,
    renderer: Renderer,
    *,
    events: Emit | None = None,
) -> RunRecord:
    """The reconstruct session, then delivery: exports and the report."""
    run_dir = pack.new_run_dir(PHASE)
    toolkit = toolkit_for(
        pack, renderer, trace_path=run_dir / "trace.jsonl", events=events
    )
    try:
        size = image_size(pack.blueprint_path)
        system, user = prompts(pack, canvas_of(size))
        record = run_session(
            phase=PHASE,
            workdir=pack.root,
            history=pack.history,
            run_dir=run_dir,
            toolkit=toolkit,
            planner=agent.planner_for(pack, run_dir, PHASE),
            system_prompt="\n\n".join(filter(None, [system, catalog(skills())])),
            user_message=user,
            events=events,
        )
        # How faithful the figure came out, for reports and evaluation.
        measured = toolkit.measure(pack.read_source(), rasterize=True, overlay=False)
        if measured.scene is not None:
            context = toolkit.check_context
            context.render = measured.png
            pack.update(fidelity=measures(measured.scene, context))
    finally:
        toolkit.close()
    record_session(pack, record)
    deliver(pack, renderer, record)
    return record
