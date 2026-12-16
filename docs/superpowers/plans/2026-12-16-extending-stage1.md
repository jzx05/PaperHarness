# Extending Figo, Stage 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One extension guide whose code references CI checks, a test that no registered gate check goes unrun, import-linter contracts on the package layers, and a dev container.

**Architecture:** The guide is prose in `docs/extending.md` (+ Chinese copy); a unit test extracts its backticked code references and resolves each against the checkout. A unit test imports every figo module and compares `CHECKS` with the run lists. import-linter reads contracts from `pyproject.toml` and runs as part of `poe lint`. The dev container builds the Dockerfile's `full` target.

**Tech Stack:** Python 3.12+, pytest, import-linter (BSD-2-Clause, dev extra), uv 0.13.0, Dev Containers spec.

**Spec:** `docs/superpowers/specs/2026-12-16-extending-stage1-design.md`

## Global Constraints

- Work only in the worktree `/home/eren/codes/figo-eng` (branch `eng-stage1`), with its own `.venv` (`UV_PROJECT_ENVIRONMENT=$PWD/.venv .venv/bin/python -m uv ...`). Never touch `/home/eren/codes/PaperHarness` or its `.venv`.
- Do not modify these (uncommitted elsewhere): ARCHITECTURE.md, AGENTS.md, CLAUDE.md, docs/architecture*.md, docs/agents*.md, docs/design*.md, `.claude/skills/add-task/SKILL.md`, any `figo/**/*.py`. Stage 1 adds tests, docs, config only.
- Docs in English with a `*.zh-CN.md` copy saying the same; identifiers unchanged in the Chinese copy.
- No `# noqa`, no `# type: ignore`; never weaken a failing test.
- import-linter goes in the `dev` extra only; `uv lock` then `uv sync --frozen --all-extras` must succeed with uv 0.13.0.
- Commits by exact path, one per task, ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A reference written in a code span that is not code (a shell command, a config value like `"gemini"`): the drift test must not demand it exist. (Task 1: the test resolves only paths and `figo.` dotted names.)
- A dotted reference to a module attribute (`figo.canvas.checks.SCENE_CHECKS`) versus a module (`figo.planner.pi`): both must resolve. (Task 1)
- A check registered in a module nothing imports at test time: the orphan test must import every figo module first, or it misses the check. (Task 2)
- An import that is only under `TYPE_CHECKING`: import-linter counts it by default; the contracts must still pass. (Task 3)
- A dev container that needs a key at build: it must not. (Task 4)

---

### Task 1: The extension guide and its drift test

**Files:**
- Create: `docs/extending.md`, `docs/extending.zh-CN.md`
- Create: `tests/unit_tests/test_extending_guide.py`
- Modify: `README.md`, `README.zh-CN.md` (one row each in the Documentation table)

**Interfaces:**
- Produces: `docs/extending.md`, linked from both READMEs; Task 3 adds a "Layers" section to it.

- [ ] **Step 1: Write the failing test**

```python
GUIDES = [ROOT / "docs/extending.md", ROOT / "docs/extending.zh-CN.md"]

@pytest.mark.parametrize("guide", GUIDES, ids=lambda p: p.name)
def test_every_code_reference_exists(guide):
    refs = references(guide.read_text(encoding="utf-8"))
    assert len(refs) >= 20            # the guide names real code
    missing = [r for r in refs if not resolves(r)]
    assert missing == []

def test_a_removed_name_is_caught():
    assert not resolves("figo.canvas.checks.FIGURE_CHECKS")
    assert not resolves("figo/planner/runtime.py")
    assert resolves("figo.canvas.checks.SCENE_CHECKS")
    assert resolves("figo/planner/pi.py")

def test_both_copies_name_the_same_code():
    en, zh = (set(references(g.read_text(encoding="utf-8"))) for g in GUIDES)
    assert en == zh
```

`references(text) -> list[str]`: the contents of single-backtick code spans that are a repo path (contains `/` and ends in `.py`, `.md`, `.toml`, `.ts`, `.json`, or `/`) or a dotted name starting `figo.`; a trailing `()` is stripped. `resolves(ref) -> bool`: a path exists under ROOT; a dotted name imports as a module, or its last part is an attribute of the module before it.

- [ ] **Step 2: Run it to see it fail**

Run: `.venv/bin/python -m pytest tests/unit_tests/test_extending_guide.py -q`
Expected: FAIL (guide files missing); `test_a_removed_name_is_caught` may pass once the helpers exist.

- [ ] **Step 3: Write `docs/extending.md`**

Sections, in order: Before you start (`poe check`, CONTRIBUTING.md, the role table in CLAUDE.md); A gate check; An agent tool; An image model or provider; A formula font set; A task package; An agent backend; A CLI command and pi action; A product skill. Each section: what to touch (files), the example to copy, the test to add, and the trap if there is one. Facts to state (verified at `a30169b`):

- Gate check: `register_check` in `figo/canvas/checks.py` with a class in `figo.canvas.checks.GATE_CLASSES`; **registering does not run it** — add its name to `figo.canvas.checks.SCENE_CHECKS`, or the reconstruction's `figo.edit.reconstruct.session.CHECKS`, or the figure task's list (`tests/unit_tests/conftest.py` builds it); tests in `tests/unit_tests/figo/canvas/test_checks.py`; Task 2's test catches an unrun one. Pack-reading checks go in `figo/vector/gate.py`, original-image ones in `figo/edit/reconstruct/gate.py`. The poster gate (`figo/poster/gate.py`) returns plain strings and does not use the registry.
- Agent tool: `figo.tools.base.tool` decorator on a method of an owner class in a `<phase>_tools.py`; register with `figo.tools.toolkit.Toolkit.add_tools` and `figo.tools.base.iter_tools`; example `figo/vector/object_tools.py`, wired in `figo/vector/toolkit.py`; prompts and skills name only registered tools.
- Image model: a new model on an existing API is config only (`figo/config.example.toml`, `[[image.models]]`). A new provider: `figo.imagegen.Api`, `figo.imagegen.parse_model`, the dispatch in `figo/imagegen.py`, a `_<provider>` function; `figo.judge.Api` repeats the literal; `figo/edit/revise/models.py` accepts `openai` only; tests in `tests/unit_tests/figo/test_imagegen.py`.
- Font set: one `figo.fonts.sets.FontSet` in `figo/fonts/sets.py`; install its faces (apt in the Dockerfile, or `docker/formula-fonts.tsv`); `tests/unit_tests/figo/fonts/test_formula_fonts.py` checks every set automatically; update `docs/fonts.md`.
- Task package: no shared base class; copy the shape of `figo/edit/` (subpackages per phase, shared `pack.py`, `rounds.py`, `skills/`), names from CLAUDE.md's role table; shared pieces: `figo.tools.toolkit.Toolkit`, `figo.session.runner.run_session`, `figo.skills.phase_skills`; then a CLI group, its catalog actions, a skills test, a pi command, docs plus Chinese copy.
- Agent backend: subclass `figo.planner.base.Planner`, implement `solve`; return it from `figo.planner.base.build_planner`; transcripts with `figo.planner.transcript.TranscriptWriter`; example `figo/planner/pi.py`; tests under `tests/unit_tests/figo/planner/`.
- CLI command: a module in `figo/cli/groups/` exporting `HELP`, `ACTIONS` (`figo.cli.catalog.Action`) and `register`; add it to `figo.cli.groups.GROUPS`; pi needs no TypeScript; `tests/unit_tests/figo/cli/test_catalog.py` checks every action.
- Product skill: `<dir>/<name>/SKILL.md` with `metadata.phases`; loaded by `figo.skills.phase_skills`; recipe in `docs/skills.md`; test `tests/unit_tests/figo/skills/test_skills.py`.

Before writing each fact, confirm it in the file (`grep`), since the drift test checks names, not claims.

- [ ] **Step 4: Write `docs/extending.zh-CN.md`** — the same sections in natural Chinese, every code span identical.

- [ ] **Step 5: Add the guide to both READMEs' Documentation tables** (`docs/extending.md` / `docs/extending.zh-CN.md`, "How to add a check, tool, model, font, task, backend, command, or skill" / its Chinese).

- [ ] **Step 6: Run the tests**

Run: `.venv/bin/python -m pytest tests/unit_tests/test_extending_guide.py tests/unit_tests/test_readme.py -q`
Expected: PASS.

- [ ] **Step 7: Commit** (exact paths).

---

### Task 2: No registered check goes unrun

**Files:**
- Create: `tests/unit_tests/figo/canvas/test_check_registry.py`

**Interfaces:**
- Consumes: `figo.canvas.checks.CHECKS`, `SCENE_CHECKS`; `figo.edit.reconstruct.session.CHECKS`; the figure list in `tests/unit_tests/conftest.py` (`(*SCENE_CHECKS, "blueprint_regions")`).

- [ ] **Step 1: Write the test**

```python
def test_every_registered_check_runs_somewhere():
    import_all_figo_modules()          # pkgutil.walk_packages over figo; a module whose optional import fails is skipped
    run = set(SCENE_CHECKS) | set(RECONSTRUCTION_CHECKS) | {"blueprint_regions"}
    assert sorted(set(CHECKS) - run) == []

def test_an_unlisted_check_is_caught(monkeypatch):
    monkeypatch.setitem(CHECKS, "never_run", ("layout", lambda scene, ctx: ()))
    assert "never_run" in orphans()
```

Factor the set difference into `orphans() -> list[str]` in the test module so both tests use it.

- [ ] **Step 2: Run both** — the second must pass and the first must pass today (27 registered, none orphaned). Prove the first can fail: temporarily remove `"crop_structure"` from a local copy of the run set in a scratch run (not committed) and see it named.

Run: `.venv/bin/python -m pytest tests/unit_tests/figo/canvas/test_check_registry.py -q`
Expected: PASS (2 passed).

- [ ] **Step 3: Commit.**

---

### Task 3: Layer contracts with import-linter

**Files:**
- Modify: `pyproject.toml` (dev extra; `[tool.importlinter]`; poe `lint` task), `uv.lock`
- Modify: `docs/extending.md`, `docs/extending.zh-CN.md` (a "Layers" section)
- Test: `tests/unit_tests/test_layers.py`

**Interfaces:**
- Produces: `lint-imports` passing in `poe lint`.

Facts (import graph at `a30169b`, packages and root modules):
- Base: `utils`, `prompt`, `fonts`, `judge`, `imagegen` import only `utils`.
- `canvas` ↔ `ocr` import each other (`figo/canvas/measure.py` imports `figo.ocr.TextBox`; `figo/ocr.py` imports `figo.canvas.geometry.BBox`).
- `tools` → `session` → `planner` → `tools` is a cycle (`figo/tools/brief_tools.py:33`, `figo/session/runner.py:17`, `figo/planner/*`).
- Tasks: `figure`, `vector`, `edit`, `poster`; `vector` → `figure`; `edit` → `figure`, `vector`; `poster` → `figure`. Front ends: `cli`, `web`.

- [ ] **Step 1: Write the failing test**

```python
def test_the_layer_contracts_hold():
    result = subprocess.run([sys.executable, "-m", "importlinter.cli", "--config", str(ROOT / "pyproject.toml")],  # or the lint-imports entry point
                            capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 0, result.stdout + result.stderr

def test_an_upward_import_is_caught(tmp_path):
    # copy pyproject's contracts into a temp config pointing at a temp package where
    # a low layer imports a high one; lint-imports must fail
```

- [ ] **Step 2: Run it** — Expected: FAIL (`importlinter` not installed).

- [ ] **Step 3: Add `import-linter` to the `dev` extra; `uv lock`; `uv sync --frozen --all-extras`.**

- [ ] **Step 4: Write the contracts in `pyproject.toml`**

1. `layers` contract, top to bottom: `figo.cli | figo.web` ; `figo.edit | figo.poster` ; `figo.vector` ; `figo.figure` ; `figo.library` ; `figo.assets` ; `figo.skills | figo.sources` ; `figo.planner | figo.session | figo.tools` (independent=false — the cycle) ; `figo.ask` ; `figo.canvas | figo.ocr` (independent=false) ; `figo.fonts | figo.imagegen | figo.judge | figo.prompt` ; `figo.utils`.
2. `independence` for the four tasks is not true (`vector` → `figure`); instead a `forbidden` contract: `figo.figure` may not import `figo.vector`, `figo.edit`, `figo.poster`.
3. `ignore_imports` only for an import that breaks a layer and is intended, each with a comment naming why. If `assets → imagegen/ocr` or others break the order above, adjust the layer order rather than ignore, and say so in the commit.

Run `lint-imports` until it passes with the fewest exceptions; record each exception and its reason.

- [ ] **Step 5: Add `lint-imports` to the poe `lint` task** (`poe check` and CI's lint job run it via `poe lint`; check `.github/workflows/ci.yml` runs `poe lint` or the hooks, and add it where it will run).

- [ ] **Step 6: Add the "Layers" section to both guides** (the order, why `canvas`/`ocr` and `tools`/`session`/`planner` share a layer, how to read a failure).

- [ ] **Step 7: Run** `.venv/bin/python -m pytest tests/unit_tests/test_layers.py tests/unit_tests/test_extending_guide.py -q` and `.venv/bin/poe lint` — Expected: PASS.

- [ ] **Step 8: Commit** (`pyproject.toml`, `uv.lock`, the test, both guides).

---

### Task 4: Dev container

**Files:**
- Create: `.devcontainer/devcontainer.json`
- Modify: `CONTRIBUTING.md`, `CONTRIBUTING.zh-CN.md` (one paragraph each under Setup)
- Test: extend `tests/unit_tests/test_ci_files.py`

- [ ] **Step 1: Write the failing test**

```python
def test_the_dev_container_builds_the_full_image():
    config = json.loads((ROOT / ".devcontainer/devcontainer.json").read_text(encoding="utf-8"))
    assert config["build"]["dockerfile"] == "../Dockerfile"
    assert config["build"]["target"] == "full"
    assert config["build"]["target"] in _stages()
    assert "workspaceFolder" in config and config["workspaceFolder"] == "/work"
    assert not any("KEY" in k or "TOKEN" in k for k in config.get("containerEnv", {}))
```

- [ ] **Step 2: Run it** — Expected: FAIL (no file).

- [ ] **Step 3: Write `devcontainer.json`**: build the `full` target, mount the workspace at `/work` (`workspaceMount`, `workspaceFolder`), `postCreateCommand` none (the image is ready), extensions `ms-python.python`, `charliermarsh.ruff`; no env with keys. Plain JSON (no comments) so the repo's `check-json` hook passes.

- [ ] **Step 4: Add the Setup paragraph** to both CONTRIBUTING files: open in a dev container → `poe check` runs; keys only for real runs.

- [ ] **Step 5: Run** `.venv/bin/python -m pytest tests/unit_tests/test_ci_files.py -q` — Expected: PASS.

- [ ] **Step 6: Commit.**

---

### Task 5: Full check

- [ ] Run: `.venv/bin/poe lint && .venv/bin/poe typecheck && .venv/bin/python -m pytest tests/unit_tests -q -n 4`
Expected: all pass. Then push the branch and open no PR until the user says; report the branch name.
