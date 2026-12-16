# `/figo-paper` end to end

This doc strings together every step of `/figo-paper` from the typed command to the delivered blueprint and report: who calls whom, which tools the agent has, what each step depends on, and what each step writes into the pack. It is an overview; the details live in the topic docs, linked here and not repeated:

- the pi extension and the protocol: [pi.md](pi.md); the planner and its three enforced rules: [agents.md](agents.md)
- layering, the state machine, the contract: [architecture.md](architecture.md); the decisions behind them: [design.md](design.md)
- the representation contract: [representation.md](representation.md); SVG and editing: [edit.md](edit.md)
- skills: [skills.md](skills.md); retrieval: [retrieval.md](retrieval.md); fonts and formulas: [fonts.md](fonts.md)

> **Change of 2026-11-26:** `/figo-paper` now stops at the chosen blueprint; `result.status` is `blueprint_ready`, and it writes only the blueprint report, no longer running draw, the visual review, or the SVG/PDF/draw.io delivery. A paper project lives in `packs/paper/<paper>/`, holding `project.json`, a shared `input/` and `extracted/`, and `figures/fig-method/`. Editable SVG now always comes from `/figo-edit <project>`'s `reconstruct`, which reads `context/` on its own; that path's gate, refinement and exports are in [edit.md](edit.md).

This doc follows the code (checked against `figo/` and `pi/figo/` on 2026-11-26). M3.5 (the image-model blueprint) and M4 (style and visual review) are implemented; the paper route uses only M3.5 and the style inputs, and the visual review is left to the old draw path and to `reconstruct`.

## 1. Overview

```mermaid
flowchart TD
    U["/figo-paper (pi)"] --> X["pi/figo/index.ts: starts the figo child process<br/>figo new|resume"]
    X <-->|JSON-lines (protocol channel copied from fd 1)| P["figo/planner/pi.py"]
    P --> R["figo/figure/pipeline.py: run()"]
    R --> A["A project, figure pack and extraction"]
    A --> B["B spec session + clarification (agent)"]
    B -->|spec frozen| C["C style session (agent, optional)"]
    C --> D["D blueprint candidates and the choice (harness + user)"]
    D --> E["E blueprint delivery: report.md, status = blueprint_ready"]
    E -.->|run by the user afterwards| F["/figo-edit <project>: reconstruct → editable SVG"]
```

`pipeline.run(pack, agent, renderer, stop_after_spec, stop_after_style, stop_after_candidates, events, images)` runs in order: prepare, the spec session, the style session (optional), the reference-image choice for each direction, `make_blueprint`, `deliver_blueprint`. The stage events are `prepare, spec, style, blueprint, deliver`. The paper route has no draw session.

`run` returns early when the spec is not frozen, on `stop_after_spec`, when the style is not complete for every direction, on `stop_after_style`, on `stop_after_candidates` once the candidates are drawn (the next run asks for the pick without drawing them again), or when no blueprint was chosen; otherwise it returns `blueprint_ready` after `deliver_blueprint`.

The two agent sessions (spec, style) are each one `run_session` (`figo/session/runner.py`) and each takes one pi session in pi, with its prompt, tool list and transcript written to `.figo/runs/<time>-<phase>/`. The blueprint and the delivery are done by the harness, with no agent. `finish` in `spec` and `style` is not the success criterion: the spec must be frozen, the style must cover every direction, and the blueprint must be chosen by the user or picked by recommendation.

## 2. Entry: the pi extension (`pi/figo/`)

| File | Job |
| --- | --- |
| `index.ts` | Registers the commands that start and control a task: `figo-paper`, `figo-edit`, `figo-poster`, `figo-ask`, `figo-stop` and so on |
| `task.ts` | The task itself: requests and notifications for the figo child process, registering tools, the status line, the title, notifications |
| `rules.ts` | Hooks pi's events: guard, after_edit, before_stop; swaps the system prompt and the context by phase |
| `pack-commands.ts` | `figo-status`, `figo-view`, `figo-export`, `figo-revise`, `figo-history` |
| `bridge.ts` | Starts the figo child process over piped stdio and exchanges JSON-lines |
| `phase.ts` | One phase's state: start time, cost, whether it can end |
| `ui.ts` / `side.ts` | Dialogs, side questions |
| `commands.ts` / `catalog.ts` | Generates `/figo-<group>` from `figo commands`, and the `figo_command` tool the model uses |
| `jobs.ts` | Background jobs |

`/figo-paper`'s branches:

1. No argument: `pickInput`, to resume an existing pack or type a paper or an idea.
2. The argument is a figure pack directory holding `pack.json`: switch to the `pi_session` recorded in `pack.json`, then run `figo resume <path>`.
3. Anything else: `figo new <input> [options]`. The input may be an existing project root (holding `project.json`) plus `--figure "name"`, which adds a figure to that project instead of starting a new project.

A project root (holding `project.json`, no `pack.json`) is not a resume input for `/figo-paper`; once the blueprint is done, use `/figo-edit <project>`. Add a second figure with `/figo-paper packs/paper/<project> --figure "name"`, which reuses the project root's paper and `extracted/`. Selectors such as `/figo-status` and `/figo-view` use `choosePack`, which accepts a project root and moves to its current figure.

The figo binary is looked up in this order: the `FIGO_BIN` environment variable, `.venv/bin/figo`, then `figo` on PATH. pi is pinned at 1.10.0, and `figo doctor` checks the version.

pi's events and what they do:

| pi event | What it does |
| --- | --- |
| `before_agent_start` | Swaps in that phase's system prompt |
| `context` | Keeps only the current phase's messages |
| `tool_call` | Calls figo's `guard`, which allows or denies reads and writes by the path policy |
| `tool_result` | Calls `after_edit`: recapture after pi's own writes and edits (the draw/reconstruct path) |
| `agent_before_settle` | Calls `before_stop`: hands the findings back to the agent when the hard gate fails (the draw/reconstruct path) |
| `agent_settled` | Ends the phase |
| `session_start` / `session_shutdown` | Pause and resume (the `figo-task` entry) |

The extension uses `setActiveTools` to enable only that phase's figo tools, plus pi's own `read / ls / find / grep / write / edit`, and registers each figo tool as a pi tool with the JSON Schema figo supplies.

## 3. The Python side and the protocol (`figo/planner/pi.py`)

The CLI entry is `_run` in `figo/cli/groups/figure.py`. It is refused when stdin is a terminal (these commands can only run as a child process of pi).

Wire format: one JSON per line. A request is `{"id","method","params"}`, a reply `{"id","result"}` or `{"id","error"}`; a notification is `{"method","params"}`. `connect()` copies fd 1 out as the protocol channel and then points fd 1 at stderr, so anything printed by accident cannot corrupt the protocol stream.

figo → pi:

| Method | Contents |
| --- | --- |
| `session` (request) | `phase, cwd, system_prompt, user_message, allow_bash, tools[{name,description,input_schema}]`; the reply is the statistics (model, turns, cost, `session_file`, error), returned only once the agent has stopped and the hard gate allows it |
| `ask` (request) | One `Question`; the reply is `{"option":i,"default":bool}` or `{"text"}`; implemented by `BridgeAsker` |
| `consult` (request) | `{prompt, files[{name, base64}]}`; the model currently selected in pi answers with a passage of text; `/figo-edit`'s image gate uses it, the paper route does not |
| `event` (notification) | `stage, drawing, candidate, candidates, blueprint, session, result` |
| `summary` (notification) | The summary of a finished run |

pi → figo (only during a session, answered by `_handlers(toolkit)`): `call_tool` (`toolkit.execute_tool`), `guard` (`guard_read` / `guard_edit`), `after_edit` (`toolkit.after_edit`), `before_stop` (`toolkit.before_stop`).

There is only one planner, `pi` (`figo/planner/pi.py`); `build_planner` constructs `PiPlanner` directly, with no registry. The shared runtime is in `figo/planner/transcript.py` (`recorded_session`).

## 4. The stages

### A. Project, figure pack and extraction

- Code: `pipeline.create_pack`, `_extract`; `figo/figure/pack.py` (`Project`, `Pack`, paths, freezing, history); `figo/sources/` (`classify_input` in `inputs.py`, `acquire.py`, `arxiv.py`, `paper.py`, `latex.py`, `latex_pack.py`, `tex_project.py`, `authors.py`, `figures.py`).
- Agent tools: none; all harness.
- Dependencies: PyMuPDF and pymupdf4llm (the `pdf` extra: PDF text, page images, masking), pylatexenc (the `latex` extra: LaTeX sections, formulas, authors), httpx (arXiv), Playwright/Chromium (rendering LaTeX's figures into `extracted/figures`).
- Process: first decide what the input is and read it through (the download, the unpacking and the LaTeX parsing all happen here; on failure there is no project directory yet, so nothing half-made is left behind), then create `packs/paper/<paper-slug>/` under `packs/paper/`, write `project.json`, create the project root's `input/` and `extracted/`, and create the first figure's pack at `figures/fig-method/`. A PDF has its text extracted by section and each page rendered to an image, both written to the project root's `extracted/`; a masking run (`figo new --mask`) first deletes the masked regions (the paper's own method figure, say) from the PDF (text, images and lines together), and the pack keeps only the masked copy. A LaTeX project (and an arXiv paper whose source is available) takes its text from LaTeX, keeps math as `$...$`, and renders each figure into `extracted/figures/` (except in a masking run); without a PDF it has no page images. Extraction happens once and is frozen afterwards.
- Writes: the project root's `project.json`, `input/paper.pdf` or `idea.md`, `extracted/{sections.json, paper.md, pages/pNN.png, figures/figNN.png}`; the current figure's `input/sketch.png`, `input/brief.json`, `references/` (`--ref`) and `pack.json` (whose `project` points at the project root). A masking run masks the regions out of the PDF before it goes into the pack.
- The project root's paper and extraction are shared by all its figures; a figure pack's `extracted/` is a symlink to the project root's `extracted/`, and its `input/` holds only this figure's own sketch and brief.
- Adding a second figure: `add_figure(project, figure=...)` reads the `sections.json` the project root already has, without fetching or extracting again, and only creates `figures/fig-<slug>/`; on a `figure_id` collision it appends a number. The new figure becomes the project's current figure.
- With `--spec`, `adopt_user_spec` freezes the spec the user supplied at once, and the spec session does not run.

### B. The spec session and clarification

- Code: `figo/figure/spec_tools.py` (`SpecTools`), `spec.py` (`FigureSpec`), `figo/ask.py` (`Question`, `Answer`, `Brief`, `Asker`, `DefaultAsker`), `prompts.py` (`spec_prompts`), `figo/skills/__init__.py`.
- Tools (as registered):
  - Paper: `paper_outline`, `read_paper` (`sources/paper.py`)
  - Files: `read_text_file`, `write_text_file`, `list_dir`, `view_image` (`tools/file_tools.py`, added by the `Toolkit` base class)
  - `read_skill`, `finish`
  - `submit_spec`
  - `use_paper_figure`: only with `--sketch-figure`
  - `ask_user`, `confirm_brief`: only when an asker exists (no `--no-ask`)
- Skills (listed in this phase): `intent`, `image-prompt`, the four `layout-*`, the four `style-*`.
- Input: the paper's sections and page images, the sketch, `ImageSettings` (the spec must write an image prompt for every layout direction).
- Writes: `notes/questions.json` (written by the agent); `input/brief.json` (appended to per answered question, with a resume starting from the first unanswered one); `notes/brief.md` (the summary the user confirmed); `figure_spec.json` (read-only once frozen, with its hash recorded in `pack.json`).
- `stop_after_spec`: the run pauses here (`spec_ready`), the user may change the spec, and `resume` adopts it; adopting a changed spec deletes the figure's blueprint, layout and `figure.svg` (an edit pack's older reconstruction output is not deleted automatically).
- Gate: the spec passing means frozen (`SpecTools.verdict`); after freezing, `pack.status` is `spec_ready`.

### C. The style session (optional)

- Runs only when the library has usable figures and some direction has no set yet (`write_style`).
- Code: `style_tools.py` (`StyleTools`), `exemplars.py` (`Induction`, `StyleContract`), `figo/library/*`, `style.py`.
- Tools: `find_exemplars`, `view_exemplar`, `compare_exemplars`, `induce_style`, plus `read_skill` (`induce-style`, `read-exemplar`), the basic file tools and `finish`. File access is read-only with no writable root; `induce_style` copies each direction's set into `exemplars/`.
- `induce_style`'s argument shape: `sets[i] = {direction, ids, contract{palette, richness, finish, lines_and_text}}` (the drawing vocabulary was removed on 2026-11-29: the direction prompt already says what each part is drawn as). The style session's prompt carries `preferences.md`, and the contract agrees with it; when `preferences.md` has colors, the contract's palette exists only in the pack and is not sent to the image model.
- Writes: `exemplars/`, `exemplars.json`, `analysis.md`.
- After the style session and before the blueprint (`pipeline.run` calls `choose_references`; this is not an agent tool): the user is asked once per direction to pick 1 of that set's 5 as the reference image, or "None: no reference image" (the options exceed the agent's limit of 4 questions, so `Question` allows up to 9, while agent-written questions stay at 4). The recommendation is the figure the contract's entries cite most; without an asker (`--no-ask`), it is taken. The result is stored in `exemplars.json`'s `reference` (a file name or null); a resume does not ask again, and running `induce_style` again clears it.
- Gate: passing means every direction has a set.
- Dependencies: pyarrow, Pillow, NumPy (the `library` extra).
- The precedence of style inputs in an image request (`style.py`): `references/` (`--ref`) → favorites `<home>/preferences/*.png` → `--style-preset` (`figo/figure/styles.toml`) → the default look `figo/figure/guides/image_look.md` (added to the system prompt whenever no picture sets the look; `preferences.md`, `--style`, and a preset outrank it, a set's shared style only adds to it). When a direction has a set, its contract text and the 1 reference image the user picked (long side scaled to 1600 px; no image when the user picked "none") go to the image model together.

### D. Blueprint candidates and the choice

- No agent tools; this is the harness plus a conversation with the user.
- Code: `figo/figure/blueprint.py` (`make_candidates`, `screen`, `_edit`, `_redraw`, `choose_blueprint`, `compose_prompt`); `figo/imagegen.py` (`generate_image`, `ImageSettings`; OpenAI-compatible `/images/generations` and `/images/edits`, Gemini `generateContent`; `[[image.models]]` and `[[image.fallbacks]]` in `config.toml`); `figo/ocr.py` (RapidOCR, locked within the process).
- Process: every direction × every model draws in parallel (`ThreadPoolExecutor`, one retry); events `drawing`, `candidate`, `candidates`, `blueprint`. The user prompt holds only the direction prose, the style layer and the precedence, with STRUCTURE no longer appended; components and connections stay in `figure_spec.json` for the later SVG reconstruction and the gate. OCR screening compares each candidate's text with the spec's labels and lists the extra text, flagging it without rejecting anything. `choose_blueprint` goes through the `Asker` for the user to pick one of the first 4, give feedback (an image edit of the choice), or ask for a redraw. Without an asker, it takes the best after screening (`chosen_by: default`).
- The complete input of one request (the system prompt, the five layers of the user prompt, the reference images): [image-prompt-input.md](image-prompt-input.md).
- Dependencies: httpx, the image-model API (gpt-image or Gemini, key in `config.toml`), the `blueprint` extra (rapidocr, onnxruntime, OpenCV, Pillow, NumPy).
- Writes: `blueprint/candidates/<name>.{png,txt,json}` (the image, the complete prompt sent, the source and the OCR), `blueprint/blueprint.png`, `blueprint/ocr.json`; the round, the choice and `chosen_by` in `pack.json`.

### E. Blueprint delivery

- Code: `pipeline.deliver_blueprint`, `report.write_blueprint_report`.
- Process: once `make_blueprint` has chosen, `deliver_blueprint` writes the result into `pack.json`'s `result`:
  `status: "blueprint_ready"`, `blueprint` (the candidate's name), `image: "blueprint/blueprint.png"`, `verdict: null`, `exports: []`, `delivered_at`.
- Report: `report.md` is rebuilt from `pack.json` and the spec and holds the blueprint image, the chosen candidate and the OCR screening, the candidate table, the questions, the brief summary, the style, the spec, the sessions, and the next command `/figo-edit "<project>"`. The report states that the run stops at the blueprint and generates no SVG.
- There is no hard gate, visual review, or PDF/PNG/draw.io export; `pack.status` becomes `blueprint_ready`, and the exit code of `figo new`/`figo resume` counts as success.
- When no candidate at all can be drawn, `BlueprintError` raises and `blueprint_ready` is not written.

### F. Moving on to SVG

`/figo-paper` ends here. Afterwards, run this against the project:

```bash
/figo-edit "<project>"
```

`/figo-edit` accepts a project root, a figure pack, or an image/edit pack. Given a project root, it finds the current figure with `Project.for_path`, takes `blueprint/blueprint.png`, creates (or reuses) an edit pack under the figure's `edits/`, copies `figure_spec.json`, `notes/brief.md` and the paper's method section into `context/`, and goes straight to `reconstruct`, with no `--svg-only` or `--context` needed. The context only helps with small modules and labels; the blueprint is the only standard. The reconstructed `layout.json`, `figure.svg`, `assets/`, `exports/` and the gate all live inside the edit pack; the details are in [edit.md](edit.md).

### G. The old path

Old-format `packs/<YYYYMMDD>-<slug>/` still read. The drawing session (`pipeline.draw`) and the visual review were deleted on 2026-12-14; compilation, the gate and the exports remain for `reconstruct`. Commands such as `/figo-export` and `figo decide` still work on old packs as before; a new `blueprint_ready` pack has no `exports/`, and `/figo-export` reports that there is no delivered figure.

## 5. External dependencies

| Dependency | Where it is used | How it is installed |
| --- | --- | --- |
| pi 1.10.0 | The front end, the planning model | npm under `pi/` |
| Playwright + Chromium | LaTeX figure rendering; `/figo-edit`'s rendering and PDF | `render` extra |
| PyMuPDF, pymupdf4llm | PDF text, page images, masking | `pdf` extra |
| pylatexenc | Reading LaTeX projects | `latex` extra |
| RapidOCR, onnxruntime, OpenCV, Pillow, NumPy | Blueprint OCR, pixel measurement | `blueprint` extra |
| pyarrow (plus Pillow, NumPy) | Importing and reading the exemplar library | `library` extra |
| httpx | arXiv and the image API | core |
| The image-model API | Blueprint candidates; `/figo-edit`'s revision stage | gpt-image (OpenAI-compatible) or Gemini, key in `config.toml` |
| XeLaTeX + dvisvgm | Formulas during `/figo-edit` reconstruction | system, optional |
| `figo/vector/drawio/viewer/` | Old packs' draw.io export check | in the repo, pinned SHA |
| python-pptx | unused (planned for M7) | not installed |

## 6. The project directory's artifacts

```text
packs/paper/<paper-slug>/
├── project.json                      project index: paper, figures, current
├── input/                            shared paper: paper.pdf | idea.md
├── extracted/                        shared extraction: sections.json, paper.md, pages/, figures/
└── figures/
    └── fig-method/
        ├── input/                    this figure's sketch.png, brief.json
        ├── extracted -> ../../extracted
        ├── references/               style references from --ref
        ├── notes/                    questions.json, brief.md
        ├── figure_spec.json          the frozen spec
        ├── exemplars/                exemplars.json, analysis.md, each direction's set
        ├── blueprint/                candidates/, blueprint.png, ocr.json, style.json
        ├── report.md                 the report up to the blueprint
        ├── pack.json                 input, options, spec, blueprint, sessions, result
        ├── .figo/                    runs/<time>-<phase>/, figo.log
        └── edits/                    /figo-edit's edit pack: versions, rounds, context, svg/vN/
```

The first figure is always named `fig-method`; a second one is created with `/figo-paper packs/paper/<project> --figure "name"` as `figures/fig-<slug>/` and becomes the project's current figure.

The state machine (paper route): `new` → `spec_ready` → `blueprint_ready`. The old draw path's success states are still `passed` / `needs_decision`, and `accepted` / `rejected` once the user decides (see [architecture.md](architecture.md)). A `blueprint_ready` pack is neither a final delivery nor a failure.

## 7. Out of scope

The other `/figo-<group>` commands (`pack`, `Imager`, `Editer`, `icons`, `library`, `doctor`, see [pi.md](pi.md)), `figo icons build`, and the `pi/voice` dictation extension. `/figo-edit`'s revision, reconstruction, gate and exports are in [edit.md](edit.md).

## 8. Where the docs and the code disagree

The code wins; nothing else in the docs was changed for these:

1. `CLAUDE.md`, `AGENTS.md` and `README.md` still describe the final product as exporting PDF, PNG and PPTX; the paper route now delivers only the blueprint, PPTX is still unimplemented (planned for M7), and SVG/PDF/PNG come from `/figo-edit`. The current code's paper route has no PDF/PNG/draw.io export.
2. `docs/architecture.md`'s "how one run executes" covers the project, the blueprint and the move to SVG, but does not yet spell out the spec's `stop_after_spec` and the style's reference-image question one by one.
3. `docs/architecture.md`'s project directory tree does not list `references/` and `exemplars/`, which `pack.py` defines.
