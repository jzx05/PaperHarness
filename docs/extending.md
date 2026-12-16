# Extending Figo

English | [简体中文](extending.zh-CN.md)

How to add each kind of piece Figo is built from: a gate check, an agent
tool, an image model, a formula font set, a task, an agent backend, a
command, a skill. Each section says what to touch, which existing piece to
copy, and what test to add. Every code name here is checked against the
code by `tests/unit_tests/test_extending_guide.py`, so a rename that
leaves this guide behind fails CI.

## Before you start

- Set up as [CONTRIBUTING.md](../CONTRIBUTING.md) says; `poe check` runs
  everything CI runs.
- A task package names its modules by role (`pack.py`, `gate.py`,
  `session.py`, ...): the table is in [CLAUDE.md](../CLAUDE.md) under
  "Module names". One role, one name.
- Code goes in the package whose job it is, and imports only downward:
  see [Layers](#layers) below.

## A gate check

A check reads a measured SVG scene and yields findings. The hard gate is
the checks a task runs, the frozen files' integrity, and the exports.

Only one task runs SVG checks: `/figo-edit`'s reconstruction, which
redraws a blueprint as SVG (`/figo-paper` stops at the blueprint). Its list,
`figo.edit.reconstruct.session.CHECKS`, is the whole gate.

1. Write a function `(scene, context) -> Iterable[Finding]` and decorate it
   with `figo.canvas.checks.register_check`, naming the check and its class
   (one of `figo.canvas.checks.GATE_CLASSES`). Where it goes depends on what
   it reads: only the scene, `figo/canvas/checks.py`; the pack or the
   blueprint, `figo/vector/gate.py`; the original image of a
   reconstruction, `figo/edit/reconstruct/gate.py`.
2. **Registering a check does not run it.** Add its name to a list that
   runs. A scene-only check goes in `figo.canvas.checks.SCENE_CHECKS`, which
   the reconstruction's list includes; a pack, blueprint, or original-image
   check goes in `figo.edit.reconstruct.session.CHECKS` itself.
   `tests/unit_tests/figo/canvas/test_check_registry.py` fails while a
   registered check is in no list that runs.
3. Test it in `tests/unit_tests/figo/canvas/test_checks.py`: an SVG that
   trips it, and one that does not. A finding names the object and the
   amount ("edge end is 40 units away from node-planner").

The poster's gate (`figo/poster/gate.py`) checks HTML, not an SVG scene, and
returns plain findings without this registry.

## An agent tool

1. Write a method on the class that owns the state it needs, in the phase's
   `<phase>_tools.py`, and decorate it with `figo.tools.base.tool`. Its
   annotated parameters become the tool's schema; `readonly=True` for a tool
   that changes nothing. Example: `figo/vector/object_tools.py`.
2. Register the owner's tools on the phase's toolkit (a subclass of
   `figo.tools.toolkit.Toolkit`) with `figo.tools.toolkit.Toolkit.add_tools`
   over `figo.tools.base.iter_tools`, as `figo/vector/toolkit.py` does.
3. Prompts and skills may name only tools the toolkit registers; mention the
   new tool where the agent needs it.
4. Test the tool through its toolkit in the package's tests under
   `tests/unit_tests/figo/`.

## An image model or provider

- **A model on an API Figo already speaks** (`openai` for gpt-image,
  `gemini`): configuration only. Add an `[[image.models]]` table to your
  `config.toml`; `figo/config.example.toml` shows the fields.
- **A new provider:** add it to `figo.imagegen.Api`, accept it in
  `figo.imagegen.parse_model`, write its request function beside the two in
  `figo/imagegen.py`, and dispatch to it there. `figo.judge.Api` repeats the
  same list for the vision judge. `/figo-edit` takes `openai` models only
  (`figo/edit/revise/models.py`). Test it in
  `tests/unit_tests/figo/test_imagegen.py` with a fake transport: no test
  reaches a paid service.

## A formula font set

1. Add one `figo.fonts.sets.FontSet` to `figo/fonts/sets.py`. A face is a
   fontconfig family name or a file name TeX finds.
2. Make sure its faces get installed: a Debian package in the `Dockerfile`'s
   TeX stage, or a pinned archive in `docker/formula-fonts.tsv` (its license
   in `NOTICE`).
3. `tests/unit_tests/figo/fonts/test_formula_fonts.py` checks every set's
   faces are installed somewhere, and `tests/unit_tests/figo/fonts/test_fonts.py`
   compiles a formula with every set where TeX is present (CI's image job).
4. Describe it in `docs/fonts.md` and its Chinese copy.

## A task package

Figure, edit, and poster are three task packages; there is no base class
they share. Copy the shape of `figo/edit/`: one subpackage per phase
(`figo/edit/revise/`, `figo/edit/reconstruct/`), and at the root what the
phases share (`figo/edit/pack.py`, `figo/edit/rounds.py`,
`figo/edit/skills/`). Name modules from the role table. What a task reuses:

- the toolkit base, `figo.tools.toolkit.Toolkit`;
- the agent-session runner, `figo.session.runner.run_session`;
- the skills loader, `figo.skills.phase_skills`;
- for a brief agreed with the user, `figo.tools.brief_tools.BriefTools`.

Then make it reachable: a command group (next section but one), a skills
folder with its test, and docs with their Chinese copies.

## An agent backend

Figo has one backend, pi (`figo/planner/pi.py`). To add another:

1. Subclass `figo.planner.base.Planner` in `figo/planner/` and implement
   `solve`. Take a finish only from the toolkit's finish result, and record
   the transcript with `figo.planner.transcript.TranscriptWriter`.
2. Return it from `figo.planner.base.build_planner`.
3. Test it offline in `tests/unit_tests/figo/planner/`.

## A CLI command and pi action

1. Each group is a module in `figo/cli/groups/` exporting `HELP`, `ACTIONS`
   (each a `figo.cli.catalog.Action`: its level, its effect, where its
   arguments come from), and `register`. Example: `figo/cli/groups/image.py`.
2. Add a new group to `figo.cli.groups.GROUPS`.
3. pi offers every action without TypeScript changes (`/figo-<group>` and
   the chat model's `figo_command` tool read the catalog). See `docs/pi.md`.
4. `tests/unit_tests/figo/cli/test_catalog.py` checks every action; add a
   test of the command itself beside it.

## A product skill

A skill is how-to the product's own agents read on demand. Make
`<skills dir>/<name>/SKILL.md` with `metadata.phases` naming the sessions
that list it; `figo.skills.phase_skills` loads them. `docs/skills.md` has the
full recipe; `tests/unit_tests/figo/skills/test_skills.py` checks every
skill.

## Layers

A package imports only the packages below it. Every package is in exactly
one layer; packages on one line are siblings that do not import each other.
Top to bottom:

| Layer | Packages |
|---|---|
| Front ends | `figo/cli/` |
| | `figo/web/` (the `figo web` command starts its server) |
| Tasks | `figo/edit/` and `figo/poster/` |
| | `figo/vector/` (rebuilds a figure pack's blueprint as SVG) |
| | `figo/figure/` |
| Data | `figo/library/` |
| | `figo/assets/` |
| Inputs and skills | `figo/sources/` and `figo/skills/` |
| Agent runtime | `figo/session/` (runs a planner over a toolkit) |
| | `figo/planner/` (drives a toolkit) |
| | `figo/tools/` |
| Questions | `figo/ask.py` |
| Measuring | `figo/canvas/` |
| | `figo/ocr.py` |
| Leaves | `figo/fonts/`, `figo/imagegen.py`, `figo/judge.py`, `figo/prompt/` |
| Base | `figo/utils/` |

Two imports go upward, each allowed by name and nothing else:

- `figo/tools/brief_tools.py` hashes files with
  `figo.session.history.sha256`, a `hashlib` wrapper that belongs in
  `figo/utils/` (moving it removes the exception).
- `figo/ocr.py` places a text box with the canvas's
  `figo.canvas.geometry.BBox`, while the canvas's measuring
  (`figo/canvas/measure.py`) reads OCR's text boxes.

`pyproject.toml` holds the order as an import-linter contract (`exhaustive`:
a new package must be given a layer); `poe lint` and CI run `lint-imports`,
and `tests/unit_tests/test_layers.py` runs it too. A failure names each
import that breaks the order, with its line, for example
`figo.canvas.geometry -> figo.figure.pack (l.169)`. Move the code down to a
layer both sides can import, or pass what the lower code needs in as an
argument. Change the order only when the layering itself should change, and
say why in the commit.
