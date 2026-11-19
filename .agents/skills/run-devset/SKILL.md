---
name: run-devset
description: Run Figo on the dev-set papers or the PaperBanana-Bench regression subset under the agreed protocol, and report gate results and comparisons separately from agent claims.
---

# Run the dev set

Read [docs/design.md](../../../docs/design.md) §2 (acceptance), §8 (hard gate),
§10 (blueprint), and §17 (dev set and evaluation) first. A run costs money: a
few images plus two agent sessions, about US$4 and 20-40 minutes for a dense
figure (2026-11). Each paper runs 3 times; say what the set will cost before
starting. Network and relay setup are as in the `run-figure` skill.

## Papers

- Starter set: 2605.11987 (Random-Set GNNs, simple), 2605.25061 (GL-LFGNN,
  medium, two branches), 2607.00529 (NoPA, complex, embedded images).
  Alternates: 2401.01326 (ATG), 2606.06878 (cross-view grasp).
- Regression: about 30 items from the PaperBanana-Bench test split. Never use
  its reference split for evaluation, and never show test-split figures to
  the agent.
  `figo ideas [ID ...]` writes the items as idea files into
  `devset/paperbanana/ideas/` (the method section and the caption, never the
  figure); `devset/paperbanana/test_meta.json` gives each item's
  `rounded_ratio` for `--aspect`.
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
- Keep the planner, model, and reasoning effort identical across runs, and the
  image side too: the `[image]` table of `config.toml` (models, `size`,
  `quality`, `directions`). Record it, without keys, with the results.
- Run unattended and alike: `--no-ask` takes the spec session's recommended
  answers and the best-screened candidate as the blueprint, so no run depends
  on what someone picked. Fix the shape with `--aspect`: the original figure's
  width / height, rounded to the nearest ratio in `[image] aspects` (with
  Gemini, its tiers). The same paper gets the same ratio in every run.
- Pin the renderer to the Playwright Chromium build so geometry is comparable:
  run `playwright install chromium` once, then set
  `FIGO_BROWSER=chromium`. Every revision and `result.json` record the
  browser name and version; check that they match across runs.
- Run each starter paper 3 times; agent runs are stochastic.

## Collect evidence

- Gate result per class from `pack.json` (`result.verdict.classes`) and the
  report, the number of gate refusals, and the user's decision if any.
- The blueprint: which candidate, its screening line (labels found, missing,
  crowded), and the prompt files in `blueprint/candidates/`.
- How far the compile got: errors and warnings of the first revision (the
  figure `submit_layout` compiled) against the final one, and whether the
  agent refined the compiled figure or rewrote it. A rewrite means the
  compile or the measurement missed; note what it missed.
- Session continuations after a dropped stream (`the stream dropped for good`
  in `.figo/figo.log`).
- Time, tool calls, revisions, and cost. Record cost; it is not an acceptance
  criterion.
- Comparison against the original figure: `figo eval <test id>
  NAME=PATH ... --study <study>` runs PaperBanana's referenced comparison
  (official prompts, original first, 3 repeats) with the first
  `[[eval.judges]]` judge in `config.toml` (gpt-6-sol). Judgements go to
  `evaluations/<study>/`, not the packs.
- For starter papers, the user's manual edit time to make the figure
  submission-ready.

Acceptance: at least 8 of 9 starter runs pass the gate, and at least 2 of the
3 starter figures need 15 minutes or less of manual editing.

## Run

```bash
figo new devset/2605.11987/paper.pdf --mask "5:0.1683,0.1086,0.799,0.2866" \
  --aspect 16:9 --no-ask --pack packs/<YYYYMMDD>-devset-2605.11987-r1 \
  > out.json 2> err.log
```

The ratio above is an example; take it from the original figure as
described under "Control the conditions". `--mask` needs a PDF: a LaTeX
project cannot be masked, so the dev set runs from the PDFs.

- `claude_code` picks up an API relay configured in the `env` block of
  `~/.claude/settings.json`; variables already set in the shell win.
- The blueprint needs at least one `[[image.models]]` table in `config.toml`
  (docs/design.md §16). Without one the run fails at the start; an image that
  cannot be drawn (after one retry) stops the run. Count such runs as failed
  and report the error from `pack.json` (`blueprint.candidates`).
- Aggregation across items arrives in M8. Until then, report each item's
  scores and note what was not scored.

## Report

State the exact commands, environment (planner, model, browser version), the
gate result of every run, and the checks or runs that were skipped. The
agent's `finish` status is a claim; never report it as success.
