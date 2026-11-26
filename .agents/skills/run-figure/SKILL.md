---
name: run-figure
description: Prepare one real figo run in pi (paper, arXiv ID, LaTeX project, or brief), hand the user the exact `/figo-paper` command, and afterwards inspect the pack and report the blueprint, the compiled and final figures, the gate verdict, time, and cost. Use when the user wants to run a real figure, try a change on a real input, or get a report on a finished pack.
---

# Run one real figure

A real run spends money and time: several image-model calls plus two agent
sessions, about US$4 and 20–40 minutes for a dense 3:1 figure (2026-11). State
the estimate before the user starts one. It changes no code.

You cannot start the run yourself: `/figo-paper` is an extension command the user
types, and while it runs pi's model is figo's agent, not you. Your part is
before and after.

## Before: prepare the command

1. Run `doctor` with `figo_command` (or have the user type `/figo-doctor`)
   and fix what it reports: `config.toml` with at least one
   `[[image.models]]`, the review model, the browser, the pi extension. Never
   print a key while checking.
2. Network: unset `ALL_PROXY all_proxy`. If HTTPS to the relay fails with
   `unexpected eof`, the local proxy drops TLS: unset `HTTPS_PROXY https_proxy
   HTTP_PROXY http_proxy` as well and go direct. Never add proxy handling to
   the code.
3. Settle the input and the shape:
   - input: a PDF, an arXiv ID, a LaTeX project, or a brief (`.md`, written
     with `/skill:figure-brief`);
   - `--aspect`: one of `[image] aspects` in `config.toml`; for a paper's
     original figure, its width / height rounded to the nearest one;
   - `--no-ask` only when the user wants it unattended: the spec session then
     takes its recommended answers and the best-screened candidate becomes the
     blueprint. Say that the user will not be asked.
4. Give the user one line to type:

   ```text
   /figo-paper <input> --aspect <W:H> [--no-ask] [--pack packs/<YYYYMMDD>-<name>]
   ```

   `/figo-paper packs/<pack>` resumes a pack that stopped.

## After: inspect, then report

Read the pack in this order, and look at every image you cite:

1. **Intent**: `notes/brief.md` and `blueprint/candidates/<name>.txt` against
   the input. Did they keep the message and the hard constraints, and drop
   the rest? `<name>.json` holds the OCR screening against the spec's labels.
2. **Blueprint**: `blueprint/blueprint.png` and why it was picked
   (`pack.json` → `blueprint.candidates`).
3. **Compiled figure**: in `.figo/revisions/`, the revision whose `action`
   is `submit_layout`. Its `report.json` counts show how far automatic
   reproduction got; `compare.png` puts blueprint and render side by side.
4. **Final figure**: the last revision's `compare.png` and
   `exports/figure.png`.
5. **Numbers**: `pack.json` → `sessions` (time, cost, gate refusals per
   phase), `result.verdict` (per gate class), `review` (visual review rounds).

Report in this shape:

- **Gate**: passed or not, per class, with the error and warning counts. The
  agent's `finish` summary is a claim; quote it separately, never as the
  result.
- **Figure**: what matches the blueprint, what drifted, what is wrong. Each
  problem with its likely cause and the fix it suggests (prompt, skill, code,
  or threshold). Use `/skill:diagnose-run` when the cause is not obvious.
- **Cost**: time and US$ per phase and in total.
- **Open**: what waits for the user's decision (`/figo-pack decide`).

Record a run worth remembering (a new failure, a record, a regression) in
`docs/roadmap.md` under the milestone it bears on.
