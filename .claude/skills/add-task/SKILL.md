---
name: add-task
description: Extend the Figo method-figure task (figo/figure and figo/vector: tools, checks, prompts, guides, template, pipeline stages) using the existing contracts.
---

# Extend the figure task

Read [docs/architecture.md](../../../docs/architecture.md) first. The figure
task is two packages.

- [figo/figure/](../../../figo/figure/) goes from a paper or an idea to a
  chosen blueprint: the pack (`pack.py`), the spec (`spec.py`) and the spec
  session's tools (`spec_tools.py`), style inputs and exemplars (`style.py`,
  `exemplars.py`, `style_tools.py`), web research (`research.py`,
  `web_tools.py`), the image candidates (`candidates.py`), their screening
  (`measure.py`), and the choice (`blueprint.py`), prompts (`prompts.py`),
  the spec and style sessions (`session.py`), the pipeline (`pipeline.py`),
  the report (`report.py`), the image guides (`guides/`), and the sessions'
  `skills/`.
- [figo/vector/](../../../figo/vector/) turns an image into editable SVG;
  `/figo-edit`'s reconstruction (`figo/edit/reconstruct/`) drives it: the
  layout (`layout.py`, `layout_tools.py`), the compiler (`compile.py`),
  parts (`parts/`), the toolkit and its tool sets (`toolkit.py`,
  `object_tools.py`, `detail_tools.py`, `asset_tools.py`,
  `revision_tools.py`), the gate's figure checks (`gate.py`), the exports
  (`export.py`, `drawio/`), starting and delivering `figure.svg`
  (`pipeline.py`), and the SVG guides and template (`guides/`,
  `templates/`). Pixel measurement is `figo/canvas/measure.py`.

A new kind of output (for example a teaser figure) would follow the same
shape in its own package.

## Where changes go

1. **Checks.** Scene checks go through `register_check(name, gate_class)` in
   `figo/canvas/checks.py`; checks that need the figure pack belong in
   `vector/gate.py`, and the reconstruction's checks against the original in
   `edit/reconstruct/gate.py`. Registering does not run a check: list it in
   `SCENE_CHECKS` or in the reconstruction's `CHECKS`
   (`figo/edit/reconstruct/session.py`), the one list production runs. Every
   check belongs to one of the gate's kinds (docs/design.md §8). Keep
   findings specific: which object, and by how much.
2. **Tools.** Methods decorated with `@tool` on an owner class, registered by
   the toolkit. Stateful tools (those that change the source) are followed by
   a capture. Every run gets the full tool set; don't add switches that hide
   tools or feedback.
3. **Hooks.** pi's own file edits reach the
   toolkit through `guard_edit`, `guard_read`, `after_edit`, and
   `before_stop`; keep those entry points consistent with the harness file
   tools' `FileAccess` policy.
4. **Spec fields.** Change `FigureSpec`, the example and rules in
   `figure/prompts.py`, the screening that reads them (`screen` in
   `figure/measure.py`), and `spec_markdown` together.
5. **Prompts, skills, and guides.** All model-facing and user-facing text is
   English. The prompt states the session's task, its tools, and the rules
   the harness checks; the skills (`figure/skills/`, listed per session by
   `metadata.phases`, see `docs/skills.md`) hold how to work; write them
   with [writing-for-agents](../writing-for-agents/SKILL.md). Write each rule
   once. Mention only tools the session's toolkit registers; text from the user or the paper goes in as a variable
   value, never into a template.
6. **Pipeline stages.** Each stage records its outcome in `pack.json` so
   `resume` can continue after it; the report is rebuilt from `pack.json`.
   Files the agent may not change once submitted are frozen through
   `pack.FROZEN` and hash-checked by the gate.
7. **Large outputs go through tools.** Anything long the agent would have to
   copy (formula fragments, crops) is written by a tool, not pasted: a
   response that runs for minutes is cut off by the connection.

## Validate

Extend the tests under `tests/unit_tests/figo/figure/` and
`tests/unit_tests/figo/vector/` (they use the
session browser and never reach the network). Update the replayed script,
`examples/scripts/figure_demo/script.json`, and
`tests/unit_tests/figo/figure/test_pipeline.py` when the end-to-end flow
changes. Then follow
[verify-change](../verify-change/SKILL.md).
