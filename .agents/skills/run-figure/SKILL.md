---
name: run-figure
description: Run PaperHarness end to end on one paper or brief with the real image model and agent, watch it, and report the blueprint, the compiled and final figures, the gate, and the cost. Use when asked to run a real figure, try a change on a real input, or reproduce a run.
---

# Run one real figure

A real run costs money (an image or a few, plus two agent sessions: about
US$4 and 20 minutes for a dense 3:1 figure on 2026-11-16) and changes nothing
in the code. Say so before starting, and start only when the user asked for a
real run.

## Before

- `config.toml` has an `[[image.models]]` table (docs/design.md §16) and
  `~/.claude/settings.json` the agent relay; check without printing keys.
- The `blueprint` extra is installed (`python -c "import rapidocr, PIL"`).
- Network: unset `ALL_PROXY all_proxy`; if the local proxy drops TLS (curl
  to the relay fails with `unexpected eof`), unset `HTTPS_PROXY https_proxy
  HTTP_PROXY http_proxy` too and go direct. Never add proxy code to the
  package. In Claude Code, outbound HTTPS needs the sandbox disabled for this
  one command.
- Without a terminal, add `--no-ask`: the spec session takes its recommended
  answers and the best-screened candidate becomes the blueprint. Tell the user
  that they were not asked.

## Run

```bash
paperharness new <paper-or-brief> --aspect <ratio> --no-ask \
  --pack packs/<YYYYMMDD>-<name> > out.json 2> err.log
```

Run it in the background and wait for it to finish; `err.log` shows the
stages and the agent's one-line narration.

## Look, then report

From the pack, in this order:

1. `notes/brief.md` and `blueprint/candidates/<name>.txt` against the input:
   did the summary and the prompt keep the message and the hard constraints,
   and distill the rest? `<name>.json` has the OCR screening against the
   spec's labels.
2. `.paperharness/revisions/`: the revision right after `submit_layout` is the
   compiled figure; its `report.json` counts say how far automatic
   reproduction got, and `compare.png` shows blueprint and render side by side.
3. The final revision's `compare.png` and `exports/figure.png`.
4. `pack.json`: `sessions` (time and cost per session), `result.verdict`.

Report what the gate judged and what the agent claimed separately (CLAUDE.md:
the environment judges). Name each problem with its cause and the fix it
suggests, and say which fixes were made and which wait for a decision. Record
a run worth remembering in the M3.5 section of `docs/roadmap.md`.
