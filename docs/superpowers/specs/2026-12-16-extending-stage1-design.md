# Extending Figo, stage 1: a guide that cannot drift, and boundaries CI keeps

Approved 2026-12-16 (stage 1 of the engineering plan; the user agreed to add
import-linter).

## Intent

Figo is about to be open-sourced. The next developers will extend it (a gate
check, a tool, an image model, a font set, a task, a backend, a command, a
skill) and build on it. Today they meet docs that point at code that no
longer exists, a check that can be registered and silently never run, and
extension steps scattered over several files. Stage 1 gives them one guide
whose names are checked against the code, and puts two of the project's
unwritten rules under CI: every registered check runs somewhere, and the
package layers do not import upward.

## Goals

1. **`docs/extending.md`** with a Chinese copy: one section per extension
   point (gate check, agent tool, image model and provider, formula font
   set, task package, agent backend, CLI command and pi action, product
   skill). Each says what to touch, which existing example to copy (by
   file), and what test to add. Facts come from the code as of `a30169b`.
2. **The guide cannot drift:** a test reads every code reference in it
   (backticked paths and `module.name` identifiers) and fails when one does
   not exist in the checkout.
3. **No orphan checks:** a test fails when a check registered with
   `register_check` is in none of the lists that run checks
   (`SCENE_CHECKS`, the reconstruction's `CHECKS`, the figure task's list).
4. **Layers under CI:** import-linter contracts in `pyproject.toml` for the
   layering CLAUDE.md implies; the four upward imports found today are named
   as explicit exceptions; `poe lint` (and so `poe check` and CI) runs it.
5. **A dev container:** `.devcontainer/devcontainer.json` on the
   Dockerfile's `full` target, so a newcomer opening the repository in VS
   Code gets an environment where `poe check` runs, with no keys.

## Non-goals

- Fixing the stale docs (`FIGURE_CHECKS`, `from_context`,
  `runtime.TranscriptWriter` in ARCHITECTURE.md, docs/architecture.md,
  docs/agents.md, the add-task skill): those files have uncommitted edits in
  the other session's checkout. Stage 2.
- Splitting `figure/blueprint.py` and `figure/pipeline.py`; trimming
  `docs/design.md`; merging the two `Api` literals. Stage 2.
- Any registry or plugin mechanism for backends or providers: each has one
  implementation today (CLAUDE.md: no speculative options).
- Any change to runtime behavior.

## Anti-goals

- A guide that states something the code does not do.
- Contracts so loose they pass anything, or exceptions that are not each
  named with the import that needs them.
- A dev container that needs the user's keys or reaches a paid service.

## Constraints

- Another session shares the main checkout (on branch `figo-site-library`,
  ~95 uncommitted files). Stage 1 works in a separate worktree
  (`../figo-eng`, branch `eng-stage1`) and touches none of those files.
- CLAUDE.md: docs in English with a Chinese copy; prompts and product text
  in English; no `# noqa` / `# type: ignore`; tests never weakened.
- import-linter is BSD-2-Clause; it is a dev-only dependency (the `dev`
  extra), so the lock changes but the runtime does not.
- No Docker here: the dev container is checked for valid JSON and the
  target it names; CI builds that target already.

## Approaches considered

- **Layer check:** import-linter (picked by the user) or a hand-written
  ~40-line test. import-linter gives named contracts and readable reports.
- **Guide freshness:** a test over the guide's code references (picked), or
  generating the guide from docstrings. Generated docs read poorly and
  still need prose; the test keeps prose and catches drift.
- **Dev container:** on the existing Dockerfile (picked), or a separate
  image definition. One definition means one thing to keep pinned.

## Left to the builder

The guide's wording and order; the exact import-linter contract shapes
(layers vs. forbidden); how the reference test extracts names, as long as it
catches a removed name like `FIGURE_CHECKS`.
