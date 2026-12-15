# Working on Figo

Figo is an open-source (Apache-2.0), Linux-first tool that turns a paper (arXiv ID,
LaTeX project, or PDF) or a clear idea into an editable SVG method figure,
exported to PDF, PNG, and PPTX. An image model draws the blueprint the user
picks; a coding agent reproduces it as SVG; a fixed set of mature tools
renders, measures, and checks; a hard gate on the final artifact decides
success. The architecture follows Harness VLA (RPent) and borrows
ResearchStudio-Reel's mechanisms.

The project was repositioned on 2026-11-10. [docs/design.md](docs/design.md)
records the decisions, and [docs/roadmap.md](docs/roadmap.md) the milestones
(M0–M11). M0–M2.1 are done (foundation, core loop, clarification; the M2
dashboard was deleted on 2026-11-20); M3 is partly done (LaTeX input); M3.5 (the image-model blueprint) and M4
(style) are built and wait for a confirmed real run.
Follow [CONTRIBUTING.md](CONTRIBUTING.md) for conventions, testing, and
commits. Use the implementation and its callers to verify behavior; report
disagreements with documentation instead of assuming either is correct.

## Repository map

- `figo/planner/`: planner registry and its two planners (`pi`, the default,
  which runs figo as the pi extension's child process; the one planner
  replay) and shared runtime helpers. See `docs/agents.md` and `docs/pi.md`.
- `figo/tools/`: tool declarations, toolkit dispatch and
  observation, the gate's stop protocol, shared file tools and their path
  policy.
- `figo/canvas/`: the measuring environment: SVG parsing, the
  browser renderer (measurement and PDF printing), scene model, checks,
  diffs, overlays.
- `figo/figure/`: the method-figure task up to the blueprint: spec and
  clarifying questions, style inputs (references, favorites, built-in
  styles), each direction's exemplar set and its shared style, the blueprint
  candidates and the choice, the spec and style tools, web research, prompts
  and skills, the project/pack pipeline from input to the chosen blueprint,
  the report, and the image guides. The paper pipeline stops at the
  blueprint; editable SVG comes from `/figo-edit`'s reconstruction.
- `figo/vector/`: image to editable SVG, on a figure pack: the layout traced
  on the image, pixel-measured parts, the compiler, the toolkit and its tool
  sets (semantic edits, details, assets, revisions), the gate's figure
  checks, the exports with the draw.io export and its check against the
  figure (`drawio/`, `docs/drawio.md`), starting and delivering
  `figure.svg`, and the SVG guides and template.
- `pi/`: the pi extension (TypeScript, loaded by pi without a build):
  `/figo-paper` runs the pipeline in a pi session with figo as its child process
  (`figo/planner/pi.py`); `/figo-<group>` and the chat model's `figo_command`
  tool run figo's other commands from its catalog. `pi/voice/` is a second,
  unrelated extension in the same package: pi-voice dictation (`alt+w`,
  `/dictate`), ported from cc-voice. See `docs/pi.md`.
- `figo/web/`: `figo web`, the browser front end: a local server that runs
  `pi --mode rpc` with the extension and relays it to a page (`static/`,
  no build step). It holds no pipeline logic. See `docs/web.md`.
- `figo/figure/pack.py`: one project per paper (`project.json`) holding the
  shared `input/` and `extracted/` and one or more figure packs
  (`figures/fig-<slug>/pack.json`); a figure pack keeps its own input, spec,
  blueprint, layout, SVG, exports, report, and harness state, and its
  `extracted/` links to the project's shared extraction.
- `figo/sources/`: PDF and idea extraction, masking, sketch crops.
- `figo/assets/`: local assets, independent of the figure task: vector
  icons (the curated set in `icons/`, picked from a catalog that `figo icons
  build` makes from pinned sets), isolated pictures drawn by an image model with
  their background cleared, and their provenance.
- `figo/edit/`: editing an existing image (`/figo-edit`, `docs/edit.md`): the
  shared pack (`edit.json`, versions, rounds), the user's rounds
  (`rounds.py`), and the flow (`pipeline.py`); `revise/`, one round from
  request to a checked repaint (plan, its tools and session and prompts, the
  gpt-image models of `[[edit.models]]`, pasting back, the gate, the
  pipeline); and `reconstruct/`, which redraws an image as SVG in a figure
  pack of its own with no spec, held to the original. Both stages' skills are
  in `figo/edit/skills/`.
- `figo/imagegen.py`: the image models (gpt-image and Gemini, set in
  `config.toml`) that draw the blueprint candidates; `figo/ocr.py`
  reads their text.
- `figo/session/`: revision history, the run record, and the agent-session
  runner (stopping a run is pi's `/figo-stop`; there is no event file or
  stop flag).
- `figo/judge.py`: the judge, the vision model (from `[[judges]]` in
  `config.toml`) that the libraries use to label and
  analyze figures (`figo library label` / `analyze`, `figo library poster
  label` / `analyze`) and that `figo doctor` checks.
- `figo/cli/`: the `figo` command. Each group in `cli/groups/` holds its
  parsers, handlers (reporting through `cli/output.py`: Markdown, or JSON
  with `--json`), and the actions pi offers (`cli/catalog.py`: level, effect,
  argument sources; `figo commands`, `figo choices`).
- `figo/prompt/`, `utils/`: prompt rendering, helpers (pinned Hugging Face
  downloads in `utils/hub.py`).
- `icons/`: the curated icons a run searches (`concepts.json`, the
  hand-picked list; `index.json` and `<set>/<name>.svg`, written by
  `figo icons curate`); the user's own `<set>/<name>.svg` go there too.
  Committed, like `library/`.
- `library/`: two libraries: `paper/`, the exemplar library of other
  papers' method figures by topic (`agent_reasoning`, ...), committed; and
  `poster/`, other papers' conference posters by orientation and layout,
  kept out of git (493 MB) and shipped in the dataset `figo library export`
  writes (`figo/library/`; `figo library` and `figo library poster`).
- `figo/vector/drawio/viewer/`: draw.io's viewer (Apache-2.0), pinned by
  SHA-256, which draws the draw.io exports for their check; its `README.md`
  says how to update it.
- `figo/fonts/data/`: bundled fonts with their licenses: the figure's text
  face, TeX Gyre Termes regular and bold, converted to TrueType (see
  `docs/fonts.md`), and optional Arimo and Inter.
- `tests/unit_tests/` and `tests/e2e_tests/` (offline; both use the browser);
  see [tests/README.md](tests/README.md).
- `docs/`: design decisions, architecture, representation contract, agents,
  retrieval, roadmap. Docs are written in English, each with a Chinese
  copy beside it (`<name>.zh-CN.md`); change both together.
- ResearchStudio-Reel's reference code is not kept; its upstream is
  <https://github.com/microsoft/ResearchStudio> (MIT). Agent skills live in
  `.agents/skills/` (pi) and `.claude/skills/` (Claude Code).

## Principles

- The environment judges; the agent claims. Success is the hard gate on the
  final artifact (docs/design.md §8), never the agent's `finish` status. Gate
  findings name the object and the amount, e.g. "edge end is 40 units away
  from node-planner".
- The figure spec is frozen once written. No code path may let the agent
  change it during a run; coverage of the spec is part of the gate.
- The representation contract is shared by code, prompts, and guides. Change
  `docs/representation.md`, `figo/vector/guides/svg_conventions.md`,
  and `figo/canvas/svg.py` together.
- Linux first. Read and write text as UTF-8 explicitly, use `pathlib`, and
  support non-ASCII paths (the user's projects live under `科研项目`). Prefer
  pip-installable packages plus Playwright's bundled Chromium. A system binary
  (TeX Live, LibreOffice) is installed in the `Dockerfile`, called only at its
  use site, and when missing fails with a clear error or is skipped and named
  in the report. Don't add one a pip package already covers (PyMuPDF replaces
  poppler's `pdfinfo`, `pdftoppm`, `pdftotext`).
- Product text is English: intent questions, reports, prompts, and
  text inside figures.
- Prefer mature, widely used tools (Playwright, PyMuPDF, pylatexenc,
  python-pptx) over hand-written replacements. Figo is Apache-2.0: a new
  dependency or vendored file needs a license that allows redistribution
  with it, and a vendored or copied one is listed in `NOTICE`.
- Keep optional imports (Playwright, PyMuPDF) at their use
  sites so the core and CLI help work without them.
- Keep prompts and tool descriptions short and model-facing; name only tools
  the toolkit registers.
- Validate external input at the boundary that owns it; keep internal control
  flow direct; make resource ownership explicit (the CLI owns renderers).
- Secrets and data: never log, print, or persist API keys or relay tokens.
  Keys live only in `config.toml` and pi's `~/.pi/agent/models.json`, both
  outside git (`figo/config.example.toml` and `pi/models.example.json` are the
  templates). Since 2026-11-22 the private repository carries the data a
  collaborator needs: the exemplar library (`library/paper/`), favorites
  (`preferences/`), the packs `.gitignore`
  lists, and the locked environment (`uv.lock`, `docker/pi/`,
  `Dockerfile`). The poster library (`library/poster/`), other packs, and
  `cache/` stay out of git; the poster library travels in the Hugging Face
  and ModelScope dataset. Before the
  repository goes public (decided 2026-12-14), the third-party data moves to
  Hugging Face and the public history carries none of it.
- Write prose about current behavior and real constraints; mark planned
  behavior with its milestone. In the Chinese copies (`*.zh-CN.md`), translate
  meaning into natural Chinese and keep identifiers unchanged.
- Test observable behavior with offline unit tests; drive end-to-end flows
  with the replay planner in `tests/unit_tests/fake_planner.py`, and use
  `tests/e2e_tests` for browser-dependent behavior.
  Never weaken a failing test to make a change pass.
- Every run gets the full tool set and full observations. This is a
  goal-oriented tool: don't add switches that hide tools or feedback.
- Keep code lean and readable: modules with one job, plain names, direct
  control flow, no speculative options. Delete what the design no longer
  needs instead of keeping it behind a flag.

### Module names

Each task package (`figure`, `edit`, `poster`) is one tree; a module has one
job and is named for its role:

| Role | Name |
| --- | --- |
| The task's state directory, and every read and write of it | `pack.py` |
| The frozen input: the spec, the confirmed plan | `spec.py`, `plan.py` |
| A deterministic pass from input to artifact | `compile.py` |
| Measurements, from pixels or the browser | `measure.py` |
| The findings that decide pass or fail | `gate.py` |
| The agent's tools | `toolkit.py`, and one `<phase>_tools.py` per set |
| A phase's prompts | `prompts.py` |
| An agent phase's runner | `session.py` |
| A flow that is not one agent session | `pipeline.py` |
| The user's rounds of request, work, and choice | `rounds.py` |
| What the user reads afterwards; what the agent sees back | `report.py`, `feedback.py` |
| A stage that makes one thing | named for the thing: `blueprint.py`, `crops.py` |

A package with several phases splits them into subpackages, one per phase
(`edit/revise/`, `edit/reconstruct/`), and keeps what they share at the root
(`pack.py`, `rounds.py`, `skills/`). A phase's own plan, tools, prompts, and
gate live inside its subpackage. Don't add a second name for a role: a
`checks.py` is a `gate.py`, a `spec_toolkit.py` is a `spec_tools.py`.
- Checks run through `poe` tasks in `pyproject.toml`; `poe check` is what
  CI runs (ruff, pyright, the core-imports test, tests, pi). Fix what they
  report instead of suppressing it: no bare `# type: ignore` or `# noqa`.
- Comment important code in English: protocols, concurrency, units and
  coordinate systems, thresholds, and any branch
  whose reason is not obvious. Say why and what must hold; don't narrate
  what the code already says, and leave trivial code uncommented.
- Workflow: commit once per milestone after the user confirms the demo (M1
  goes to `main`); never push without asking.

## Task skills

Two agents share this checkout. pi uses figo and loads `.agents/skills/`;
Claude Code develops and tests figo and loads `.claude/skills/`. Read the
relevant skill when the task calls for it.

| Task (pi: using figo) | Skill |
| --- | --- |
| Plan a figure with the user and write a brief for `/figo-paper` | [figure-brief](.agents/skills/figure-brief/SKILL.md) |
| Prepare one real run and report its pack | [run-figure](.agents/skills/run-figure/SKILL.md) |
| Find why a run went wrong from its pack | [diagnose-run](.agents/skills/diagnose-run/SKILL.md) |
| Write a handoff for the next session or for Claude Code (`/skill:handoff`) | [handoff](.agents/skills/handoff/SKILL.md) |
| Search the web; drive a browser | `brave-search`, `browser-tools` (badlogic/pi-skills, MIT; `npm install` in the folder once; `brave-search` needs `BRAVE_API_KEY`; `browser-tools` patched to find Chrome on Linux) |
| Find a skill for a task | [find-skills](.agents/skills/find-skills/SKILL.md) (vercel-labs/skills) |
| Stress-test a plan or design, decision by decision (`/skill:grill-me`) | [grill-me](.agents/skills/grill-me/SKILL.md) |

| Task (Claude Code: developing figo) | Skill |
| --- | --- |
| Extend the figure task's tools, checks, prompts, guides, or template | [add-task](.claude/skills/add-task/SKILL.md) |
| Change the pi extension (`pi/`) or `figo/planner/pi.py` | [pi-extension](.claude/skills/pi-extension/SKILL.md) |
| Select and run checks for a change and report evidence | [verify-change](.claude/skills/verify-change/SKILL.md) |
| Stress-test a plan or design, decision by decision | [grill-me](.claude/skills/grill-me/SKILL.md) |
| Design modules, prototype, write skills and prompts | `codebase-design`, `prototype`, `writing-for-agents` (Matt Pocock, MIT) |

The product's own agent sessions follow the skills in
`figo/figure/skills/`: process skills (`intent`, `image-prompt`,
`induce-style`, `read-exemplar`, `trace-blueprint`), layout skills (`layout-*`), and domain styles
(`style-*`); `/figo-edit`'s own (`edit-plan`, `reconstruct-figure`) are in
`figo/edit/skills/`, and those both tasks use (`trace-blueprint`,
`place-icons`, the `layout-*` families) beside the loader in `figo/skills/`.
`metadata.phases` in each front matter
names the sessions that list it. Their prompts state the task, the tools, and the rules the harness
checks; the skills hold how to work, and each rule is written once. Every
backend gets the same mechanism (`figo/skills/__init__.py`, `docs/skills.md`):
the prompt lists the phase's skills by name and description, and the agent
reads one with `read_skill` when its task matches. Development skills live in
`.agents/skills/` (pi) and `.claude/skills/` (Claude Code); `CLAUDE.md`
links to this file.
