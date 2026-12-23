# Changelog

All notable changes to Figo are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/). Pushing a tag `vX.Y.Z` publishes
that version's section as a GitHub release (`.github/workflows/release.yml`),
with the source archives Figo runs from.

## [0.3.0]

### Added

- External agents: `--agent codex|dsh|workbuddy` (or `[agent] backend` in
  `config.toml`, or `FIGO_AGENT`) lets Codex, DSH (DeepSeek Harness), or
  WorkBuddy (CodeBuddy) drive figo's sessions instead of pi. figo serves its
  tools to the CLI as an MCP server (`figo mcp serve`); the gate still decides
  when a session ends. See `docs/agents.md`.
- A DSH plugin in `dsh/`: `/figo-paper`, `/figo-edit`, `/figo-poster`, figo's
  other commands, and the `figo_command` tool in DSH web
  (`./dsh/install.sh`, then `dsh web`).
- Native Windows: figo, pi, and the external agents run in PowerShell
  without WSL2. See `docs/windows.md`; WSL2 still works.
- `docs/getting-started.md`: from a fresh clone to a first figure on Linux
  or Windows, with pi, DSH, Codex, or WorkBuddy, including how to use a
  subscription (ChatGPT, GitHub Copilot, ...) instead of API keys.
- `docs/macos.md`: running Figo on macOS.

### Changed

- `config.toml` needs one line to start: the image model's `api_key`.
  `base_url` defaults to the API's own service; set it only for a relay.
  The template lists everything else as optional.
- `figo doctor` warns instead of failing when `config.toml` or an image
  model is missing: converting an image to SVG and `/figo-poster` run
  without one.
- A run typed in a terminal with an external agent takes `--no-ask`
  (`--svg-only` for `figo edit`).

### Removed

- The pi-voice dictation extension.

## [0.2.0]

### Added

- `figo library add <folder>`: add your own method figures and conference
  posters to the libraries from one folder, a `library.json` and its
  pictures. The whole folder is checked first (names, licenses, captions,
  labels, picture sizes) and every problem is listed before anything is
  written; the pictures come in kept. `docs/library-contributing.md` says
  what to read from each picture, and `examples/library-contribution/` is
  a folder to copy.

## [0.1.0]

The first public release.

### Added

- `/figo-paper` in pi: a paper (arXiv ID, LaTeX project, or PDF) or an idea
  becomes a frozen figure spec, image-model candidates, and the blueprint
  you pick.
- `/figo-edit`: an image is revised round by round with gpt-image models, or
  reconstructed as an editable SVG held to the original by a hard gate, with
  residual rounds after the gate passes; exports SVG, PDF, PNG, and draw.io.
- `/figo-poster`: a conference poster from a paper, in a template whose look
  is induced from the poster library.
- The exemplar and poster libraries, labeled and analyzed by a vision model,
  and `figo library export` to publish them as a Hugging Face or ModelScope
  dataset. The libraries are published on both Hugging Face
  (`jzx116/figo-libraries`) and ModelScope (`jzx005/figo-libraries`).
- `figo doctor`, `figo --version`, and the `/figo-<group>` commands in pi.
- Engineering: ruff and pyright in CI, a test of the core without its
  extras, branch coverage with a floor, pre-commit hooks with a secret scan,
  Dependabot, and this release workflow.
- A README built around one real run: the CoPDT blueprint, its three
  candidates, and a replay of `figo web` playing the run back
  (`examples/scripts/readme_replay/`, assets in `docs/assets/showcase/`).
- Two Docker targets, `blueprint` (no TeX) and `full` (TeX for formulas). A
  version tag pushes both to GitHub's container registry as
  `ghcr.io/<owner>/figo:<version>` and `:latest`, and `:<version>-full` and
  `:latest-full`; CI builds both on every change and reports their sizes.
- `docker/figo-docker` runs any command in the image on the checkout, as
  you, with your `~/.pi/agent`; the README's Docker steps go from a fresh
  clone to a run with it.
- `figo library pull` also writes the dataset's benchmark (PaperBanana-Bench's
  test split) to `devset/test/<id>/`: the method section as a run's input,
  the paper's figure, and its caption.

### Changed

- The formula fonts that `texlive-fonts-extra` (1.7 GB) supplied (STIX Two,
  New Computer Modern, Libertinus) come from `docker/formula-fonts.tsv`, a
  manifest pinned by SHA-256, installed by `docker/formula-fonts.sh`.
