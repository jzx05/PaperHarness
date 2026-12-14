# Skills

A skill holds the "how": how to pin down what is wanted, how to write an image prompt, how to compose a figure in a given layout, how to trace a blueprint back as SVG. Prompts carry only the task, the tools and the rules the harness checks. Each rule is written once.

## The mechanism: what Claude Code and Codex do (decided 2026-11-18, pi only since 2026-11-25)

Claude Code and Codex both follow the same open standard, Agent Skills, and both are built on **loading on demand**: a session starts with only the skill catalog, the agent judges which skill its task needs, then reads that skill's full text. Figo does the same, and every agent session in pi shares one implementation:

1. **Skill directory**: one folder per skill holding a `SKILL.md`. The front matter has `name` and `description`; the body follows. Supporting files the body mentions (`references/`, `assets/`) live in the same folder.
2. **Listed per phase**: `metadata.phases` says which sessions list the skill, as one or more of `spec`, `style`, `plan`, `reconstruct`, `poster-fill` (`draw` went with the drawing session on 2026-12-14) (a `style` session picks one set of exemplars per direction, see [design.md](design.md) §9). Skills sit in four directories by ownership (2026-11-26): those only the method figure uses are in `figo/figure/skills/`; those only `/figo-edit` uses are in `figo/edit/skills/` (`edit-plan` for the plan session, `reconstruct-figure` for reconstruction, [edit.md](edit.md)); those only `/figo-poster` uses are in `figo/poster/skills/` (`poster-fill` and `poster-writing` for the fill phase); those several tasks share (`trace-blueprint`, `place-icons`, the four `layout-*`) are in `figo/skills/`, beside the loader. A session lists the skills its phase shares plus its own task's. One name appears in one directory only. `metadata` is the standard's field reserved for per-client data. Development skills (`.agents/skills/`, `.claude/skills/`) do not go through this loader and are out of scope here.
3. **Only the catalog goes in the prompt**: each session's system prompt ends with a skill catalog listing the name and description of the phase's skills (`catalog` in `figo/skills/__init__.py`).
   - When the catalog passes 8,000 characters (Codex's default limit), descriptions are dropped and only names remain.
   - Trigger rule copied from Codex: when the task matches a skill's description, read that skill in full before starting; when several apply, use the smallest set.
4. **Read with a tool**: the agent reads a skill's full text with the harness's `read_skill(name, file?)`, or reads one of the supporting files it points to.
   - It can read only files inside that skill's own folder, independent of the pack's read restrictions.
   - Every read counts as a tool call in the run record, so you can tell which skills were used.
5. **No agent-native skill loading**: skills go only through the catalog plus `read_skill`, never through the agent's own loading mechanism, and never mix in the user's own skills (pi's system prompt is replaced wholesale, see [pi.md](pi.md)).

Why not an agent's native loading (Claude Code's `Skill` tool at the time, since deleted from the backend):
- not every agent has such a loader, so behavior would differ;
- on 2026-11-18 it turned out that in every earlier Claude Code run the agent's tool list had no `Skill`, so no skill was ever loaded, and nothing reported an error.

With the harness doing the loading, whether a skill loads can be tested, and it stays in the run record.

## Decoupling rules

- **A skill holds only practice**: it cites no research notes, states no statistics, and names no figure in the exemplar library. Counts and provenance stay out of skills. A skill can be rewritten at any time without being dragged along by a data update.
- **Finding exemplars is a tool's job**: when reference figures are needed, the skill says how to retrieve them (`find_exemplars` plus `structure`); which figures to use is decided by that run's retrieval.
- **The description is the trigger**: `description` must make clear when to use the skill; the agent decides whether to read it from the catalog description alone.
- **Each rule is written once**: the four layouts' recipes are in `layout-*`, for example, and `image-prompt` only says to read the layout's skill for each direction.

When writing or changing a skill, check these in turn:

- **The description is a trigger**: say when to use it, list only branches that truly differ, and leave out identity statements the body already makes.
- **Steps first**: the first screen gives the practice; definitions, exceptions and long lists move to where the reader needs them.
- **Every step has a done condition**: the agent must be able to tell whether it is finished; "understood" is not enough.
- **Don't repeat the prompt**: rules the harness already enforces, such as the gate, the tools, file formats, stay out of the skill.
- **References can expand**: long tables, enumerations and concept lists go in `references/`, and the body keeps only the entry point.

## Current skills

| Directory | Kind | Skills | Phases |
|---|---|---|---|
| `figo/skills/` (shared) | Process | `trace-blueprint` (reconstruct a blueprint, revise SVG), `place-icons` (pick icons from the curated set, set their color, size and position; `references/concepts.md` is the concept list, generated by `figo icons curate` from `icons/concepts.json`) | draw, reconstruct |
| `figo/skills/` (shared) | Layout | `layout-pipeline-inset`, `layout-stage-panels`, `layout-stacked-rows`, `layout-method-shaped` | spec (the first three, for writing prompts), draw, reconstruct; `layout-method-shaped` only for the last two |
| `figo/figure/skills/` | Process | `intent` (pin down what is wanted), `image-prompt` (write the image prompt) | spec |
| `figo/figure/skills/` | Process | `induce-style` (pick one set of same-layout exemplars per direction, induce the look they share, write it as a style contract), `read-exemplar` (read one exemplar figure; `figo library analyze` also analyzes by its "Read" section when adding entries to the library) | style |
| `figo/figure/skills/` | Domain style | `style-agent-reasoning`, `style-vision-perception`, `style-generative-learning`, `style-science-applications` | spec |
| `figo/edit/skills/` | Process | `edit-plan` (pin down the edit request and write it as a plan) | plan |
| `figo/edit/skills/` | Process | `reconstruct-figure` (the tradeoffs of turning an image into editable SVG) | reconstruct |
| `figo/poster/skills/` | Process | `poster-fill` (add content from the report, or pull a lever), `poster-writing` (how to write poster text) | poster-fill |

The four layouts come from a count over the exemplar library's 298 reference figures (2026-11); together they cover 82%. The domain styles come from the same count, induced separately for each of PaperBanana's four topics.

## Planned skills

| Kind | Skills | Phases | When |
|---|---|---|---|
| How to draw small data pictures | Image thumbnails, token grids, stacked 3D features, heatmaps and attention, point clouds and 3D, line plots, node networks, text snippets and speech bubbles, robots and icons, molecules and biology | spec, reconstruct: how to describe each in a prompt; whether to redraw it in vectors in the SVG or crop it from the blueprint | once the exemplar library has grown and each kind has enough examples |
| Finer domain styles | Split the current four domain styles along CCF-A's 17 topics | spec | after the exemplar library moves to 17 topics |
| Other | Formula typesetting, exemplar retrieval, revision | all phases | they are scattered through prompts now; pull them out when needed |

When skills run to dozens and the catalog no longer fits, add a pre-selection step the way Codex is experimenting with: pick candidates from the session's conditions (the paper's topic, the chosen layout) and list only those in the catalog. The library's BM25 retrieval can be reused.

## Relation to the exemplar library and to collection

The same knowledge exists in three forms, each with its own job:

1. **Collection**: take method figures, captions and method sections out of papers into the exemplar library (`figo/library/`).
2. **Exemplar library**: individual figures, used only after a human has reviewed them; when writing the spec, each direction retrieves one, the agent reads it and writes a style contract, and that goes out with the 1 reference image the user picked on the direction's image request.
3. **Skills**: the practice induced from the exemplar library.

How an update goes:
1. the exemplar library grows;
2. layouts and styles are relabeled (the labeling table is in the research notes);
3. the counts are redone;
4. skills are changed or added where needed.

A skill does not depend on the library's contents, so a change of library data does not force a skill change—not until the counts say some practice should change.

## Adding a skill

1. Under the task's own skill directory (`figo/figure/skills/`, `figo/edit/skills/`, `figo/poster/skills/`, with shared ones in `figo/skills/`), create `<name>/SKILL.md` and write the front matter: `name` matches the folder's name; `description` says what it is and when to use it; `metadata.phases` names the phases.
2. The body holds the practice, following the decoupling rules above; longer detail goes in `references/`, pointed to from the body.
3. Run `tests/unit_tests/figo/skills/test_skills.py`: it checks the name, description, phases and catalog of the existing skills; when you add a task, add that task's skill directories to this test too.
