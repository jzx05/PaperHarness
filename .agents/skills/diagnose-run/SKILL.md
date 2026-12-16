---
name: diagnose-run
description: Find why a figo run went wrong (a weak blueprint, a figure that drifts from it, a gate that passed something broken or refused something fine, a crash, a stuck or costly phase) from the evidence in its pack, and report the cause, the owning stage, and the fix. Use when the user hands you a pack, says a run or figure is broken, or asks why something happened.
license: MIT (diagnosis loop adapted from Matt Pocock's diagnosing-bugs; see LICENSE)
---

# Diagnose a run

The environment judges, the agent claims: start from what the gate and the
files show, never from the agent's `finish` summary. Redact keys and relay
tokens from anything you quote.

Your output is a diagnosis, not a test suite: tests and regression tests are
written in the development environment (Claude Code). When a fix needs code,
say exactly what and where, and offer a handoff (`/skill:handoff`).

## 1. Pin the symptom

Restate the user's complaint as something observable in the pack (an image
region, a gate finding, a log line, a number), and show it. If you cannot
point to it, ask before going on: a wrong symptom leads to a wrong fix.

## 2. Read the pack, in this order

1. `pack.json`: `sessions` (phase, model, elapsed, cost, gate refusals),
   `result.verdict` (counts per gate class), `review` (visual review rounds),
   `blueprint.candidates` (model, direction, exemplar, screening, error), the
   `spec` and `layout` hashes.
2. `.figo/runs/<stamp>-<phase>/`: `result.json`, `system_prompt.md` and
   `user_prompt.md` (what the agent was told), `tools.json` (what it could
   call), `trace.jsonl` (each tool call with its error and revision),
   `transcript.jsonl` (stats, and the pi session file holding the full
   conversation).
3. `.figo/figo.log`, then `.figo/revisions.json` and `.figo/revisions/rNNN/`
   (`compare.png`, `report.json`) to find the revision where it went wrong.
4. The artifacts: `blueprint/blueprint.png` against `exports/figure.png`,
   `layout.json`, `figure.svg`, `report.md`. Look at the images.

## 3. Place the fault in one stage

The first stage whose output is already wrong owns the problem; later stages
only inherit it.

| Symptom | Stage | Where the fix lives |
| --- | --- | --- |
| Wrong components or relations, missing formula | spec | `figo/figure/skills/intent`, the spec toolkit, extraction (`figo/sources/`) |
| Ugly blueprint, wrong layout, garbled text | blueprint | `image-prompt`, `layout-*`, `style-*` skills, `candidates.py`, `figo/imagegen.py`, exemplar choice |
| Figure drifts from a good blueprint | layout / draw | `trace-blueprint`, `layout_tools.py`, `compile.py`, `measure.py`, `guides/` |
| Gate passed a broken figure or refused a fine one | gate | `figo/vector/gate.py`, `figo/canvas/` checks and thresholds |
| Crash, hang, dropped stream, wrong cost | harness | `figo/planner/pi.py`, `figo/figure/pipeline.py`, `pi/figo/` |

## 4. Reproduce cheaply

Use the cheapest check that shows the symptom, run it, and quote the output:

- **Gate**: `figo_command` `pack check <pack>` re-judges the current
  `figure.svg`. To judge an older revision, copy the pack to `/tmp` and put
  that revision's `figure.svg` in place; never change the original pack.
- **Prompt or skill**: compare `system_prompt.md` and the skill text with
  what the agent did in the transcript. Model behavior is one sample per
  run; say so, and suggest a rerun with `/skill:run-figure` if more evidence
  is needed.
- **Crash or hang**: the traceback or the last lines of `figo.log`, and the
  last tool call in `trace.jsonl`.

## 5. Hypothesise, then check

List 3–5 ranked, falsifiable hypotheses ("if X is the cause, then Y in the
pack shows it"), show them to the user, and check them one at a time against
the evidence. Drop the ones the evidence contradicts.

## 6. Report

- **Symptom**: what the user saw, pinned to the pack.
- **Cause**: the hypothesis that held, with the evidence.
- **Stage**: the owning stage from the table.
- **Fix**: at that layer (prompt, skill, code, or threshold), concrete
  enough to implement. Fix the cause: never weaken a check, never let the
  agent change a frozen spec or layout, never add a switch that hides tools
  or feedback. A gate finding names the object and the amount.
- **Next**: a skill or prompt edit you may make here if the user asks; code
  changes and their tests go to the development side with a handoff.
