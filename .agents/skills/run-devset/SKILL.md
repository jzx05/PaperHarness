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
- Sources live in the checkout's `devset/<arxiv-id>/`, which git ignores.
  `devset/devset.json` lists each starter paper's PDF (relative to that
  file), the
  page and box of its method figure (fractions of the page, origin at the
  top left), and its caption.

## Control the conditions

- Withhold the target method figure from everything the agent can see: pass
  its page and box as `--mask PAGE:L,T,R,B`, which removes it (text, images,
  and drawings) from the PDF before extraction, so only the redacted copy
  enters the pack. Only the judge and the user see the original. The agent's
  reads are confined to the pack, so do not pass `--allow-bash`.
- Use a fresh pack for every run.
- Keep the planner, model, and reasoning effort identical across runs.
- Pin the renderer to the Playwright Chromium build so geometry is comparable:
  run `playwright install chromium` once, then set
  `PAPERHARNESS_BROWSER=chromium`. Every revision and `result.json` record the
  browser name and version; check that they match across runs.
- Run each starter paper 3 times; agent runs are stochastic.

## Collect evidence

- Gate result per class from `pack.json` (`result.verdict.classes`) and the
  report, the number of gate refusals, and the user's decision if any.
- Time, tool calls, revisions, and cost. Record cost; it is not an acceptance
  criterion.
- Blind pairwise comparison against the original figure:
  `google/gemini-3.1-pro-preview` through CommonStack, both image orders,
  3 runs. Store judgements in `evaluations/<study>/`, not in
  the packs.
- For starter papers, the user's manual edit time to make the figure
  submission-ready.

Acceptance: at least 8 of 9 starter runs pass the gate, and at least 2 of the
3 starter figures need 15 minutes or less of manual editing.

## Run

```bash
paperharness new devset/2605.11987/paper.pdf --mask "5:0.1683,0.1086,0.799,0.2866"
```

- `claude_code` picks up an API relay configured in the `env` block of
  `~/.claude/settings.json`; variables already set in the shell win.
- The quick version needs the `[image]` table of `config.toml` (endpoint and
  key; see docs/design.md §16); runs without it record the failure and go on.
- The judge and the aggregation tooling arrive in M8. Until then, report raw
  outputs and note what was not scored.

## Report

State the exact commands, environment (planner, model, browser version), the
gate result of every run, and the checks or runs that were skipped. The
agent's `finish` status is a claim; never report it as success.
