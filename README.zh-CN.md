# Figo

[![CI](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml/badge.svg)](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)
![Checked with pyright](https://img.shields.io/badge/types-pyright-informational.svg)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

[English](README.md) | 简体中文

**给一篇论文，Figo 画出一张可以编辑的方法图。** 输入 arXiv 编号、LaTeX 工程、PDF，或者一段讲清楚了的 idea，它先把图的规格冻结下来，再让生图模型画若干张整图候选，让你挑一张作**蓝本**。之后让 coding agent 把蓝本重建为可编辑的 SVG，每一步都在会渲染、会测量的环境里检查。

<p align="center">
  <img src="docs/assets/showcase/c3.jpg" alt="Figo 为 CoPDT 画的方法图：上半部分是约束优先提示编码器，下半部分是 RTG 生成和 DT 策略" width="100%">
</p>
<p align="center"><sub>Figo 为 <a href="https://neurips.cc/virtual/2025/loc/san-diego/poster/118870"><i>Adaptable Safe Policy Learning from Multi-task Data with Constraint Prioritized Decision Transformer</i></a>（CoPDT；Xue et al., NeurIPS 2025）画的蓝本，由 <code>gemini-3-pro-image</code> 从论文方法节生成。</sub></p>

### 一次真实运行

上面这张图是一个素材包里的候选 c3。写规格用了 9 min，选风格用了 4 min；生图模型按这份规格和风格并行画了三张候选。每张都用 OCR 比对了规格里的标签（三张各找到 18 个里的 16 个）。Figo 推荐 c2；我们选了 c3。

<table>
  <tr>
    <td width="33%"><img src="docs/assets/showcase/c1.jpg" alt="候选 c1：三栏布局"></td>
    <td width="33%"><img src="docs/assets/showcase/c2.jpg" alt="候选 c2：单流程加两个放大插图"></td>
    <td width="33%"><img src="docs/assets/showcase/c3.jpg" alt="候选 c3：上下两条"></td>
  </tr>
  <tr>
    <td align="center"><sub>c1</sub></td>
    <td align="center"><sub>c2 · Figo 的推荐</sub></td>
    <td align="center"><sub><b>c3 · 最终选用</b></sub></td>
  </tr>
</table>

同一次运行在 `figo web`（浏览器前端）里的样子：阶段依次推进，候选逐张出现，最后在面板上选图。

<p align="center">
  <img src="docs/assets/showcase/replay.gif" alt="figo web 回放这次 CoPDT 运行：各阶段、三张候选和最终选图" width="100%">
</p>
<p align="center"><sub>这是回放，不是现场录制：页面重放了这次运行的真实阶段、时间和候选；最后的选图是为这份 README 做的（<code>examples/scripts/readme_replay/</code>）。</sub></p>

## 工作原理

<p align="center">
  <img src="docs/assets/overview.svg" alt="Figo 的工作原理：/figo-paper 从论文到项目、冻结的规格、生图候选、OCR 筛查和你挑的蓝本；/figo-edit 描摹并测量蓝本，编译出初版 SVG，由 coding agent 在硬门槛把关下精修，导出 SVG、PDF、PNG 和 draw.io" width="100%">
</p>

1. **`/figo-paper`** 把论文读取一次存成**项目**，再由 agent 写出**图规格**：组件、关系、分组、阅读方向和宽高比，每项都标明在论文里的出处。规格提交后冻结。
2. **先出蓝本。** 生图模型以其他论文的范图为参考，按规格画出若干**候选**。OCR 比对候选的标签和规格，你挑一张作**蓝本**。
3. **`/figo-edit`** 让 coding agent 把蓝本逐个组件重建为 **SVG**，所用的工具在真实浏览器里渲染、测量、对比、做语义编辑。导出 SVG、PDF、PNG 和 draw.io。

几条原则：

- **环境判定，agent 只是申报。** 决定成败的是对最终产物的硬门槛（规格覆盖、版面、尺寸、素材、导出），不是 agent 自己说"完成"。
- **规格先行并冻结**，agent 不能靠删掉难画的组件过关。
- **只用成熟工具：** Playwright、PyMuPDF、pylatexenc。

各部分怎么配合见 [ARCHITECTURE.md](ARCHITECTURE.md)，全部设计决策见 [docs/design.zh-CN.md](docs/design.zh-CN.md)。

## 快速开始

Figo 跑在 Linux 上。真实运行要用你自己的 key：生图模型和看图模型填在 `config.toml`，pi 的对话模型填在 `~/.pi/agent/models.json`。key 不进仓库，模板是 `figo/config.example.toml` 和 `pi/models.example.json`。

### 1. 不用 Docker

需要 Python 3.12 以上、[uv](https://docs.astral.sh/uv/)，以及给 pi 用的 Node。

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
uv sync --frozen --all-extras
.venv/bin/playwright install chromium       # 渲染和测量用的浏览器
cp figo/config.example.toml config.toml     # 填生图模型和看图模型的 key
.venv/bin/figo doctor                       # 逐项自检，缺什么会给出修复命令
.venv/bin/figo library pull                 # 范例库和海报库，约 1.1 GB
```

库的数据集目前是私有的：`figo library pull` 要设 `MODELSCOPE_API_TOKEN`（或用 `--hub huggingface` 加 `HF_TOKEN`）。

再装 pi 1.10.0，用 `pi install ./pi` 注册扩展（见 [docs/pi.zh-CN.md](docs/pi.zh-CN.md)）。跑 `/figo-paper` 到这里就够了。

SVG 里的公式要用 TeX；没有 TeX 时，公式标签写成纯文字：

```bash
sudo apt install texlive-xetex dvisvgm fonts-liberation tex-gyre fonts-texgyre fonts-texgyre-math
docker/formula-fonts.sh ~/texmf             # 另外三套公式字体，按 SHA-256 校验
```

### 2. 拉取发布的镜像

每次打版本标签发布，都会往 GitHub 的容器仓库推两个镜像，里面装好了 Python、uv、Node、pi、Chromium 和锁定版本的 Python 包。目前还没有发布：第一个版本标签之后才有，在那之前请自己构建（见下面第 3 步）。

| 镜像 | 用途 | 体积 |
|---|---|---|
| `ghcr.io/jzx05/figo:latest` | `/figo-paper` 到蓝本、`figo web`、不含公式的 SVG | 1097 MB |
| `ghcr.io/jzx05/figo:latest-full` | 全部功能，带公式用的 TeX | 1335 MB |

体积是拉取后在磁盘上占的空间，由 CI 在 2026-12-16 测得；下载时经过压缩，会小一些。

```bash
docker pull ghcr.io/jzx05/figo:latest
cp figo/config.example.toml config.toml
mkdir -p ~/.pi/agent/sessions && cp -n pi/models.example.json ~/.pi/agent/models.json
docker run --rm -v "$PWD":/work ghcr.io/jzx05/figo:latest figo doctor

# 进入 pi，输入 /figo-paper <论文> 开始
docker run -it --rm -v "$PWD":/work \
  -v "$HOME/.pi/agent/models.json":/root/.pi/agent/models.json \
  -v "$HOME/.pi/agent/sessions":/root/.pi/agent/sessions \
  ghcr.io/jzx05/figo:latest pi
```

在仓库目录里运行：镜像只装环境，配置、素材包和库都在挂载到 `/work` 的仓库里。

### 3. 自己构建镜像

```bash
docker build --target blueprint -t figo .   # 不带 TeX
docker build -t figo:full .                 # 带 TeX，也是默认目标
```

钉死的各个版本写在 `Dockerfile` 开头的注释里。

## 画一张图

在 pi 里：

```text
/figo-paper 2302.03004                              # arXiv 编号、PDF、LaTeX 工程或 idea.md
/figo-paper packs/paper/<项目> --figure "训练流程"   # 给已有论文项目加一张图
/figo-paper packs/paper/<项目>/figures/<figure>      # 接着跑停下的 figure
/figo-edit  packs/paper/<项目>                       # 把蓝本重建为可编辑的 SVG
```

其他命令都以 `/figo-` 开头，输入 `/figo-` 就能列出。花钱或改数据的命令会先确认。每张图的结果在 `packs/paper/<项目>/figures/<figure>/report.md`。

也可以在浏览器里跑同一个流程：在仓库目录里运行 `figo web`。它打印一个带令牌的本地地址，在页面背后驱动 pi，显示运行过程、提问（点图片就能选候选），以及每张图的候选、会话、文件和报告。见 [docs/web.zh-CN.md](docs/web.zh-CN.md)。

## 现状

| | |
|---|---|
| **能用** | 在 pi 和 `figo web` 里跑通 `/figo-paper`：澄清问答 → 冻结的规格 → 生图候选和挑蓝本 → 蓝本报告。`/figo-edit <项目>` 重建 SVG，走五类硬门槛，导出 SVG、PDF、PNG 和 draw.io（[docs/edit.zh-CN.md](docs/edit.zh-CN.md)） |
| **做好了，等真实运行确认** | 编译器照蓝本放节点名；精选图标库和 `place-icons` 技能 |
| **还没做** | PPTX 导出（M7）、修订和变体（M6） |

里程碑见 [docs/roadmap.zh-CN.md](docs/roadmap.zh-CN.md)。

## 文档

| 文档 | 内容 |
|---|---|
| [docs/architecture.zh-CN.md](docs/architecture.zh-CN.md) | 各部分怎么配合 |
| [docs/design.zh-CN.md](docs/design.zh-CN.md) | 全部设计决策和理由 |
| [docs/extending.zh-CN.md](docs/extending.zh-CN.md) | 怎么加检查、工具、模型、字体、任务、后端、命令或技能 |
| [docs/figo-paper-flow.zh-CN.md](docs/figo-paper-flow.zh-CN.md) | `/figo-paper` 一步一步怎么走 |
| [docs/edit.zh-CN.md](docs/edit.zh-CN.md) | `/figo-edit`：改图，以及重建为 SVG |
| [docs/web.zh-CN.md](docs/web.zh-CN.md) | 浏览器前端 `figo web` |
| [docs/pi.zh-CN.md](docs/pi.zh-CN.md) | pi 扩展：安装、命令、协议 |
| [docs/representation.zh-CN.md](docs/representation.zh-CN.md) | SVG 标注约定 |
| [docs/skills.zh-CN.md](docs/skills.zh-CN.md) | 产品里的 agent 读的技能 |
| [docs/retrieval.zh-CN.md](docs/retrieval.zh-CN.md) | 范例检索 |
| [docs/fonts.zh-CN.md](docs/fonts.zh-CN.md) | 字体和公式 |
| [docs/drawio.zh-CN.md](docs/drawio.zh-CN.md) | draw.io 导出和检查 |
| [docs/roadmap.zh-CN.md](docs/roadmap.zh-CN.md) | 里程碑 |

## 开发

```bash
uv sync --frozen --all-extras && .venv/bin/playwright install chromium
npm ci --prefix pi && .venv/bin/pre-commit install
.venv/bin/poe check        # CI 跑的全部检查
```

`poe check` 跑 ruff、pyright、不装可选依赖时的核心导入检查、离线的单元和端到端测试（在真实浏览器里，不联网、不调模型），以及 pi 扩展的类型检查和测试。CI 还会构建两个 Docker 镜像并报告体积。约定见 [CONTRIBUTING.md](CONTRIBUTING.md)；仓库地图和原则见 [CLAUDE.md](CLAUDE.md)，人和 agent 都按它来。

## 数据

范例库的图来自 [FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench)（dev 划分）、[PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench)（reference 划分），以及 `figo-ref`（从会议论文里挑的图）。整理过的库发布在 ModelScope 上，数据集是 [`jzx005/figo-libraries`](https://www.modelscope.cn/datasets/jzx005/figo-libraries)；`figo library pull` 下载它们，每个文件都对照按 SHA-256 钉死的清单校验。每张图的记录都注明它原本的许可，复用时以该许可为准。

## 引用

如果在研究中用到 Figo，请按 [CITATION.cff](CITATION.cff) 引用。

## 许可与致谢

Figo 采用 [Apache License 2.0](LICENSE)。第三方组件保留各自的许可，清单见 [NOTICE](NOTICE)。

- 整体组织方式参照 Harness VLA（RPent，Apache-2.0）。
- 若干机制、海报模板和海报任务的部分代码来自 ResearchStudio-Reel（[上游](https://github.com/microsoft/ResearchStudio)，MIT）。
- 展示的图是为 CoPDT 画的，论文作者是 Ruiqi Xue、Ziqian Zhang、Lihe Li、Cong Guan、Lei Yuan 和 Yang Yu（NeurIPS 2025）。图是 Figo 画的，方法是他们的。
- 图标来自各自的开源图标集，出处和许可见 `icons/index.json`。
