# Figo

[![CI](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml/badge.svg)](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)
![Checked with pyright](https://img.shields.io/badge/types-pyright-informational.svg)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

English | [简体中文](README.zh-CN.md)

**Figo turns a paper into an editable method figure.** Give it an arXiv ID, a
LaTeX project, a PDF, or a clearly written idea:

1. **`/figo-paper`** writes a frozen figure spec from the paper, has image
   models draw several whole-figure candidates, and lets you pick one as the
   **blueprint**.
2. **`/figo-edit`** has a coding agent rebuild the blueprint, component by
   component, as an **editable SVG**, in an environment that renders,
   measures, and checks every step. It exports SVG, PDF, PNG, and draw.io.
3. **A hard gate decides success.** The agent saying "done" does not count;
   the checks on the final artifact do.

<p align="center">
  <img src="docs/assets/example-2212.09561.png" alt="A method figure Figo drew for arXiv 2212.09561" width="100%">
</p>
<p align="center"><sub>Drawn for arXiv 2212.09561. The deliverable is the SVG: every box, arrow, and label is a separate, editable object.</sub></p>

## How it works

- **One project per paper.** The paper is extracted once into a frozen
  **figure pack**. The first agent session reads the paper and writes the
  **figure spec**: components, relations, groups, reading direction, and
  aspect ratio, each with its source in the paper. Once submitted, the spec
  is frozen.
- **Blueprint first.** Image models draw **candidates** from the spec; OCR
  checks their labels against it; you pick one as the **blueprint**.
- **Reconstruction in a measured environment.** `/figo-edit` parses the
  blueprint into a layout, measures colors, stroke widths, and font sizes
  from its pixels, and compiles a first SVG. The agent then refines it with
  tools that render, check, diff, and make semantic edits, all measured in
  a real browser.
- **A five-part hard gate**: spec coverage, layout, sizes, assets, and
  exports. A failing figure is sent back; after five failed attempts, you
  decide.

Principles:

- The environment judges; the agent only claims.
- The spec comes first and is frozen, so the agent cannot pass by dropping
  a component that is hard to draw.
- The SVG is the artifact, annotated with `ph-*` attributes and measured
  exactly by the browser.
- Mature tools only: Playwright, PyMuPDF, pylatexenc.

Read [ARCHITECTURE.md](ARCHITECTURE.md) for how the pieces fit together, and
[docs/design.md](docs/design.md) for every design decision.

## Status

| | |
|---|---|
| **Works** | `/figo-paper` in pi end to end: clarifying questions → frozen figure spec → image-model candidates and the blueprint pick → blueprint report. `/figo-edit <project>` takes the blueprint, the spec, the brief, and the method excerpt, rebuilds the SVG, runs the five gates, and exports SVG, PDF, PNG, and draw.io ([docs/edit.md](docs/edit.md)) |
| **Built, awaiting a confirmed real run** | One directory per paper project; the compiler places node names as the blueprint does and measures text widths in the browser; the curated icon library and its `place-icons` skill |
| **Planned** | PPTX export (M7), revisions and variants (M6) |

Milestones are in [docs/roadmap.md](docs/roadmap.md).

## Quick start

**Docker (recommended; the exact versions the project is developed with):**
Python 3.14, uv 0.13.0, Node 24, pi 1.10.0, TeX Live 2022, and the Python
packages locked in `uv.lock`. The image is about 4.5 GB.

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
docker build -t figo .
cp figo/config.example.toml config.toml                     # your image-model and vision-model keys
mkdir -p ~/.pi/agent/sessions
cp -n pi/models.example.json ~/.pi/agent/models.json   # the models pi uses
docker run --rm -v "$PWD":/work figo figo doctor       # checks every prerequisite and prints fixes
docker run --rm -v "$PWD":/work figo figo library pull # the exemplar and poster libraries, about 1.1 GB

# Start pi, then type /figo-paper <paper>
docker run -it --rm -v "$PWD":/work \
  -v "$HOME/.pi/agent/models.json":/root/.pi/agent/models.json \
  -v "$HOME/.pi/agent/sessions":/root/.pi/agent/sessions \
  figo pi
```

**Without Docker** (Linux, Python ≥ 3.12):

```bash
uv sync --frozen --all-extras
.venv/bin/playwright install chromium
sudo apt install texlive-xetex texlive-fonts-extra dvisvgm fonts-liberation fonts-texgyre fonts-texgyre-math   # formulas
cp figo/config.example.toml config.toml && .venv/bin/figo doctor
.venv/bin/figo library pull                             # the exemplar and poster libraries, about 1.1 GB
```

A real run needs every extra: with pip, `pip install 'figo[all]'`. `figo new`,
`resume`, `edit` and `poster` check them before anything is spent and name
the one that is missing; `figo doctor` lists them too.

Then install pi 1.10.0 and register the extension with `pi install ./pi`
(see [docs/pi.md](docs/pi.md)).

**Keys never enter the repository.** Fill in `config.toml` and pi's
`~/.pi/agent/models.json` yourself, from `figo/config.example.toml` and
`pi/models.example.json`.

## Drawing a figure

Figo runs inside [pi](https://www.npmjs.com/package/@earendil-works/pi-coding-agent).
In pi:

```text
/figo-paper 2302.03004                                  # an arXiv ID, a PDF, a LaTeX project, or idea.md
/figo-paper packs/paper/<project> --figure "Training"  # another figure for the same paper
/figo-paper packs/paper/<project>/figures/<figure>     # resume a figure that stopped
/figo-edit  packs/paper/<project>                      # rebuild the blueprint as editable SVG
```

Every other command starts with `/figo-`; type `/figo-` to list them.
Commands that spend money or change data ask first. Each figure's result is
in `packs/paper/<project>/figures/<figure>/report.md`.

To run the same flow from a browser, start `figo web` in the checkout. It
prints a local URL with a token, drives pi in RPC mode behind the page, and
shows the run, its questions (pick a candidate by clicking it), and each
figure's candidates, sessions, files and report. See [docs/web.md](docs/web.md).

## Development

```bash
uv sync --frozen --all-extras && .venv/bin/playwright install chromium
npm ci --prefix pi && .venv/bin/pre-commit install
.venv/bin/poe check        # everything CI runs
```

`poe check` runs ruff, pyright, an import check of the core without its
optional dependencies, the offline unit and end-to-end tests (in a real
browser, with no network or model calls), and the pi extension's typecheck
and tests. CI runs the same tasks on Python 3.12 and 3.14, reports branch
coverage, and scans the whole git history for secrets.
[CONTRIBUTING.md](CONTRIBUTING.md) has the conventions;
[CLAUDE.md](CLAUDE.md) has the repository map and principles that both
human and agent contributors follow.

## Repository layout

| Path | |
|---|---|
| `figo/` | The core: packs, inputs, image models, the canvas environment (parse, render, check), the tool layer, the CLI |
| `figo/figure/`, `figo/edit/`, `figo/poster/` | The tasks: method figures, editing and reconstruction, posters |
| `pi/` | The pi extension (TypeScript): `/figo-paper` and the other `/figo-` commands |
| `figo/web/` | `figo web`: the browser page and the server that drives pi for it |
| `tests/`, `examples/` | Offline tests; an offline demo |
| `icons/` | Curated icons, each with its set, author and license |
| `figo/fonts/data/`, `figo/vector/drawio/viewer/` | The bundled text faces and draw.io's viewer, shipped inside the package so a pip install runs without the checkout |
| `docs/` | Design, architecture, representation contract, roadmap (English; each has a `*.zh-CN.md` original) |
| `Dockerfile`, `docker/pi/`, `uv.lock` | The locked environment |

## Data

The exemplar library takes figures from three sources:
[FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench) (its
dev split), [PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench)
(its reference split), and `figo-ref`, figures picked from conference papers
and imported from a paperdata-exported folder. `figo library import`
downloads the first two at pinned commits, checked by SHA-256
(`figo/library/importers.py`, `figo/utils/hub.py`).

The curated libraries are published as the dataset
[`jzx005/figo-libraries`](https://www.modelscope.cn/datasets/jzx005/figo-libraries)
on ModelScope, in Parquet, with three configs:

| Config | Rows | What |
|---|---|---|
| `paper` | 648 | method figures, labeled by topic and structure, each with a read of how it is drawn |
| `poster` | 660 | conference posters, labeled by orientation and layout |
| `test` | 292 | PaperBanana-Bench's test split, for evaluation; never imported into the libraries |

`figo library pull` downloads `paper` and `poster` into `library/`, checking
every file against a manifest pinned by SHA-256 in `figo/library/dataset.py`,
so a checkout reads exactly the release it was made for. While the dataset is
private, set `MODELSCOPE_API_TOKEN`; `--hub huggingface` reads a Hugging Face
copy with `HF_TOKEN`. `figo library export <folder>` writes the dataset from
the local libraries. Each figure's record names the license it came under;
reuse a figure only as that license allows.

## License and acknowledgements

Figo is licensed under the [Apache License 2.0](LICENSE). Third-party
components keep their own licenses; [NOTICE](NOTICE) lists them.

- The overall organization follows RPent (Apache-2.0).
- The poster templates and parts of the poster task are ported from
  ResearchStudio-Reel's paper2poster and paper2assets
  ([upstream](https://github.com/microsoft/ResearchStudio), MIT).
- Icons come from open icon sets; each one's source and license is in
  `icons/index.json`.
