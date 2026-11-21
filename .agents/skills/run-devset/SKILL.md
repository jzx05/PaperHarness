---
name: run-devset
description: Run figo in pi on the starter papers or the PaperBanana-Bench regression items under the agreed protocol (masked originals, fixed conditions, fresh packs), score them with `figo eval`, and report gate results and judge scores separately from agent claims. Use when the user wants a dev-set or regression run, or a before/after comparison of a change.
---

# Run the dev set

Read [docs/design.md](../../../docs/design.md) §2 (acceptance), §8 (hard
gate), §10 (blueprint), and §17 (dev set and evaluation) first.

Each item is one real run (about US$4 and 20–40 minutes for a dense figure,
2026-11), and starter papers run 3 times each. Give the user the total
estimate and the item list before anything starts.

- **Regression items run unattended**: call `figo_command` with `batch run`
  and `<study> <ids…>` (design §17); `--model` is the model pi runs with.
  It asks the user first, then runs apart from pi (one fresh pi per item,
  conditions in `evaluations/<study>/batch.json`); running it again goes on
  after a stop. The user can type `/figo-batch run` instead.
- **Starter papers** need a masked PDF, so as in
  [run-figure](../run-figure/SKILL.md) the user starts each with `/figo-paper`,
  one pi session per pack; you prepare the commands, then collect and report.

## Items

- **Starter papers** (by arXiv ID): 2605.11987 (Random-Set GNNs, simple),
  2605.25061 (GL-LFGNN, medium, two branches), 2607.00529 (NoPA, complex,
  embedded images). Alternates: 2401.01326 (ATG), 2606.06878 (cross-view
  grasp).
- **Regression**: about 30 items of the PaperBanana-Bench `test` split.
  `batch run` writes a missing item's idea file into
  `devset/paperbanana/ideas/` (method section and caption, never the
  figure); `devset/paperbanana/test_meta.json` gives each item's
  `rounded_ratio` for `--aspect`.
- `devset/` is git-ignored: `paperbanana/` (`gt/` originals, `ideas/`,
  `test_meta.json`) and `figurebench/` (`dl/`, `gt/`).
- The `ref` split is the exemplar library: never evaluate on it. Never let
  the agent see a `test` figure.

## Fix the conditions

Every run of a comparison must differ only in what is being compared.

- **Hide the original.** For a paper, pass `--mask PAGE:L,T,R,B` (fractions
  of the page, origin top left): the region is removed from the PDF before
  extraction, so only the redacted copy enters the pack. `--mask` needs a
  PDF; LaTeX projects cannot be masked. Idea files never contain the figure.
- **Unattended and alike**: `--no-ask` (recommended answers, best-screened
  candidate), and `--aspect` from the original's ratio, the same for every
  run of an item.
- **Fresh pack per run**: `--pack packs/<YYYYMMDD>-devset-<item>-r<n>`.
- **Same agent and image side**: the same pi model (`/model`) and thinking
  level, and the same `[image]` table of `config.toml` (models, `size`,
  `quality`, `directions`). Record them, without keys.
- **Same renderer**: `FIGO_BROWSER=chromium` (the Playwright build). Each
  `result.json` records the browser version; check that they match.

A run command, for the user to type:

```text
/figo-paper <paper.pdf> --mask "5:0.168,0.109,0.799,0.287" --aspect 16:9 --no-ask --pack packs/<YYYYMMDD>-devset-2605.11987-r1
```

## Collect, per run

- Gate per class (`pack.json` → `result.verdict.classes`) and gate refusals
  per session.
- Blueprint: the chosen candidate, its screening (labels found, missing,
  crowded), its prompt file.
- Compile reach: errors and warnings of the first revision after
  `submit_layout` against the final one; whether the agent refined the
  compiled figure or rewrote it (a rewrite means compile or measurement
  missed something: say what).
- Dropped streams (`the stream dropped for good` in `.figo/figo.log`), time,
  tool calls, revisions, and cost. Cost is recorded, not judged.
- A run that fails before a figure (no image model, an image that could not
  be drawn after one retry) counts as failed; quote the error from
  `pack.json` → `blueprint.candidates`.

## Score

For a batch, `figo_command` `batch report <study>` shows where the runs stand;
`batch judge <study>` (asks first, paid) judges every exported figure not yet
judged and writes the table to `evaluations/<study>/summary.json`.
For a single figure, `eval <test id> NAME=PATH ...` runs PaperBanana's
referenced comparison (official prompts, original first, 3 repeats) with the
first `[[eval.judges]]` judge in `config.toml`. Results go to
`evaluations/<study>/`, which is committed; never into the packs.

For starter papers, the user times their manual edit to submission-ready.

**Acceptance** (design §2): at least 8 of 9 starter runs pass the gate, and
at least 2 of the 3 starter figures need 15 minutes or less of manual edit.

## Report

1. Conditions: model, thinking level, `[image]` settings, browser version,
   the exact `/figo-paper` lines.
2. A table, one row per run: item, gate, refusals, compile reach, judge
   score, time, cost.
3. Against acceptance, and against the previous study if one exists.
4. What was skipped or failed, and why.

The agent's `finish` status is a claim; never report it as success.
