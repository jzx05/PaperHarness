---
name: run-devset
description: Run PaperHarness on the dev-set papers or the PaperBanana-Bench regression subset under the agreed protocol, and report gate results and comparisons separately from agent claims.
---

# Run the dev set

Read [docs/design.md](../../../docs/design.md) §2 (acceptance), §8 (hard gate),
and §17 (dev set and evaluation) first.

## Papers

- Starter set: 2605.11987 (Random-Set GNNs, simple), 2605.25061 (GL-LFGNN,
  medium, two branches), 2607.00529 (NoPA, complex, embedded images).
  Alternates: 2401.01326 (ATG), 2606.06878 (cross-view grasp).
- Regression: about 30 items from the PaperBanana-Bench test split. Never use
  its reference split for evaluation, and never show test-split figures to
  the agent.
- Sources live in `~/PaperHarness/devset/<arxiv-id>/`, never in the repository.

## Control the conditions

- Withhold the target method figure from everything the agent can see: the
  LaTeX source, PDF crops, references, and retrieved style examples. Only the
  judge and the user see it.
- Use a fresh pack (or, before M1, a fresh workspace) for every run.
- Keep the planner, model, reasoning effort, and limits identical across runs.
- Pin the renderer to the Playwright Chromium build so geometry is comparable:
  run `playwright install chromium` once, then set
  `PAPERHARNESS_BROWSER=chromium`. Every revision and `result.json` record the
  browser name and version; check that they match across runs.
- Run each starter paper 3 times; agent runs are stochastic.

## Collect evidence

- Gate result per check class, pass or fail, and whether a limit stopped the run.
- Time, tool calls, revisions, and cost. Record cost; it is not an acceptance
  criterion.
- Blind pairwise comparison against the original figure:
  `google/gemini-3.1-pro-preview` through CommonStack, both image orders,
  3 runs. Store judgements in `~/PaperHarness/evaluations/<study>/`, not in
  the packs.
- For starter papers, the user's manual edit time to make the figure
  submission-ready.

Acceptance: at least 8 of 9 starter runs pass the gate, and at least 2 of the
3 starter figures need 15 minutes or less of manual editing.

## Before M1 and M8 land

- Before M1, run the current CLI with the method section saved as Markdown:

  ```bash
  paperharness run --task figure --workspace workspaces/<id>-<n> \
    --paper <method.md> --planner claude_code --renderer playwright
  ```

  `claude_code` picks up an API relay configured in the `env` block of
  `~/.claude/settings.json`; variables already set in the shell win.
- The judge and the aggregation tooling arrive in M8. Until then, report raw
  outputs and note what was not scored.

## Report

State the exact commands, environment (planner, model, browser version), the
gate result of every run, and the checks or runs that were skipped. The
agent's `finish` status is a claim; never report it as success.
