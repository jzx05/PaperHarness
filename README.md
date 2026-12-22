# Figo

**English** · [简体中文](README.zh-CN.md)

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Platform: Linux | macOS | Windows](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

[![Website](https://img.shields.io/badge/website-figo--site-orange.svg)](https://jzx05.github.io/figo-site/)
[![Hugging Face dataset](https://img.shields.io/badge/%F0%9F%A4%97%20dataset-figo--libraries-yellow.svg)](https://huggingface.co/datasets/jzx116/figo-libraries)
[![ModelScope dataset](https://img.shields.io/badge/ModelScope-figo--libraries-624aff.svg)](https://www.modelscope.cn/datasets/jzx005/figo-libraries)
[![Docker image](https://img.shields.io/badge/docker-ghcr.io%2Fjzx05%2Ffigo-2496ed.svg?logo=docker&logoColor=white)](#2-with-docker)
[![Discussions](https://img.shields.io/badge/discussions-ask%20a%20question-brightgreen.svg)](https://github.com/jzx05/PaperHarness/discussions)

[Project website](https://jzx05.github.io/figo-site/)

***No ego. Be real.*** *We want drawing a figure to be **cheap and easy** for
everyone—something you do without fear or anxiety. Everyone is welcome to
improve and polish it.*

**Figo turns a paper into a method figure you can edit.** Give it an arXiv
ID, a LaTeX project, a PDF, or a clearly written idea. It writes a frozen
spec of the figure, has an image model draw several whole-figure candidates,
and lets you pick the **blueprint**. A coding agent can then rebuild the
blueprint as an editable SVG in an environment that measures and checks
every step.

<p align="center">
  <img src="docs/assets/showcase/c3.jpg" alt="A method figure Figo drew for CoPDT: a constraint prioritized prompt encoder above, return-to-go generation and a Decision Transformer policy below" width="100%">
</p>
<p align="center"><sub>The blueprint Figo drew for <a href="https://neurips.cc/virtual/2025/loc/san-diego/poster/118870"><i>Adaptable Safe Policy Learning from Multi-task Data with Constraint Prioritized Decision Transformer</i></a> (CoPDT; Xue et al., NeurIPS 2025). Drawn by <code>gemini-3-pro-image</code> from the paper's method text.</sub></p>

| Supporter | Thanks |
| --- | --- |
| <img src="docs/assets/rayin.png" width="140" alt="RayinAPI"> [RayinAPI](https://code1.rayinai.com/register?aff=GEVMSBFMK2AH) | Thank you for supporting Figo! |
| <img src="docs/assets/lllyz906.png" width="48" alt="lllyz906"> [lllyz906](https://github.com/lllyz906) | Thank you for supporting Figo! |

### One real run

The figure above is candidate c3 of one figure pack. The spec session took
9 min and picking the style 4 min; from that spec and style the image model
drew three candidates in parallel. Each was read back with OCR against the
spec (16 of 18 labels found in each). Figo recommended c2; we picked c3.

<table>
  <tr>
    <td width="33%"><img src="docs/assets/showcase/c1.jpg" alt="Candidate c1: three columns"></td>
    <td width="33%"><img src="docs/assets/showcase/c2.jpg" alt="Candidate c2: one flow with two zoomed insets"></td>
    <td width="33%"><img src="docs/assets/showcase/c3.jpg" alt="Candidate c3: two bands"></td>
  </tr>
  <tr>
    <td align="center"><sub>c1</sub></td>
    <td align="center"><sub>c2 · Figo's recommendation</sub></td>
    <td align="center"><sub><b>c3 · picked</b></sub></td>
  </tr>
</table>

The same run in `figo web`, the browser front end: the stages advance, the
candidates come in, and the pick is made on the board. Then *New figure*
switches between a figure, an edit, and a poster, and the board shows a
finished poster pack and an edit pack's versions.

<p align="center">
  <img src="docs/assets/showcase/replay.gif" alt="figo web replaying the CoPDT run: the stages, three candidates, and the pick; then the New figure form switching between Figure, Edit and Poster, a poster pack, and an edit pack's versions" width="100%">
</p>
<p align="center"><sub>A replay, not a live recording: the page plays back this run's real stages, times, and candidates; the pick is the one made for this README; the poster and edit packs are staged from a real poster and a real edit (<code>examples/scripts/readme_replay/</code>).</sub></p>

## How it works

<p align="center">
  <img src="docs/assets/overview.svg" alt="How Figo works: /figo-paper goes from the paper to a project, a frozen spec, image-model candidates, OCR screening, and the blueprint you pick; /figo-edit revises an image round by round and traces, measures, compiles and refines it into editable SVG behind a hard gate, exporting SVG, PDF, PNG and draw.io; /figo-poster goes from the paper to a frozen poster spec, a look from real posters, a template you pick, and filled cards behind a hard gate, to a one-page poster.pdf; figo web runs all three in a browser workbench with the packs on the left, each stage on a timeline with its pictures, picture questions on the board, and sessions, files and report on the right" width="100%">
</p>

1. **`/figo-paper`** reads the paper once into a **project**, then an agent
   writes the **figure spec**: components, relations, groups, reading
   direction, and aspect ratio, each traced to the paper. Once submitted the
   spec is frozen.
2. **Blueprint first.** An image model draws **candidates** from the spec,
   guided by exemplar figures from other papers. OCR checks their labels
   against the spec, and you pick one as the **blueprint**.
3. **`/figo-edit`** revises an existing image round by round: an agent plans
   the regions, an image model repaints only them, and a rule check and a
   judge decide whether the result is kept. It also rebuilds the blueprint,
   component by component, as an **SVG**, with tools that render, measure,
   diff, and make semantic edits in a real browser, behind a hard gate, and
   exports SVG, PDF, PNG, and draw.io.
4. **`/figo-poster`** makes a poster of a paper: a frozen poster spec, a look
   learned from real posters, a template you pick, then a fill agent writing
   the cards while the browser measures them, behind a hard gate, to a
   one-page `poster.pdf`.
5. **`figo web`** is the browser workbench for all three: every paper, edit,
   and poster pack on the left, each stage on a timeline with its pictures
   and the newest as a sheet, picture questions answered on the board, and
   the selected pack's candidates, sessions, files, and report on the right.

Principles:

- **The environment judges; the agent only claims.** A hard gate on the
  final artifact (spec coverage, layout, sizes, assets, exports) decides
  success, not the agent saying "done".
- **The spec comes first and is frozen**, so the agent cannot pass by
  dropping a component that is hard to draw.
- **Mature tools only:** Playwright, PyMuPDF, pylatexenc.

[ARCHITECTURE.md](ARCHITECTURE.md) shows how the pieces fit together;
[docs/design.md](docs/design.md) records every design decision.

## Quick start

New to Figo? [docs/getting-started.md](docs/getting-started.md) walks through
every step on Linux and Windows, from a fresh clone to a first figure, with
pi, DSH, Codex, or WorkBuddy as the agent. Figo runs on Linux, macOS
([docs/macos.md](docs/macos.md)), and Windows, natively or inside WSL2
([docs/windows.md](docs/windows.md)).

You need two things:

- **An image model key** for `/figo-paper`'s blueprints: a Gemini key (or a
  relay's), written into `config.toml`.
- **An agent**: pi by default. A subscription you already pay for (ChatGPT,
  GitHub Copilot, ...) works through pi's `/login`; an API key works too.
  Codex, DSH, and WorkBuddy can drive a run instead (`--agent codex`; see
  [docs/agents.md](docs/agents.md)).

No image key? Converting an image to SVG (`/figo-edit`) and `/figo-poster`
run with the agent alone; see
[Using a subscription](docs/getting-started.md#using-a-subscription-instead-of-api-keys).

### 1. Without Docker

Python 3.12 or newer comes with [uv](https://docs.astral.sh/uv/); pi needs
Node.

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
uv sync --frozen --all-extras
.venv/bin/playwright install chromium       # the browser that renders and measures
cp figo/config.example.toml config.toml     # then fill in api_key
.venv/bin/figo doctor                       # checks every prerequisite and prints fixes
.venv/bin/figo library pull                 # the libraries and the devset, about 1.2 GB
```

`config.toml` needs only this to start; the template explains the optional
rest:

```toml
[[image.models]]
model = "gemini-3-pro-image"        # Nano Banana Pro, the recommended image model
api_key = "your key"
# base_url = "https://your-relay.example/v1beta"   # only through a relay
```

In mainland China, where Google's API is not reachable directly, use a relay
([register here](https://omniakey.com/zh/register?aff=RruWpOdr), a referral
link of the author's) and set its `base_url`.

Then install pi and register the extension, and give pi a chat model:

```bash
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0
pi install ./pi
pi                                          # /login to sign in, then: /figo-paper 2302.03004
```

To use the same commands in DeepSeek Harness (DSH), install the plugin bundle
from `dsh/` and start `dsh web` (see [dsh/README.md](dsh/README.md)):

```bash
./dsh/install.sh       # dsh plugin --profile web add ./dsh
dsh web
```

Optional extras:

- **Formulas** in the SVG need TeX; without it a figure writes them as plain
  text. Linux: `sudo apt install texlive-xetex dvisvgm fonts-liberation
  tex-gyre fonts-texgyre fonts-texgyre-math`; macOS: `brew install --cask
  mactex-no-gui font-liberation`; then `docker/formula-fonts.sh ~/texmf` for
  three more formula font sets.
- If a hub rate-limits `figo library pull`, set `MODELSCOPE_API_TOKEN` (or
  `HF_TOKEN` with `--hub huggingface`).

### 2. With Docker

The image holds Python, uv, Node, pi, Chromium, TeX, and the locked
packages; your checkout, mounted at `/work`, holds your config, packs,
libraries, and devset. `docker/figo-docker` runs any command in the image as
you, so what it writes stays yours. Every step below runs from the checkout's
root.

**Get the image** (once). Build it:

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
docker build -t figo:full .                 # the full image, with TeX
```

Behind a proxy, or where DNS for Docker Hub is unreliable, pull the base
images first and build through your proxy:

```bash
docker pull node:24-bookworm-slim && docker pull ghcr.io/astral-sh/uv:0.13.0 \
  && docker pull python:3.14-slim-bookworm
docker build --network host --build-arg HTTPS_PROXY=http://proxy:3128 \
  --build-arg HTTP_PROXY=http://proxy:3128 -t figo:full .
```

Or pull a released image and name it in every command below with
`export FIGO_IMAGE=ghcr.io/jzx05/figo:latest-full`:

| Image | For | Size |
|---|---|---|
| `ghcr.io/jzx05/figo:latest` | `/figo-paper` up to the blueprint, `figo web`, and SVG without formulas | about 1.1 GB |
| `ghcr.io/jzx05/figo:latest-full` | everything, with TeX for formulas | about 1.3 GB |

Sizes are on disk once pulled; the download is compressed and smaller. The
`Dockerfile` header lists the pinned versions, and its `blueprint` target
(`docker build --target blueprint -t figo .`) leaves out TeX.

**Set it up** (once):

```bash
cp figo/config.example.toml config.toml                     # fill in api_key
mkdir -p ~/.pi/agent && cp -n pi/models.example.json ~/.pi/agent/models.json   # a chat-model key, or skip it and /login in pi
docker/figo-docker pi install /work/pi                      # register the figo extension
docker/figo-docker figo doctor                              # every row should say ok
docker/figo-docker figo library pull                        # libraries and devset, about 1.2 GB
```

`figo library pull` writes the exemplar and poster libraries to `library/`
and PaperBanana-Bench's test split to `devset/test/<id>/`: each item holds
its method section as `<paper title>.md` (a run's input), the paper's own
figure as `figure.jpg`, and its caption and other fields in `meta.json`.

**Run**:

```bash
docker/figo-docker pi                       # then type: /figo-paper devset/test/test_0
docker/figo-docker figo web                 # the same in a browser; open the URL it prints
docker/figo-docker poe check                # every check CI runs
```

pi in the container uses your `~/.pi/agent`: its sessions stay there, and
`/model` in pi picks the chat model (set `defaultProvider` and
`defaultModel` in `~/.pi/agent/settings.json` to make one the default).

### 3. Adding your own figures and posters

To have Figo learn from method figures or conference posters you picked,
put them in one folder: a `library.json` (one record per picture: the
paper's title, the caption, the license, and optionally the method text,
topics, and structure), with the pictures under `figures/` and `posters/`.
Then:

```bash
figo library add path/to/my-figures         # checks the whole folder, lists every problem, writes only when clean
figo library label                          # the judge fills in topics and structure the records left out
figo library analyze                        # reads how each new figure is drawn, once
```

Posters have `figo library poster label` and `figo library poster analyze`.
With Docker, put `docker/figo-docker` before each command. What to read
from each picture, and the size and license it needs, are in
[docs/library-contributing.md](docs/library-contributing.md); a folder to
copy is in [examples/library-contribution/](examples/library-contribution/).

Anyone can extend the reference library or build one from scratch; the
pipeline is in [figo/library/](figo/library/). With limited manual effort,
we selected 648 reference figures from about 2,500 top-venue paper figures;
better reference figures can improve generation to some extent.

## Drawing a figure

In pi:

```text
/figo-paper 2302.03004                                  # an arXiv ID, a PDF, a LaTeX project, or idea.md
/figo-paper packs/paper/<project> --figure "Training"  # another figure for the same paper
/figo-paper packs/paper/<project>/figures/<figure>     # resume a figure that stopped
/figo-edit  packs/paper/<project>                      # rebuild the blueprint as editable SVG
/figo-edit  figure.png                                 # revise an image round by round
/figo-poster 2302.03004                                 # a one-page poster of the paper
```

Every other command starts with `/figo-`; type `/figo-` to list them.
Commands that spend money or change data ask first. Each figure's result is
in `packs/paper/<project>/figures/<figure>/report.md`; an edit lives in
`packs/edit/<name>/` and a poster in `packs/poster/<name>/`. See
[docs/edit.md](docs/edit.md) and [docs/poster.md](docs/poster.md).

To run the same flows from a browser, start `figo web` in the checkout. It
prints a local URL with a token and drives pi behind the page: *New figure*
starts a figure, an edit, or a poster, the board shows each stage's
pictures and asks its questions (pick a candidate by clicking it), and every
pack's candidates, sessions, files and report are on the right. See
[docs/web.md](docs/web.md).

## Status

| | |
|---|---|
| **Works** | `/figo-paper` in pi and in `figo web`, end to end: clarifying questions → frozen spec → image-model candidates and the pick → blueprint report. `/figo-edit` revises an image round by round, and `/figo-edit <project>` rebuilds the SVG, runs the five gates, and exports SVG, PDF, PNG, and draw.io ([docs/edit.md](docs/edit.md)). `/figo-poster` from paper to a gated one-page `poster.pdf` ([docs/poster.md](docs/poster.md)). `figo web` lists, shows, starts, and continues all three |
| **Built, awaiting a confirmed real run** | The compiler placing node names as the blueprint does; the curated icon library and its `place-icons` skill |
| **Platforms** | Linux, macOS, and Windows: natively (see [docs/windows.md](docs/windows.md)) or inside WSL2. The release workflow builds a Windows installer (`Figo-Setup-<version>.exe`) and a portable zip |
| **Agent backends** | pi (default), and external CLIs over an MCP bridge: Codex, DSH, and WorkBuddy (`--agent codex|dsh|workbuddy`, or `[agent] backend` in `config.toml`; [docs/agents.md](docs/agents.md)) |
| **DSH** | A DSH plugin bundle in [dsh/](dsh/README.md) runs `/figo-paper`, `/figo-edit`, `/figo-poster`, figo's other commands, and the `figo_command` tool in DSH web, on Linux, macOS, and Windows |
| **Docker** | `Dockerfile` builds `blueprint` and `full` images; `docker/figo-docker` runs figo in the checkout; releases push them to `ghcr.io` |

## PaperBanana-Bench

Baselines are author-reported; sample and run settings differ, so compare magnitudes only. Due to funding constraints, we are sorry that Figo's results cover only the first 30 of the 292 test images for now; we will fill in the rest as funding allows. Figo's two rows are drawn with `gemini-nano-banana-3` and judged by Gemini 3.1 Pro. **VLM judge scores are for reference only; your own preference is what counts.** **Judging solely with a VLM is a paradox: VLMs seem to prefer more AI-styled images.**

| Source | Method | Judge | Faithfulness | Conciseness | Readability | Aesthetics | Overall |
|---|---|---|---:|---:|---:|---:|---:|
| PaperBanana (ICML 2026, [arXiv](https://arxiv.org/abs/2601.23265)) | GPT-Image-1.5 | Gemini-3-Pro | 4.5 | 37.5 | 30.0 | 37.0 | 11.5 |
| PaperBanana (ICML 2026, [arXiv](https://arxiv.org/abs/2601.23265)) | NB-Pro | Gemini-3-Pro | 43.0 | 43.5 | 38.5 | 65.5 | 43.2 |
| PaperBanana (ICML 2026, [arXiv](https://arxiv.org/abs/2601.23265)) | NB-Pro (few-shot) | Gemini-3-Pro | 41.6 | 49.6 | 37.6 | 60.5 | 41.8 |
| PaperBanana (ICML 2026, [arXiv](https://arxiv.org/abs/2601.23265)) | Paper2Any | Gemini-3-Pro | 6.5 | 44.0 | 20.5 | 40.0 | 8.5 |
| PaperBanana (ICML 2026, [arXiv](https://arxiv.org/abs/2601.23265)) | PaperBanana + GPT-Image-1.5 | Gemini-3-Pro | 16.0 | 65.0 | 33.0 | 56.0 | 19.0 |
| PaperBanana (ICML 2026, [arXiv](https://arxiv.org/abs/2601.23265)) | PaperBanana + NB-Pro | Gemini-3-Pro | 45.8 | 80.7 | 51.4 | 72.1 | 60.2 |
| PaperBanana (ICML 2026, [arXiv](https://arxiv.org/abs/2601.23265)) | Human | Gemini-3-Pro | 50.0 | 50.0 | 50.0 | 50.0 | 50.0 |
| Crafter ([arXiv](https://arxiv.org/abs/2605.30611)) | NB2 | Gemini-3.1-Pro | 15.07 | 11.99 | 26.88 | 47.95 | 11.13 |
| Crafter ([arXiv](https://arxiv.org/abs/2605.30611)) | NB-Pro | Gemini-3.1-Pro | 25.43 | 36.13 | 37.16 | 50.52 | 22.43 |
| Crafter ([arXiv](https://arxiv.org/abs/2605.30611)) | PaperBanana + NB2 | Gemini-3.1-Pro | 28.10 | 52.41 | 42.64 | 61.68 | 33.73 |
| Crafter ([arXiv](https://arxiv.org/abs/2605.30611)) | PaperBanana + NB-Pro | Gemini-3.1-Pro | 31.34 | 52.74 | 45.03 | 61.30 | 35.96 |
| Crafter ([arXiv](https://arxiv.org/abs/2605.30611)) | Crafter + NB2 | Gemini-3.1-Pro | 38.18 | 53.42 | 47.77 | 64.21 | 50.34 |
| Crafter ([arXiv](https://arxiv.org/abs/2605.30611)) | Crafter + NB-Pro | Gemini-3.1-Pro | 37.72 | 55.31 | 48.46 | 65.29 | 50.00 |
| Interact ([arXiv](https://arxiv.org/abs/2608.30241)) | AutoFigure | Gemini-3.1-Pro | — | — | — | — | 1.9 |
| Interact ([arXiv](https://arxiv.org/abs/2608.30241)) | AutoFigure-Edit | Gemini-3.1-Pro | — | — | — | — | 0.3 |
| Interact ([arXiv](https://arxiv.org/abs/2608.30241)) | NB-Pro | Gemini-3.1-Pro | — | — | — | — | 22.4 |
| Interact ([arXiv](https://arxiv.org/abs/2608.30241)) | GPT-Image-2 | Gemini-3.1-Pro | — | — | — | — | 41.6 |
| Interact ([arXiv](https://arxiv.org/abs/2608.30241)) | Crafter | Gemini-3.1-Pro | — | — | — | — | 35.4 |
| Interact ([arXiv](https://arxiv.org/abs/2608.30241)) | PaperBanana | Gemini-3.1-Pro | — | — | — | — | 50.3 |
| Figo (ours) | OCR pick | Gemini-3.1-Pro | 41.66 | 66.11 | 50.00 | 74.45 | 61.12 |
| Figo (ours) | Best-of-3 | Gemini-3.1-Pro | 49.44 | 66.67 | 54.45 | 76.11 | 75.56 |

## Documentation

| Document | What it covers |
|---|---|
| [docs/getting-started.md](docs/getting-started.md) | From a fresh clone to a first figure on Linux or Windows, with pi, DSH, Codex, or WorkBuddy |
| [ARCHITECTURE.md](ARCHITECTURE.md) | How the pieces fit together |
| [docs/design.md](docs/design.md) | Every design decision and why |
| [docs/extending.md](docs/extending.md) | How to add a check, tool, model, font, task, backend, command, or skill |
| [docs/figo-paper-flow.md](docs/figo-paper-flow.md) | `/figo-paper` step by step |
| [docs/edit.md](docs/edit.md) | `/figo-edit`: editing an image and rebuilding it as SVG |
| [docs/poster.md](docs/poster.md) | `/figo-poster`: a poster of a paper |
| [docs/web.md](docs/web.md) | `figo web`, the browser front end |
| [docs/pi.md](docs/pi.md) | The pi extension: install, commands, protocol |
| [docs/representation.md](docs/representation.md) | The SVG annotation contract |
| [docs/skills.md](docs/skills.md) | The skills the product's agents read |
| [docs/retrieval.md](docs/retrieval.md) | Exemplar retrieval |
| [docs/library-contributing.md](docs/library-contributing.md) | Adding your own figures and posters to the libraries |
| [docs/macos.md](docs/macos.md) | Running Figo on macOS |
| [docs/windows.md](docs/windows.md) | Running Figo on Windows, natively or inside WSL2 |
| [docs/fonts.md](docs/fonts.md) | Fonts and formulas |
| [docs/drawio.md](docs/drawio.md) | The draw.io export and its check |

## Development

[![CI](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml/badge.svg)](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml)
![Checked with pyright](https://img.shields.io/badge/types-pyright-informational.svg)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
![CLI tests: 25 passed](https://img.shields.io/badge/CLI%20tests-25%20passed-brightgreen.svg)

```bash
uv sync --frozen --all-extras && .venv/bin/playwright install chromium
npm ci --prefix pi && .venv/bin/pre-commit install
.venv/bin/poe check        # everything CI runs
```

`poe check` runs ruff, pyright, an import check of the core without its
optional dependencies, the offline unit and end-to-end tests (in a real
browser, with no network or model calls), and the pi extension's typecheck
and tests. CI also builds both Docker images and reports their sizes; a
change to documentation alone skips them and tests on Python 3.14 only.
[CONTRIBUTING.md](CONTRIBUTING.md) has the conventions;
[CLAUDE.md](CLAUDE.md) has the repository map and principles that human
and agent contributors follow.

## Data

The exemplar library takes figures from
[FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench) (dev
split), [PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench)
(reference split), and `figo-ref`, figures picked from conference papers.
The curated libraries are published as the dataset
[`jzx116/figo-libraries`](https://huggingface.co/datasets/jzx116/figo-libraries)
on Hugging Face and
[`jzx005/figo-libraries`](https://www.modelscope.cn/datasets/jzx005/figo-libraries)
on ModelScope; `figo library pull` downloads them from ModelScope by default
(`--hub huggingface` reads the Hugging Face copy), checking every file
against a manifest pinned by SHA-256. Each figure's record names the
license it came under; reuse a figure only as that license allows.

## Citation

If you use Figo in your research, please cite it as described in
[CITATION.cff](CITATION.cff).

## Contributors

- [jzx05](https://github.com/jzx05)
- [lllyz906](https://github.com/lllyz906)

## License and acknowledgements

Figo is licensed under the [Apache License 2.0](LICENSE). Third-party
components keep their own licenses; [NOTICE](NOTICE) lists them.

- The overall organization follows Harness VLA (RPent, Apache-2.0).
- Several mechanisms, the poster templates, and parts of the poster task
  come from ResearchStudio-Reel
  ([upstream](https://github.com/microsoft/ResearchStudio), MIT).
- Thanks to [lllyz906](https://github.com/lllyz906) for help testing the
  model APIs, and to [RayinAPI](https://code1.rayinai.com/register?aff=GEVMSBFMK2AH)
  for its support.
- The showcase figure is drawn for CoPDT by Ruiqi Xue, Ziqian Zhang, Lihe
  Li, Cong Guan, Lei Yuan, and Yang Yu (NeurIPS 2025). The figure is
  Figo's; the method is theirs.
- Icons come from open icon sets; each one's source and license is in
  `icons/index.json`.
