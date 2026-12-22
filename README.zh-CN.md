# Figo

[English](README.md) · **简体中文**

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Platform: Linux | macOS | Windows](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

[![项目主页](https://img.shields.io/badge/website-figo--site-orange.svg)](https://jzx05.github.io/figo-site/)
[![Hugging Face 数据集](https://img.shields.io/badge/%F0%9F%A4%97%20dataset-figo--libraries-yellow.svg)](https://huggingface.co/datasets/jzx116/figo-libraries)
[![ModelScope 数据集](https://img.shields.io/badge/ModelScope-figo--libraries-624aff.svg)](https://www.modelscope.cn/datasets/jzx005/figo-libraries)
[![Docker 镜像](https://img.shields.io/badge/docker-ghcr.io%2Fjzx05%2Ffigo-2496ed.svg?logo=docker&logoColor=white)](#2-用-docker)
[![Discussions](https://img.shields.io/badge/discussions-ask%20a%20question-brightgreen.svg)](https://github.com/jzx05/PaperHarness/discussions)

[项目主页](https://jzx05.github.io/figo-site/)

***No ego. Be real.*** *我们希望画图对每个人来说都**便宜、简单**，是不必害怕、不必焦虑的一件事。欢迎大家改进和打磨。*

**Figo 把一篇论文变成一张可以编辑的方法图。** 给它一个 arXiv ID、一个
LaTeX 项目、一份 PDF，或一段写清楚的想法。它先写出一份冻结的图规格
（spec），让图像模型画出几张完整的候选图，由你从中挑出**蓝图**
（blueprint）。之后，编码智能体可以在一个每一步都会测量和检查的环境里，
把蓝图重建成可编辑的 SVG。

<p align="center">
  <img src="docs/assets/showcase/c3.jpg" alt="Figo 为 CoPDT 画的方法图：上方是约束优先的 prompt 编码器，下方是 return-to-go 生成和 Decision Transformer 策略" width="100%">
</p>
<p align="center"><sub>Figo 为 <a href="https://neurips.cc/virtual/2025/loc/san-diego/poster/118870"><i>Adaptable Safe Policy Learning from Multi-task Data with Constraint Prioritized Decision Transformer</i></a>（CoPDT；Xue 等，NeurIPS 2025）画的蓝图，由 <code>gemini-3-pro-image</code> 根据论文的方法部分绘制。</sub></p>

| 支持者 | 致谢 |
| --- | --- |
| <img src="docs/assets/rayin.png" width="140" alt="RayinAPI"> [RayinAPI](https://code1.rayinai.com/register?aff=GEVMSBFMK2AH) | 感谢对 Figo 的支持！ |
| <img src="docs/assets/lllyz906.png" width="48" alt="lllyz906"> [lllyz906](https://github.com/lllyz906) | 感谢对 Figo 的支持！ |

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

同一次运行在浏览器前端 `figo web` 里的样子：各阶段依次推进，候选陆续出现，
在看板上完成挑选。随后 *New figure* 在 Figure、Edit、Poster 三种任务间切换，
看板上依次展示一个完成的海报包和一个编辑包的各个版本。

<p align="center">
  <img src="docs/assets/showcase/replay.gif" alt="figo web 回放 CoPDT 运行：各阶段、三张候选和挑选；随后 New figure 表单在 Figure、Edit、Poster 间切换，展示一个海报包和一个编辑包的版本" width="100%">
</p>
<p align="center"><sub>这是回放，不是实时录屏：页面重放这次运行真实的阶段、耗时和候选；挑选是为本 README 做的那一次；海报包和编辑包取自一张真实海报和一次真实编辑（<code>examples/scripts/readme_replay/</code>）。</sub></p>

## 工作原理

<p align="center">
  <img src="docs/assets/overview.svg" alt="Figo 的工作方式：/figo-paper 从论文到项目、冻结的 spec、图像模型候选、OCR 筛查和你挑的蓝图；/figo-edit 一轮轮修改图片，并把它描摹、测量、编译、精修为可编辑 SVG，经过硬门槛后导出 SVG、PDF、PNG 和 draw.io；/figo-poster 从论文到冻结的海报 spec、从真实海报学到的外观、你挑的模板和填好的卡片，经过硬门槛后得到单页 poster.pdf；figo web 在浏览器工作台里运行这三者" width="100%">
</p>

1. **`/figo-paper`** 把论文读一遍存成一个**项目**，然后由智能体写出
   **图规格**：组件、关系、分组、阅读方向和宽高比，每一项都能追溯到论文。
   提交后 spec 即被冻结。
2. **先出蓝图。** 图像模型根据 spec 画出**候选**，并参考其他论文的范例图。
   OCR 对照 spec 检查它们的标签，你从中挑一张作为**蓝图**。
3. **`/figo-edit`** 一轮轮修改已有图片：智能体规划要改的区域，图像模型只重绘
   这些区域，再由规则检查和评审模型决定是否保留结果。它也能把蓝图逐个组件地
   重建为 **SVG**，用真实浏览器里的工具渲染、测量、比对和做语义编辑，经过
   硬门槛后导出 SVG、PDF、PNG 和 draw.io。
4. **`/figo-poster`** 为论文做海报：冻结的海报 spec、从真实海报学到的外观、
   你挑的模板，再由填充智能体写卡片、浏览器实时测量，经过硬门槛后输出单页
   `poster.pdf`。
5. **`figo web`** 是这三者共用的浏览器工作台：左侧是所有论文、编辑和海报包，
   每个阶段在时间线上配有图片，最新的一张作为大图，图片类问题直接在看板上
   回答，右侧是所选包的候选、会话、文件和报告。

原则：

- **环境裁判，智能体只是声称。** 决定成功的是最终产物上的硬门槛（spec
  覆盖、布局、尺寸、素材、导出），而不是智能体说“完成了”。
- **spec 先行并被冻结**，智能体不能靠删掉难画的组件来通过检查。
- **只用成熟工具：** Playwright、PyMuPDF、pylatexenc。

[ARCHITECTURE.md](ARCHITECTURE.md) 说明各部分如何配合；
[docs/design.md](docs/design.md) 记录每一项设计决策。

## 快速开始

第一次使用？[docs/getting-started.md](docs/getting-started.md)（英文）按步骤讲解在
Linux 和 Windows 上从克隆代码到画出第一张图，以及如何用 pi、DSH、Codex 或
WorkBuddy 作为 agent。Figo 支持 Linux、macOS（见 [docs/macos.md](docs/macos.md)）和
Windows（原生或 WSL2，见 [docs/windows.md](docs/windows.md)）。

只需要准备两样东西：

- **一个图像模型的密钥**：`/figo-paper` 用它画蓝图。Gemini 的密钥（或中转站的密钥），
  写进 `config.toml`。
- **一个 agent**：默认是 pi。已有的订阅（ChatGPT 会员、GitHub Copilot 等）可以在
  pi 里用 `/login` 登录使用，也可以用 API 密钥。也可以改用 Codex、DSH 或 WorkBuddy
  来跑（`--agent codex`，见 [docs/agents.md](docs/agents.md)）。

没有图像模型密钥？只用 agent 也能把图片转成可编辑 SVG（`/figo-edit`）和做海报
（`/figo-poster`），见
[用订阅代替 API 密钥](docs/getting-started.md#using-a-subscription-instead-of-api-keys)。

### 1. 不用 Docker

uv（[安装方法](https://docs.astral.sh/uv/)）会自动准备 Python 3.12 以上版本；pi 需要 Node。

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
uv sync --frozen --all-extras
.venv/bin/playwright install chromium       # 负责渲染和测量的浏览器
cp figo/config.example.toml config.toml     # 然后填入 api_key
.venv/bin/figo doctor                       # 检查所有前置条件并给出修复方法
.venv/bin/figo library pull                 # 范例库、海报库和 devset，约 1.2 GB
```

`config.toml` 起步只需要这几行，其余可选项在模板里有说明：

```toml
[[image.models]]
model = "gemini-3-pro-image"        # Nano Banana Pro，推荐的图像模型
api_key = "你的密钥"
# base_url = "https://中转站地址/v1beta"   # 只有用中转站时才需要
```

大陆用户无法直接访问 Google 的 API，可以用中转站
（[在这里注册](https://omniakey.com/zh/register?aff=RruWpOdr)，作者的推荐链接），
并填上它的 `base_url`。

然后安装 pi、注册扩展，并给 pi 配一个对话模型：

```bash
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0
pi install ./pi
pi                                          # 先 /login 登录，再输入：/figo-paper 2302.03004
```

想在 DeepSeek Harness（DSH）里使用同一套命令，安装 `dsh/` 里的插件包并启动
`dsh web`（见 [dsh/README.md](dsh/README.md)）：

```bash
./dsh/install.sh       # dsh plugin --profile web add ./dsh
dsh web
```

可选：

- **公式**：SVG 中的公式需要 TeX，没有时按纯文本写出。Linux：`sudo apt install
  texlive-xetex dvisvgm fonts-liberation tex-gyre fonts-texgyre fonts-texgyre-math`；
  macOS：`brew install --cask mactex-no-gui font-liberation`；再运行
  `docker/formula-fonts.sh ~/texmf` 安装另外三套公式字体。
- 如果 `figo library pull` 被限流，设置 `MODELSCOPE_API_TOKEN`（或配合
  `--hub huggingface` 设置 `HF_TOKEN`）。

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
cp figo/config.example.toml config.toml                     # 填入 api_key
mkdir -p ~/.pi/agent && cp -n pi/models.example.json ~/.pi/agent/models.json   # 对话模型的密钥；或跳过，在 pi 里 /login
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

每个人都可以自行扩充或自建参考库，管线已包含在 [figo/library/](figo/library/) 中。由于人力有限，我们从约 2,500 张顶会论文图中选出了 648 张参考图；参考图的质量可以在一定程度上改善生图效果。

## 画一张图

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

## 状态

| | |
|---|---|
| **可用** | `/figo-paper` 在 pi 和 `figo web` 中端到端可用：澄清问题 → 冻结的 spec → 图像模型候选和挑选 → 蓝图报告。`/figo-edit` 一轮轮修改图片，`/figo-edit <project>` 重建 SVG，运行五道门槛，导出 SVG、PDF、PNG 和 draw.io（[docs/edit.md](docs/edit.md)）。`/figo-poster` 从论文到通过硬门槛的单页 `poster.pdf`（[docs/poster.md](docs/poster.md)）。`figo web` 能列出、展示、开始和继续这三种任务 |
| **已实现，待真实运行确认** | 编译器按蓝图的方式放置节点名称；精选图标库及其 `place-icons` skill |
| **平台** | Linux、macOS 和 Windows：原生运行（见 [docs/windows.md](docs/windows.md)）或 WSL2。发布流程会构建 Windows 安装包（`Figo-Setup-<version>.exe`）和便携 zip |
| **Agent 后端** | 默认 pi，也可通过 MCP 桥接外部 CLI：Codex、DSH、WorkBuddy（`--agent codex|dsh|workbuddy`，或 `config.toml` 的 `[agent] backend`；[docs/agents.md](docs/agents.md)） |
| **DSH** | [dsh/](dsh/README.md) 中的 DSH 插件包在 DSH web 中提供 `/figo-paper`、`/figo-edit`、`/figo-poster`、figo 其他命令和 `figo_command` 工具，支持 Linux、macOS 和 Windows |
| **Docker** | `Dockerfile` 构建 `blueprint` 和 `full` 镜像；`docker/figo-docker` 在检出目录里运行 figo；发布流程推送到 `ghcr.io` |

## PaperBanana-Bench

基线为作者报告；样本和运行设置不同，只能比较量级。由于资金限制，非常抱歉 Figo 目前只测试了 292 张中的前 30 张，后续会尽力补齐。Figo 两行使用 `gemini-nano-banana-3`，评审为 Gemini 3.1 Pro。**VLM 评审分数仅供参考，实际效果还需看自己的偏好。** **仅靠 VLM 评审本身是一个悖论：VLM 似乎更偏好更 AI 风格的图片。**

| 来源 | 方法 | 评审 | Faithfulness | Conciseness | Readability | Aesthetics | Overall |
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

## 文档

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
| [docs/getting-started.md](docs/getting-started.md) | 新手上手：在 Linux 或 Windows 上从克隆代码到第一张图，使用 pi、DSH、Codex 或 WorkBuddy |
| [docs/macos.md](docs/macos.md) | 在 macOS 上运行 Figo |
| [docs/windows.md](docs/windows.md) | 在 Windows 上运行 Figo（原生或 WSL2） |
| [docs/fonts.md](docs/fonts.md) | 字体和公式 |
| [docs/drawio.md](docs/drawio.md) | draw.io 导出及其检查 |

## 开发

[![CI](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml/badge.svg)](https://github.com/jzx05/PaperHarness/actions/workflows/ci.yml)
![Checked with pyright](https://img.shields.io/badge/types-pyright-informational.svg)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
![CLI tests: 25 passed](https://img.shields.io/badge/CLI%20tests-25%20passed-brightgreen.svg)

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

## 数据

范例库的图来自 [FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench)
（dev 划分）、[PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench)
（reference 划分），以及从会议论文中挑选的 `figo-ref`。整理后的库作为数据集发布在
Hugging Face 的 [`jzx116/figo-libraries`](https://huggingface.co/datasets/jzx116/figo-libraries)
和 ModelScope 的 [`jzx005/figo-libraries`](https://www.modelscope.cn/datasets/jzx005/figo-libraries)；
`figo library pull` 默认从 ModelScope 下载（`--hub huggingface` 读取 Hugging Face
副本），并按 SHA-256 锁定的清单校验每个文件。每张图的记录写明了它的许可证；请只在
该许可证允许的范围内复用。

## 引用

如果你在研究中使用了 Figo，请按 [CITATION.cff](CITATION.cff) 引用。

## 贡献者

- [jzx05](https://github.com/jzx05)
- [lllyz906](https://github.com/lllyz906)

## 许可证与致谢

Figo 采用 [Apache License 2.0](LICENSE) 许可。第三方组件保留各自的许可证，
列在 [NOTICE](NOTICE) 中。

- 整体组织参照 Harness VLA（RPent，Apache-2.0）。
- 若干机制、海报模板和海报任务的部分内容来自 ResearchStudio-Reel
  （[上游](https://github.com/microsoft/ResearchStudio)，MIT）。
- 十分感谢 [lllyz906](https://github.com/lllyz906) 在模型 API 测试上提供的帮助与支持，也感谢 [RayinAPI](https://code1.rayinai.com/register?aff=GEVMSBFMK2AH) 的支持。
- 展示图是为 CoPDT 画的，该论文作者为 Ruiqi Xue、Ziqian Zhang、Lihe Li、
  Cong Guan、Lei Yuan 和 Yang Yu（NeurIPS 2025）。图由 Figo 绘制；方法属于原作者。
- 图标来自开源图标集；每个图标的来源和许可证记录在 `icons/index.json`。
