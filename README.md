# PaperHarness

PaperHarness 是一个面向科研视觉创作的领域 harness。底座是 Claude Code、Codex 等现成 coding agent，agent 直接编写、渲染、检查、修改论文配图和学术海报的源代码，harness 负责其余部分：

- **代码即真源**：产物是带语义标注的 SVG（配图）或 HTML（海报）。人可以用任意编辑器修改，也可以把配图复用进海报。
- **可观察、可检查的闭环**：每次提交都记为一个 revision，包含源码快照、渲染图、对象场景（ID、角色、框、关系）和确定性检查报告，agent 据此决定下一步。
- **环境判定与 agent 自报分开**：`finish` 只是 agent 的声明；成功与否以环境对最终产物的检查结果（verdict）为准。
- **两类任务共用一套环境**：配图生成（论文 → 方法图）和论文转海报共用工作区、场景模型、检查和 diff；配图可以连同来源记录一起导入海报。

架构参考 [RPent](https://github.com/RLinf/RPent)（[Harness VLA](https://arxiv.org/abs/2607.08448)）的组织方式：现成 agent、领域操作、环境状态、执行反馈组成闭环。

## 架构

```text
论文 / 绘图需求
            │
            ▼
┌───────────────────────────┐   Claude Agent SDK（进程内 MCP server）
│ Planner adapter           │◀─▶ Codex SDK / DeepSeek Harness（本地 HTTP MCP）
│ claude_code│codex│dsh│... │   scripted：回放工具调用；第三方可用 entry point 注册
└─────────────┬─────────────┘
              │ list_tools / execute_tool（严格参数校验）
              ▼
┌────────────────────────────────────────────────────┐
│ Toolkit（CanvasToolkit → FigureToolkit/PosterToolkit）│
│ render · restore_revision · view_revision          │
│ inspect_objects · diff_revisions · paper_* · finish│
│ [ops] set_text · set_attributes · move_objects ... │
└─────────────┬──────────────────────────────────────┘
              │ 改动源码的工具调用之后：capture()
              ▼
┌────────────────────────────────────────────────────┐
│ Canvas 环境                                         │
│ Workspace：figure.svg / poster.html、assets、paper  │
│ 解析 → Scene（对象、关系、文字、框）                  │
│ 渲染：Playwright 浏览器（精确测量）│null（离线测试） │
│ 确定性检查 → report；diff；ID 叠加图                  │
│ RevisionHistory：.paperharness/revisions/rNNN/      │
└────────────────────────────────────────────────────┘
```

## 与 RPent 的对应

| RPent | PaperHarness |
| --- | --- |
| `robots/<robot>/` 环境插件 | `tasks/<task>/` 任务插件：`figure`、`poster` |
| `RobotSpec` + `get_toolkit` | `TaskSpec` + `get_toolkit` |
| 动作工具执行后自动采集环境状态 | 改动源码的工具执行后自动记录 revision（渲染、测量、检查） |
| `EnvState`（单次会话） | `Workspace` + `RevisionHistory`（跨会话持久） |
| `solved()` 以环境为准 | `verdict()` 以确定性检查为准 |
| VLA 和运动原语 | 直接写代码（agent 原生文件工具），或基于 ID 的语义操作（`ops` profile） |
| planner：`claude_code`、`codex`、`api`、`flash` | planner：`claude_code`、`codex`、`dsh`（DeepSeek Harness）、`scripted`；注册表加 entry point，任何 agent 都可以接入 |
| memory（inbox → 合并发布） | memory（可选，默认关闭） |
| Dashboard | 尚无；`paperharness mcp` 可把工具挂到任意 MCP 客户端上使用 |

## 目录

```text
paperharness/
  planner/     Claude / Codex / scripted adapter；MCP 桥（stdio、HTTP）
  tools/       @tool 声明、Toolkit 调度与观测、harness profile、文件工具
  canvas/      workspace、scene、SVG/HTML 解析、渲染器、检查、diff、叠加图、CanvasToolkit
  session/     revision 历史；session runner（运行记录）
  tasks/       任务契约与注册表
  sources/     论文加载（Markdown、LaTeX、TXT、PDF 文本）与论文工具
  memory/      可选的跨会话记忆（只读语料 + 写入 inbox）
  evaluation/  运行记录 result.json
  prompt/      Python 定义的 prompt 树与共享段落
  cli/         paperharness 命令
tasks/
  figure/      方法图/框架图：spec、toolkit、ops、prompts、guides、templates
  poster/      学术海报：spec、toolkit（含 import_figure）、prompts、guides、templates
examples/      示例论文（虚构）与 scripted 演示
tests/         unit_tests（离线）、e2e_tests（需浏览器）
docs/          设计决策、架构、表示约定、profile、实验、路线图
skills/        从 ResearchStudio-Reel 拷来的 skill（paper2assets、paper2poster）
research/      调研笔记快照：相关工作、近邻系统、评测基准、Harness VLA
```

## 快速开始

```bash
cd PaperHarness
uv venv --python 3.12 .venv && source .venv/bin/activate
# 核心、测试、渲染、Claude SDK、MCP（清华源）
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple \
  uv pip install -e ".[test,render,claude,mcp]"
# Codex SDK 目前清华源没有同步，从 PyPI 安装
uv pip install --default-index https://pypi.org/simple "openai-codex>=0.160" "uvicorn>=0.27" httpx
# PDF 论文输入（可选）
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv pip install -e ".[pdf]"
```

Playwright 渲染会优先用自带的 Chromium，找不到时退回系统 Chrome（`channel="chrome"`）；也可以设置 `PAPERHARNESS_BROWSER=/path/to/chrome`，或者运行 `playwright install chromium`。没有浏览器时，`--renderer auto` 退回 null 渲染器：不出图，几何为估算值。

### 离线演示

不需要模型。scripted planner 依次执行：先画一张有缺陷的图，读取检查结果，再修正并完成。

```bash
paperharness run --task figure --workspace workspaces/tinyloop \
  --paper examples/papers/tinyloop.md \
  --planner scripted --script examples/scripts/figure_demo/script.json
```

### 用真实 agent 生成配图

```bash
paperharness run --task figure --workspace workspaces/myfig --paper path/to/paper.md \
  --planner claude_code --model sonnet --profile inspect --budget-usd 5
paperharness run --task figure --workspace workspaces/myfig --paper path/to/paper.md \
  --planner codex --profile inspect
```

### 用 DeepSeek Harness

```bash
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv pip install -e ".[dsh]"
paperharness run --task figure --workspace workspaces/myfig --paper path/to/paper.md \
  --planner dsh --model deepseek-flash --profile inspect --max-tool-calls 150
```

dsh 里只有 `deepseek-flash` 能接收图像。SDK 默认的 `deepseek-v4-flash` 会被当成纯文本模型：渲染图会被替换成一段文字占位，`render`、`inspect` 等档的视觉反馈就此丢失，而且不会报错。所以示例显式指定了 `--model deepseek-flash`。

需要提供 `DEEPSEEK_API_KEY`，或使用 harness home 里的登录凭据；home 默认是 `~/.paperharness/dsh-home`，可以用 `--planner-option dsh_home=...` 修改。其他 agent 的接入方式、各 planner 的参数和注意事项见 [docs/agents.md](docs/agents.md)。

### 重新检查

```bash
paperharness check --workspace workspaces/myfig
```

渲染并检查 workspace 当前的源码，输出检查报告。如果源码与最新的 revision 不一致，会先把当前源码记为一个新的 revision。

### 导出 PDF

```bash
paperharness export --workspace workspaces/myposter --out myposter.pdf
```

用浏览器把最新的 revision（或用 `--revision N` 指定）按画布尺寸打印成一页 PDF，存为该 revision 的 `print.pdf`；给了 `--out` 时再复制一份。命令会输出页数、页面尺寸，以及是否与画布一致；不是正好一页、或尺寸不符时退出码为 1。需要 Playwright 渲染器。

### 在 Claude Code 或 Codex 的交互界面里使用

```bash
claude mcp add paperharness -- "$PWD/.venv/bin/paperharness" mcp --workspace "$PWD/workspaces/myfig" --profile inspect
codex mcp add paperharness -- "$PWD/.venv/bin/paperharness" mcp --workspace "$PWD/workspaces/myfig" --profile inspect
```

### 论文转海报

```bash
paperharness run --task poster --workspace workspaces/myposter --paper path/to/paper.md \
  --planner claude_code --profile inspect
```

海报会话里，agent 可以调用 `import_figure`（例如 `{"workspace": "../myfig"}`）复用配图。工具会把图复制到 `assets/`，并记录来源 workspace、源码哈希，以及是否与最新 revision 一致。

## Harness profile（消融阶梯）

| profile | agent 能看到、能调用的 |
| --- | --- |
| `code` | 写代码；`render` 只报告解析或渲染错误，不返回图 |
| `render` | 增加渲染图 |
| `inspect` | 增加对象场景、检查结果、ID 叠加图；检查有错误时拒绝 `finish(success)`，最多两次 |
| `fill` | 只限海报：增加每个面板和栏的填充档位，以及 `measure_fill`，它列出不达标的面板和栏、要增减的像素和要改的源码原文 |
| `ops` | 增加基于稳定 ID 的语义操作 |
| `ops_only` | 只能通过语义操作修改源码，关闭直接写文件 |

各档之间只有返回给 agent 的观测和注册的工具不同；revision 的记录方式和 verdict 的计算方式完全一致，所以结果可以直接比较。`code` 和 `render` 档隐藏的检查结果，会话期间不会写盘，agent 用自己的文件工具也读不到。详见 [docs/harness_profiles.md](docs/harness_profiles.md)。

## 运行产物

- `runs/<tag>/`：tag 默认为 `<task>-<时间戳>`，也可以用 `--run-dir` 指定目录。其中有 `result.json`（verdict、agent 自报、revision、工具调用、token/成本）、`trace.jsonl`、`transcript.jsonl`、渲染后的 prompt 与 `tools.json`。
- `<workspace>/.paperharness/revisions/rNNN/`：每个 revision 的源码快照、`render.png`、`overlay.png`、`scene.json`、`report.json`；海报还有 `fill.json`，导出过的还有 `print.pdf`。

## 当前状态

已验证：
- 64 个离线单元测试；
- 6 个端到端测试：
  - 4 个浏览器测试，用本机 Chrome 通过 Playwright 跑；
  - 2 个 DeepSeek Harness 测试，在真实的 dsh 运行时（deepseek-harness-sdk 0.2.1rc2）里加载脚本化的假模型，经 MCP 调用 harness 工具；
- scripted 端到端演示，null 和 Chrome 两种渲染器都跑过；
- Claude、Codex adapter 已对照已安装的 SDK（claude-agent-sdk 0.2.179、openai-codex 0.167.0）做了离线构造测试。

**尚未用真实模型跑过一次完整会话。**

还没有实现：
- 从 PDF 抽取论文原图；
- slides 和数据图任务；
- 基于 hooks 的自动渲染；
- VLM 批评工具；
- memory 实验流程；
- 可视化 Dashboard。

详见 [docs/roadmap.md](docs/roadmap.md)。

## 文档

- [docs/design.md](docs/design.md)：设计决策、对 Harness VLA 的观察、primitive 分类
- [docs/architecture.md](docs/architecture.md)：执行流程、组件职责、扩展入口
- [docs/representation.md](docs/representation.md)：SVG/HTML 表示约定、几何来源、可编辑性
- [docs/harness_profiles.md](docs/harness_profiles.md)：消融阶梯与不变量
- [docs/experiments.md](docs/experiments.md)：第一阶段实验协议
- [docs/agents.md](docs/agents.md)：已支持的 agent，以及接入新 agent 的方法
- [CONTRIBUTING.md](CONTRIBUTING.md)、[tests/README.md](tests/README.md)、[AGENTS.md](AGENTS.md)

## 致谢

整体组织方式参考 [RPent](https://github.com/RLinf/RPent)（Apache-2.0）：插件式环境、工具调度后自动观测、以环境判定为准、多 planner adapter、开发者 skills。本仓库的代码按这里的领域需求重新实现。许可证尚未确定。
