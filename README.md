# PaperHarness

<p align="center">
  <img src="docs/assets/overview.svg" alt="PaperHarness v1：从论文或 idea 到可编辑方法图的流程" width="100%">
</p>

**给自己用的论文方法图生成工具。** 输入一篇论文（arXiv 编号、LaTeX 工程或 PDF），或者一个讲清楚的 idea，coding agent 就在一个可观测、可判定的环境里画出可编辑的 SVG 方法图，再导出 PDF、PNG 和 PPTX。架构参照 [Harness VLA](https://arxiv.org/abs/2607.08448)（代码是 [RPent](https://github.com/RLinf/RPent)），并吸收了 [ResearchStudio-Reel](https://arxiv.org/abs/2607.04438) 的设计。

> **当前状态**
> - v1 在 `v1` 分支上按[路线图](docs/roadmap.md)开发。M0（打地基）已完成：删掉了消融档位；改为 Windows 原生、Edge 优先；修好了 Claude Code 走中转站的认证。下一步是 M1 核心闭环。
> - 方法图的规格冻结、硬门槛和素材包都还没实现，这是 M1 的内容。海报任务冻结。
> - 已用真实模型在示例论文上跑通一次完整会话：`claude_code` 经中转站连接，约 2 分钟画完，verdict 通过。

## 它怎么工作

1. **素材包**：从论文里抽取章节、方法描述、原图、图注和元数据。只抽一次，之后冻结共用。
2. **任务书和图规格**：
   - 把你的意图整理成任务书。
   - agent 写出图规格：有哪些组件、什么关系、怎么分组、按什么方向阅读，每项都标明出处。规格写完就冻结。
3. **绘图闭环**：
   - agent 直接改 SVG，调用渲染、检查、版本对比、语义编辑等基础操作。
   - 代码画不好的图标和插画，交给冻结的生图模型 gpt-image-2。
   - 三条规则由程序强制执行：每次改动后自动渲染和检查；门槛不过不许结束；规格和版本记录只读。
4. **硬门槛**：规格覆盖、版面、可读性、尺寸、素材、导出，6 类检查全部通过才算完成。agent 自己说"完成"不算数。
5. **交付**：
   - 产出 SVG（唯一的源码）、矢量 PDF、PNG，以及能在 PowerPoint 里直接改的 PPTX。
   - 之后可以写修改意见再修一轮，也可以生成几个变体并排挑选。

所有任务都在本地 dashboard 里发起和观看。风格有三个来源，优先级依次是：你这次给的参考图、你的喜好库、从真实论文图整理出的内置风格库。你只需要做选择，不需要写提示词。

## 设计要点

| 要点 | 含义 |
|---|---|
| 以环境判定为准 | 成败只看硬门槛；agent 调用 `finish` 只是它自己的声明 |
| 规格先行并冻结 | 先定"画什么"再动笔；门槛对照规格检查，agent 没法靠删掉难画的组件过关 |
| 源码就是产物 | SVG 带 `data-ph-*` 标注，浏览器精确测量每个元素；对象 ID 跨版本稳定，可以对比、可以回退 |
| 用成熟工具 | 渲染和测量用 Edge（Playwright），PDF 用 PyMuPDF，LaTeX 用 pylatexenc，PPTX 用 python-pptx |
| Windows 原生 | 只依赖 pip 能装的库和系统自带的 Edge |

## 参照的两个项目

| 项目 | 借鉴的内容 |
|---|---|
| Harness VLA / RPent | 整体思路：agent 负责规划，固定的基础操作负责执行，冻结的模型也当作一个基础操作，成败由环境判定。实现上参照它的 planner 适配层和 dashboard |
| ResearchStudio-Reel | 素材包只抽一次；测量给出精确差值；只返回出问题的源码片段；风格组合；独立复核；防止来回改；交付门禁 |

详见[设计文档](docs/design.md) §3、§4。

## 现在能跑的

下面的命令都在 Windows 11 上实测过（Python 3.13，Edge 157）。

```bash
# Git Bash；用 PowerShell 的话，激活命令换成 .venv\Scripts\Activate.ps1
uv venv --python 3.13 .venv && source .venv/Scripts/activate
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv pip install -e ".[test,render,claude,mcp]"
```

渲染和测量默认用系统自带的 Edge；没有 Edge 就用 Chrome；两者都没有时，用 Playwright 自带的 Chromium，需要先运行 `playwright install chromium`。要指定浏览器，就设置 `PAPERHARNESS_BROWSER`，取值为 `msedge`、`chrome`、`chromium` 或浏览器可执行文件的路径。每个版本都会记下实际所用浏览器的名称和版本号。

**离线演示**：不需要模型。脚本化的 agent 先画一张有缺陷的图，读到检查结果后改好，再结束。

```bash
paperharness run --task figure --workspace workspaces/tinyloop \
  --paper examples/papers/tinyloop.md \
  --planner scripted --script examples/scripts/figure_demo/script.json
```

第一版有 4 个 error：两条边的端点没接到节点上，两个节点重叠，一个标签超出了框。第二版全部改好，verdict 通过。每一版的渲染图、叠加图和检查报告都在 `workspaces/tinyloop/.paperharness/revisions/` 下。

**其他命令**：

| 命令 | 作用 |
|---|---|
| `paperharness check --workspace <ws>` | 渲染并检查当前源码 |
| `paperharness export --workspace <ws> --out figure.pdf` | 按画布尺寸打印一页 PDF |
| `paperharness mcp --workspace <ws>` | 把工具挂到交互式 Claude Code 上用（`claude mcp add paperharness -- <项目>/.venv/Scripts/paperharness mcp --workspace <ws>`） |

## 目录

```text
paperharness/    核心：agent 适配、工具层、canvas 环境（解析、渲染、检查、diff）、版本记录、命令行
tasks/figure/    方法图任务：规格、工具、语义编辑、提示词、SVG 约定
tasks/poster/    海报任务（冻结）
docs/            设计、架构、路线图、表示约定、agent 接入
examples/        虚构的示例论文和离线演示脚本
tests/           离线单元测试、浏览器端到端测试
reference/reel/  Reel 原版，只作参考，harness 不调用
research/        定位调整前的调研笔记，只作背景
```

## 文档

| 文档 | 内容 |
|---|---|
| [docs/design.md](docs/design.md) | 定位和全部设计决策 |
| [docs/architecture.md](docs/architecture.md) | 组件、数据流、素材包布局、现状和计划 |
| [docs/roadmap.md](docs/roadmap.md) | 里程碑 M0–M9 |
| [docs/representation.md](docs/representation.md) | SVG 标注约定 |
| [docs/agents.md](docs/agents.md) | agent 后端和认证 |
| [CONTRIBUTING.md](CONTRIBUTING.md)、[AGENTS.md](AGENTS.md) | 开发约定 |

## 使用范围与致谢

- **使用范围**：仅供个人使用，不开源、不分发。
- **致谢**：
  - 整体组织方式参照 RPent（Apache-2.0）。
  - `reference/reel/` 下保留的 Reel 原版是 MIT 许可，版权声明见 `reference/reel/LICENSE`。
- **关于顶部的总览图**：它按本项目自己的 SVG 标注约定写成，用项目自己的 15 项配图检查验证过，没有 error。
