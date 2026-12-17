<div align="center">
  <h1>✨ Figo</h1>
  <p><strong>把一篇论文变成一张可以编辑的方法图</strong></p>
  <p>arXiv ID、LaTeX 项目、PDF 或一段写清楚的想法，变成你挑的图蓝图，再变成经过硬门槛检查的可编辑 SVG，导出 PDF、PNG 和 draw.io</p>
</div>

<div align="center">

  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-green?style=for-the-badge" alt="License: Apache-2.0" /></a>
  <a href="docs/windows.md"><img src="https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20%28WSL2%29-lightgrey?style=for-the-badge&logo=linux&logoColor=white" alt="Platform: Linux | Windows (WSL2)" /></a>
  <img src="https://img.shields.io/badge/Python-3.12+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12+" />


  <a href="https://huggingface.co/datasets/jzx116/figo-libraries"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20Dataset-figo--libraries-yellow?style=for-the-badge" alt="Hugging Face 数据集" /></a>
  <a href="https://www.modelscope.cn/datasets/jzx005/figo-libraries"><img src="https://img.shields.io/badge/ModelScope-figo--libraries-624aff?style=for-the-badge" alt="ModelScope 数据集" /></a>
  <a href="#2-用-docker"><img src="https://img.shields.io/badge/Docker-ghcr.io%2Fjzx05%2Ffigo-2496ed?style=for-the-badge&logo=docker&logoColor=white" alt="Docker 镜像" /></a>


  <a href="README.md"><img src="https://img.shields.io/badge/English-lightgrey?style=for-the-badge" alt="English" /></a>
  <a href="README.zh-CN.md"><img src="https://img.shields.io/badge/中文文档-lightgrey?style=for-the-badge" alt="中文文档" /></a>


  <a href="https://jzx05.github.io/figo-site/">🌐 项目主页</a> •
  <a href="https://jzx05.github.io/figo-site/#demo">🎬 48 秒演示</a> •
  <a href="docs/design.md">📚 设计文档</a> •
  <a href="https://github.com/jzx05/PaperHarness/discussions">💬 讨论区</a>

</div>

---

## 🖼️ 效果展示

<p align="center">
  <img src="docs/assets/showcase/c3.jpg" alt="Figo 为 CoPDT 画的方法图：上方是约束优先的 prompt 编码器，下方是 return-to-go 生成和 Decision Transformer 策略" width="100%">
</p>
<p align="center"><sub>Figo 为 <a href="https://neurips.cc/virtual/2025/loc/san-diego/poster/118870"><i>Adaptable Safe Policy Learning from Multi-task Data with Constraint Prioritized Decision Transformer</i></a>（CoPDT；Xue 等，NeurIPS 2025）画的蓝图，由 <code>gemini-3-pro-image</code> 根据论文的方法部分绘制。</sub></p>

### 一次真实运行

上图是一个图包（figure pack）里的候选 c3。写 spec 的会话用了 9 min，
挑选风格用了 4 min；图像模型根据这份 spec 和风格并行画了三张候选。每张
都用 OCR 对照 spec 读回（每张都找到了 18 个标签中的 16 个）。Figo 推荐
c2，我们选了 c3。

<table>
  <tr>
    <td width="33%"><img src="docs/assets/showcase/c1.jpg" alt="候选 c1：三列"></td>
    <td width="33%"><img src="docs/assets/showcase/c2.jpg" alt="候选 c2：一条主流程加两个放大插图"></td>
    <td width="33%"><img src="docs/assets/showcase/c3.jpg" alt="候选 c3：上下两栏"></td>
  </tr>
  <tr>
    <td align="center"><sub>c1</sub></td>
    <td align="center"><sub>c2 · Figo 推荐</sub></td>
    <td align="center"><sub><b>c3 · 选中</b></sub></td>
  </tr>
</table>

### 浏览器工作台

同一次运行在 `figo web` 里的样子：各阶段依次推进，候选陆续出现，在看板上
完成挑选。随后 *New figure* 在 Figure、Edit、Poster 三种任务间切换，看板上
依次展示一个完成的海报包和一个编辑包的各个版本。

<p align="center">
  <img src="docs/assets/showcase/replay.gif" alt="figo web 回放 CoPDT 运行：各阶段、三张候选和挑选；随后 New figure 表单在 Figure、Edit、Poster 间切换，展示一个海报包和一个编辑包的版本" width="100%">
</p>
<p align="center"><sub>这是回放，不是实时录屏：页面重放这次运行真实的阶段、耗时和候选；挑选是为本 README 做的那一次；海报包和编辑包取自一张真实海报和一次真实编辑（<code>examples/scripts/readme_replay/</code>）。</sub></p>

### 一次编辑和一张海报

<table>
  <tr>
    <td width="50%"><img src="docs/assets/showcase/edit-before.jpg" alt="编辑前：两个 RMS 框是红色"></td>
    <td width="50%"><img src="docs/assets/showcase/edit-after.jpg" alt="编辑后：两个 RMS 框都变成统一的浅绿色，其余不变"></td>
  </tr>
  <tr>
    <td align="center"><sub>编辑前</sub></td>
    <td align="center"><sub><code>/figo-edit</code>：“Make both RMS boxes one uniform light green”</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/assets/showcase/poster.jpg" alt="Figo 为 Collective Certified Robustness against Graph Injection Attacks 做的单页竖版海报：问题、动机、方法、主要结果、消融、关键数字、结论" width="60%">
</p>
<p align="center"><sub><code>/figo-poster</code>：为 <i>Collective Certified Robustness against Graph Injection Attacks</i> 做的单页海报。</sub></p>

---

## 🌟 主要功能

- **📄 什么论文都能进**：arXiv ID、LaTeX 项目、PDF，或一段写清楚的想法
- **🧊 冻结的规格**：组件、关系、分组、阅读方向和宽高比，每一项都能追溯到论文，写好即冻结
- **🎨 先出蓝图**：图像模型参考其他论文的范例图，画出几张完整的候选；OCR 检查标签，由你挑一张
- **✏️ 可编辑 SVG**：编码智能体逐个组件重建蓝图，用真实浏览器里的工具渲染、测量和比对
- **🚦 硬门槛裁决**：spec 覆盖、布局、尺寸、素材和导出决定结果，而不是智能体说“完成了”
- **🖌️ 一轮轮编辑**：`/figo-edit` 只重绘你要求的区域，由规则检查和评审模型决定是否保留
- **🪧 海报**：`/figo-poster` 用从真实海报学到外观的模板，做出单页 `poster.pdf`
- **🌐 浏览器工作台**：`figo web` 在一个页面里运行三种任务，每个阶段、图片和问题一目了然
- **📦 导出**：SVG、PDF、PNG 和 draw.io

---

## 🏗️ 工作原理

<p align="center">
  <img src="docs/assets/overview.svg" alt="Figo 的工作方式：/figo-paper 从论文到项目、冻结的 spec、图像模型候选、OCR 筛查和你挑的蓝图；/figo-edit 一轮轮修改图片，并把它描摹、测量、编译、精修为可编辑 SVG，经过硬门槛后导出 SVG、PDF、PNG 和 draw.io；/figo-poster 从论文到冻结的海报 spec、从真实海报学到的外观、你挑的模板和填好的卡片，经过硬门槛后得到单页 poster.pdf；figo web 在浏览器工作台里运行这三者" width="100%">
</p>

| 命令 | 输入 | 输出 |
|---|---|---|
| **`/figo-paper`** | 一篇论文或一段想法 | 一个项目、冻结的**图规格**、图像模型的**候选**，以及你挑的**蓝图** |
| **`/figo-edit`** | 一张图片，或项目的蓝图 | 每轮保留的重绘；或经过硬门槛的 **SVG**，导出 SVG、PDF、PNG 和 draw.io |
| **`/figo-poster`** | 一篇论文 | 冻结的海报 spec、你挑的模板，以及通过硬门槛的单页 **`poster.pdf`** |
| **`figo web`** | 你的浏览器 | 三种任务都能跑，每个阶段在时间线上，图片类问题直接在看板上回答 |

### 🧭 原则

- **环境裁判，智能体只是声称。** 决定成功的是最终产物上的硬门槛。
- **spec 先行并被冻结**，智能体不能靠删掉难画的组件来通过检查。
- **只用成熟工具：** Playwright、PyMuPDF、pylatexenc。

[ARCHITECTURE.md](ARCHITECTURE.md) 说明各部分如何配合；
[docs/design.md](docs/design.md) 记录每一项设计决策。（文档为英文。）

---

## 🚀 快速开始

Figo 运行在 Linux 上；Windows 上通过 WSL2 运行（见
[docs/windows.md](docs/windows.md)）。真实运行需要你自己的密钥：图像模型和
视觉模型写在 `config.toml`，pi 的对话模型写在 `~/.pi/agent/models.json`。
密钥不会进入仓库：从模板 `figo/config.example.toml` 和
`pi/models.example.json` 复制。

### 1. 不用 Docker

需要 Python 3.12 或更新版本、[uv](https://docs.astral.sh/uv/)，以及运行 pi 的 Node。

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
uv sync --frozen --all-extras
.venv/bin/playwright install chromium       # 负责渲染和测量的浏览器
cp figo/config.example.toml config.toml     # 填入图像模型和视觉模型的密钥
.venv/bin/figo doctor                       # 检查所有前置条件并给出修复方法
.venv/bin/figo library pull                 # 范例库、海报库和 devset，约 1.2 GB
```

数据集是公开的。如果某个 hub 限制匿名下载，设置 `MODELSCOPE_API_TOKEN`
（或配合 `--hub huggingface` 设置 `HF_TOKEN`）。

> **🇨🇳 大陆用户**无法直接访问 Google 的 API，生图可以走 OmniaKey 中转站，
> 它提供 Gemini 的原生接口。[在这里注册](https://omniakey.com/zh/register?aff=RruWpOdr)
> （作者的推荐链接），然后在 `config.toml` 里填你自己的中转站密钥：

```toml
[[image.models]]
api = "gemini"
base_url = "https://api.omniakey.com/v1beta"
model = "gemini-3-pro-image"                # Nano Banana Pro
size = "2K"
api_key = ""                                # 你的 OmniaKey 密钥，或用 key_env = "变量名"

[[image.models]]
api = "gemini"
base_url = "https://api.omniakey.com/v1beta"
model = "gemini-nano-banana-3"              # Nano Banana 3
size = "2K"
api_key = ""
enabled = false                             # 用 `figo image use gemini-nano-banana-3` 切换
```

`/figo-edit` 的 `[[edit.models]]` 也可以用同一个 `base_url` 和密钥。

然后安装 pi 1.10.0，并用 `pi install ./pi` 注册扩展（见
[docs/pi.md](docs/pi.md)）。`/figo-paper` 不再需要别的东西。

SVG 中的公式需要 TeX；没有 TeX 时，图里的公式按纯文本写出：

```bash
sudo apt install texlive-xetex dvisvgm fonts-liberation tex-gyre fonts-texgyre fonts-texgyre-math
docker/formula-fonts.sh ~/texmf             # 另外三套公式字体，按 SHA-256 锁定
```

### 2. 用 Docker

镜像里有 Python、uv、Node、pi、Chromium、TeX 和锁定版本的依赖；你的检出
目录挂载在 `/work`，存放你的配置、包、库和 devset。`docker/figo-docker`
以你的身份在镜像里运行任意命令，所以它写出的文件归你所有。下面每一步都在
检出目录的根目录下运行。

**获取镜像**（一次）。自己构建：

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
docker build -t figo:full .                 # 完整镜像，带 TeX
```

如果在代理后面，或者 Docker Hub 的 DNS 不稳定，先拉取基础镜像，再通过代理构建：

```bash
docker pull node:24-bookworm-slim && docker pull ghcr.io/astral-sh/uv:0.13.0 \
  && docker pull python:3.14-slim-bookworm
docker build --network host --build-arg HTTPS_PROXY=http://proxy:3128 \
  --build-arg HTTP_PROXY=http://proxy:3128 -t figo:full .
```

或者拉取已发布的镜像，并在下面每条命令前用
`export FIGO_IMAGE=ghcr.io/jzx05/figo:latest-full` 指定它：

| 镜像 | 用途 | 大小 |
|---|---|---|
| `ghcr.io/jzx05/figo:latest` | `/figo-paper` 到蓝图、`figo web`，以及不含公式的 SVG | 约 1.1 GB |
| `ghcr.io/jzx05/figo:latest-full` | 全部功能，带 TeX 公式 | 约 1.3 GB |

大小是拉取后在磁盘上的占用；下载时经过压缩，会更小。`Dockerfile` 开头列出
了锁定的版本，它的 `blueprint` 目标（`docker build --target blueprint -t figo .`）
不含 TeX。

**配置**（一次）：

```bash
cp figo/config.example.toml config.toml                     # 填入图像模型和评审模型的密钥
mkdir -p ~/.pi/agent && cp -n pi/models.example.json ~/.pi/agent/models.json   # 填入 pi 对话模型的密钥
docker/figo-docker pi install /work/pi                      # 注册 figo 扩展
docker/figo-docker figo doctor                              # 每一行都应显示 ok
docker/figo-docker figo library pull                        # 库和 devset，约 1.2 GB
```

`figo library pull` 把范例库和海报库写到 `library/`，把 PaperBanana-Bench
的测试集写到 `devset/test/<id>/`：每一项包含方法部分 `<论文标题>.md`（一次
运行的输入）、论文原图 `figure.jpg`，以及写在 `meta.json` 里的图注和其他字段。

**运行**：

```bash
docker/figo-docker pi                       # 然后输入：/figo-paper devset/test/test_0
docker/figo-docker figo web                 # 在浏览器里做同样的事；打开它打印的 URL
docker/figo-docker poe check                # CI 运行的全部检查
```

容器里的 pi 使用你的 `~/.pi/agent`：会话保存在那里，在 pi 里用 `/model`
选择对话模型（在 `~/.pi/agent/settings.json` 里设置 `defaultProvider` 和
`defaultModel` 可以设为默认）。

### 3. 添加自己的图和海报

想让 Figo 参考你自己挑的方法图或会议海报，把它们放进一个文件夹：一个
`library.json`（每张图一条记录：论文标题、图注、许可证，以及可选的方法段落、
主题和构图），加上 `figures/` 和 `posters/` 里的图片。然后：

```bash
figo library add path/to/my-figures         # 先检查整个文件夹，列出所有问题，干净了才写入
figo library label                          # 让评审模型补上记录里没写的主题和构图
figo library analyze                        # 读一遍每张新图是怎么画的
```

海报对应 `figo library poster label` 和 `figo library poster analyze`。用 Docker
时在命令前加 `docker/figo-docker`。每张图要读哪些字段、图片尺寸和许可证要求，见
[docs/library-contributing.md](docs/library-contributing.md)；可以直接照抄的示例在
[examples/library-contribution/](examples/library-contribution/)。

---

## ✍️ 画一张图

在 pi 里：

```text
/figo-paper 2302.03004                                  # arXiv ID、PDF、LaTeX 项目或 idea.md
/figo-paper packs/paper/<project> --figure "Training"  # 同一篇论文的另一张图
/figo-paper packs/paper/<project>/figures/<figure>     # 继续一张中断的图
/figo-edit  packs/paper/<project>                      # 把蓝图重建为可编辑 SVG
/figo-edit  figure.png                                 # 一轮轮修改一张图片
/figo-poster 2302.03004                                 # 为论文做一张单页海报
```

其他命令都以 `/figo-` 开头；输入 `/figo-` 即可列出。会花钱或改动数据的命令
会先询问。每张图的结果在 `packs/paper/<project>/figures/<figure>/report.md`；
编辑在 `packs/edit/<name>/`，海报在 `packs/poster/<name>/`。见
[docs/edit.md](docs/edit.md) 和 [docs/poster.md](docs/poster.md)。

要在浏览器里走同样的流程，在检出目录里启动 `figo web`。它会打印一个带令牌的
本地 URL，在页面背后驱动 pi：*New figure* 可以开始一张图、一次编辑或一张海报，
看板展示每个阶段的图片并提出问题（点击候选即可挑选），右侧是每个包的候选、
会话、文件和报告。见 [docs/web.md](docs/web.md)。

---

## 🎯 适用场景

- **正在写的论文**：截稿前根据方法部分或一段想法画出方法图
- **已有的一张图**：改一个颜色、一个标签或一块区域，其余不用重画
- **想继续修改的图**：把图片重建为 SVG，在 draw.io 或矢量编辑器里打开
- **会议海报**：根据论文生成一页海报，外观学自真实的会议海报

---

## 📊 状态

| | |
|---|---|
| **可用** | `/figo-paper` 在 pi 和 `figo web` 中端到端可用：澄清问题 → 冻结的 spec → 图像模型候选和挑选 → 蓝图报告。`/figo-edit` 一轮轮修改图片，`/figo-edit <project>` 重建 SVG，运行五道门槛，导出 SVG、PDF、PNG 和 draw.io（[docs/edit.md](docs/edit.md)）。`/figo-poster` 从论文到通过硬门槛的单页 `poster.pdf`（[docs/poster.md](docs/poster.md)）。`figo web` 能列出、展示、开始和继续这三种任务 |
| **已实现，待真实运行确认** | 编译器按蓝图的方式放置节点名称；精选图标库及其 `place-icons` skill |

---

## 📚 文档

文档均为英文。

| 文档 | 内容 |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | 各部分如何配合 |
| [docs/design.md](docs/design.md) | 每一项设计决策及其理由 |
| [docs/extending.md](docs/extending.md) | 如何新增检查、工具、模型、字体、任务、后端、命令或 skill |
| [docs/figo-paper-flow.md](docs/figo-paper-flow.md) | `/figo-paper` 逐步说明 |
| [docs/edit.md](docs/edit.md) | `/figo-edit`：编辑图片并重建为 SVG |
| [docs/poster.md](docs/poster.md) | `/figo-poster`：为论文做海报 |
| [docs/web.md](docs/web.md) | 浏览器前端 `figo web` |
| [docs/pi.md](docs/pi.md) | pi 扩展：安装、命令、协议 |
| [docs/representation.md](docs/representation.md) | SVG 标注约定 |
| [docs/skills.md](docs/skills.md) | 产品内智能体读取的 skills |
| [docs/retrieval.md](docs/retrieval.md) | 范例检索 |
| [docs/library-contributing.md](docs/library-contributing.md) | 向库中添加自己的图和海报 |
| [docs/windows.md](docs/windows.md) | 在 Windows 上通过 WSL2 运行 Figo |
| [docs/fonts.md](docs/fonts.md) | 字体和公式 |
| [docs/drawio.md](docs/drawio.md) | draw.io 导出及其检查 |

---

## 🛠️ 开发

[![CI](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml/badge.svg)](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml)
![Checked with pyright](https://img.shields.io/badge/types-pyright-informational.svg)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

```bash
uv sync --frozen --all-extras && .venv/bin/playwright install chromium
npm ci --prefix pi && .venv/bin/pre-commit install
.venv/bin/poe check        # CI 运行的全部检查
```

`poe check` 运行 ruff、pyright、核心模块在不装可选依赖时的导入检查、离线的
单元测试和端到端测试（在真实浏览器中，不联网、不调用模型），以及 pi 扩展的
类型检查和测试。CI 还会构建两个 Docker 镜像并报告大小；只改文档的提交跳过
镜像构建，只在 Python 3.14 上测试。约定见
[CONTRIBUTING.md](CONTRIBUTING.md)；仓库结构和人与智能体共同遵守的原则见
[CLAUDE.md](CLAUDE.md)。

---

## 🗂️ 数据

范例库的图来自 [FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench)
（dev 划分）、[PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench)
（reference 划分），以及从会议论文中挑选的 `figo-ref`。整理后的库作为数据集发布在
Hugging Face 的 [`jzx116/figo-libraries`](https://huggingface.co/datasets/jzx116/figo-libraries)
和 ModelScope 的 [`jzx005/figo-libraries`](https://www.modelscope.cn/datasets/jzx005/figo-libraries)；
`figo library pull` 默认从 ModelScope 下载（`--hub huggingface` 读取 Hugging Face
副本），并按 SHA-256 锁定的清单校验每个文件。每张图的记录写明了它的许可证；请只在
该许可证允许的范围内复用。

---

## 📖 引用

如果你在研究中使用了 Figo，请按 [CITATION.cff](CITATION.cff) 引用。

---

## 📄 许可证

Figo 采用 [Apache License 2.0](LICENSE) 许可。第三方组件保留各自的许可证，
列在 [NOTICE](NOTICE) 中。

---

## 🙏 致谢

**贡献者**：[jzx05](https://github.com/jzx05)、[lllyz906](https://github.com/lllyz906)

- 整体组织参照 Harness VLA（RPent，Apache-2.0）。
- 若干机制、海报模板和海报任务的部分内容来自 ResearchStudio-Reel
  （[上游](https://github.com/microsoft/ResearchStudio)，MIT）。
- 感谢 [lllyz906](https://github.com/lllyz906) 在模型 API 测试上提供的帮助。
- 展示图是为 CoPDT 画的，该论文作者为 Ruiqi Xue、Ziqian Zhang、Lihe Li、
  Cong Guan、Lei Yuan 和 Yang Yu（NeurIPS 2025）。图由 Figo 绘制；方法属于原作者。
- 图标来自开源图标集；每个图标的来源和许可证记录在 `icons/index.json`。

---

<div align="center">
  <p>⭐ 如果 Figo 对你有用，欢迎在 GitHub 上点个 Star！</p>
</div>
