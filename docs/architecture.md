# System architecture

This page describes the structure as it is in the code. The reasons behind a
decision are in [design.md](design.md).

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
   ├── Input pipeline ─────── PDF parsing · idea · sketch · arXiv · LaTeX
   ├── Image model ────────── gpt-image · Gemini: whole-figure candidates · local assets
   ├── Blueprint ──────────── full prompts kept as txt · OCR pass · pick, edit from
   │                          the image, redraw
   ├── Style system ───────── this run's references · favorites · built-in styles · retrieval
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
 Storage ──────────────────── <repo>/{packs, cache, preferences}

 Models: the model selected in pi (planning, review) · gpt-image and Gemini (blueprint
 candidates, assets) · another vendor's multimodal model (the judge: it labels and
 analyzes the exemplar library's figures, in `figo/judge.py`).
```

## Components

| Component | Responsibility | Code |
|---|---|---|
| Pipeline | Take a pack from its input to the chosen blueprint; each step's result is written to `pack.json`, so an interrupted run resumes. The SVG's drafting, delivery and the user's decisions are in `vector/pipeline.py` | `figure/pipeline.py`, `vector/pipeline.py`, `figure/report.py`, `cli/main.py` |
| Pack | One directory per task: layout, metadata, state, read-only scopes | `figure/pack.py` |
| Input pipeline | Decide what the input is; draw text out of a PDF by section and render every page to an image; read a LaTeX project into sections, captions, authors and image files; download and cache arXiv; hide a region of the paper in a masked run (`figo new --mask`), e.g. its own method figure; idea; sketch | `sources/`: `inputs.py`, `acquire.py`, `paper.py`, `tex_project.py`, `latex.py`, `authors.py`, `figures.py`, `latex_pack.py`, `arxiv.py` |
| Spec | The figure spec's fields and validation; read-only once frozen | `figure/spec.py`, `figure/spec_tools.py`, `figure/session.py` |
| Image model | Two interfaces, gpt-image (OpenAI-compatible, any legal size) and Gemini (aspect-ratio buckets); provenance recorded | `imagegen.py` |
| Blueprint | Candidates: one per model × per layout direction, the full prompt saved as txt; an OCR pass; picking, editing from the image, redrawing; the chosen one is copied to `blueprint.png` | `figure/candidates.py`, `figure/measure.py`, `figure/blueprint.py`, `ocr.py` |
| Layout | The blueprint's scene graph: structure and validation, styles measured from pixels, compiled into a first SVG, the `read_blueprint` / `preview_layout` / `submit_layout` tools, `compare_region` / `measure_region` for a closer look, and parts (grids, stacks, cylinders) measured from pixels and drawn as vectors — `parts` and `trace_part` | `vector/layout.py`, `canvas/measure.py`, `vector/compile.py`, `vector/layout_tools.py`, `vector/detail_tools.py`, `vector/parts/` |
| Session runner | One agent session: writes down what the agent receives, runs the planner, computes the gate at the end, writes `result.json` | `session/runner.py`, `session/run_record.py` |
| Planner adapter | Drives the agent: for pi, event hooks enforce the three run rules | `planner/` |
| Toolkit | Tool declarations, strict argument validation, read/write dispatch, capture after a call, the finish protocol, the retry count | `tools/` |
| Figure toolkit | SVG measurement, semantic edits, the check set (cross-checks and region comparison against the blueprint), the hard gate, the side-by-side "blueprint \| rendering" image | `vector/toolkit.py`, `vector/revision_tools.py`, `vector/object_tools.py`, `vector/gate.py` |
| Canvas env | Parse SVG into a scene, render and measure in the browser, check, object-level diff, id overlays, print a PDF | `canvas/` |
| Storage | Packs and the favorites library; the built-in styles are `figo/figure/styles.toml` | `packs/`, `preferences/` |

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

## Reading a LaTeX project and arXiv

The input is detected first: an existing path always wins (a folder named
`2605.11987` is a folder), and only a name that is not a path and parses as
an arXiv ID goes to arXiv. A folder, `.zip`, `.tar.gz` or single `.tex` is a
LaTeX project; it gives the same material as a PDF, except that math stays
LaTeX, captions are the authors' own, and each figure is its own file.

- **Main file** (`tex_project.py`): `toplevel` in arXiv's `00README.json`;
  otherwise the file with `\begin{document}` that no other file includes,
  preferring names such as `main`, `paper` and `ms`, then the largest.
- **Plain text**: comments, `comment` environments and `\iffalse` blocks are
  removed (a commented-out `\input` is not followed). `\input`, `\include`
  and `\subfile` are replaced by the file's content, and only files inside
  the project directory are read. The authors' own `\newcommand`, `\def` and
  `\DeclareMathOperator` are expanded, with a cap on the size of the result.
- **Material** (`latex.py`): pylatexenc splits sections at `\section`; math
  stays `$...$` and `$$...$$`; `\ref` becomes the number the reader sees,
  `\cite` keeps its key, footnotes are dropped; a figure, table or algorithm
  becomes one line, `[Figure N: caption]`, with subfigure captions merged. A
  section that does not parse keeps its raw LaTeX and the rest of the paper
  still reads.
- **Figures** (`figures.py`): each `figure` records its number, caption,
  label, image file and section. The file is found as TeX finds it (PDF before
  raster, honoring `\graphicspath`) and rendered to `extracted/figures/figNN.png`:
  a PDF to about 2400 px on the long side (between 150 and 400 DPI, never over
  4000 px), a raster image with its transparency filled white and scaled down
  when oversized. A format it cannot render (EPS, for one) is recorded under
  `missing` in that figure's entry of `extracted/sections.json`, with the reason. `paper_outline` lists every
  figure's caption and file, and the agent looks at them with `view_image`.
- **Authors** (`authors.py`): two template families are read, Springer
  `llncs` and ECCV (`\inst` with `\institute`) and NeurIPS-style `\And`
  blocks. Placeholder authors a template ships ("First Author") are dropped,
  and anything unreadable comes out empty rather than wrong.
- **No PDF**: a LaTeX project has no page images, so `--mask` and
  `--sketch-figure` are refused for it. A masked run of an arXiv paper keeps
  the paper's own figure files out of the pack and keeps only their captions.
- **arXiv** (`arxiv.py`, `acquire.py`): the client fetches metadata, the PDF
  and the source, at least 3 seconds apart, waits as long as arXiv asks when
  it answers 429 or 503, and retries an interrupted connection three times.
  Downloads are cached by versioned ID under `cache/arxiv/`, so a versioned
  ID never hits the network twice (an unversioned ID asks for the current
  version each time, which is how a new version is noticed). A source archive
  is untrusted: unpacking rejects absolute paths, `..` and links that point
  outside, and caps the file count and size. When there is no source, or its
  text is unusable, the PDF's text is used and the report says so. If the network keeps failing, download the source archive and hand the
  `.tar.gz` or the unpacked folder to `figo new`.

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
└── <pack>/                       a figure pack kept directly under packs/, opened the same way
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
| A built-in style | A section in `figo/figure/styles.toml`: a title and an image-prompt fragment |
