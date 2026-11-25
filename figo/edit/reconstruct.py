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

import json
from pathlib import Path
from typing import Any

from figo.canvas.checks import SCENE_CHECKS
from figo.canvas.render import Renderer
from figo.edit import SKILLS_DIR
from figo.edit.fidelity import EDGE, ReconstructContext, measures
from figo.edit.pack import EditPack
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
from figo.figure.prompts import DISCIPLINE, LAYOUT_EXAMPLE
from figo.figure.toolkit import GUIDES_DIR, FigureToolkit
from figo.ocr import TextBox, load_ocr, read_text
from figo.pack import FigureOptions, Pack
from figo.prompt.utils import Numbered, format_prompt
from figo.session.history import sha256
from figo.session.runner import run_session
from figo.skills import SkillTools, catalog, phase_skills
from figo.sources.paper import Paper
from figo.utils.images import image_size
from figo.utils.io import write_json_atomic, write_text_atomic

PHASE = "reconstruct"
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
        system, user = prompts(pack)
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


def prompts(pack: Pack) -> tuple[str, str]:
    """The reconstruct session's system prompt and first message."""
    size = image_size(pack.blueprint_path)
    width, height = canvas_of(size)
    layout_done = pack.layout_frozen
    variables = {
        "pack": pack.root, "width": width, "height": height, "bw": size[0],
        "bh": size[1], "guides": str(GUIDES_DIR), "edge": f"{EDGE:.0%}",
        "example": json.dumps(LAYOUT_EXAMPLE, indent=1),
    }  # fmt: skip
    system = {
        "Role": """
            You are a scientific-figure engineer. The user has a figure only as an image
            and wants it back as editable SVG: the same figure, element by element, its
            layout, text, colors, and look kept exactly. Reproduce it; do not improve it.
        """,
        "Pack": [
            "Working directory: `{{pack}}`.",
            "`blueprint/blueprint.png`: the original, {{bw}} x {{bh}} pixels. "
            "`read_blueprint` shows it, or zooms into a region, with the OCR text lines "
            "and their boxes.",
            "`blueprint/target.json`: the original's text lines as the OCR read them, "
            "frozen: the gate checks every one is written.",
            "`layout.json`: you write it in step 1; it is frozen once submitted."
            if not layout_done
            else "`layout.json`: the frozen layout of the original, already compiled.",
            "`figure.svg`: the source of truth, a {{width}} x {{height}} canvas. "
            + (
                "`submit_layout` writes it; you may edit it only after that."
                if not layout_done
                else "Edit it with your file tools or the operations below."
            ),
            "Guides: `{{guides}}`. Read `svg_conventions.md` before editing the SVG.",
        ],
        "Step 1: the layout": None
        if layout_done
        else [
            "Write `layout.json`: the original as a scene graph, in its pixels "
            "`[x, y, w, h]` (origin top-left). For example:\n\n```json\n{{example}}\n```",
            "`nodes`: each component the original draws, with an id you choose "
            "(`node-encoder`). `box` sits tight on the drawn outline. `shape` defaults to "
            "auto (fitted, or traced when irregular). `lines` is its text as the original "
            "breaks it; omit it to take the OCR's text in the box.",
            "`groups`: frames around several components, with `title_box` on a title the "
            "original draws; `zooms` names the node an inset details. `extras`: other "
            "boxes, `extra-` ids. `labels`: other text (titles, notes, panel letters), "
            "`label-` ids.",
            "`edges`: every arrow the original draws, with `points` from its start "
            "through every bend to its tip; `curve`, `head`, `both`, `block`, `dashed` as "
            "drawn. There is no spec, so leave `implied` empty and `extra` false.",
            "`illustrations`: only pictures, cropped from the original as they are, "
            "`inside` their node or group: photos, natural images, rendered 3D, dense "
            "data plots. A crop may hold no arrow end and no line of text.",
            "`parts`: what is made of flat shapes, drawn as vectors measured from the "
            "pixels: `grid` (token rows, matrices, heatmaps, strips, legend swatches; give "
            "`rows` and `cols`), `stack` (`layers`, and `style` sheets or slices), "
            "`cylinder` (a database). A row whose boxes arrows connect to is nodes.",
            "`font`: the face closest to the original's text, for the whole figure: "
            "`serif` (Times-like), `sans` (Arial- or Helvetica-like), or `sans-modern` "
            "(Inter, geometric).",
            "The `trace-blueprint` skill says how to read the original into this file "
            "(skip its section on the spec).",
            "Check with `preview_layout`, fix what it shows or lists, then call "
            "`submit_layout`: it measures colors, outlines, radii, text sizes, and arrow "
            "widths from the pixels and compiles `figure.svg`.",
        ],
        "Step 2: refine": [
            "After every change to `figure.svg`, the harness renders it, runs the checks, "
            "and records a revision; you get the findings, the original and the render "
            "side by side, and an overlay of every object's ID and box. Look at them.",
            "The `reconstruct-figure` skill says how to compare and refine. A part the "
            "layout missed: `trace_part`; pictures the figure lacks: `place_crop`; simple symbols: `find_icons` "
            "and `place_icon`; details the full view blurs: `compare_region` (the original "
            "and the render zoomed side by side) and `measure_region` (colors, outline, "
            "radius, text size, a line's width and arrowhead, in canvas units); "
            "`inspect_objects`, `diff_revisions`, `restore_revision`, and "
            "`view_revision(compare=True)` as in any figure.",
        ],
        "The gate": [
            "The figure is done only when every check passes:",
            "Fidelity: every line of `target.json` is written as `<text>` near its place "
            "(one character of OCR error allowed); every node and group of the layout "
            "has each edge within {{edge}} of the canvas of its place in the original; "
            "no region the original draws is missing; no crop holds an arrow end or a "
            "line of the original's text.",
            "Layout: nodes do not overlap; text stays inside its frame and off other "
            "text; arrows end on frames; groups contain their members; everything stays "
            "on the canvas; no edge passes through a node or across text.",
            "Assets: every referenced file exists, every `<image>` has a recorded "
            "source. Export: one-page vector PDF with fonts.",
            "`finish`, and ending your turn, are refused while the gate fails, up to three "
            "times; after that the figure goes to the user with its failures listed.",
        ],
        "Workflow": Numbered(
            [
                "Look at the original with `read_blueprint`."
                if not layout_done
                else "Look at the latest revision with `view_revision(compare=True)`.",
                "Write `layout.json`, check it with `preview_layout`, and `submit_layout`."
                if not layout_done
                else None,
                "Compare the compiled figure with the original; fix every error finding.",
                "Bring the look closer to the original, a few objects per edit.",
                "Call `finish`.",
            ]
        ),  # fmt: skip
        "Output discipline": DISCIPLINE,
    }
    user = {
        "Task": "Reproduce the original as `figure.svg` ({{width}} x {{height}}).",
        "Begin": "Read the original, write and submit the layout, then refine until the "
        "gate passes."
        if not layout_done
        else "The layout is frozen; refine `figure.svg` until the gate passes.",
    }
    return format_prompt(system, variables=variables), format_prompt(
        user, variables=variables
    )
