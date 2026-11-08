---
name: verify-change
description: Select and run PaperHarness checks for a code, prompt, documentation, or dependency change, and report the evidence before handoff or a pull request.
---

# Verify a change

Read [CONTRIBUTING.md](../../../CONTRIBUTING.md) and
[tests/README.md](../../../tests/README.md). Use the project environment
(`.venv`); do not install unrelated extras.

## Select checks

- Core or task Python: `pytest tests/unit_tests -v` (offline, CPU). Add or
  extend tests for new behavior or a concrete regression.
- Renderer, HTML probe, or measurement changes: also
  `pytest tests/e2e_tests -v` (needs Playwright and a Chrome/Chromium).
- Prompt, profile, or tool-set changes: the prompt/tool consistency test in
  `tests/unit_tests/paperharness/tasks/` must pass; read the rendered prompts
  in a run directory (`system_prompt.md`, `tools.json`).
- Planner adapter changes: the offline adapter tests, then one short real
  session if credentials are available (state the model and cost).
- End-to-end flow: the scripted demo:

  ```bash
  paperharness run --task figure --workspace /tmp/ph-demo --paper examples/papers/tinyloop.md \
    --planner scripted --script examples/scripts/figure_demo/script.json --renderer auto
  ```

## Run repository checks

```bash
ruff check . && ruff format --check .
pytest tests/unit_tests -v
```

## Report evidence

State the exact commands, results, and environment (renderer, browser,
planner, model). Name checks that were not run and why. Keep integration
evidence (the pipeline ran) separate from task quality (the figure is good).
