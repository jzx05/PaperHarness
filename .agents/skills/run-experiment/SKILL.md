---
name: run-experiment
description: Run and compare PaperHarness agent sessions across harness profiles, planners, and tasks, with controlled settings and evidence that separates environment verdicts from agent claims.
---

# Run an experiment

Read [docs/experiments.md](../../../docs/experiments.md) and
[docs/harness_profiles.md](../../../docs/harness_profiles.md) first.

## Control the conditions

- Fix planner, model, reasoning effort, `--max-turns`, `--timeout-s`, budget,
  renderer, and task options across the conditions being compared. Change one
  factor at a time (usually `--profile`). Always pass `--profile` explicitly;
  without it the CLI uses the task's full set (figure `ops`, poster `fill`).
- Give every condition a fresh workspace created from the same template and
  paper. Never reuse a workspace across conditions; revisions accumulate.
- Claude runs ignore user and project settings (`setting_sources=[]`). Codex
  still reads `CODEX_HOME`; point it at a clean directory for controlled runs.
- Without `--allow-bash`, Claude has file tools only. Keep that choice the
  same across conditions.
- Repeat each condition several times; agent runs are stochastic.

## Collect evidence

Each run directory holds `result.json`, `trace.jsonl`, `transcript.jsonl`,
the rendered prompts, and `tools.json`; the workspace holds every revision.
Report:

- verdict pass rate and error/warning counts (`result.json:verdict`);
- cost and effort: `planner_stats` (tokens, cost), tool calls, revisions, time.

The agent's `finish` status is a claim; never report it as success. Visual
quality and faithfulness need human or separately validated model judgements;
store those next to the run directories rather than in them.
