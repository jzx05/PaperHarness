---
name: verify-change
description: Select and run Figo checks for a code, prompt, documentation, or dependency change, and report the evidence before handoff or a pull request.
---

# Verify a change

Read [CONTRIBUTING.md](../../../CONTRIBUTING.md) and
[tests/README.md](../../../tests/README.md). Use the project environment
(`.venv`); do not install unrelated extras.

## Select checks

- Any Python change: `pytest tests/unit_tests tests/e2e_tests -v`. Tests are
  offline but need Playwright and a browser (the Playwright Chromium or the
  system Chrome), as real runs do; the blueprint tests also need the
  `blueprint` extra (RapidOCR, Pillow). Add or extend tests for new behavior
  or a concrete regression. Never weaken a failing test to make a change pass.
- Prompt, skill, or tool-set changes: read the rendered prompts and
  declarations in a run directory (`.figo/runs/<id>/system_prompt.md`,
  `tools.json`) and check that they name only registered tools. A rule the
  harness checks lives in the prompt; how to work lives in the session's skill
  (`figo/figure/skills/`); state each once.
- pi extension or `figo/planner/pi.py` changes: the checks in the
  [pi-extension](../pi-extension/SKILL.md) skill. Never print or log a key
  or relay token while debugging.
- End-to-end flow: the replayed figure task, from a paper to the chosen
  blueprint through the CLI (the script is
  `examples/scripts/figure_demo/script.json`, replayed by
  `tests/unit_tests/fake_planner.py`):

  ```bash
  pytest tests/unit_tests/figo/figure/test_pipeline.py
  ```

- A change that needs the real image model or agent: ask the user to run it
  in pi (`/skill:run-figure` prepares the `/figo-paper` line and reports the
  pack); never start a paid run yourself.
- Paths: changes to file I/O or paths need a case with a non-ASCII path,
  because paths may contain non-ASCII characters such as `科研项目`.

## Run repository checks

```bash
.venv/bin/poe check    # what CI runs: lint, pyright, core imports, tests, e2e, pi
```

`.venv/bin/poe` lists the single tasks (`lint`, `typecheck`, `core`, `test`,
`e2e`, `cov`, `pi`, `hooks`) for a narrower check while iterating; finish with
`poe check`.

## Report evidence

State the exact commands, results, and environment (browser, planner,
model). Name checks that were not run and why. Keep integration
evidence (the pipeline ran) separate from task quality (the figure is good).
