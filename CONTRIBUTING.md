# Contributing to Figo

Figo is open source under the [Apache License 2.0](LICENSE). This guide
covers how to set up, the conventions the code follows, and the checks a
change must pass. [docs/design.md](docs/design.md) records why
Figo is built the way it is. Everyone taking part follows the
[code of conduct](CODE_OF_CONDUCT.md); report a security problem as
[SECURITY.md](SECURITY.md) says, not in a public issue.

## Setup

Linux and macOS are the target platforms, and paths may contain non-ASCII characters
(such as `科研项目`). Python 3.12 or newer.

```bash
uv sync --frozen --all-extras          # figo, every extra, and the dev tools, as uv.lock pins them
.venv/bin/playwright install chromium  # the browser that renders and measures
npm ci --prefix pi                     # the pi extension's typecheck and tests
.venv/bin/pre-commit install
```

Keep every extra installed: a real run needs `figo[all]`, and the checkout's
`.venv` is shared with whatever pi runs from it, so a `uv sync` with fewer
extras breaks a run in progress. Always sync with `--all-extras`.

Or open the repository in a dev container (VS Code's "Reopen in
Container"): `.devcontainer/devcontainer.json` builds the Dockerfile's
`full` image, mounts the checkout at `/work`, and installs the pi
extension's packages into a volume of their own (so the host's
`pi/node_modules` is left alone), so `poe check` runs as soon as it opens.
A proxy set on the host (`HTTPS_PROXY`) is passed in. It needs no keys; a
real run still needs your `config.toml` and pi's `models.json`.

Every check is a [Poe the Poet](https://poethepoet.natn.io/) task in
`pyproject.toml` (`[tool.poe.tasks]`); CI runs the same tasks, and
`.venv/bin/poe` lists them:

| Task | What it does |
|---|---|
| `poe check` | Everything CI runs, in order: the tasks below |
| `poe lint` / `poe format` | ruff's checks / ruff's fixes and formatting |
| `poe typecheck` | pyright on `figo/`, `tests/`, and `examples/` |
| `poe core` | With every extra blocked, each module imports and each `--help` builds |
| `poe test` / `poe e2e` | Unit tests / end-to-end tests, in parallel |
| `poe cov` | All tests with branch coverage into `coverage.xml`; below the `fail_under` floor (85%) it fails, and the floor only goes up |
| `poe pi` | The pi extension's tsc and tests |
| `poe hooks` | Every pre-commit hook on every file |

The first install of the gitleaks and actionlint hooks builds them from Go
sources; behind a network that cannot reach `proxy.golang.org`, set
`export GOPROXY=https://goproxy.cn,direct` first.

## Conventions

- **Focused changes.** Features, refactors, and repository-wide cleanups go
  in separate commits.
- **Lean and readable.** One job per module, plain names, direct control
  flow, no options for imagined needs. Delete what the design no longer
  needs instead of keeping it behind a flag.
- **Code where it belongs.** What only the method figure needs lives in
  `figo/figure/`; what is shared lives in the `figo/` module whose job it
  is. Check every caller and subclass before changing a shared interface.
- **Modules named by role.** The task packages (`figure`, `edit`, `poster`)
  name modules after one table, in [AGENTS.md](AGENTS.md) under "Module
  names": `pack.py` (the state directory), `spec.py` / `plan.py` (the frozen
  input), `compile.py`, `measure.py`, `gate.py` (the findings that decide
  pass or fail), `toolkit.py` and `<phase>_tools.py`, `prompts.py`,
  `session.py`, `pipeline.py`, `rounds.py`, `report.py` / `feedback.py`.
  A role has one name: a `checks.py` is a `gate.py`.
- **Optional dependencies at their use sites.** Playwright, PyMuPDF, and
  the other extras are imported inside the functions that use them, so
  `import figo` and `--help` work on a bare install (`poe core` checks it).
- **Linux and macOS first.**
  - Read and write text as UTF-8 explicitly, use `pathlib`, and support
    non-ASCII paths.
  - Prefer pip-installable packages and Playwright's Chromium. A system
    program that is truly needed (TeX Live) goes in the `Dockerfile`, is
    called only where it is used, and when missing fails with a clear error
    or is skipped and named in the report. Don't add one a pip package
    covers (PyMuPDF replaces poppler's `pdfinfo`, `pdftoppm`, `pdftotext`).
- **Product text is English**: questions, reports, prompts, and text in
  figures. `docs/`, the README, and this guide are in English.
- **Data stays compatible.** Pack layouts and the fields of `pack.json`,
  `revisions.json`, and `result.json` belong to existing packs; a change
  says what it affects and how to migrate.
- **Tests come with the change.**
  - Tests are offline: no network, no model. Model output comes from the
    replay planner in `tests/unit_tests/fake_planner.py`, a stub, or
    httpx's `MockTransport`.
  - Measurements use the browser, as real runs do. Whole-pipeline tests
    live in `tests/unit_tests/`; those that need an external agent runtime
    (pi) live in `tests/e2e_tests/`.
- **Style.**
  - Ruff formats and lints. The lint rules enforce several conventions:
    explicit encodings (`PLW1514`), `pathlib` (`PTH`), no `print` outside
    the CLI (`T20`), and no module-level import of an extra (`TID253`,
    whose list is also what `poe core` blocks).
  - Public APIs have type annotations and Google-style docstrings.
  - Comment important code in English: protocols, concurrency, units and
    coordinate systems, thresholds, and branches whose reason is not
    obvious. Say why and what must hold; don't narrate the code.
  - Runtime messages go through the project logger, not `print`.
- **Prompts and tool descriptions** are short, model-facing, and name only
  tools the toolkit registers.

## Before a pull request

```bash
.venv/bin/poe check
```

CI (`.github/workflows/ci.yml`) runs on every pull request and every push
to `main`:

- **Lint and types**: every pre-commit hook (ruff, whitespace, large files,
  private keys, workflows) and pyright.
- **Core without extras**: a bare install runs `figo --help` and `poe core`,
  and the built wheel runs from a clean environment.
- **Tests**: unit and end-to-end tests on Python 3.12, 3.13, and 3.14, with
  coverage summarized on the run page.
- **pi extension**: tsc and node tests.
- **Docker images**: both targets build, and each is checked inside.
- **Secret scan**: gitleaks over the whole history; reviewed false positives
  are listed in `.gitleaksignore`.

A change that touches only documentation (a top-level `*.md`, or anything
under `docs/`) skips the Docker images and runs the tests on Python 3.14
alone; every other job still runs. A manual run (`workflow_dispatch`) runs
everything.

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/):
`<type>(<scope>): <description>`, e.g. `feat(canvas): add label collision check`.
Add what users will notice to `CHANGELOG.md` under `Unreleased`.

## Releases

Bump `__version__` in `figo/__init__.py`, move CHANGELOG's `Unreleased` items under
the new version, commit, then push a tag: `git tag v0.1.0 && git push origin v0.1.0`.
The release workflow checks that the tag names the version and publishes a
GitHub release with that version's notes; GitHub attaches the source
archives, which is how Figo is installed (it runs from a checkout).

## Never

- Weaken or delete a failing test to make a change pass.
- Commit, print, or log a key or token, including relay keys. Keys live only
  in `config.toml` and `~/.pi/agent/models.json`, both outside git.
- Commit run outputs (`runs/`, packs), paper sources, downloads, or large
  model outputs.
- Make CI depend on a model or paid service.
- Add a bare `# type: ignore` or a file-wide suppression. When a third-party
  library's types fall short, use `typing.cast` or a rule-named
  `# pyright: ignore[rule]` with the reason.
