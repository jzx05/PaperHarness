# PaperHarness

<p align="center">
  <img src="docs/assets/overview.svg" alt="PaperHarness v1：从论文或 idea 到可编辑方法图的流程" width="100%">
</p>

**给自己用的论文方法图生成工具。** 输入一篇论文（arXiv 编号、LaTeX 工程或 PDF），或者一个讲清楚的 idea，coding agent 就在一个可观测、可判定的环境里画出可编辑的 SVG 方法图，再导出 PDF、PNG 和 PPTX。架构参照 [Harness VLA](https://arxiv.org/abs/2607.08448)（代码是 [RPent](https://github.com/RLinf/RPent)），并吸收了 [ResearchStudio-Reel](https://arxiv.org/abs/2607.04438) 的设计。

> **当前状态**
> - v1 按[路线图](docs/roadmap.md)开发。M0（打地基）和 M1（核心闭环）已完成：论文 PDF 或 idea 进来，经过冻结的图规格、gpt-image-2 快速版、带三条强制规则的绘图会话和 6 类硬门槛，交付可编辑的 SVG、PDF 和 PNG。
> - 下一步是 M2 dashboard。现在用命令行。

## 它怎么工作

1. **素材包**：论文按章节抽出文字，每页渲染成图片，只抽一次，之后冻结。可以附一张初步框架图（草图），也可以指定论文里的某张图当草图。
2. **图规格**：第一个 agent 会话读论文和草图，写出图规格：有哪些组件、什么关系、怎么分组、按什么方向阅读、宽高比，每项都标明出处。规格提交后就冻结。
3. **快速版**：gpt-image-2 按规格里的提示词画一张整图（有草图时以图改图），随结果交付，给第二个会话参考。
4. **绘图会话**：
   - agent 直接改 SVG，调用渲染、检查、版本对比、语义编辑等基础操作。
   - 三条规则由程序强制执行：每次改动后自动渲染和检查；门槛不过就打回，最多三次；规格和版本记录只读。
5. **硬门槛**：规格覆盖、版面、可读性、尺寸、素材、导出，6 类检查全部通过才算完成。agent 自己说"完成"不算数。打回三次仍不过，就交给你判定。
6. **交付**：SVG（唯一的源码）、矢量 PDF、PNG、快速版和一份报告。门槛通过或你采用之后，复制进论文工程。PPTX、修订和变体在后面的里程碑。

以后所有任务都在本地 dashboard 里发起和观看（M2）。风格有三个来源，优先级依次是：你这次给的参考图、你的喜好库、从真实论文图整理出的内置风格库。你只需要做选择，不需要写提示词。

## 设计要点

| 要点 | 含义 |
|---|---|
| 以环境判定为准 | 成败只看硬门槛；agent 调用 `finish` 只是它自己的声明 |
| 规格先行并冻结 | 先定"画什么"再动笔；门槛对照规格检查，agent 没法靠删掉难画的组件过关 |
| 源码就是产物 | SVG 带 `data-ph-*` 标注，浏览器精确测量每个元素；对象 ID 跨版本稳定，可以对比、可以回退 |
| 用成熟工具 | 渲染和测量用 Chromium（Playwright），PDF 用 PyMuPDF，LaTeX 用 pylatexenc，PPTX 用 python-pptx |
| 跨平台支持 | 主要在 Linux 上使用，只依赖 pip 能装的库和 Playwright 自带的 Chromium |

## 参照的两个项目

| 项目 | 借鉴的内容 |
|---|---|
| Harness VLA / RPent | 整体思路：agent 负责规划，固定的基础操作负责执行，冻结的模型也当作一个基础操作，成败由环境判定。实现上参照它的 planner 适配层和 dashboard |
| ResearchStudio-Reel | 素材包只抽一次；测量给出精确差值；只返回出问题的源码片段；风格组合；独立复核；防止来回改；交付门禁 |

详见[设计文档](docs/design.md) §3、§4。

## 现在能跑的

下面的命令在 Linux 上测试通过（推荐 Python 3.12 或 3.13）。

```bash
# 创建虚拟环境并安装依赖
python -m venv .venv && source .venv/bin/activate
pip install -e ".[test,render,pdf,claude,mcp]"

# 安装 Playwright 浏览器（Chromium，必需）
playwright install chromium

# 数学公式渲染（可选）：没有 TeX Live 时公式功能不可用，其余功能照常
sudo apt install texlive-xetex texlive-fonts-extra dvisvgm fonts-liberation
```

验证安装：

```bash
python -c "from paperharness.canvas.render import Renderer; print('render ok')"   # 渲染模块（需要 Playwright）
python -c "from paperharness.fonts.texrender import render_formula"             # 公式（需要 TeX Live）
pytest tests/unit_tests -q                                                     # 离线测试
```

常见问题：

- `no browser available`：运行 `playwright install chromium`。
- `xelatex not found`：装上面的 TeX Live 包；图中不含公式时可以先不管。
- 端口被占用（dashboard 默认 8765）：`paperharness dashboard --port 8766`。

渲染和测量默认用 Playwright 自带的 Chromium（最稳定、跨平台一致）；也可以用系统的 Chrome。要指定浏览器，就设置 `PAPERHARNESS_BROWSER` 环境变量，取值为 `chromium`、`chrome` 或浏览器可执行文件的路径。

**画一张方法图**：

```bash
paperharness new path/to/paper.pdf --copy-to path/to/paper/fig/method.pdf
paperharness new path/to/paper.pdf --sketch-figure "Fig. 2"     # 拿论文里的图当草图
paperharness new idea.md --sketch sketch.png --aspect 2.4        # idea 加一张手画草图
```

- 素材包建在仓库的 `packs/<日期>-<名字>/`（设置 `PAPERHARNESS_HOME` 可以换位置），结果看里面的 `report.md`。
- 快速版的接口和 key 写在仓库根目录的 `config.toml` 里（不进 git，格式见 design §16）；不要快速版就加 `--no-draft`。
- 想先审规格，加 `--stop-after-spec`，改好 `figure_spec.json` 后运行 `paperharness resume <素材包>`。
- 目标宽度默认 17.5 cm（双栏论文的通栏），用 `--width-cm` 改；字号按这个宽度换算，不低于 6 pt。

**离线演示**：不需要模型和网络。脚本化的 agent 先读 idea、写出并提交规格；再画一张有缺陷的图，`finish` 被门槛打回一次，改好后通过。

```bash
paperharness new examples/papers/tinyloop.md --no-draft \
  --planner scripted --script examples/scripts/figure_demo/script.json
```

第一版有 10 个 error：两条边的端点没接到节点上，两个节点重叠，一个标签超出了框，内容没占满画布，还缺了规格里的分组和反馈边。第二版全部改好，6 类门槛通过。

**其他命令**：

| 命令 | 作用 |
|---|---|
| `paperharness resume <素材包>` | 从停下的地方接着跑：写完规格停下的，或者中途被打断的 |
| `paperharness decide <素材包> accept\|reject --note "..."` | 对"待你判定"的图记下采用或不采用；采用后复制进论文工程 |
| `paperharness check <素材包>` | 手改 `figure.svg` 之后，用硬门槛重新判一次 |
| `paperharness mcp <素材包>` | 把绘图工具挂到交互式 Claude Code 上用（`claude mcp add paperharness -- <项目>/.venv/bin/paperharness mcp <素材包>`）；这种用法不执行三条规则 |
| `paperharness dashboard` | 打开 dashboard（`127.0.0.1:8765`）：发起任务、实时看运行、看结果、采用或导出、翻历史 |

启动一次运行之前，规格会话会先在终端里问清只有你知道的需求（图要强调什么、宽高比等）：回车取推荐，输入编号或自己的答案，`done` 收尾。按 Ctrl-C 会立刻结束，并打印可以直接粘贴的 `paperharness resume <素材包>`；`resume` 把已答的问题和答案交给新的规格会话，只问没答的。Ctrl-D 和输入 `done` 一样，表示问到这里为止。脚本、CI 这类没有终端的环境要显式加 `--no-ask`，否则报错退出。

## 目录

```text
paperharness/         核心：素材包、输入、生图、canvas 环境（解析、渲染、检查、diff）、工具层、agent 适配、版本记录、命令行
paperharness/figure/  方法图任务：规格、门槛、两个会话的工具和提示词、流水线、报告、绘图指南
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
| [CONTRIBUTING.md](CONTRIBUTING.md)、[AGENTS.md](AGENTS.md) | 开发约定 |

## 使用范围与致谢

- **使用范围**：仅供个人使用，不开源、不分发。
- **致谢**：
  - 整体组织方式参照 RPent（Apache-2.0）。
  - `reference/reel/` 下保留的 Reel 原版是 MIT 许可，版权声明见 `reference/reel/LICENSE`。
- **关于顶部的总览图**：它按本项目自己的 SVG 标注约定写成，用项目自己的配图检查验证过版面，没有 error。
