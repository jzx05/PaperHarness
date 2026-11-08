---
name: add-task
description: Add a PaperHarness task plugin (figure, poster, slides, chart, ...) or extend a task's tools, checks, prompts, guides, or templates using the existing task contracts.
---

# Add or extend a task

Read [docs/architecture.md](../../../docs/architecture.md), the task contracts
in [paperharness/tasks/spec.py](../../../paperharness/tasks/spec.py) and
[registry.py](../../../paperharness/tasks/registry.py), and
[CanvasToolkit](../../../paperharness/canvas/toolkit.py). Use the closest
existing task as the template: `tasks/figure` for SVG artifacts,
`tasks/poster` for HTML pages.

## Wire the task

1. Create `tasks/<name>/` with a lazy `__init__.py` exposing `get_task_spec`
   and `get_toolkit` (copy the figure task's pattern so discovery stays cheap).
2. `spec.py`: `TaskSpec` (name, source file, prompts, CLI options with `None`
   defaults, option parsing merged over stored workspace options, template)
   and `get_toolkit(workspace, config, renderer, trace_path)` building a
   `FileAccess` policy and `CheckContext`.
3. `toolkit.py`: subclass `CanvasToolkit`; set `checks`; implement
   `measure(source, rasterize, overlay)` returning a `Measurement`. Set any
   attribute `measure` needs before calling `super().__init__()`, because the
   base records the baseline revision during construction.
4. New checks go through `register_check` in `paperharness/canvas/checks.py`
   when they apply to more than one task; otherwise keep them in the task and
   append them to the task's check list.
5. Tools: methods decorated with `@tool` on an owner class, registered by the
   toolkit, gated by the profile when they change what the agent can do.
   Stateful tools (those that change the source) are followed by a capture.
6. Prompts in `prompt_bundle.py` and `prompts/`; model-facing guides in
   `guides/`; the source template in `templates/`. Mention only tools the
   active profile registers.

## Validate

Extend the unit tests under `tests/unit_tests/tasks/<name>/` (null renderer)
and, if measurement depends on the browser, `tests/e2e_tests/`. Add a scripted
demo under `examples/scripts/` when the task has an end-to-end flow. Then
follow [verify-change](../verify-change/SKILL.md).
