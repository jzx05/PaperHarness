# System architecture

This page describes the structure as it is in the code today. The reasons
behind a decision are in [design.md](design.md); the order things were built
in is in [roadmap.md](roadmap.md).

## Layers

```text
 pi (terminal, the pi extension /figo-paper)
   │  a JSON-lines channel on the child's stdin/stdout (see pi.md)
   ▼
 figo CLI ─────────────────── new · resume · library · edit …
   │
   ▼
 Pipeline ─────────────────── build the pack · spec session · candidates and the chosen
   │                          blueprint · reconstruction · delivery · the gate
   │                          parallel variants · revisions (M6)
   ├── Input pipeline ─────── PDF parsing · idea · sketch (M1) · arXiv · LaTeX (M3)
   ├── Image model ────────── gpt-image · Gemini: whole-figure candidates (M3.5)
   ├── Blueprint ──────────── full prompts kept as txt · OCR pass · pick, edit from
   │                          the image, redraw (M3.5)
   ├── Style system ───────── this run's references · favorites · built-in styles · retrieval (M4)
   ▼
 Session runner ───────────── writes the prompt and tool declarations · starts the
   │                          planner · computes the final gate · writes the run record
   ▼
 Planner adapter ──────────── pi
   │  pi event hooks (the three run rules)
   ▼
 Toolkits ─────────────────── spec session: read the paper · crop the sketch · submit_spec
   │                          reconstruction: read the blueprint · write and submit the
   │                          layout (measure styles, compile the SVG) · render · look at
   │                          objects · compare versions · semantic edits · finish
   │  capture(): after every change
   ▼
 Canvas env ───────────────── SVG → scene · browser measurement · checks and the hard
   │                          gate · id overlays · PDF printing
   ▼
 Storage ──────────────────── <repo>/{packs, cache, preferences, styles}

 Models: the model selected in pi (planning, review) · gpt-image and Gemini (blueprint
 candidates, assets) · another vendor's multimodal model (the judge: it labels and
 analyzes the exemplar library's figures, in `figo/judge.py`).
```

## Components

| Component | Responsibility | Code | Later |
|---|---|---|---|
| Pipeline | Take a pack from its input to the chosen blueprint; each step's result is written to `pack.json`, so an interrupted run resumes. The SVG's drafting, delivery and the user's decisions are in `vector/pipeline.py` | `figure/pipeline.py`, `vector/pipeline.py`, `figure/report.py`, `cli/main.py` | revisions and variants (M6) |
| Pack | One directory per task: layout, metadata, state, read-only scopes | `figure/pack.py` | concurrent access (M2) |
| Input pipeline | Decide what the input is; draw text out of a PDF by section and render every page to an image; read a LaTeX project into sections, captions, authors and image files; download and cache arXiv; hide a region of the paper in a masked run (`figo new --mask`), e.g. its own method figure; idea; sketch | `sources/`: `inputs.py`, `acquire.py`, `paper.py`, `tex_project.py`, `latex.py`, `authors.py`, `figures.py`, `latex_pack.py`, `arxiv.py` | embedded images and exact PDF crops (M3) |
| Spec | The figure spec's fields and validation; read-only once frozen | `figure/spec.py`, `figure/spec_tools.py` | — |
| Image model | Two interfaces, gpt-image (OpenAI-compatible, any legal size) and Gemini (aspect-ratio buckets); provenance recorded | `imagegen.py` | local assets (M5), transparent backgrounds |
| Blueprint | Candidates: one per model × per layout direction, the full prompt saved as txt; an OCR pass; picking, editing from the image, redrawing; the chosen one is copied to `blueprint.png` | `figure/blueprint.py`, `ocr.py` | style references as input images (M4) |
| Layout | The blueprint's scene graph: structure and validation, styles measured from pixels, compiled into a first SVG, the `read_blueprint` / `preview_layout` / `submit_layout` tools, `compare_region` / `measure_region` for a closer look, and parts (grids, stacks, cylinders) measured from pixels and drawn as vectors — `parts` and `trace_part` | `vector/layout.py`, `canvas/measure.py`, `vector/compile.py`, `vector/layout_tools.py`, `vector/detail_tools.py`, `vector/parts/` | measuring gradients and shadows |
| Session runner | One agent session: writes down what the agent receives, runs the planner, computes the gate at the end, writes `result.json` | `session/runner.py`, `session/run_record.py` | — |
| Planner adapter | Drives the agent: for pi, event hooks enforce the three run rules | `planner/` | — |
| Toolkit | Tool declarations, strict argument validation, read/write dispatch, capture after a call, the finish protocol, the retry count | `tools/` | — |
| Figure toolkit | SVG measurement, semantic edits, the check set (cross-checks and region comparison against the blueprint), the hard gate, the side-by-side "blueprint \| rendering" image | `vector/toolkit.py`, `vector/revision_tools.py`, `vector/object_tools.py`, `vector/gate.py` | icons and review (M4) |
| Canvas env | Parse SVG into a scene, render and measure in the browser, check, object-level diff, id overlays, print a PDF | `canvas/` | PPTX (M7) |
| Storage | Packs, the favorites library, the style library | `packs/`, `preferences/` | the style library (M4) |

## One run, step by step

1. **Create the project.** First decide what the input is and read it to the
   end — downloading, unpacking and parsing LaTeX all happen here, so a
   failure leaves no half-made project directory — then create
   `packs/paper/<paper>/`, write `project.json`, and make the first figure's
   pack at `figures/fig-method/`, copying the input in. The project root
   shares the paper's files and extraction: `input/paper.pdf` (or `idea.md`)
   and `extracted/` are written once; a figure pack's `input/` holds only that
   figure's `sketch.png` and `brief.json`, and its `extracted/` is a symlink
   to the project root's. A PDF's text is drawn out by section and every page
   is rendered, into the project's `extracted/`; a masked run
   (`figo new --mask`) first removes the masked region (text, images and
   lines together) from the PDF, and only the edited copy goes into the pack.
   A LaTeX project (and an arXiv paper with sources) takes its text from
   LaTeX, keeps math as `$...$`, and renders each figure into
   `extracted/figures/` (except in a masked run); without a PDF it has no page
   images. Extraction happens once and is frozen afterwards.
2. **The spec session.** The first agent session reads the paper (text and
   page images) and the sketch, writes `figure_spec.json`, and calls
   `submit_spec`. Once it validates, the spec is frozen: its hash goes into
   `pack.json` and the file becomes read-only. When the sketch is one of the
   paper's own figures, the agent first crops it with `use_paper_figure` into
   `input/sketch.png`. With "stop after the spec" turned on, the run ends
   here; edit the spec and `resume` and the harness validates and freezes your
   version.
3. **Candidates and the blueprint.** The harness attaches the structural
   constraints to each layout direction's prompt and hands it to every
   configured image model (in parallel, one retry on failure); the full
   prompts, pictures and provenance go into `blueprint/candidates/`. After an
   OCR pass you pick one in pi's dialog, or write a request to edit from the
   image, or ask for a redraw, until one is chosen; if nobody picks, the
   recommended one is taken. The chosen one is copied to
   `blueprint/blueprint.png` and the OCR result to `blueprint/ocr.json`. If
   nothing can be drawn, the run stops with an error.
4. **Delivering the blueprint.** Once a blueprint is chosen, the paper route
   stops here: it writes a `report.md` about the blueprint only (candidates,
   the OCR pass, the spec, the questions and answers) and sets
   `result.status` to `blueprint_ready`. It does not draw, and produces no
   SVG, PDF or draw.io file.
5. **Moving to SVG.** The user runs `/figo-edit <project>` on the project (or
   on one figure's pack). No `--svg-only` or `--context` is needed.
   `/figo-edit` reads `project.json` / `pack.json`, takes the chosen
   blueprint, copies the spec, the brief and the method excerpt from the
   paper into the edit pack's `context/`, and runs `reconstruct`: the agent
   writes `layout.json` from the blueprint, compiles `figure.svg`, and refines
   it; the final SVG is still judged by the hard gate. The context only
   explains small modules — the blueprint is the only standard.

## Project layout

```text
packs/
├── paper/<paper-slug>/           a new paper project
│   ├── project.json              the project index: paper, figures, current
│   ├── input/                    the shared paper: paper.pdf (a masked copy in a
│   │                             masked run) or idea.md
│   ├── extracted/                the shared extraction (frozen): sections.json,
│   │                             paper.md, pages/pNN.png, figures/figNN.png
│   │                             (LaTeX sources)
│   └── figures/
│       └── fig-method/
│           ├── input/            this figure's own input: sketch.png, brief.json
│           ├── extracted -> ../../extracted
│           ├── figure_spec.json  the figure spec (frozen; its hash is in pack.json)
│           ├── blueprint/        candidates/, blueprint.png (the chosen one),
│           │                     ocr.json, style.json
│           ├── notes/            the agent's own notes (including brief.md)
│           ├── report.md         the paper route's report, up to the blueprint
│           ├── pack.json         this figure's metadata: input, options, spec,
│           │                     blueprint, every session, the result
│           └── edits/            /figo-edit's pack (versions, rounds, context,
│                                 svg/vN/)
├── edit/<date>-edit-<name>/      a standalone image edit pack
├── poster/<date>-poster-<name>/  a poster run
└── <old pack>/                   packs made before 2026-11-26, still readable
```

A figure pack keeps its original `layout.json`, `figure.svg`, `assets/`,
`exports/` and `.figo/`: those are what `/figo-edit`'s reconstruction
produces. The paper route writes only `figure_spec.json`, `blueprint/`,
`notes/` and `report.md`, and sets `result.status` to `blueprint_ready`.

A project root can also be given to `/figo-edit` directly; the agent finds
the current figure in `project.json`. A second figure in a project is added
with `/figo-paper <project> --figure "name"`, reusing the project's paper and
`extracted/`.

## Key contracts

| Contract | What it is |
|---|---|
| `@tool` | Builds the argument model and JSON Schema from the signature and a Google-style docstring; a `readonly=True` tool may run concurrently and is not captured after |
| `Toolkit.execute_tool` | Strict argument validation; exceptions become structured errors; a tool that changes state runs alone and calls `observe` when done |
| `Toolkit.stop_decision` | The release decision shared by `finish` and the Stop hook: a failing gate sends the agent back and counts the attempt, and after five it lets go |
| `Toolkit.guard_edit` / `guard_read` / `after_edit` / `before_stop` | The entry points the three hooks call; the harness's own file tools take the same path rules |
| `FigureToolkit.capture` | Parse, render, measure, check, then record a version; triggered by both tool calls and the post-edit hook |
| `FigureToolkit.verdict` | The hard gate: the task's given checks (reconstruction: the scene checks plus the fidelity checks), whether a frozen file was changed, image provenance, and the printed PDF's export checks |
| `FigureSpec` | Components, relations, groups, reading order, aspect ratio, provenance, the difference from the sketch, and one image prompt per layout direction; validated strictly by pydantic |
| `Layout` | Nodes, groups, edges, text and illustrations in the blueprint's pixel coordinates; `submit_layout` validates (boxes and points inside the figure, references exist, arrows do not cross pictures) and freezes it, then compiles the first SVG |
| `Planner.solve` | Drives the agent until it ends the session; `finish` always goes through `toolkit.finish_result`; no turn, time or cost limit |

## Extension points

| Goal | Where |
|---|---|
| A new check | Register it with `register_check(name, gate_class)` in `figo/canvas/checks.py` and list it in the reconstruction's `CHECKS` (`figo/edit/reconstruct/session.py`), directly or through `SCENE_CHECKS`; a check that reads the pack goes in `vector/gate.py`, and one that compares against the original image goes in `edit/reconstruct/gate.py` |
| A new agent backend | Subclass `Planner` and implement `solve` under `figo/planner/`, following `figo/planner/pi.py` |
| A new input type | `figo/sources/`, then wire it into `create_pack` in `figure/pipeline.py` |
| A new style | `styles/` (its format is settled in M4) |
