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
  `pytest tests/e2e_tests -v` (needs Playwright and a browser: the system
  Edge or Chrome, or the Playwright Chromium).
- Prompt or tool-set changes: the prompt/tool consistency test in
  `tests/unit_tests/paperharness/tasks/` must pass; read the rendered prompts
  in a run directory (`system_prompt.md`, `tools.json`).
- Planner adapter changes: the offline adapter tests, then one short real
  session if credentials are available (state the model and cost). Never print
  or log `ANTHROPIC_AUTH_TOKEN` or any other key while debugging.
- End-to-end flow: the scripted demo:

  ```bash
  paperharness run --task figure --workspace workspaces/ph-demo --paper examples/papers/tinyloop.md \
    --planner scripted --script examples/scripts/figure_demo/script.json --renderer auto
  ```

- Windows: run the checks on Windows (Git Bash or PowerShell), the only
  supported platform. Changes to file I/O or paths need a case with a
  non-ASCII path, because the user's projects live under `科研项目`.

## Run repository checks

```bash
ruff check . && ruff format --check .
pytest tests/unit_tests -v
```

## Report evidence

State the exact commands, results, and environment (renderer, browser,
planner, model). Name checks that were not run and why. Keep integration
evidence (the pipeline ran) separate from task quality (the figure is good).
