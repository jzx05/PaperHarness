---
name: verify-change
description: Select and run PaperHarness checks for a code, prompt, documentation, or dependency change, and report the evidence before handoff or a pull request.
---

# Verify a change

Read [CONTRIBUTING.md](../../../CONTRIBUTING.md) and
[tests/README.md](../../../tests/README.md). Use the project environment
(`.venv`); do not install unrelated extras.

## Select checks

- Any Python change: `pytest tests/unit_tests tests/e2e_tests -v`. Tests are
  offline but need Playwright and a browser (the system Edge or Chrome, or the
  Playwright Chromium), as real runs do. Add or extend tests for new behavior
  or a concrete regression.
- Prompt or tool-set changes: read the rendered prompts and declarations in a
  run directory (`.paperharness/runs/<id>/system_prompt.md`, `tools.json`) and
  check that they name only registered tools.
- Planner adapter changes: the offline adapter tests, then one short real
  session if credentials are available (state the model and cost). Never print
  or log `ANTHROPIC_AUTH_TOKEN` or any other key while debugging.
- End-to-end flow: the scripted demo, in a scratch home:

  ```bash
  PAPERHARNESS_HOME=$(mktemp -d) paperharness new examples/papers/tinyloop.md --no-draft \
    --planner scripted --script examples/scripts/figure_demo/script.json
  ```

- Windows: run the checks on Windows (Git Bash or PowerShell), the only
  supported platform. Changes to file I/O or paths need a case with a
  non-ASCII path, because the user's projects live under `科研项目`.

## Run repository checks

```bash
ruff check . && ruff format --check .
pytest tests/unit_tests tests/e2e_tests -v
```

## Report evidence

State the exact commands, results, and environment (browser, planner,
model). Name checks that were not run and why. Keep integration
evidence (the pipeline ran) separate from task quality (the figure is good).
