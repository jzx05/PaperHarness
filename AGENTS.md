# Working on PaperHarness

PaperHarness is a research harness: off-the-shelf coding agents (Claude Code,
Codex) write scientific figures and posters as code, and the harness turns the
workspace into an observable, checkable environment. Follow
[CONTRIBUTING.md](CONTRIBUTING.md) for conventions, testing, and commits. Use
the implementation and its callers to verify behavior; report disagreements
with documentation instead of assuming either is correct.

## Repository map

- `paperharness/planner/`: planner registry and adapters (Claude Agent SDK,
  Codex SDK, DeepSeek Harness SDK, scripted replay), shared runtime helpers,
  and the MCP bridges (stdio, in-process HTTP). See `docs/agents.md`.
- `paperharness/tools/`: tool declarations, toolkit dispatch and observation,
  harness profiles, shared file tools.
- `paperharness/canvas/`: the shared creation environment: workspace, scene
  model, SVG/HTML parsing, renderers (including PDF printing), checks, diffs,
  overlays, poster fill measurement, and `CanvasToolkit`.
- `paperharness/session/`: revision history and the session runner (run
  records).
- `paperharness/tasks/`: task contracts and discovery. `tasks/<task>/` owns each
  concrete task: spec and options, toolkit, prompts, guides, templates.
- `paperharness/sources/`, `memory/`, `evaluation/`, `prompt/`, `cli/`, `utils/`:
  paper loading, optional memory, run records, prompt rendering, entry points.
- `tests/unit_tests/` (offline) and `tests/e2e_tests/` (browser); see
  [tests/README.md](tests/README.md).
- `docs/`: design decisions, architecture, representation contract, profiles,
  experiments, roadmap.
- `skills/`: agent skills vendored from ResearchStudio-Reel (`paper2assets`,
  `paper2poster`); see [skills/README.md](skills/README.md). Ruff skips this
  directory. Development skills live in `.agents/skills/` instead.
- `research/`: research notes (Chinese) copied on 2026-11-09: related work,
  neighbor systems, Reel, benchmarks, Harness VLA. They are snapshots;
  `docs/design.md` wins where they conflict.

## Principles

- The environment judges; the agent claims. Report `verdict` (deterministic
  checks on the final artifact), never `agent_finish`, as task success.
- Keep profiles comparable. Stored revisions and the verdict are computed the
  same way under every profile; only observations and registered tools differ.
  When a profile changes, update `paperharness/prompt/common.py` and keep the
  prompt/tool consistency test passing.
- The representation contract is shared by code, prompts, and guides. Change
  `docs/representation.md`, `tasks/figure/guides/svg_conventions.md`, and
  `paperharness/canvas/svg.py` together.
- Keep optional imports (agent SDKs, `mcp`, Playwright, PyMuPDF) at
  their use sites so the core, task discovery, and CLI help work without them.
- Keep prompts and tool descriptions short and model-facing; name only tools
  the active profile registers.
- Validate external input at the boundary that owns it; keep internal control
  flow direct; make resource ownership explicit (the CLI owns renderers).
- Write prose about current behavior and real constraints. Translate meaning
  into natural Chinese for Chinese docs and keep identifiers unchanged.
- Test observable behavior with offline unit tests; use the scripted planner
  for end-to-end flows and `tests/e2e_tests` for browser-dependent behavior.
  Never weaken a failing test to make a change pass.

## Task skills

Read the relevant skill when the task calls for it.

| Task | Skill |
| --- | --- |
| Add a task plugin or extend a task's tools, checks, prompts, or templates | [add-task](.agents/skills/add-task/SKILL.md) |
| Select and run checks for a change and report evidence | [verify-change](.agents/skills/verify-change/SKILL.md) |
| Run or compare agent sessions across profiles and planners | [run-experiment](.agents/skills/run-experiment/SKILL.md) |
| Connect a new coding agent as a planner backend | [add-planner](.agents/skills/add-planner/SKILL.md) |

Skill sources live in `.agents/skills/`. `.claude/skills` links to that
directory and `CLAUDE.md` links to this file, so both clients share them.
