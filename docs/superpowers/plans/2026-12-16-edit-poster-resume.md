# Edit and poster resume Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `/figo-edit` and `/figo-poster` resume a stopped pack the way `/figo-paper` does.

**Architecture:** Python side: the edit pack gains `pi_session`, a stored `mode`, an unfinished-round finder, and a `progress()`; the poster gains a full `progress()`; `figo choices` gains `edit-pack` and `poster-pack`; `figo archive` accepts edit and poster packs. pi side: the two commands reuse `/figo-paper`'s picker, Resume/Start new/Archive dialog, `backToSession` and recap; the paused notice names the right command.

**Tech Stack:** Python 3.12 (pytest), TypeScript run by pi (node:test).

**Spec:** `docs/superpowers/specs/2026-12-16-edit-poster-resume-design.md`

## Global Constraints

- The checkout is shared: commit with exact file paths; `docs/edit.md`, `docs/pi.md`, `figo/cli/catalog.py`, `figo/cli/groups/pack.py`, `figo/cli/groups/poster.py`, `figo/poster/pipeline.py`, `pi/figo/ui.ts` already carry another session's uncommitted edits — commit only this plan's hunks of them (`git add -p` or a temporary index).
- Product text is English. No new dependency.
- Docs are English only; change `docs/edit.md` and `docs/pi.md`.
- `poe check` must pass (ruff, pyright, tests, `npm --prefix pi run check`, `npm --prefix pi test`).

## Review Focus

1. An edit pack made before this change (no `mode`, no `pi_session`) resumes: it asks the mode once, then stores it.
2. A round recorded `failed` whose attempts all lack an image and whose plan was confirmed (the 503 case) is offered for redrawing; a round that drew an image, was discarded, or was cancelled is not.
3. A redraw of an unfinished round uses the version the round planned against; if versions changed since (undo/keep), the round is not offered.
4. `figo archive` on an edit or poster pack hides it from its picker and does not crash on a missing `pack.json`.
5. The poster recap gets `sessions` even when `pack.json` has none (fresh pack).

---

### Task 1: Edit pack remembers mode, session, and its unfinished round

**Files:**
- Modify: `figo/edit/pack.py`, `figo/edit/pipeline.py`, `figo/edit/rounds.py`
- Test: `tests/unit_tests/figo/edit/test_pipeline.py`, `tests/unit_tests/figo/edit/revise/test_pipeline.py`

**Interfaces:**
- Produces: `EditPack.unfinished_round() -> Path | None`; `EditPack.progress() -> dict` with keys `status`, `next`, `blueprint` (current image path), `sessions` (list, `phase`=`round N`, `gate_passed`, plus `request`), `mode`; `meta["mode"]` in `{"edit","svg","both"}`; `meta["pi_session"]`; `meta["archived"]`.
- `rounds.REDRAW, rounds.DROP` option labels: `"Draw the confirmed plan again"`, `"Drop it"`.

- [ ] **Step 1: Failing tests**

In `test_pipeline.py` (edit flow):
```python
def test_the_mode_is_asked_once_and_kept(monkeypatch, tmp_path) -> None:
    pack = EditPack.create(png_file(tmp_path), tmp_path / "packs")
    monkeypatch.setattr(
        edit_flow, "_reconstruct", lambda p, e: {"svg_status": "passed"}
    )
    asker = OneAnswer(option=1)  # SVG
    edit_flow.run(pack, asker=asker)
    assert EditPack.open(pack.root).meta["mode"] == "svg"
    edit_flow.run(EditPack.open(pack.root), asker=NeverAsked())
```
(`png_file`, `OneAnswer`, `NeverAsked` are small helpers in the test file.)

In `revise/test_pipeline.py`:
```python
def test_a_confirmed_round_that_drew_nothing_is_offered_again(pack) -> None:
    # The relay answered 503 every time: the round is "failed" with no image.
    asker = Asker(edit=["make it blue", ""], keep=[0])  # keep=[0]: Discard
    session.run(
        pack, EditSettings([MODEL]), Consult(), asker, Planner(PLAN), transport=down()
    )
    folder = pack.unfinished_round()
    assert folder is not None and folder.name == "1"
    asker = Asker(resume=[0], keep=[0], edit=[""])
    planner = Planner()  # never called
    kept = session.run(
        pack,
        EditSettings([MODEL]),
        Consult(),
        asker,
        planner,
        transport=model(recolored),
    )
    assert kept == 1 and planner.requests == []
    assert pack.rounds[-1] == {
        "folder": "rounds/2",
        "status": "kept",
        "request": "make it blue",
        "redraw_of": "rounds/1",
    }
    assert pack.unfinished_round() is None


def test_a_dropped_round_is_not_offered_again(pack) -> None:
    ...
    # resume=[1] -> rounds[-1] == {"folder": "rounds/1", "status": "dropped", ...}; unfinished_round() is None


def test_a_round_whose_version_moved_on_is_not_offered(pack) -> None:
    ...
    # after the failed round, add_version(...) -> unfinished_round() is None
```
`down()` is a transport answering `httpx.Response(503, json={"error": {"code": "model_not_found"}})`. The planner in the test must also write `plan.json` and a `round.json` confirmation to the round folder (the real plan session does); add that to the `Planner` fake: write `PLAN.model_dump_json()` to `folder/"plan.json"` and `RoundRecord(folder).add("confirmations", {"answer": "yes", "plan_sha256": sha256(...)})`.

- [ ] **Step 2: Run, expect failures** — `.venv/bin/pytest tests/unit_tests/figo/edit -q`

- [ ] **Step 3: Implement**

`figo/edit/pack.py`:
- `record_round` also stores `"version": len(self.versions) - 1` (the version the round planned against).
- `unfinished_round()`: the last entry of `rounds`, if its status is `failed`, no attempt in its `round.json` has an `image`, its last confirmation is `yes` with `plan_sha256` equal to the current `plan.json` hash, `version` equals the current version, and no later entry has `redraw_of` or `dropped` for it. Return its folder.
- `progress()`: as in Interfaces; `next` is `"redraw the unfinished round, or the next request"` when `unfinished_round()` else `"the next request"`, or `"the SVG reconstruction"` for mode `svg`.

`figo/edit/pipeline.py`: `run()` reads `pack.meta.get("mode")`; asks only when missing, stores `{"edit","svg","both"}` via `pack.meta["mode"]=...; pack.save()`. `svg_only=True` stores `"svg"`.

`figo/edit/rounds.py`: at the top of `run()`, if `pack.unfinished_round()` and no `request` was given, ask `Question(id="q-resume", question=f"Round {n} was confirmed but drew nothing: {request}", options=[REDRAW, DROP], reply="options")`. REDRAW: `folder = pack.new_round()`, `confirmed = load_plan(old/"plan.json")`, copy `plan.json` and `regions.png` into it, then the same draw → choice → keep path as a fresh round (factor the existing body after `confirmed` into `_draw_and_choose(pack, folder, text, confirmed, ...) -> tuple[int, str | None]`); the recorded round gets `redraw_of=pack.relative(old)`. DROP: `pack.record_round(old, request=text, status="dropped")`.

- [ ] **Step 4: Tests pass** — `.venv/bin/pytest tests/unit_tests/figo/edit -q`

- [ ] **Step 5: Commit** `figo/edit/pack.py figo/edit/pipeline.py figo/edit/rounds.py` and the two test files: `feat(edit): remember the mode and offer a confirmed round that drew nothing`.

### Task 2: CLI — edit sends progress and records its session; poster sends full progress; pickers; archive

**Files:**
- Modify: `figo/cli/groups/edit.py`, `figo/cli/groups/poster.py`, `figo/poster/pipeline.py`, `figo/cli/catalog.py`, `figo/cli/groups/pack.py`
- Test: `tests/unit_tests/figo/cli/test_catalog.py`, `tests/unit_tests/figo/cli/test_edit.py`, `tests/unit_tests/figo/poster/test_pipeline.py`

**Interfaces:**
- Consumes: `EditPack.progress()` (Task 1).
- Produces: `poster.pipeline.progress(pack: PosterPack) -> dict` with `status`, `next`, `sessions` (always a list), `blueprint` (latest `poster.png` if any); `figo choices edit-pack` and `figo choices poster-pack` → `[{value, label, description}]`, latest first, unfinished only (edit: not archived; poster: not archived and status ≠ `passed`); `figo archive <edit or poster pack>` sets `archived: true`.

- [ ] **Step 1: Failing tests**
```python
def test_edit_and_poster_packs_have_their_own_pickers(isolated_home, capsys):
    ...
    # create an EditPack under packs_dir("edit") and a PosterPack-shaped pack.json (kind poster) under packs_dir("poster")
    # `choices edit-pack` lists the edit pack only; `choices poster-pack` the poster only
    # `archive <edit pack>` -> edit.json archived True; it leaves `choices edit-pack`


def test_poster_progress_always_lists_sessions(tmp_path):
    ...
    # a fresh pack.json without "sessions" -> progress()["sessions"] == [] and "next" is a non-empty str
```
In `test_edit.py`: the `pack` request's params carry `progress` with `status` and `sessions`, and a reply `{"session_file": "/s.jsonl"}` lands in `edit.json` as `pi_session` (drive `_edit` with a fake bridge via monkeypatching `figo.planner.pi.connect`, as the file already does if it does; otherwise patch `connect` and `BridgeAsker`, and `run_edit`).

- [ ] **Step 2: Run, expect failures.**

- [ ] **Step 3: Implement**
- `edit.py::_edit`: `reply = bridge.request("pack", {"pack": ..., "progress": pack.progress()})`; store `session_file` as `pi_session`.
- `poster/pipeline.py::progress(pack)`: `next` reuses the wording of `summary()`'s `next` per status (`new` → "the brief session", `spec_ready` → "the look, then a template", `styled` → "a template", `filling` → "the fill", `needs_decision` → "the fill again"); `sessions` from `meta.get("sessions", [])` mapped to `phase`, `elapsed_s`, `cost_usd`, `gate_passed=None`.
- `poster.py::_run`: send `pipeline.progress(pack)`.
- `catalog.py`: `_edit_packs()`, `_poster_packs()`; register `"edit-pack"`, `"poster-pack"` in `SOURCES`. Description: edit → `f"v{len(versions)-1}, {len(rounds)} rounds"`; poster → its status.
- `pack.py::_archive`: if `EditPack.is_pack` → set `meta["archived"]=True; save()`; elif `PosterPack.is_pack` → `update(archived=True)`; else `resolve_pack` as now.

- [ ] **Step 4: Tests pass** — `.venv/bin/pytest tests/unit_tests/figo/cli tests/unit_tests/figo/poster/test_pipeline.py -q`

- [ ] **Step 5: Commit** (only this task's hunks of the shared files).

### Task 3: pi — the two commands resume like /figo-paper; paused notice names the command

**Files:**
- Modify: `pi/figo/index.ts`, `pi/figo/packs.ts`, `pi/figo/rules.ts`, `pi/figo/task.ts`
- Test: `pi/figo/tests/packs.test.ts` (new)

**Interfaces:**
- Consumes: `figo choices edit-pack|poster-pack`, `progress` in the `pack` request (Task 2), `pi_session` in `edit.json`.
- Produces: in `packs.ts`: `meta(path)` reads `pack.json` or `edit.json`; `packKind(path) -> "figure" | "poster" | "edit" | undefined`; `continueCommand(root: string) -> "/figo-paper" | "/figo-edit" | "/figo-poster"`; `packState` treats an edit pack as never `passed`. `pausedPack` accepts a root holding `edit.json`. `inPack` stops at `edit.json` too.

- [ ] **Step 1: Failing test** `packs.test.ts`: write temp folders with `pack.json` (no kind), `pack.json` (`kind: "poster"`), `edit.json`; assert `packKind` and `continueCommand` give figure/poster/edit and `/figo-paper`/`/figo-poster`/`/figo-edit`; `packState` of an archived edit pack is `"archived"`.

- [ ] **Step 2: Run** `npm --prefix pi test` — fails.

- [ ] **Step 3: Implement**
- `index.ts`: factor `/figo-paper`'s "existing pack" branch into `async function carryOn(ctx, args, path, command, words): Promise<"resume" | "new" | undefined>` (Resume / Start new / Archive, `backToSession`, sets `task.recap`). `/figo-edit`: no argument → picker over `choices("edit-pack")` with a first entry "An image… (PNG or JPEG)"; an edit pack → `carryOn`; Resume → `task.start(["edit", path])`; Start new → input box for an image. `/figo-poster`: no argument → picker over `choices("poster-pack")` plus "A paper…"; a poster pack → `carryOn` (replacing the current direct `backToSession`).
- `rules.ts`: `pausedState` and both notices use `continueCommand(task.paused)`; the title "Figure task paused" stays.
- `task.ts`: the `paused` doc comment names the three commands.

- [ ] **Step 4:** `npm --prefix pi run check && npm --prefix pi test` pass.

- [ ] **Step 5: Commit** the four TS files and the test.

### Task 4: Docs and full check

**Files:** `docs/edit.md`, `docs/pi.md`

- [ ] **Step 1:** `docs/edit.md`: a short "Going on with an edit" section — the mode is asked once; a confirmed round that drew nothing is offered again (redraw or drop); `/figo-edit` with no argument lists unfinished edits. `docs/pi.md`: the command table rows for `/figo-edit` and `/figo-poster` say they resume like `/figo-paper` (picker, Resume/Start new/Archive, back to the session, recap).
- [ ] **Step 2:** `.venv/bin/poe check` passes (record any failure that predates this change, with its output).
- [ ] **Step 3: Commit** only this task's hunks of the two docs.
