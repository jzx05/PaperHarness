# Figo

<p align="center">
  <img src="docs/assets/overview.svg" alt="Figo v1：从论文或 idea 到可编辑方法图的流程" width="100%">
</p>

**给自己用的论文方法图生成工具。** 输入一篇论文（arXiv 编号、LaTeX 工程或 PDF），或者一个讲清楚的 idea：生图模型先画出几张整图候选，你挑一张作为蓝本；coding agent 再在一个可观测、可判定的环境里把蓝本逐个组件还原成可编辑的 SVG，导出 PDF、PNG 和 PPTX。架构参照 [Harness VLA](https://arxiv.org/abs/2607.08448)（代码是 [RPent](https://github.com/RLinf/RPent)），并吸收了 [ResearchStudio-Reel](https://arxiv.org/abs/2607.04438) 的设计。

> **当前状态**
> - v1 按[路线图](docs/roadmap.md)开发。M0（打地基）和 M1（核心闭环）已完成：论文 PDF 或 idea 进来，经过冻结的图规格、gpt-image-2 快速版（M3.5 起改为蓝本）、带三条强制规则的绘图会话和 6 类硬门槛，交付可编辑的 SVG、PDF 和 PNG。
> - M2（dashboard，2026-11-20 已删除，改用 pi）、M2.1（终端澄清，现在在 pi 里）已完成，M3（LaTeX 输入）部分完成。M3.5（蓝本复刻，2026-11-16 定）进行中：生图从"快速版"升为版式蓝本。

## 它怎么工作

1. **素材包**：论文按章节抽出文字，每页渲染成图片，只抽一次，之后冻结。可以附一张初步框架图（草图），也可以指定论文里的某张图当草图。
2. **图规格**：第一个 agent 会话读论文和草图，写出图规格：有哪些组件、什么关系、怎么分组、按什么方向阅读、宽高比，每项都标明出处。规格提交后就冻结。
3. **候选和蓝本**：配置的每个生图模型（gpt-image 或 Gemini）按规格里每个版式方向的提示词各画一张，发出去的完整提示词存成 `.txt`。OCR 把每张图的文字和规格比对，标出写错和漏掉的标签。你挑一张，或者写意见让它以图改图，选定的就是蓝本。
4. **还原会话**：
   - agent 先把蓝本解析成 `layout.json`（节点、边、分组、插画的位置），提交后冻结；代码从像素里测出颜色、线宽、圆角、字号，编译出初版 SVG。
   - agent 再精修 SVG，调用渲染、检查、版本对比、语义编辑等基础操作；每次改动后都能看到"蓝本 | 渲染"的并排图。
   - 三条规则由程序强制执行：每次改动后自动渲染和检查；门槛不过就打回，最多三次；规格、蓝本、layout 和版本记录只读。
5. **硬门槛**：规格覆盖、版面（含边穿节点、边穿文字等交叉检查）、尺寸、素材、导出，5 类检查全部通过才算完成。agent 自己说"完成"不算数。打回三次仍不过，就交给你判定。
6. **交付**：SVG（唯一的源码）、矢量 PDF、PNG、蓝本和全部候选、一份报告。门槛通过或你采用之后，复制进论文工程。PPTX、修订和变体在后面的里程碑。

所有任务都在 pi 里用 `/figo-paper` 发起和观看（[docs/pi.md](docs/pi.md)）。风格有三个来源，优先级依次是：你这次给的参考图、你的喜好库、从真实论文图整理出的内置风格库。你只需要做选择，不需要写提示词。

## 设计要点

| 要点 | 含义 |
|---|---|
| 以环境判定为准 | 成败只看硬门槛；agent 调用 `finish` 只是它自己的声明 |
| 规格先行并冻结 | 先定"画什么"再动笔；门槛对照规格检查，agent 没法靠删掉难画的组件过关 |
| 源码就是产物 | SVG 带 `ph-*` 标注，浏览器精确测量每个元素；对象 ID 跨版本稳定，可以对比、可以回退 |
| 用成熟工具 | 渲染和测量用 Chromium（Playwright），PDF 用 PyMuPDF，LaTeX 用 pylatexenc，PPTX 用 python-pptx |
| 跨平台支持 | 主要在 Linux 上使用，只依赖 pip 能装的库和 Playwright 自带的 Chromium |

## 参照的两个项目

| 项目 | 借鉴的内容 |
|---|---|
| Harness VLA / RPent | 整体思路：agent 负责规划，固定的基础操作负责执行，冻结的模型也当作一个基础操作，成败由环境判定。实现上参照它的 planner 适配层 |
| ResearchStudio-Reel | 素材包只抽一次；测量给出精确差值；只返回出问题的源码片段；风格组合；独立复核；防止来回改；交付门禁 |

详见[设计文档](docs/design.md) §3、§4。

## 现在能跑的

下面的命令在 Linux 上测试通过（推荐 Python 3.12 或 3.13）。

```bash
# 创建虚拟环境并安装依赖
python -m venv .venv && source .venv/bin/activate
pip install -e ".[test,render,pdf,latex]"

# 安装 Playwright 浏览器（Chromium，必需）
playwright install chromium

# 数学公式渲染（可选）：没有 TeX Live 时公式功能不可用，其余功能照常
sudo apt install texlive-xetex texlive-fonts-extra dvisvgm fonts-liberation
```

填好配置，再逐项自检（缺什么会给出修复命令）：

```bash
cp config.example.toml config.toml   # 填自己的 key；git 不收这个文件
figo doctor
```

真实运行只能在 pi 里：装好 [pi](https://pi.dev) 后运行 `pi install ./pi`，然后在 pi 里输入 `/figo-paper <论文>`（见 [docs/pi.md](docs/pi.md)）。

验证安装：

```bash
python -c "from figo.canvas.render import Renderer; print('render ok')"   # 渲染模块（需要 Playwright）
python -c "from figo.fonts.texrender import render_formula"             # 公式（需要 TeX Live）
pytest tests/unit_tests -q                                                     # 离线测试
```

常见问题：

- `no browser available`：运行 `playwright install chromium`。
- `xelatex not found`：装上面的 TeX Live 包；图中不含公式时可以先不管。

渲染和测量默认用 Playwright 自带的 Chromium（最稳定、跨平台一致）；也可以用系统的 Chrome。要指定浏览器，就设置 `FIGO_BROWSER` 环境变量，取值为 `chromium`、`chrome` 或浏览器可执行文件的路径。

**画一张方法图**（在 pi 里输入 `/figo-paper <参数>`，参数同 `figo new`；在普通终端里直接跑 `figo new` 会被拒绝，只有 `--planner scripted` 的离线回放可以）：

```bash
figo new path/to/paper.pdf --copy-to path/to/paper/fig/method.pdf
figo new path/to/paper.pdf --sketch-figure "Fig. 2"     # 拿论文里的图当草图
figo new idea.md --sketch sketch.png --aspect 2.4        # idea 加一张手画草图
figo new path/to/latex-project/                          # LaTeX 工程：文件夹、.zip、.tar.gz 或 .tex
```

- **LaTeX 工程比 PDF 准**：数学是原始 LaTeX，图注是作者写的，每张图是它自己的文件（`extracted/figures/`），agent 看到的是原图而不是页面截图。要装 `latex` 这个 extra。LaTeX 工程没有 PDF，所以不能用 `--mask` 和 `--sketch-figure`。
- **arXiv 编号**也能直接给（`figo new 2605.11987`），会下载 PDF 和源码；这一块暂缓，经本地代理时连接可能被掐断，重试几次仍失败就报错。那时自己下载源码包，把 `.tar.gz` 或解压后的文件夹交给上面的命令。下载缓存在 `cache/`。

- 素材包建在仓库的 `packs/<日期>-<名字>/`（设置 `FIGO_HOME` 可以换位置），结果看里面的 `report.md`。
- 生图模型的接口和 key 写在仓库根目录的 `config.toml` 里（不进 git，格式见 design §16），没配置就不能跑。要装 `blueprint` 这个 extra（RapidOCR、Pillow、NumPy）。
- 想先审规格，加 `--stop-after-spec`，改好 `figure_spec.json` 后运行 `figo resume <素材包>`。
- 目标宽度默认 17.5 cm（双栏论文的通栏），用 `--width-cm` 改；字号不设下限，照蓝本还原。

**离线演示**：不需要模型和网络，演示蓝本（`examples/scripts/figure_demo/blueprint.png`）代替生图模型。脚本化的 agent 先读 idea、写出并提交规格；候选经 OCR 初筛后被选为蓝本；agent 写 `layout.json` 并提交，编译出的初版 SVG 直接过门槛；然后脚本故意写一张有缺陷的图，`finish` 被门槛打回一次，改好后通过。

```bash
python examples/scripts/figure_demo/offline_demo.py
```

有缺陷的那一版有 11 个 error：两条边的端点没接到节点上，两个节点重叠，一个标签超出了框，还缺了规格里的分组和反馈边等。最后一版全部改好，5 类门槛通过。

**其他命令**都在 pi 里，以 `/figo-` 开头，输入 `/figo-` 就能列出（详见 [docs/pi.md](docs/pi.md)）：

| 命令 | 作用 |
|---|---|
| `/figo-paper <素材包>` | 从停下的地方接着跑：写完规格停下的，或者中途被打断的 |
| `/figo-pack check\|decide\|favorite` | 一个素材包：手改 `figure.svg` 后用门槛重判；对"待你判定"的图采用或不采用；收藏 |
| `/figo-icons search\|build\|curate` | 图标：检索精选库（带拼图）、建全库、生成精选库 |
| `/figo-memory list\|learn\|verify\|prune` | 执行记忆：修复、版式、论文三层，通过的运行自动合并（[docs/memory.md](docs/memory.md)） |
| `/figo-batch run\|report\|judge\|stop`、`/figo-eval` | 评测：批量跑 PaperBanana-Bench、汇总、裁判打分 |
| `/figo-library`、`/figo-doctor` | 范例库；检查环境 |

花钱、耗时或改数据的命令会先弹框确认。聊天里也可以直接让 pi 做（它通过 `figo_command` 工具调用同一套命令）。终端里的 `figo` 命令行照常可用，开发和调试时用。

启动一次运行之前，规格会话会先问清只有你知道的需求（图要强调什么、宽高比等），在 pi 的对话框里回答：选推荐答案、选其他选项或自己打字。`--no-ask` 一律取推荐答案，报告里注明未参与澄清；`--planner scripted` 的离线回放不问任何人。停止一次运行用 pi 的 `/figo-stop`，之后 `/figo-paper packs/<素材包>` 接着跑。

## 给协作者

仓库是私有的，代码之外这些也一起提交了，拉下来就能用：开发集论文（`devset/`）、范例库（`library/`）、执行记忆（`memory/`）、评测结果（`evaluations/`）、几个真实运行的素材包（`packs/` 里 `.gitignore` 列出的 7 个），以及锁定版本的依赖（`uv.lock`、`docker/pi/` 里 pi 的锁文件）。**密钥不在仓库里**：`config.toml` 和 pi 的 `models.json` 要自己填。

**用 Docker（版本和作者的机器一致）**：Python 3.14、uv 0.13.0、Node 24、pi 1.5.2、TeX Live 2022、`uv.lock` 里的 Python 包。

```bash
docker build -t figo .                     # 约 4.5 GB；在代理后面就加 --network host --build-arg HTTPS_PROXY=http://<代理>
cp config.example.toml config.toml                       # 填自己的生图模型和裁判的 key
cp pi/models.example.json ~/figo-pi-models.json           # 填 pi 用的模型 key
docker run -it --rm -v "$PWD":/work \
  -v ~/figo-pi-models.json:/root/.pi/agent/models.json figo
# 容器里：
figo doctor                                  # 逐项自检
pytest tests/unit_tests -q                   # 离线测试
pi                                           # 进 pi，输入 /figo-paper <论文>
```

仓库挂载在容器的 `/work`，figo 以可编辑模式装在那里，在宿主机上改代码立即生效。镜像只装代码和环境，数据都来自挂载的仓库，所以一定要带 `-v "$PWD":/work`。

**不用 Docker**：按上面"现在能跑的"装，Python 依赖用 `uv sync --all-extras` 按 `uv.lock` 装成一样的版本；pi 固定 1.5.2（`figo doctor` 会检查）。

开发约定见 [CONTRIBUTING.md](CONTRIBUTING.md) 和 [CLAUDE.md](CLAUDE.md)；`devset/` 原来在 `/data/paperharness/devset`，那里现在是指回仓库的软链接，旧素材包里记的路径照样能用。

## 目录

```text
figo/         核心：素材包、输入、生图、canvas 环境（解析、渲染、检查、diff）、工具层、agent 适配、版本记录、命令行
figo/figure/  方法图任务：规格、门槛、两个会话的工具和提示词、流水线、报告、绘图指南
docs/                 设计、架构、路线图、表示约定、agent 接入
examples/             虚构的示例 idea 和离线演示脚本
tests/                离线单元测试、端到端测试（都用浏览器，都不联网）
reference/reel/       Reel 原版，只作参考，harness 不调用
research/             定位调整前的调研笔记，只作背景
```

## 文档

| 文档 | 内容 |
|---|---|
| [docs/design.md](docs/design.md) | 定位和全部设计决策 |
| [docs/architecture.md](docs/architecture.md) | 组件、数据流、素材包布局、现状和计划 |
| [docs/roadmap.md](docs/roadmap.md) | 里程碑 M0–M8 |
| [docs/representation.md](docs/representation.md) | SVG 标注约定 |
| [docs/agents.md](docs/agents.md) | agent 后端和认证 |
| [docs/memory.md](docs/memory.md) | 执行记忆：修复配方的记录、生命周期和用法 |
| [CONTRIBUTING.md](CONTRIBUTING.md)、[AGENTS.md](AGENTS.md) | 开发约定 |

## 使用范围与致谢

- **使用范围**：仅供个人使用，不开源、不分发。
- **致谢**：
  - 整体组织方式参照 RPent（Apache-2.0）。
  - `reference/reel/` 下保留的 Reel 原版是 MIT 许可，版权声明见 `reference/reel/LICENSE`。
- **关于顶部的总览图**：它按本项目自己的 SVG 标注约定写成，用项目自己的配图检查验证过版面，没有 error。
