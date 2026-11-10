---
name: add-task
description: Extend the PaperHarness method-figure task (tools, checks, prompts, guides, template, pipeline stages) using the existing contracts.
---

# Extend the figure task

Read [docs/architecture.md](../../../docs/architecture.md) first. The figure
task lives in [paperharness/figure/](../../../paperharness/figure/): the spec
(`spec.py`), the gate's figure checks (`gate.py`), the two toolkits
(`spec_toolkit.py` for the spec session, `toolkit.py` for the draw session),
semantic edits (`ops.py`), prompts (`prompts.py`), the pipeline
(`pipeline.py`), the report (`report.py`), and the model-facing `guides/` and
`templates/`. paper2poster is paused; a new kind of output (for example a
teaser figure) would follow the same shape in its own package.

## Where changes go

1. **Checks.** Scene checks go through `register_check(name, gate_class)` in
   `paperharness/canvas/checks.py` and are listed in `FIGURE_CHECKS`; checks
   that read the frozen spec belong in `figure/gate.py` (`SPEC_CHECKS`). Every
   check belongs to one of the six gate classes (docs/design.md §8). Keep
   findings specific: which object, and by how much.
2. **Tools.** Methods decorated with `@tool` on an owner class, registered by
   the toolkit. Stateful tools (those that change the source) are followed by
   a capture. Every run gets the full tool set; don't add switches that hide
   tools or feedback.
3. **Hooks.** Claude Code's own edits reach the toolkit through
   `guard_edit`, `guard_read`, `after_edit`, and `before_stop`; keep those
   entry points consistent with the harness file tools' `FileAccess` policy.
4. **Spec fields.** Change `FigureSpec`, the example and rules in
   `prompts.py`, the gate checks that read them, and `spec_markdown` together.
5. **Prompts and guides.** All model-facing and user-facing text is English.
   Mention only tools the session's toolkit registers; text from the user or
   the paper goes in as a variable value, never into a template.
6. **Pipeline stages.** Each stage records its outcome in `pack.json` so
   `resume` can continue after it; the report is rebuilt from `pack.json`.

## Validate

Extend the tests under `tests/unit_tests/paperharness/figure/` (they use the
session browser and never reach the network). Update the scripted demo under
`examples/scripts/figure_demo/` when the end-to-end flow changes. Then follow
[verify-change](../verify-change/SKILL.md).
