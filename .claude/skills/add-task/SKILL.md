---
name: add-task
description: Extend the Figo method-figure task (tools, checks, prompts, guides, template, pipeline stages) using the existing contracts.
---

# Extend the figure task

Read [docs/architecture.md](../../../docs/architecture.md) first. The figure
task lives in [figo/figure/](../../../figo/figure/): the spec
(`spec.py`), the image candidates and the choice (`blueprint.py`), the layout
(`layout.py`, `layout_tools.py`), pixel measurement (`measure.py`), the
compiler from layout to SVG (`compile.py`), the gate's figure checks
(`gate.py`), the two toolkits (`spec_toolkit.py` for the spec session,
`toolkit.py` for the draw session), semantic edits (`ops.py`, including
`place_formulas`), prompts (`prompts.py`), the pipeline (`pipeline.py`), the
report (`report.py`), the model-facing `guides/` and `templates/`, the image
system prompt (`image_system.md`), and the sessions' `skills/`. A new kind of
output (for example a teaser figure) would follow the same shape in its own
package.

## Where changes go

1. **Checks.** Scene checks go through `register_check(name, gate_class)` in
   `figo/canvas/checks.py` and are listed in `FIGURE_CHECKS`; checks
   that read the frozen spec belong in `figure/gate.py` (`SPEC_CHECKS`). Every
   check belongs to one of the five gate classes (docs/design.md §8). Keep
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
   `prompts.py`, the gate checks that read them, and `spec_markdown` together.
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

Extend the tests under `tests/unit_tests/figo/figure/` (they use the
session browser and never reach the network). Update the scripted demo under
`examples/scripts/figure_demo/` when the end-to-end flow changes. Then follow
[verify-change](../verify-change/SKILL.md).
