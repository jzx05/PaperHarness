"""Prompts of the two agent sessions: writing the spec, then drawing the figure.

Each builder returns ``(system prompt, user message)`` rendered with
:func:`~paperharness.prompt.utils.format_prompt`. Rendering is strict about
``{{placeholders}}``, so text that comes from the user or the paper (the style
note, the spec's labels) is passed as a variable value, which is inserted
as is, never written into a template. Prompts name only tools the session's
toolkit registers.
"""

from __future__ import annotations

import json
from typing import Any

from paperharness.figure.intent import MAX_QUESTIONS, load_brief, load_questions
from paperharness.figure.spec import FigureSpec, extract_spec_formulas, spec_markdown
from paperharness.pack import Pack
from paperharness.prompt.utils import Numbered, format_prompt
from paperharness.sources.paper import Paper, page_image_name

DISCIPLINE = [
    "Before each tool call, state in one sentence what you observed and what you will do.",
    "Do not re-read files you already read in this session unless they changed.",
    "Never edit files under `.paperharness/`, `input/`, `extracted/`, or `draft/`; the harness owns them.",
    "End with `finish(status, summary)` and stop talking after it.",
]

#: The spec format, shown to the agent as one example.
SPEC_EXAMPLE = {
    "title": "Overview of the retrieval-augmented captioner",
    "reading_direction": "left-to-right",
    "aspect_ratio": 2.4,
    "components": [
        {"id": "node-image", "label": "Input image", "kind": "input", "ref": "s3"},
        {
            "id": "node-encoder",
            "label": "Vision encoder",
            "kind": "module",
            "group": "group-encoding",
            "ref": "s3",
            "note": "frozen weights: snowflake icon",
        },
        {
            "id": "node-caption",
            "label": "Caption $\\hat{y}$",
            "kind": "output",
            "ref": "s5",
        },
    ],
    "relations": [
        {"source": "node-image", "target": "node-encoder", "ref": "s3"},
        {
            "source": "group-encoding",
            "target": "node-caption",
            "label": "visual tokens",
            "kind": "flow",
            "ref": "s5",
        },
    ],
    "groups": [{"id": "group-encoding", "label": "Encoding", "ref": "s3"}],
    "sketch": "",
    "sketch_differences": [],
    "image_prompt": "A clean, flat method-overview figure on a white background, reading "
    "left to right: ...",
}


def _inputs(pack: Pack, paper: Paper) -> list[str]:
    """The pack's inputs as prompt bullets."""
    lines = []
    if paper.pages:
        first, last = page_image_name(paper, 1), page_image_name(paper, paper.pages)
        lines += [
            "Paper: `extracted/paper.md`, Markdown whose headings carry section IDs "
            "such as `[s3]`; `paper_outline` and `read_paper` read it by section.",
            f"Page images: `extracted/pages/{first}` to `{last}`, one per page. Look at "
            "the pages with figures, tables, and equations; text extraction misses them.",
        ]
    else:
        lines.append(
            "Idea: `extracted/paper.md`; `paper_outline` and `read_paper` read it by section."
        )
    sketch = pack.sketch or {}
    if sketch.get("kind") == "image":
        lines.append(
            "Sketch: `input/sketch.png`, the user's preliminary drawing of this figure."
        )
    elif sketch.get("kind") == "paper_figure":
        lines.append(
            "Sketch: the user's preliminary drawing is a figure in the paper: "
            "{{sketch_hint}}. Find it in the page images and crop it with "
            "`use_paper_figure`; check the crop it shows you."
        )
    return lines


def _asked_before(pack: Pack) -> str:
    """What an earlier session of this run already asked, for a resumed spec session.

    A resumed session is a new model conversation: it knows nothing of the
    questions and answers ``brief.json`` holds unless the prompt says so. The
    text carries the user's own words, so the caller passes it as a variable,
    never inside a template. Empty when nothing was asked yet.
    """
    brief = load_brief(pack.brief_path)
    if brief is None:
        return ""
    try:
        asked = {item.id: item for item in load_questions(pack.questions_path).questions}
    except ValueError:
        asked = {}
    lines = [
        "An earlier session of this run already asked the user. Their answers stand: "
        "never ask these again, and extend `notes/questions.json` instead of rewriting it "
        "(answers are in `input/brief.json`):"
    ]
    for answer in brief.answers.values():
        question = asked[answer.question_id].question if answer.question_id in asked else answer.question_id
        lines.append(f"- {question} -> {answer.answer}")
    if brief.finished:
        lines.append(
            "The user ended the questions: ask nothing more, and fill the rest from "
            "the inputs and your judgement."
        )
    else:
        pending = [key for key in asked if brief.answered(key) is None]
        if pending:
            lines.append(
                f"Still unanswered in `notes/questions.json`: {', '.join(pending)}. Ask "
                "them with `ask_user`, or drop one if the answers above already settle it."
            )
    return "\n".join(lines)


def spec_prompts(
    pack: Pack, paper: Paper, *, may_ask: bool = False, formulas: bool = True
) -> tuple[str, str]:
    """Prompts of the spec session; with ``may_ask``, it clarifies before writing.

    ``may_ask`` mirrors whether the toolkit registered ``ask_user``: prompts
    name only tools the session has. ``formulas`` says whether this machine can
    typeset them; without it the session is not told to write any.
    """
    options = pack.options
    sketch = pack.sketch or {}
    variables: dict[str, Any] = {
        "pack": pack.root,
        "title": paper.title,
        "width_cm": f"{options.width_cm:g}",
        "style": options.style,
        "sketch_hint": sketch.get("hint", ""),
        "example": json.dumps(SPEC_EXAMPLE, indent=2),
        "max_questions": MAX_QUESTIONS,
        "earlier": _asked_before(pack) if may_ask else "",
    }
    variables["aspect"] = (
        f"Use {options.aspect_ratio:.3g}, the user's choice."
        if options.aspect_ratio is not None
        else "Propose one that suits the layout, e.g. 2.0 to 3.0 for a wide pipeline."
    )
    with_sketch = bool(sketch)
    system = {
        "Role": """
            You are a scientific-figure designer. You read a paper (or an idea) and write
            the spec of its method overview figure: everything the figure must show, before
            anyone draws it. A second session draws the figure from your spec, and the
            harness checks the drawing against it, so the spec is the contract.
        """,
        "Pack": [
            "Working directory: `{{pack}}`. Write `figure_spec.json` and, if you like, notes under `notes/`.",
            *_inputs(pack, paper),
        ],
        "The spec": [
            "`figure_spec.json` is one JSON object, for example:\n\n```json\n{{example}}\n```",
            "`components`: every box of the figure. `id` is `node-` plus lowercase words "
            "joined by dashes; it becomes the SVG id. `label` is the name the paper uses. "
            "Math in a label: when the paper writes a symbol or formula beside a name, put "
            "it in the label as inline LaTeX between `$` signs, e.g. `Latent state $z_t$` or "
            "`Loss $\\mathcal{L}_{total}$`; the words stay outside the dollars, and a plain word "
            "needs none. The drawing session typesets each formula in a TeX font that matches "
            "the figure's text, and formulas are frozen with the spec, so decide them now."
            if formulas
            else None,
            "`kind` is input, output, module, operation, data, loss, or other. `group` is a "
            "group id or omitted. `ref` says where it comes from: a section ID, `sketch`, or "
            "`idea`. `note` holds visual hints: icons, shapes, symbols, emphasis.",
            "`relations`: the arrows, from `source` to `target` (component or group ids), "
            "with `kind` flow, feedback, or optional, and a short `label` only where the "
            "arrow's meaning is not obvious.",
            "`groups`: frames around the components of one stage or module, with `group-` ids.",
            "`aspect_ratio` is the canvas width / height. {{aspect}} "
            "When an answer carries `field: aspect`, the user chose the shape: read "
            "the number from their answer and use exactly that ratio.",
            "`sketch` says where the sketch comes from (e.g. 'Fig. 2 on page 5'); "
            "`sketch_differences` lists each place the sketch and the paper disagree. "
            "Leave both empty without a sketch.",
            "`image_prompt` is the prompt for an image model that draws a quick version of "
            "the figure (see below).",
        ],
        "Clarify first": [
            "{{earlier}}" if may_ask and variables["earlier"] else None,
            "Before the spec, find out what only the user knows: what the figure must "
            "stress, how it should differ from the paper's own method figure, the aspect "
            "ratio, the audience. Read the paper or the idea first; never ask what the "
            "inputs already answer (component names, structure, section numbers) or what "
            "you can decide yourself (shapes, colors, spacing).",
            "Ask what must be settled before drawing, nothing else: a question whose "
            "answer would not change a component, a relation, a label, the layout, or "
            "the image prompt does not belong here.",
            "Write all questions to `notes/questions.json` first, one object per "
            "question: `id` (e.g. `q-aspect`), `question`, `why` (one line on what it "
            "changes), `options` (2 to 4 likely answers), `recommended` (the index you "
            "would choose), and `field` (`\"aspect\"` when the answer is the canvas "
            "width / height, else omitted). At most {{max_questions}}.",
            "Then ask them one at a time with `ask_user(question_id)`, in the order you "
            "wrote them. Read each answer and write the spec from them; do not call "
            "`ask_user` again for an id you already asked.",
            "If an answer opens a question worth asking that the paper cannot settle, "
            "append it to `notes/questions.json` and ask it too.",
            "Stop as soon as every component, relation, label, and the aspect ratio can "
            "be traced to the paper, the idea, the sketch, or an answer. The user may "
            "end the questions early; then fill the rest from the paper and your judgement.",
        ]
        if may_ask
        else None,
        "Rules": [
            "Faithful: every component and relation comes from the paper, the idea, or the "
            "sketch. Invent nothing; use the paper's terms and symbols.",
            "Focused: the method's main components and data flow, usually 5 to 15 "
            "components; leave out what the caption or the text can say.",
            "With a sketch, the sketch decides which parts the figure has and roughly where "
            "they sit; the paper supplies names and details. Where they disagree, follow "
            "the sketch and list the difference."
            if with_sketch
            else None,
            "The image prompt describes the finished figure in English: the reading "
            "direction and layout, each component as a labeled shape with its exact label, "
            "the arrows, the group frames with their titles, and a clean flat style on a "
            "white background. "
            + (
                "Write any math there as plain Unicode symbols (ŷ, z_t, ℒ), never as LaTeX, "
                "which the image model cannot typeset. "
                if formulas
                else ""
            )
            + "80 to 250 words.",
            "The image model receives the sketch as its input image, so the image prompt "
            "asks it to redraw the sketch as a clean, publication-quality figure that keeps "
            "its layout."
            if with_sketch
            else None,
            "Style wanted by the user: {{style}}" if options.style else None,
        ],
        "Workflow": Numbered(
            [
                "Read the outline and the method sections; look at the pages with figures.",
                "Write `notes/questions.json` and ask its questions with `ask_user`, one "
                "call each, then write the spec from the answers."
                if may_ask
                else None,
                "Crop the sketch with `use_paper_figure`."
                if sketch.get("kind") == "paper_figure"
                else None,
                "Write `figure_spec.json`, then call `submit_spec`. Fix every problem it "
                "reports and submit again.",
                "Once `submit_spec` accepts the spec, it is frozen: call `finish`.",
            ]
        ),
        "Output discipline": DISCIPLINE,
    }
    user = {
        "Task": [
            "Paper: {{title}}" if paper.pages else "Idea: {{title}}",
            "Figure: the method overview (framework) figure.",
            "Printed width: {{width_cm}} cm.",
        ],
        "Begin": "Read the inputs, then write and submit the spec."
        if not may_ask
        else "Read the inputs, settle what only the user knows, then write and submit the spec.",
    }
    return format_prompt(system, variables=variables), format_prompt(
        user, variables=variables
    )


def draw_prompts(
    pack: Pack,
    paper: Paper,
    spec: FigureSpec,
    *,
    canvas: tuple[int, int],
    min_font_units: float,
    guides_dir: str,
) -> tuple[str, str]:
    """Prompts of the draw session."""
    options = pack.options
    draft_ok = (pack.meta.get("draft") or {}).get("status") == "ok"
    references = [
        name
        for name, present in (
            ("the sketch", pack.sketch_path.is_file()),
            ("the quick version", draft_ok),
        )
        if present
    ]
    formula_owners = list(extract_spec_formulas(spec))
    variables: dict[str, Any] = {
        "pack": pack.root,
        "width": canvas[0],
        "height": canvas[1],
        "aspect": f"{spec.aspect_ratio:.2f}",
        "width_cm": f"{options.width_cm:g}",
        "min_font": f"{min_font_units:.1f}",
        "guides": guides_dir,
        "spec": spec_markdown(spec),
        "style": options.style,
    }
    system = {
        "Role": """
            You are a scientific-figure engineer. You draw a paper's method figure as SVG
            code. The SVG is the deliverable: people will edit it by hand, so its structure
            matters as much as its look.
        """,
        "Pack": [
            "Working directory: `{{pack}}`. The source of truth is `figure.svg`, a "
            "{{width}} x {{height}} canvas; edit it with your file tools.",
            "`figure_spec.json`: the frozen spec, reproduced below. It is read-only.",
            "`input/sketch.png`: the user's sketch. Follow its structure and layout."
            if pack.sketch_path.is_file()
            else None,
            "`draft/draft.png`: a quick version an image model drew from the spec. Borrow "
            "its layout ideas and palette where they help, never its text."
            if draft_ok
            else None,
            "`extracted/paper.md` and `extracted/pages/`: the paper, for names and symbols."
            if paper.pages
            else "`extracted/paper.md`: the idea.",
            "`assets/`: images the SVG references, by relative path.",
            "Guides: `{{guides}}`. Read `svg_conventions.md` before drawing and "
            "`figure_style.md` before styling: text is regular weight in the canvas's "
            "font and near-black.",
        ],
        "The spec": "{{spec}}",
        "Representation contract": [
            'Each component: `<g id="<component id>" data-ph-role="node" '
            'data-ph-label="<component label>">`, its frame shape first, then its content.',
            'Each relation: `<g id="edge-..." data-ph-role="edge" data-ph-from="<source>" '
            'data-ph-to="<target>">` with one path from the source frame to the target frame.',
            'Each group: `<g id="<group id>" data-ph-role="group">`, a background frame first, '
            "then its members.",
            "`data-ph-label` always carries the spec label; visible text is optional where an "
            "icon or a shape says enough.",
            "Formulas: the labels of "
            + ", ".join(formula_owners)
            + " contain `$...$`. Typeset each formula with `render_formula(latex, font_size)`, "
            "with its LaTeX exactly as written in the label, and paste the fragment it returns "
            "into that component's node as returned (move it with `x` and `y`). Never imitate "
            "math with `<text>` or `<tspan>`: the gate checks that every formula is embedded "
            "this way. `svg_conventions.md` has the details."
            if formula_owners
            else None,
            "Keep IDs stable across edits. No `<foreignObject>`.",
        ],
        "The gate": [
            "The harness judges the figure with six classes of checks; it is done only when "
            "all pass.",
            "Coverage: every spec component, relation, and group is drawn with its id and label.",
            "Layout: nodes do not overlap; text stays inside its frame and off other text; "
            "arrows end on frames; groups contain their members; everything stays on the "
            "canvas; the content spans at least 90% of the canvas width and of its height.",
            "Legibility: all text prints at 6 pt or more at {{width_cm}} cm wide, so "
            "`font-size` is at least {{min_font}} canvas units.",
            "Size: the canvas keeps the spec's aspect ratio, {{aspect}}:1, within 3%.",
            "Assets: every referenced file exists.",
            "Export: the figure prints to a one-page vector PDF of the canvas size with "
            "embedded fonts.",
        ],
        "Feedback": [
            "After each change to `figure.svg`, the harness renders it, runs the checks, and "
            "records a revision; you get the findings. `render` also returns the image and "
            "an overlay of every object's ID and box: look at them.",
            "The browser measures every element, so you never need exact coordinates in "
            "advance: write approximate ones and adjust by the amounts the findings report.",
            "`inspect_objects` lists measured boxes, `diff_revisions` compares revisions, and "
            "`restore_revision` undoes. `set_text`, `set_attributes`, `move_objects`, "
            "`delete_objects`, `add_node`, and `connect` edit objects by ID.",
            "`finish`, and ending your turn, are refused while the gate fails, up to three "
            "times; after that the figure goes to the user with its failures listed.",
        ],
        "Workflow": Numbered(
            [
                "Read the guides"
                + (f"; look at {' and '.join(references)}." if references else "."),
                "Decide the layout in a few lines: the rows and columns each component "
                "goes in, and rough sizes.",
                "Build `figure.svg` in passes, each a separate edit followed by a look at "
                "the findings: first the groups and every node with its label, then the "
                "edges, then icons and finishing touches. Don't compose the whole file in "
                "your head first; the file is the draft.",
                "Fix every error finding, then improve the look; prefer small edits "
                "(`Edit` or the operations above) to rewriting the whole file. Repeat.",
                "Call `finish`.",
            ]
        ),
        "Quality bar": [
            "Faithful to the spec: the labels and arrows it lists, nothing it does not.",
            "Clean: one reading direction, aligned rows and columns, consistent palette, "
            "strokes, and fonts; arrows start and end on frame boundaries and do not cross nodes.",
            "Style wanted by the user: {{style}}" if options.style else None,
        ],
        "Output discipline": DISCIPLINE,
    }
    user = {
        "Task": [
            "Draw the figure the spec describes in `figure.svg` ({{width}} x {{height}}).",
            "Printed width: {{width_cm}} cm.",
        ],
        "Begin": "Read the guides, then draw, look, and iterate until the gate passes.",
    }
    return format_prompt(system, variables=variables), format_prompt(
        user, variables=variables
    )
