# Architecture

Figo turns a paper, or a clear idea, into an editable method figure. The
user picks a blueprint drawn by an image model; a coding agent redraws it as
SVG; a fixed set of measuring and checking tools decides whether the result
passes. This page is the map: the layers, what each package owns, and the
contracts that hold between them. The decisions behind it are recorded in
[design.md](docs/design.md) and the milestones in
[roadmap.md](docs/roadmap.md).

## The one rule

**The environment judges; the agent claims.** Success is the hard gate on
the final artifact — rendered, measured, checked — never the agent's own
`finish` status. Every pipeline phase ends the same way: the tools capture
the artifact, the gate names what is wrong ("edge end is 40 units away from
node-planner"), and the agent is sent back until nothing is wrong or its
attempts run out.

Two consequences shape the code:

- Every run gets the full tool set and the full observations. There are no
  switches that hide tools or feedback from the agent.
- The spec, once submitted, is frozen by hash into `pack.json`. No code path
  lets the agent change it afterwards, and coverage of the spec is checked
  by the gate.

## Layers

```text
 pi (terminal)                    pi extension: /figo-paper, /figo-<group>
   │                              JSON-lines over the child's stdin/stdout
   ▼
 figo/cli                         the figo command: groups, catalog, output
   ▼
 <task>/pipeline.py               the flow: figure · vector · edit · poster
   ▼
 figo/session                     one agent session: prompt, planner, gate, record
   ▼
 figo/planner                     drives a backend; pi.py is the pi child process
   │                              three run rules enforced on pi's events
   ▼
 figo/tools                       tool declarations, dispatch, observation, stop
   ▼
 figo/canvas                      SVG → scene, browser render, measure, check
   ▼
 the gate                         pass or fail, with findings that name amounts
```

Python owns the pipeline, the gate, and resume. The pi extension is a front
end: it draws dialogs, shows pictures, and relays events. A feature both
sides can see is a protocol method, defined in `figo/planner/pi.py` first.

## Packages

| Package | Owns |
| --- | --- |
| `figo/planner/` | The planner registry and the pi planner (`pi.py`, the extension's child process), plus the transcript. |
| `figo/session/` | One agent session: the prompt it writes, the planner it starts, the gate it computes at the end, the run record it keeps. Revision history and events live here too. |
| `figo/tools/` | The `@tool` decorator, toolkit dispatch and observation, the stop protocol shared by `finish` and the Stop hook, and the shared file tools with their path policy. |
| `figo/figure/` | The method-figure task up to the blueprint: spec and clarifying questions, style inputs, each direction's exemplars and shared style, blueprint candidates and the choice, web research, prompts, skills, the project and figure pack pipeline, the report. |
| `figo/vector/` | Image to editable SVG on a figure pack: the layout traced on the image, pixel-measured parts, the compiler, the toolkit and its tool sets (semantic edits, details, assets, revisions), the gate's figure checks, exports with the draw.io export, and delivery of `figure.svg`. |
| `figo/edit/` | Editing an existing image, `/figo-edit`: the shared pack, versions and rounds (`pack.py`, `rounds.py`); `revise/` takes one round from request to a checked repaint; `reconstruct/` redraws an image as SVG in a figure pack of its own, held to the original. |
| `figo/poster/` | Conference posters, `/figo-poster`: the frozen poster spec, template and style choice, HTML fill, browser-measured slack and polish, the gate, PDF/PNG/PPTX. |
| `figo/canvas/` | The measuring environment: SVG parsing, the browser renderer, the scene model, checks, diffs, overlays, region zoom, text metrics. |
| `figo/sources/` | PDF, LaTeX project, arXiv and idea extraction, masking, sketch crops. |
| `figo/assets/` | Vector icons (a curated set and a catalog built from pinned sources), isolated pictures drawn by an image model with their background cleared, and provenance. |
| `figo/library/` | The exemplar and poster libraries: records, importers, retrieval, contact sheets, the judge's labels, and the published dataset (export, pull). |
| `figo/skills/` | The skill loader, and the skills both tasks use. Each task keeps its own set beside it (`figure/skills/`, `edit/skills/`, `poster/skills/`). |
| `figo/cli/` | The `figo` command. Each group in `cli/groups/` holds its parsers, its handlers, and the actions pi offers (`cli/catalog.py`). |
| `figo/fonts/`, `figo/prompt/`, `figo/utils/` | Bundled font faces, prompt rendering, and helpers (config, io, pinned downloads). |
| `figo/judge.py`, `figo/ocr.py`, `figo/imagegen.py` | The vision model that labels and reads figures; OCR of a blueprint; the image models that draw candidates. |

Every package follows one naming rule: a module is named for the job it
does. `pack.py` holds a task's state directory, `compile.py` is a
deterministic pass from input to artifact, `gate.py` holds the findings that
decide pass or fail, `toolkit.py` and `<phase>_tools.py` are the agent's
tools, `session.py` runs an agent phase, `pipeline.py` is a flow that is not
one agent session. A package with several phases splits them into
subpackages (`edit/revise/`, `edit/reconstruct/`) and keeps what they share
at the root.

## Two stages, one figure

The paper route stops at the blueprint. `/figo-paper` takes a paper or an
idea to a chosen blueprint and writes a report saying so; `/figo-edit`
reconstructs that blueprint as SVG in a figure pack of its own, with no spec
to satisfy — the blueprint is the only standard. That split keeps the
expensive, unbounded drawing work out of the paper run, and makes the
reconstruction repeatable on any image.

## One run

1. **Create.** The input is read and frozen first: PDF sections, page
   renders, LaTeX text with math kept as `$...$`, arXiv download, masked
   copy. A project is created with a shared `input/` and `extracted/`, and
   one figure pack per figure.
2. **Spec.** An agent session reads the paper and the sketch, writes
   `figure_spec.json`, and calls `submit_spec`. The spec is validated,
   hashed into `pack.json`, and made read-only.
3. **Candidates.** The harness sends one prompt per layout direction to each
   configured image model, in parallel. The prompts, pictures and provenance
   are written to `blueprint/candidates/`; OCR filters them; the user picks
   one, asks for a change, or asks for a redraw.
4. **Report.** The chosen blueprint is copied to `blueprint/blueprint.png`,
   `report.md` is written, and `result.status` becomes `blueprint_ready`.
5. **Reconstruct.** `/figo-edit` copies the spec, brief and method excerpt
   into an edit pack's `context/`, and an agent session traces the blueprint
   into `layout.json`, compiles `figure.svg`, and refines it until the gate
   passes.
6. **Deliver.** PDF, PNG and PPTX are exported; the draw.io export is drawn
   by a pinned viewer and checked against the figure.

## Layout on disk

```text
packs/
├── paper/<paper-slug>/
│   ├── project.json             the project: paper, figures, current figure
│   ├── input/                   the shared paper, or idea.md
│   ├── extracted/               frozen: sections.json, paper.md, pages/, figures/
│   └── figures/fig-<slug>/
│       ├── input/               this figure's sketch and brief
│       ├── extracted -> ../../extracted
│       ├── figure_spec.json     frozen; its hash is in pack.json
│       ├── blueprint/           candidates/, blueprint.png, ocr.json, style.json
│       ├── notes/               the agent's own notes
│       ├── report.md
│       ├── pack.json            input, options, spec, blueprint, sessions, result
│       └── edits/               /figo-edit's pack: versions, rounds, context
├── edit/<date>-edit-<name>/     a standalone image edit
└── poster/<date>-poster-<name>/ a poster run
```

## Contracts

| Contract | What it promises |
| --- | --- |
| `@tool` | Parameters and JSON Schema come from the signature and a Google-style docstring. A `readonly=True` tool may run concurrently and is not observed. |
| `Toolkit.execute_tool` | Strict argument validation; exceptions become structured errors; a tool that changes state runs alone and is observed afterwards. |
| `Toolkit.stop_decision` | The one release decision behind `finish` and the Stop hook: a failing gate sends the agent back and counts the attempt; after five it lets go. |
| `Toolkit.guard_edit` / `guard_read` / `after_edit` / `before_stop` | The three hooks the planner enforces on the backend's events. The harness's own file tools take the same path policy. |
| `FigureToolkit.capture` | Parse, render, measure, check, and record a version; triggered by tool calls and by the post-edit hook. |
| `FigureToolkit.verdict` | The hard gate: the task's checks, whether a frozen file changed, image provenance, and the printed PDF's export checks. |
| `FigureSpec` | Components, relations, groups, reading order, aspect ratio, provenance, sketch difference, one image prompt per layout direction; validated strictly. |
| `Layout` | Nodes, groups, edges, text and illustrations in blueprint pixels; `submit_layout` validates and freezes it, then compiles the first SVG. |
| `Planner.solve` | Drive the agent until it stops; `finish` always goes through `toolkit.finish_result`; no turn, time or cost limit. |
| Representation | One contract for code, prompts and guides: `docs/representation.md`, `figo/vector/guides/svg_conventions.md` and `figo/canvas/svg.py` change together. |

## Extending it

| To add | Where |
| --- | --- |
| A check | Register it with `register_check(name, gate_class)` in `figo/canvas/checks.py`, then list it in the reconstruction's `CHECKS` (`figo/edit/reconstruct/session.py`), directly or through `SCENE_CHECKS`. A check that reads the pack belongs in `vector/gate.py`; one that compares against the original image belongs in `edit/reconstruct/gate.py`. |
| An agent backend | Subclass `Planner` and implement `solve` under `figo/planner/`, following `pi.py`. |
| An input type | `figo/sources/`, wired into `create_pack` in `figure/pipeline.py`. |
| A command | A parser and handler in `figo/cli/groups/`, plus an `Action` in `figo/cli/catalog.py`. Python only: pi lists it without any TypeScript. |

Read [CONTRIBUTING.md](CONTRIBUTING.md) for setup, conventions and the
checks CI runs. Product text — prompts, reports, and the text inside
figures — is English, and so are the docs.
