<div align="center">
  <h1>✨ Figo</h1>
  <p><strong>Turn a paper into a method figure you can edit</strong></p>
  <p>An arXiv ID, a LaTeX project, a PDF, or a clear idea becomes a figure blueprint you pick, then an editable SVG checked by a hard gate, exported to PDF, PNG, and draw.io</p>
</div>

<div align="center">

  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-green?style=for-the-badge" alt="License: Apache-2.0" /></a>
  <a href="docs/windows.md"><img src="https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20%28WSL2%29-lightgrey?style=for-the-badge&logo=linux&logoColor=white" alt="Platform: Linux | Windows (WSL2)" /></a>
  <img src="https://img.shields.io/badge/Python-3.12+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12+" />


  <a href="https://huggingface.co/datasets/jzx116/figo-libraries"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20Dataset-figo--libraries-yellow?style=for-the-badge" alt="Hugging Face dataset" /></a>
  <a href="https://www.modelscope.cn/datasets/jzx005/figo-libraries"><img src="https://img.shields.io/badge/ModelScope-figo--libraries-624aff?style=for-the-badge" alt="ModelScope dataset" /></a>
  <a href="#2-with-docker"><img src="https://img.shields.io/badge/Docker-ghcr.io%2Fjzx05%2Ffigo-2496ed?style=for-the-badge&logo=docker&logoColor=white" alt="Docker image" /></a>


  <a href="README.md"><img src="https://img.shields.io/badge/English-lightgrey?style=for-the-badge" alt="English" /></a>
  <a href="README.zh-CN.md"><img src="https://img.shields.io/badge/中文文档-lightgrey?style=for-the-badge" alt="中文文档" /></a>


  <a href="https://jzx05.github.io/figo-site/">🌐 Project website</a> •
  <a href="https://jzx05.github.io/figo-site/#demo">🎬 48-second demo</a> •
  <a href="docs/design.md">📚 Design</a> •
  <a href="https://github.com/jzx05/PaperHarness/discussions">💬 Discussions</a>

</div>

---

## 🖼️ Showcase

<p align="center">
  <img src="docs/assets/showcase/c3.jpg" alt="A method figure Figo drew for CoPDT: a constraint prioritized prompt encoder above, return-to-go generation and a Decision Transformer policy below" width="100%">
</p>
<p align="center"><sub>The blueprint Figo drew for <a href="https://neurips.cc/virtual/2025/loc/san-diego/poster/118870"><i>Adaptable Safe Policy Learning from Multi-task Data with Constraint Prioritized Decision Transformer</i></a> (CoPDT; Xue et al., NeurIPS 2025). Drawn by <code>gemini-3-pro-image</code> from the paper's method text.</sub></p>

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

### The browser workbench

The same run in `figo web`: the stages advance, the candidates come in, and
the pick is made on the board. Then *New figure* switches between a figure,
an edit, and a poster, and the board shows a finished poster pack and an
edit pack's versions.

<p align="center">
  <img src="docs/assets/showcase/replay.gif" alt="figo web replaying the CoPDT run: the stages, three candidates, and the pick; then the New figure form switching between Figure, Edit and Poster, a poster pack, and an edit pack's versions" width="100%">
</p>
<p align="center"><sub>A replay, not a live recording: the page plays back this run's real stages, times, and candidates; the pick is the one made for this README; the poster and edit packs are staged from a real poster and a real edit (<code>examples/scripts/readme_replay/</code>).</sub></p>

### An edit and a poster

<table>
  <tr>
    <td width="50%"><img src="docs/assets/showcase/edit-before.jpg" alt="A figure before the edit: the two RMS boxes are red"></td>
    <td width="50%"><img src="docs/assets/showcase/edit-after.jpg" alt="The same figure after the edit: both RMS boxes are light green, the rest unchanged"></td>
  </tr>
  <tr>
    <td align="center"><sub>Before</sub></td>
    <td align="center"><sub><code>/figo-edit</code>: "Make both RMS boxes one uniform light green"</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/assets/showcase/poster.jpg" alt="A one-page portrait poster Figo made for Collective Certified Robustness against Graph Injection Attacks: problem, motivation, method, key results, ablation, headline numbers, takeaway" width="60%">
</p>
<p align="center"><sub><code>/figo-poster</code>: a one-page poster of <i>Collective Certified Robustness against Graph Injection Attacks</i>.</sub></p>

---

## 🌟 Key Features

- **📄 Any paper in**: an arXiv ID, a LaTeX project, a PDF, or a clearly written idea
- **🧊 A frozen spec**: components, relations, groups, reading direction, and aspect ratio, each traced to the paper, frozen once written
- **🎨 Blueprint first**: an image model draws whole-figure candidates, guided by exemplar figures from other papers; OCR checks their labels and you pick one
- **✏️ Editable SVG**: a coding agent rebuilds the blueprint component by component, with tools that render, measure, and diff in a real browser
- **🚦 A hard gate decides**: spec coverage, layout, sizes, assets, and exports judge the result, not the agent saying "done"
- **🖌️ Round-by-round edits**: `/figo-edit` repaints only the regions you ask for, and a rule check and a judge decide what is kept
- **🪧 Posters**: `/figo-poster` makes a one-page `poster.pdf` in a template whose look is learned from real posters
- **🌐 A browser workbench**: `figo web` runs all three tasks with every stage, picture, and question on one page
- **📦 Exports**: SVG, PDF, PNG, and draw.io

---

## 🏗️ How it works

<p align="center">
  <img src="docs/assets/overview.svg" alt="How Figo works: /figo-paper goes from the paper to a project, a frozen spec, image-model candidates, OCR screening, and the blueprint you pick; /figo-edit revises an image round by round and traces, measures, compiles and refines it into editable SVG behind a hard gate, exporting SVG, PDF, PNG and draw.io; /figo-poster goes from the paper to a frozen poster spec, a look from real posters, a template you pick, and filled cards behind a hard gate, to a one-page poster.pdf; figo web runs all three in a browser workbench with the packs on the left, each stage on a timeline with its pictures, picture questions on the board, and sessions, files and report on the right" width="100%">
</p>

| Command | From | To |
|---|---|---|
| **`/figo-paper`** | a paper or an idea | a project, a frozen **figure spec**, image-model **candidates**, and the **blueprint** you pick |
| **`/figo-edit`** | an image, or a project's blueprint | a kept repaint per round; or an **SVG** behind a hard gate, exported to SVG, PDF, PNG, and draw.io |
| **`/figo-poster`** | a paper | a frozen poster spec, a template you pick, and a gated one-page **`poster.pdf`** |
| **`figo web`** | your browser | all three, with each stage on a timeline and picture questions answered on the board |

### 🧭 Principles

- **The environment judges; the agent only claims.** A hard gate on the
  final artifact decides success.
- **The spec comes first and is frozen**, so the agent cannot pass by
  dropping a component that is hard to draw.
- **Mature tools only:** Playwright, PyMuPDF, pylatexenc.

[ARCHITECTURE.md](ARCHITECTURE.md) shows how the pieces fit together;
[docs/design.md](docs/design.md) records every design decision.

---

## 🚀 Quick Start

Figo runs on Linux, and on Windows inside WSL2
([docs/windows.md](docs/windows.md)). A real run needs your own keys for an
image model and a vision model in `config.toml`, and for pi's chat model in
`~/.pi/agent/models.json`. Keys never enter the repository: copy the
templates `figo/config.example.toml` and `pi/models.example.json`.

### 1. Without Docker

Python 3.12 or newer, [uv](https://docs.astral.sh/uv/), and Node for pi.

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
uv sync --frozen --all-extras
.venv/bin/playwright install chromium       # the browser that renders and measures
cp figo/config.example.toml config.toml     # your image-model and vision-model keys
.venv/bin/figo doctor                       # checks every prerequisite and prints fixes
.venv/bin/figo library pull                 # the libraries and the devset, about 1.2 GB
```

The libraries' dataset is public. If a hub rate-limits anonymous downloads,
set `MODELSCOPE_API_TOKEN` (or `HF_TOKEN` with `--hub huggingface`).

> **🇨🇳 In mainland China**, where Google's API is not reachable directly,
> the image model can go through the OmniaKey relay, which serves Gemini's
> native API. [Register here](https://omniakey.com/zh/register?aff=RruWpOdr)
> (a referral link of the author's) and put your own relay key in
> `config.toml`:

```toml
[[image.models]]
api = "gemini"
base_url = "https://api.omniakey.com/v1beta"
model = "gemini-3-pro-image"                # Nano Banana Pro
size = "2K"
api_key = ""                                # your OmniaKey key, or key_env = "NAME"

[[image.models]]
api = "gemini"
base_url = "https://api.omniakey.com/v1beta"
model = "gemini-nano-banana-3"              # Nano Banana 3
size = "2K"
api_key = ""
enabled = false                             # `figo image use gemini-nano-banana-3` switches
```

The same `base_url` and key serve `[[edit.models]]` for `/figo-edit`.

Then install pi 1.10.0 and register the extension with `pi install ./pi`
(see [docs/pi.md](docs/pi.md)). `/figo-paper` needs nothing more.

Formulas in the SVG need TeX; without it a figure just writes them as
plain text:

```bash
sudo apt install texlive-xetex dvisvgm fonts-liberation tex-gyre fonts-texgyre fonts-texgyre-math
docker/formula-fonts.sh ~/texmf             # three more formula font sets, pinned by SHA-256
```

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
cp figo/config.example.toml config.toml                     # fill in the image-model and judge keys
mkdir -p ~/.pi/agent && cp -n pi/models.example.json ~/.pi/agent/models.json   # fill in pi's chat-model key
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

---

## ✍️ Drawing a figure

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

---

## 🎯 Use cases

- **A paper in progress**: the method figure before the deadline, from the
  method section or a written idea
- **A figure you already have**: change a color, a label, or a region
  without redrawing the rest
- **A figure to keep editing**: rebuild a picture as SVG and open it in
  draw.io or a vector editor
- **A conference poster**: one page from the paper, in a look learned from
  real posters

---

## 📊 Status

| | |
|---|---|
| **Works** | `/figo-paper` in pi and in `figo web`, end to end: clarifying questions → frozen spec → image-model candidates and the pick → blueprint report. `/figo-edit` revises an image round by round, and `/figo-edit <project>` rebuilds the SVG, runs the five gates, and exports SVG, PDF, PNG, and draw.io ([docs/edit.md](docs/edit.md)). `/figo-poster` from paper to a gated one-page `poster.pdf` ([docs/poster.md](docs/poster.md)). `figo web` lists, shows, starts, and continues all three |
| **Built, awaiting a confirmed real run** | The compiler placing node names as the blueprint does; the curated icon library and its `place-icons` skill |

---

## 📚 Documentation

| Document | What it covers |
|---|---|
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
| [docs/windows.md](docs/windows.md) | Running Figo on Windows, inside WSL2 |
| [docs/fonts.md](docs/fonts.md) | Fonts and formulas |
| [docs/drawio.md](docs/drawio.md) | The draw.io export and its check |

---

## 🛠️ Development

[![CI](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml/badge.svg)](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml)
![Checked with pyright](https://img.shields.io/badge/types-pyright-informational.svg)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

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

---

## 🗂️ Data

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

---

## 📖 Citation

If you use Figo in your research, please cite it as described in
[CITATION.cff](CITATION.cff).

---

## 📄 License

Figo is licensed under the [Apache License 2.0](LICENSE). Third-party
components keep their own licenses; [NOTICE](NOTICE) lists them.

---

## 🙏 Acknowledgements

**Contributors**: [jzx05](https://github.com/jzx05),
[lllyz906](https://github.com/lllyz906)

- The overall organization follows Harness VLA (RPent, Apache-2.0).
- Several mechanisms, the poster templates, and parts of the poster task
  come from ResearchStudio-Reel
  ([upstream](https://github.com/microsoft/ResearchStudio), MIT).
- Thanks to [lllyz906](https://github.com/lllyz906) for help testing the
  model APIs.
- The showcase figure is drawn for CoPDT by Ruiqi Xue, Ziqian Zhang, Lihe
  Li, Cong Guan, Lei Yuan, and Yang Yu (NeurIPS 2025). The figure is
  Figo's; the method is theirs.
- Icons come from open icon sets; each one's source and license is in
  `icons/index.json`.

---

<div align="center">
  <p>⭐ Star Figo on GitHub — it helps!</p>
</div>
