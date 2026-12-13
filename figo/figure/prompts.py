"""Prompts of the two agent sessions: writing the spec, then drawing the figure.

Each builder returns ``(system prompt, user message)`` rendered with
:func:`~figo.prompt.render.format_prompt`. Rendering is strict about
``{{placeholders}}``, so text that comes from the user or the paper (the style
note, the spec's labels) is passed as a variable value, which is inserted
as is, never written into a template. Prompts name only tools the session's
toolkit registers.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from figo.ask import MAX_QUESTIONS, load_brief, load_questions
from figo.figure.exemplars import SET_SIZE, SET_TARGET
from figo.figure.pack import Pack
from figo.figure.spec import FigureSpec, extract_spec_formulas, spec_markdown
from figo.figure.style import preferences_block, preferences_text, references_of
from figo.imagegen import ImageSettings, parse_ratio
from figo.prompt.render import Numbered, format_prompt
from figo.skills import Skill, catalog
from figo.skills import phase_skills as shared_phase_skills
from figo.sources.paper import Paper, page_image_name

DISCIPLINE = [
    "Before each tool call, state in one sentence what you observed and what you will do.",
    "Do not re-read files you already read in this session unless they changed.",
    "Never edit files under `.figo/`, `input/`, `extracted/`, or `blueprint/`; the harness owns them.",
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
    "image_prompts": [
        "A method-overview figure reading left to right: an 'Input image' card on the "
        "left feeds a frame titled 'Encoding' that holds ..."
    ],
}


def _inputs(pack: Pack, paper: Paper) -> list[str]:
    """The pack's inputs as prompt bullets."""
    inputs = pack.meta["inputs"]
    lines = []
    if inputs["kind"] == "idea":
        lines.append(
            "Idea: `extracted/paper.md`; `paper_outline` and `read_paper` read it by section."
        )
    else:
        from_latex = inputs.get("text_from") == "latex" or inputs["kind"] == "latex"
        lines.append(
            "Paper: `extracted/paper.md`, Markdown whose headings carry section IDs "
            "such as `[s3]`; `paper_outline` and `read_paper` read it by section."
            + (
                " It was read from the LaTeX source: math is LaTeX between `$` signs, and "
                "a figure or table is a line `[Figure N: caption]`."
                if from_latex
                else ""
            )
        )
    if paper.pages:
        first, last = page_image_name(paper, 1), page_image_name(paper, paper.pages)
        lines.append(
            f"Page images: `extracted/pages/{first}` to `{last}`, one per page. Look at "
            "the pages with figures, tables, and equations; text extraction misses them."
        )
    shown = [figure for figure in paper.figures if figure.images]
    if shown:
        lines.append(
            "Figures: the paper's own figures are files, `extracted/figures/figNN.png` "
            f"({', '.join(str(figure.number) for figure in shown)}), and `paper_outline` lists "
            "each with its caption. Open the ones that show the method, its data, or "
            "examples: a figure file is exact, a page image is not."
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
    references = references_of(pack)
    if references:
        names = ", ".join(f"`references/{path.name}`" for path in references)
        lines.append(
            f"Style references: {names}, images whose look the user wants. They go "
            "to the image model with every request. Look at them and write "
            "`notes/style.md`, the style the image prompts then describe, as the "
            "`image-prompt` skill says; take nothing of their content."
        )
    return lines


def _asked_before(pack: Pack) -> str:
    """What an earlier session of this run already asked, for a resumed spec session.

    A resumed session is a new model conversation: it knows nothing of the
    questions and answers ``brief.json`` holds unless the prompt says so. The
    text carries the user's own words, so the caller passes it as a variable,
    never inside a template. Empty when nothing was asked yet.
    """
    brief = load_brief(pack.answers_path)
    if brief is None:
        return ""
    try:
        asked = {
            item.id: item for item in load_questions(pack.questions_path).questions
        }
    except ValueError:
        asked = {}
    lines = [
        "An earlier session of this run already asked the user. Their answers stand: "
        "never ask these again, and extend `notes/questions.json` instead of rewriting it "
        "(answers are in `input/brief.json`):"
    ]
    for answer in brief.answers.values():
        question = (
            asked[answer.question_id].question
            if answer.question_id in asked
            else answer.question_id
        )
        lines.append(f"- {question} -> {answer.answer}")
    summary = pack.summary
    if summary.get("confirmed"):
        lines.append(
            "The user confirmed `notes/brief.md`; write the spec from it (confirm again "
            "if you change it)."
        )
    elif summary.get("correction"):
        lines.append(
            f"The user corrected `notes/brief.md`: {summary['correction']}. Update it and "
            "call `confirm_brief` again."
        )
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


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------

#: The task's skills, one directory each. Prompts state each session's task,
#: tools, and the rules the harness checks; skills hold the craft: how to ask,
#: distill, trace, lay out, and style. A session's prompt lists the skills its
#: phase names (``metadata.phases``) and the agent reads them with
#: ``read_skill`` (:mod:`figo.skills`).
SKILLS_DIR = Path(__file__).resolve().parent / "skills"


def phase_skills(phase: str) -> list[Skill]:
    """The skills the ``spec`` or ``draw`` session lists."""
    return shared_phase_skills(SKILLS_DIR, phase)


def with_skills(system: str, phase: str) -> str:
    """``system``, followed by the catalog of the session's skills."""
    return "\n\n".join(filter(None, [system, catalog(phase_skills(phase))]))


def spec_prompts(
    pack: Pack,
    paper: Paper,
    *,
    may_ask: bool = False,
    formulas: bool = True,
    images: ImageSettings | None = None,
) -> tuple[str, str]:
    """Prompts of the spec session; with ``may_ask``, it clarifies before writing.

    ``may_ask`` mirrors whether the toolkit registered ``ask_user``: prompts
    name only tools the session has. ``formulas`` says whether this machine can
    typeset them; without it the session is not told to write any. ``images``
    sets how many image prompts to write and the ratios the canvas may take.
    """
    images = images or ImageSettings()
    directions = images.directions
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
        "directions": directions,
        "earlier": _asked_before(pack) if may_ask else "",
    }
    if options.aspect_ratio is not None:
        aspect = f"Use {options.aspect_ratio:.3g}, the user's choice."
    elif may_ask:
        aspect = (
            "The user has not settled it: ask it with `ask_user` (a question with "
            "`field: aspect` whose options are the allowed ratios that suit the "
            "layout best, recommending the one the input suggests if any, e.g. a "
            "wide ratio for a pipeline; name every allowed ratio in `why`); "
            "`submit_spec` refuses the spec until it is asked."
        )
    else:
        aspect = "Propose one that suits the layout, e.g. a wide ratio for a pipeline."
    if options.aspect_ratio is None and images.aspects:
        # The image models draw only some shapes (Gemini: its ratio tiers); a
        # canvas of another shape would stretch the blueprint onto it.
        ratios = ", ".join(
            f"{item} ({parse_ratio(item):.3g})" for item in images.aspects
        )
        aspect = (
            f"It must be one of the ratios the image models draw: {ratios}. {aspect}"
        )
    variables["aspect"] = aspect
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
            "Math in a label, sparingly: only the few symbols a reader must recognize to "
            "follow the method, and at most one or two short equations where one is the "
            "clearest name for a step; most of the paper's symbols and equations stay in "
            "the paper, and arrows rarely need one. Write each as inline LaTeX between `$` "
            "signs, e.g. `Latent state $z_t$`; the words stay outside the dollars. Every "
            "formula in the spec must then be typeset into the figure, and formulas are "
            "frozen with the spec, so decide them now."
            if formulas
            else None,
            "`kind` is input, output, module, operation, data, loss, or other. `ref` says "
            "where it comes from: a section ID, `sketch`, or `idea`. `note` holds visual "
            "hints: icons, shapes, symbols, emphasis.",
            "`relations`: what flows from `source` to `target` (component or group ids), "
            "with `kind` flow, feedback, or optional, and a short `label` only where the "
            "arrow's meaning is not obvious. Only what a reader must see to follow the "
            "method: a part inside its stage, or one card beside the next, often says "
            "it without an arrow.",
            "`groups`: the named stages or modules, with `group-` ids and their titles. "
            "Which components each holds, and any zoom-in inset, follow the drawing: the "
            "draw session decides them from the chosen blueprint.",
            "`aspect_ratio` is the canvas width / height. {{aspect}} "
            "When an answer carries `field: aspect`, the user chose the shape: read "
            "the number from their answer and use exactly that ratio.",
            "`sketch` says where the sketch comes from (e.g. 'Fig. 2 on page 5'); "
            "`sketch_differences` lists each place the sketch and the paper disagree. "
            "Leave both empty without a sketch.",
            "`image_prompts` holds exactly {{directions}} prompt(s) for image models; "
            "each draws the whole figure, and the user picks the best drawing as the "
            "blueprint the SVG reproduces (see below).",
        ],
        "Clarify first": [
            "{{earlier}}" if may_ask and variables["earlier"] else None,
            "Before the spec, settle what only the user knows; the `intent` skill says "
            "what to ask, how, and when to stop. Read what the inputs answer; ask every "
            "content or composition choice they leave open or contradict. Style (colors, "
            "weights, spacing) is yours. Never guess a spec field: an unresolved "
            "component, relation, label, formula, aspect ratio, or exclusion is a "
            "question or an Assumption in the brief.",
            'Write all questions to `notes/questions.json` first, as `{"questions": '
            "[...]}` with one object per question: `id` (e.g. `q-aspect`), `question`, "
            "`why` (one line on what it changes), `options` (2 to 4 likely answers), "
            "`recommended` (the index you "
            'would choose), and `field` (`"aspect"` when the answer is the canvas '
            "width / height, else omitted). At most {{max_questions}}.",
            "Ask them one at a time with `ask_user(question_id)`, in the order you wrote "
            "them; never ask an id twice. A question an answer opens is appended to "
            "`notes/questions.json` and asked too. The user may end the questions early.",
            "Then write `notes/brief.md`, the distilled summary the `intent` skill "
            "describes, with an `## Assumptions` section (`- None` when none), and show "
            "it with `confirm_brief` until the user confirms it and accepts any listed "
            "assumptions. The spec and its image prompts follow that summary; "
            "`submit_spec` refuses a spec without a confirmed, unchanged summary and "
            "accepted assumptions.",
        ]
        if may_ask
        else None,
        "Rules": [
            "Faithful: every component and relation comes from the paper, the idea, or the "
            "sketch. Invent nothing; use the paper's terms and symbols.",
            "Research first, every time: before the brief, look up how others drew "
            "this method as the `web-research` skill says: the closest prior work or "
            "a baseline's method figure, and each concrete thing the figure draws. "
            "`web_search` finds papers (OpenAlex) and pages (Bing); `web_fetch` opens "
            "one into `notes/web/`; `bash` also has network access. Cite what you "
            "opened in `notes/sources.md`, or say under `## Searched` which queries "
            "found nothing usable. Content taken from the web enters the spec only "
            "through a confirmed brief.",
            "Focused: the spec holds the brief's `Must show` components (usually 5 "
            "to 15); the caption carries its `Supporting` parts. Keep the mechanism "
            "that makes the method new; cut what only labels or decorates.",
            "With a sketch, the sketch decides which parts the figure has and roughly where "
            "they sit; the paper supplies names and details. Where they disagree, follow "
            "the sketch and list the difference."
            if with_sketch
            else None,
            "Image prompts are in English, written as the `image-prompt` skill says: "
            "for every component, what is drawn inside and beside it and how large it "
            "is next to its neighbors, with the new mechanism as a small picture. The "
            "image model gets the look elsewhere, so describe no palette, finish, "
            "backdrop, or arrow shape. `submit_spec` returns a prompt with fewer than "
            "40 words per component (at most 600 asked), one that asks for an "
            "excluded look, or one that labels anything with words the spec does "
            "not name."
            + (
                " Write math in them as plain Unicode symbols (ŷ, z_t, ℒ, x²), never as "
                "LaTeX, which the image model cannot typeset. Every formula of the spec's "
                "labels must be drawn, so a formula the figure leaves out stays out of "
                "the labels too."
                if formulas
                else ""
            ),
            "With more than one prompt, give each a different one of the layout skills "
            "listed (`layout-*`) and the same content, so the user compares layouts. "
            "Pick the ones that fit the method, best first."
            if directions > 1
            else None,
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
                "call each."
                if may_ask
                else None,
                "Write `notes/brief.md`, the distilled summary, and confirm it with "
                "`confirm_brief`."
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


def style_prompts(pack: Pack, spec: FigureSpec, *, directions: int) -> tuple[str, str]:
    """Prompts of the style session, after the spec is frozen: one set of
    library figures per direction, and the style it shares."""
    prompts = "\n\n".join(
        f"{number}. {prompt}"
        for number, prompt in enumerate(spec.image_prompts[:directions], 1)
    )
    preferences = preferences_text()
    variables = {
        "pack": pack.root, "title": spec.title, "prompts": prompts,
        "directions": directions, "target": SET_TARGET,
        "low": SET_SIZE[0], "high": SET_SIZE[1],
        # Through a variable: the user's file is never parsed as a template.
        "preferences": preferences_block(preferences) if preferences else "",
    }  # fmt: skip
    system = {
        "Role": """
            You are a scientific-figure designer. The spec of a method figure is frozen;
            image models will draw it once per layout direction. For each direction you
            choose a set of other papers' figures in that layout, and write down the
            style they share, which the image model then follows.
        """,
        "Pack": [
            "Working directory: `{{pack}}`. `figure_spec.json` is frozen: read it, never "
            "change it.",
        ],
        "Workflow": Numbered(
            [
                "Read each direction's image prompt below and name its layout (a "
                "structure of `find_exemplars`).",
                "For each direction, search with `find_exemplars` and that structure, "
                "and keep a set of {{target}} figures of it (at least {{low}}, at most "
                "{{high}}; use fewer only when the library is thin): compare them with "
                "`compare_exemplars`, open one with `view_exemplar` where the sheet is "
                "too small.",
                "Write the style the set shares and keep every direction's set with "
                "`induce_style`, as the `induce-style` skill says. Fix every problem "
                "it reports and call it again.",
                "Once every direction has its set, call `finish`.",
            ]
        ),
        "Rules": [
            "The contract is about the look and how richly each component is drawn. "
            "The spec alone says which components, arrows, and groups exist and the "
            "image prompt where they go: never write a number of modules or panels, "
            "or a component the spec lacks.",
            "A trait is shared when at least half the set shows it; name the figures "
            "that do. Leave out what only one or two show.",
            "The user's standing preferences, when given below, say what they like: "
            "the contract agrees with them and adds only what this set shows beyond "
            "them. When they fix the palette, your palette stays in the pack and "
            "the image model takes its hues from the preferences.",
            "The image rules fix a white canvas with white region interiors, flat "
            "fills, and straight or right-angle arrows; `induce_style` refuses a "
            "trait that asks for a tinted region, a shadow, a gradient fill, a 3D "
            "block, a glossy or glowing finish, or a curved arrow.",
            "Web: when the library has no set for a direction, `web_search` and "
            "`web_fetch` show how other papers draw that layout. A trait still "
            "cites only the library figures in the set.",
        ],
        "Output discipline": DISCIPLINE,
    }
    user = {
        "Task": [
            "Figure: {{title}}",
            "The {{directions}} image prompt(s), numbered by direction:\n\n{{prompts}}",
        ],
        "Preferences": "{{preferences}}" if preferences else None,
        "Begin": "Choose each direction's set, then keep the styles with `induce_style`.",
    }
    return format_prompt(system, variables=variables), format_prompt(
        user, variables=variables
    )


#: The layout format, shown to the draw session as one example (blueprint pixels).
LAYOUT_EXAMPLE = {
    "nodes": [
        {"id": "node-image", "box": [40, 300, 260, 220],
         "lines": ["Input", "image"]},
        {"id": "node-encoder", "box": [520, 330, 300, 160]},
    ],
    "groups": [
        {"id": "group-encoding", "box": [460, 220, 1100, 420],
         "title_box": [490, 240, 260, 50]},
    ],
    "extras": [{"id": "extra-overview", "box": [880, 40, 260, 120]}],
    "edges": [
        {"source": "node-image", "target": "node-encoder",
         "points": [[300, 410], [520, 410]]},
        {"source": "group-encoding", "target": "node-caption",
         "points": [[1560, 430], [1700, 430], [1700, 700]],
         "label_box": [1710, 540, 180, 40]},
    ],
    "implied": [{"source": "group-encoding", "target": "node-encoder", "by": "group"}],
    "labels": [{"id": "label-panel-a", "text": "(a) Training", "box": [40, 40, 300, 50]}],
    "illustrations": [{"id": "illus-photo", "box": [70, 360, 200, 140],
                       "inside": "node-image"}],
}  # fmt: skip


def draw_prompts(
    pack: Pack,
    spec: FigureSpec,
    *,
    canvas: tuple[int, int],
    guides_dir: str,
    blueprint_size: tuple[int, int],
) -> tuple[str, str]:
    """Prompts of the draw session: the blueprint into a layout, then the figure refined."""
    options = pack.options
    formula_owners = list(extract_spec_formulas(spec))
    variables: dict[str, Any] = {
        "pack": pack.root,
        "width": canvas[0],
        "height": canvas[1],
        "bw": blueprint_size[0],
        "bh": blueprint_size[1],
        "aspect": f"{spec.aspect_ratio:.2f}",
        "width_cm": f"{options.width_cm:g}",
        "guides": guides_dir,
        "spec": spec_markdown(spec),
        "style": options.style,
        "example": json.dumps(LAYOUT_EXAMPLE, indent=1),
    }
    layout_done = pack.layout_frozen
    system = {
        "Role": """
            You are a scientific-figure engineer. An image model drew this paper's method
            figure and the user chose that drawing as the blueprint. You reproduce it as
            SVG code, component by component, keeping its layout and look: the SVG is the
            deliverable, editable by hand, so its structure matters as much as its look.
        """,
        "Pack": [
            "Working directory: `{{pack}}`.",
            "`blueprint/blueprint.png`: the blueprint, {{bw}} x {{bh}} pixels. "
            "`read_blueprint` shows it, or zooms into a region, with the OCR text lines "
            "and their boxes.",
            "`figure_spec.json`: the frozen spec, reproduced below. It decides the content: "
            "where the blueprint misspells, omits, or adds something, follow the spec.",
            "`layout.json`: you write it in step 1; it is frozen once submitted."
            if not layout_done
            else "`layout.json`: the frozen layout of the blueprint, already compiled.",
            "`figure.svg`: the source of truth, a {{width}} x {{height}} canvas. "
            + (
                "`submit_layout` writes it; you may edit it only after that."
                if not layout_done
                else "Edit it with your file tools or the operations below."
            ),
            "`extracted/paper.md`: the paper (or idea), for names and symbols.",
            "Guides: `{{guides}}`. Read `svg_conventions.md` before editing the SVG and "
            "`figure_style.md` before styling: text is the canvas's serif, at the "
            "blueprint's size and weight.",
        ],
        "The spec": "{{spec}}",
        "Step 1: the layout": None
        if layout_done
        else [
            "Write `layout.json`: the blueprint as a scene graph, in blueprint pixels "
            "`[x, y, w, h]` (origin top-left). For example:\n\n```json\n{{example}}\n```",
            "`nodes`: one per spec component, with its `id`. `box` sits tight on the drawn "
            "outline. `shape` defaults to auto: a regular shape fitted to the outline, or "
            "the outline traced when it is irregular (a trapezoid, a hexagon, stacked "
            "cards); name rect, rounded, ellipse, circle, diamond, traced, or none (no "
            "outline) to override. `lines` is the visible text as the blueprint breaks "
            "it, without formulas; omit it to draw the spec label on one line.",
            "`groups`: one per spec group: its frame and `title_box`, the title's place. A "
            "group holds the components whose boxes it holds, so draw each where the "
            "blueprint does. `zooms` names the node or extra a zoom-in inset opens up.",
            "`extras`: boxes the blueprint draws that the spec has no component for (an "
            "overview box of a stage, say), with `extra-` ids; their text is read off the "
            "blueprint unless `lines` gives it. Keep them: dropping them breaks the flow.",
            "`edges`: the blueprint's arrows. `points` follow one from its start through "
            "every bend to its tip, at any angle. A spec relation's arrow has its `source` "
            "and `target` (an arrow into a module instead of a part its inset shows, or "
            "the reverse, stands for it); mark an arrow the spec has no relation for "
            "`extra`. Color, width, and dashes are measured; set `curve`, `head` (filled, "
            "open, none), `both`, or `block` (a broad filled arrow) where the blueprint "
            "shows them, and `label_box` where it shows the relation's label.",
            "`implied`: spec relations the blueprint shows without an arrow, each with "
            "`by`: group (a group holds the other end), inset (an inset and its module), "
            "adjacent (side by side in reading order), or callout (an extra edge joins "
            "them). The gate checks the claim on the drawing; add no arrow the blueprint "
            "lacks.",
            "`labels`: other text of the blueprint worth keeping (panel titles, notes), "
            "with `label-` ids.",
            "`illustrations`: anything hard to redraw faithfully, cropped from the "
            "blueprint as it is: photos, plots, scatter diagrams, small schematics. Text "
            "in a crop that the spec does not name (axes, legends, notes) stays in the "
            "picture; spec labels in it are painted out and written as SVG text. `inside` "
            "names the node, extra, or group it belongs to.",
            "`parts`: what is made of flat shapes, drawn as vectors measured from the "
            "pixels instead of cropped, `part-` ids, `inside` as above: `grid` (token "
            "rows, matrices, heatmaps, color bars, legend swatches; give `rows` and "
            "`cols`), `stack` (layers: `layers`, and `style` sheets or slices), "
            "`cylinder` (a database). You count; the compiler measures the rest.",
            "`font`: `serif` (Termes, the Roman face) always. The figure task never "
            "chooses another face; only an image reconstruction may.",
            "Every spec component, group, and relation needs an entry, also where the "
            "blueprint lacks it. The `trace-blueprint` skill says how to read the "
            "blueprint into this file.",
            "Check with `preview_layout` (it also lists the compiled figure's gate "
            "errors), fix what it shows or lists, then call "
            "`submit_layout`. It measures colors, outlines, radii, text sizes, and arrow "
            "widths from the pixels and compiles `figure.svg`.",
        ],
        "Step 2: refine": [
            "After every change to `figure.svg`, the harness renders it, runs the checks, "
            "and records a revision; you get the findings, the blueprint and the render "
            "side by side, and an overlay of every object's ID and box. Look at them.",
            "Aim for the blueprint's look; leave it only to fix a gate error or a content "
            "error. The `trace-blueprint` skill says how to refine. Gradients are fine "
            "(`linearGradient` in `<defs>`); `filter` and `pattern` are not, because they "
            "make the PDF a picture.",
            "Formulas: the labels of "
            + ", ".join(formula_owners)
            + " contain `$...$`. Place each with `place_formulas` (LaTeX exactly as "
            "written in the label, `into` the component's node), which writes the "
            "fragment into figure.svg; never copy fragments by hand or imitate math "
            "with `<text>`: the gate checks every formula is placed this way."
            if formula_owners
            else None,
            "Pictures the figure lacks or redrew poorly: `place_crop` places a region of "
            "the blueprint as it is; `find_icons` shows matching vector icons on a numbered "
            "sheet (line icons, logos, colored icons, biology and chemistry) and "
            "`place_icon` places one (preferred for simple symbols); `generate_asset` "
            "draws an isolated picture "
            "with the image model. Each places its element itself and records its "
            "source, which the gate requires of every `<image>`.",
            "Details the full view blurs (line widths, arrowheads, corners, text size): "
            "`compare_region` zooms into one region of the blueprint and the render side by "
            "side; `measure_region` reads a region's colors, outline, radius, and text size, "
            "and a line's width and arrowhead, from the blueprint's pixels in canvas units.",
            "`inspect_objects` lists measured boxes, `diff_revisions` compares revisions, "
            "`restore_revision` undoes, and `view_revision(compare=True)` shows a stored "
            "comparison. `set_attributes` edits an object's attributes by ID; prefer small "
            "edits to rewriting "
            "the file. `draw_arrow` draws a new arrow or redraws one by id from its ends "
            "and route; it snaps the ends to the frames and sizes the head from the line "
            "width, so never write an arrow marker by hand.",
        ],
        "Representation contract": [
            'Each component: `<g id="<component id>" ph-role="node" ph-label="<component '
            'label>">`, its frame shape first, then its content.',
            'Each relation: `<g id="edge-..." ph-role="edge" ph-from="<source>" '
            'ph-to="<target>">` with one path from the source frame to the target frame.',
            'Each group: `<g id="<group id>" ph-role="group">`, a background frame first, '
            "then its members.",
            'Each extra: `<g id="extra-..." ph-role="extra">`, its frame first; an extra '
            'arrow is `ph-role="extra-edge"`.',
            'All text, formulas included, sits in the last group, `<g id="layer-text">`, '
            "naming its object with `ph-owner`; pictures go below arrows, arrows below "
            "text.",
            "Keep IDs stable across edits. No `<foreignObject>`.",
        ],
        "The gate": [
            "The figure is done only when all five classes of checks pass.",
            "Coverage: every spec component, relation, and group is drawn with its id and "
            "label, each component inside the group the layout puts it in; every formula "
            "is typeset.",
            "Layout: nodes do not overlap; text stays inside its frame and off other text; "
            "arrows end on frames; groups contain their members; everything stays on the "
            "canvas; no edge passes through a node other than its ends or across text, "
            "and no edge label lies on another edge or a node.",
            "Size: the canvas keeps the spec's aspect ratio, {{aspect}}:1, within 3%.",
            "Assets: every referenced file exists. Export: one-page vector PDF with fonts.",
            "Warnings, not errors: crossing edges, an edge entering a group twice, drift "
            "from the blueprint's layout, and regions that look unlike the blueprint. "
            "Clear them when you can.",
            "`finish`, and ending your turn, are refused while the gate fails, up to five "
            "times; after that the figure goes to the user with its failures listed.",
            "Once the gate passes, a visual reviewer who sees only the render and the "
            "spec may send major problems back before you stop (minor ones go to the "
            "report). Fix them, answer every point with `answer_review` (fixed, or "
            "declined with the reason), and stop again.",
        ],
        "Workflow": Numbered(
            [
                "Look at the blueprint with `read_blueprint`."
                if not layout_done
                else "Look at the latest revision with `view_revision(compare=True)`.",
                "Write `layout.json`, check it with `preview_layout`, and `submit_layout`."
                if not layout_done
                else None,
                "Compare the compiled figure with the blueprint; fix every error finding.",
                "Bring the look closer to the blueprint, a few objects per edit.",
                "Call `finish`.",
            ]
        ),
        "Quality bar": [
            "Faithful to the spec: its labels and arrows, nothing it does not have.",
            "Faithful to the blueprint: a reader putting the two side by side sees the "
            "same figure, drawn crisply.",
            "Style wanted by the user: {{style}}" if options.style else None,
        ],
        "Output discipline": DISCIPLINE,
    }
    user = {
        "Task": [
            "Reproduce the blueprint as `figure.svg` ({{width}} x {{height}}).",
            "Printed width: {{width_cm}} cm.",
        ],
        "Begin": "Read the blueprint, write and submit the layout, then refine until the "
        "gate passes."
        if not layout_done
        else "The layout is frozen; refine `figure.svg` until the gate passes.",
    }
    return format_prompt(system, variables=variables), format_prompt(
        user, variables=variables
    )
