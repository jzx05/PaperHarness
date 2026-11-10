# Working on PaperHarness

PaperHarness is a personal, Windows-first tool that turns a paper (arXiv ID,
LaTeX project, or PDF) or a clear idea into an editable SVG method figure,
exported to PDF, PNG, and PPTX. A coding agent plans and edits; a fixed set of
mature tools renders, measures, and checks; a hard gate on the final artifact
decides success. The architecture follows Harness VLA (RPent) and borrows
ResearchStudio-Reel's mechanisms.

The project was repositioned on 2026-11-10. [docs/design.md](docs/design.md)
records the decisions, and [docs/roadmap.md](docs/roadmap.md) the milestones
(M0–M9) on the `v1` branch. Until M0 lands, the code still has the old
structure: ablation profiles, the poster task, and Reel under `skills/`.
Follow [CONTRIBUTING.md](CONTRIBUTING.md) for conventions, testing, and
commits. Use the implementation and its callers to verify behavior; report
disagreements with documentation instead of assuming either is correct.

## Repository map

- `paperharness/planner/`: planner registry and adapters (Claude Agent SDK,
  Codex SDK, DeepSeek Harness SDK, scripted replay), shared runtime helpers,
  and the MCP bridges (stdio, in-process HTTP). See `docs/agents.md`.
- `paperharness/tools/`: tool declarations, toolkit dispatch and observation,
  shared file tools. `profile.py` holds the ablation profiles that M0 removes.
- `paperharness/canvas/`: the creation environment: workspace, scene model,
  SVG/HTML parsing, renderers (including PDF printing), checks, diffs,
  overlays, and `CanvasToolkit`.
- `paperharness/session/`: revision history and the session runner (run
  records).
- `paperharness/tasks/`: task contracts and discovery. `tasks/figure/` is the
  task under development; `tasks/poster/` is frozen while paper2poster is
  paused.
- `paperharness/sources/`, `memory/`, `evaluation/`, `prompt/`, `cli/`, `utils/`:
  paper loading, optional memory, run records, prompt rendering, entry points.
- `tests/unit_tests/` (offline) and `tests/e2e_tests/` (browser); see
  [tests/README.md](tests/README.md).
- `docs/`: design decisions, architecture, representation contract, agents,
  roadmap. Docs are written in Chinese.
- `skills/`: ResearchStudio-Reel's `paper2assets` and `paper2poster`, kept
  as a reference implementation only; the harness never calls them. M0 moves
  them to `reference/reel/`. Ruff skips this directory. Development skills
  live in `.agents/skills/` instead.
- `research/`: research notes (Chinese) from before the repositioning. They
  are background only; `docs/design.md` wins where they conflict.

## Principles

- The environment judges; the agent claims. Success is the hard gate on the
  final artifact (docs/design.md §8), never the agent's `finish` status. Gate
  findings name the object and the amount, e.g. "edge end is 40 units away
  from node-planner".
- The figure spec is frozen once written. No code path may let the agent
  change it during a run; coverage of the spec is part of the gate.
- The representation contract is shared by code, prompts, and guides. Change
  `docs/representation.md`, `tasks/figure/guides/svg_conventions.md`, and
  `paperharness/canvas/svg.py` together.
- Windows first. Read and write text as UTF-8 explicitly, use `pathlib`, and
  support non-ASCII paths (the user's projects live under `科研项目`). Depend
  only on pip-installable packages plus the system Edge: no poppler,
  Ghostscript, LibreOffice, fontconfig, cairo, or WSL.
- Product text is English: dashboard, intent questions, reports, prompts, and
  text inside figures.
- Prefer mature, widely used tools (Playwright, PyMuPDF, pylatexenc,
  python-pptx) over hand-written replacements. This is a personal tool, so
  licenses don't constrain choices.
- Keep optional imports (agent SDKs, `mcp`, Playwright, PyMuPDF) at their use
  sites so the core, task discovery, and CLI help work without them.
- Keep prompts and tool descriptions short and model-facing; name only tools
  the toolkit registers.
- Validate external input at the boundary that owns it; keep internal control
  flow direct; make resource ownership explicit (the CLI owns renderers).
- Secrets and data: never log, print, or persist API keys or relay tokens.
  Paper sources and dev-set downloads stay outside the repository
  (`~/PaperHarness/devset/`).
- Write prose about current behavior and real constraints; mark planned
  behavior with its milestone. In Chinese docs, translate meaning into natural
  Chinese and keep identifiers unchanged.
- Test observable behavior with offline unit tests; use the scripted planner
  for end-to-end flows and `tests/e2e_tests` for browser-dependent behavior.
  Never weaken a failing test to make a change pass.
- The ablation profiles are being removed (M0): don't extend them or add new
  profile gates.
- Workflow: develop on `v1`; commit once per milestone after the user confirms
  the demo; never push without asking.

## Task skills

Read the relevant skill when the task calls for it.

| Task | Skill |
| --- | --- |
| Add a task plugin or extend a task's tools, checks, prompts, or templates | [add-task](.agents/skills/add-task/SKILL.md) |
| Select and run checks for a change and report evidence | [verify-change](.agents/skills/verify-change/SKILL.md) |
| Run the dev set or the PaperBanana-Bench regression and report results | [run-devset](.agents/skills/run-devset/SKILL.md) |
| Connect a new coding agent as a planner backend | [add-planner](.agents/skills/add-planner/SKILL.md) |

Skill sources live in `.agents/skills/`. `.claude/skills` links to that
directory and `CLAUDE.md` links to this file, so both clients share them.
