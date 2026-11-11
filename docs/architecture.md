# 系统架构

本文描述 v1 的结构，以及 M1 之后代码里已经有的部分。决策理由见 [design.md](design.md)，实施顺序见 [roadmap.md](roadmap.md)。

## 分层

```text
 浏览器（Chromium）
   │  HTTP + SSE（只监听 127.0.0.1）
   ▼
 Dashboard server ─────────── 新建任务 · 实时进度 · 结果 · 喜好库 · 历史 · 风格画廊（M2）
   │
   ▼
 Pipeline ─────────────────── 建素材包 · 规格会话 · 快速版 · 绘图会话 · 交付 · 判定
   │                          并行变体 · 修订（M6）
   ├── Input pipeline ─────── PDF 解析 · idea · 草图（M1）· arXiv · LaTeX（M3）
   ├── Image model ────────── gpt-image-2（OpenAI 兼容接口）：快速版（M1）· 局部素材（M5）
   ├── Style system ───────── 本次参考图 · 喜好库 · 内置风格库 · 检索（M4）
   ▼
 Session runner ───────────── 写下提示词和工具声明 · 启动 planner · 计算最终门槛 · 写运行记录
   ▼
 Planner adapter ──────────── claude_code（默认）· codex · dsh · scripted
   │  MCP 工具 + hooks（三条强制规则）
   ▼
 Toolkits ─────────────────── 规格会话：读论文 · 裁草图 · submit_spec
   │                          绘图会话：渲染 · 查看对象 · 版本对比 · 语义编辑 · finish
   │  capture()：每次改动之后
   ▼
 Canvas env ───────────────── SVG → 场景 · 浏览器测量 · 检查与硬门槛 · ID 叠加图 · 打印 PDF
   │
   ▼
 Storage ──────────────────── <仓库>/{packs, preferences, styles, devset, evaluations}

 模型：Claude（规划、评审子 agent）· gpt-image-2（快速版、素材）· Gemini（评测裁判）
```

## 组件

| 组件 | 职责 | 代码 | 以后 |
|---|---|---|---|
| Dashboard | 6 个页面，见 design §12 | 没有，M1 用命令行 | M2 起，参照 RPent 的 `rpent/dashboard/` |
| Pipeline | 把一个素材包从输入推到交付；每一步的结果写进 `pack.json`，中断后能接着跑 | `figure/pipeline.py`、`figure/report.py`、`cli/main.py` | M6 修订和变体 |
| Pack | 一次任务一个目录：布局、元数据、状态、只读范围 | `pack.py` | M2 并发读写 |
| Input pipeline | PDF 按节抽文字、每页渲染成图；测评时遮住原方法图；idea；草图 | `sources/paper.py` | M3 arXiv、LaTeX、精确裁图 |
| Spec | 图规格的字段和校验；冻结后只读 | `figure/spec.py`、`figure/spec_toolkit.py` | — |
| Image model | 快速版：生成或以图改图，记下出处，失败就跳过 | `imagegen.py` | M5 局部素材、透明背景、OCR |
| Session runner | 一次 agent 会话：写下 agent 收到的内容，跑 planner，计算结束时的门槛，写 `result.json` | `session/runner.py` | M2 为 dashboard 输出事件流 |
| Planner adapter | 驱动 agent；Claude 用 hooks 执行三条强制规则；Codex 和 dsh 每轮结束后由门槛决定要不要再来一轮 | `planner/` | — |
| Toolkit | 工具声明、参数严格校验、读写调度、调用后采集、finish 协议、打回计数 | `tools/` | — |
| Figure toolkit | SVG 测量、语义编辑、检查集合、硬门槛 | `figure/toolkit.py`、`figure/ops.py`、`figure/gate.py` | M4 图标和评审 |
| Canvas env | SVG 解析成场景、浏览器渲染和测量、检查、对象级 diff、ID 叠加图、打印 PDF | `canvas/` | M7 PPTX |
| Storage | 素材包、喜好库、风格库、开发集、评测结果 | `packs/`、`devset/devset.json` | M4 风格库，M8 评测 |

## 一次运行的执行过程

1. **创建素材包。** 在 `packs/` 下新建目录，复制输入。PDF 按章节抽出文字，每页渲染成图片，写入 `extracted/`；测评运行先把原方法图从 PDF 里删掉（文字、图片、线条一起），素材包里只留删过的副本。抽取只做一次，之后冻结。
2. **规格会话。** 第一个 agent 会话读论文（文字和页面图片）和草图，写出 `figure_spec.json`，调用 `submit_spec`。校验通过就冻结：哈希写进 `pack.json`，文件变成只读。草图是论文里的某张图时，agent 先用 `use_paper_figure` 把它裁成 `input/sketch.png`。打开"写完规格先停下"时，运行到这里结束；你改过规格再 `resume`，harness 校验后按你的版本冻结。
3. **快速版。** harness 用规格里的提示词调 gpt-image-2；有草图时走以图改图。结果和出处写进 `draft/`。失败就记下原因，接着往下走。
4. **绘图会话。** 第二个 agent 会话从空白画布（宽高比来自规格）开始画 `figure.svg`。
   - agent 用自己的文件工具改 `figure.svg`，或者调用语义编辑工具。
   - 每次改动之后，PostToolUse hook 调用 `capture()`：解析、渲染、测量、检查，记一个版本，再把没过的检查项反馈给 agent。
   - agent 调用 `finish` 或想结束这一轮时，计算硬门槛：没过就打回，最多三次；第三次之后放行。
5. **交付。** 对最终版本再算一次门槛，导出 `exports/figure.pdf`（就是门槛检查过的那份打印件）和 `exports/figure.png`，写 `report.md` 和 `pack.json` 的 `result`。门槛通过就复制进论文工程；没通过就标"待你判定"，用 `paperharness decide` 记下采用或不采用，采用后再复制。

## 素材包布局

```text
packs/<YYYYMMDD>-<slug>/
├── input/                    原始输入：paper.pdf（测评时是遮过的副本）或 idea.md；sketch.png
├── extracted/                抽取结果（冻结）：sections.json、paper.md、pages/pNN.png
├── figure_spec.json          图规格（冻结，哈希记在 pack.json）
├── draft/                    快速版：draft.png、draft.json（模型、提示词、尺寸、耗时、用量、错误）
├── figure.svg                唯一源码
├── assets/                   SVG 引用的图片
├── notes/                    agent 自己的笔记
├── exports/                  figure.pdf、figure.png
├── report.md                 最终报告：三栏判定、6 类门槛、规格、草图差异、快速版、各次会话
├── pack.json                 元数据：输入、选项、规格哈希、快速版、各次会话、结果、你的判定
└── .paperharness/            harness 专用，agent 只读
    ├── revisions/rNNN/       每个版本的源码快照、render.png、overlay.png、scene.json、report.json，
    │                         门槛判过的版本还有 print.pdf、export.json
    ├── runs/<时间>-<阶段>/    result.json、trace.jsonl、transcript.jsonl、system_prompt.md、
    │                         user_prompt.md、tools.json
    └── paperharness.log
```

agent 能写的只有 `figure.svg`、`assets/`、`notes/`，以及冻结之前的 `figure_spec.json`；能读的只有素材包和绘图指南。`--allow-bash` 打开的 Bash 不受这条限制。

素材包的状态：`new`（还没有冻结的规格）→ `spec_ready` → `passed` 或 `needs_decision` → `accepted` 或 `rejected`。

## 关键契约

| 契约 | 内容 |
|---|---|
| `@tool` | 由函数签名和 Google 风格 docstring 生成参数模型和 JSON Schema；`readonly=True` 的工具可以并发执行，调用后不采集 |
| `Toolkit.execute_tool` | 参数严格校验；异常转成结构化错误；改动状态的工具独占执行，执行完调用 `observe` |
| `Toolkit.stop_decision` | `finish` 和 Stop hook 共用的放行判断：门槛没过就打回并计数，满三次后放行 |
| `Toolkit.guard_edit` / `guard_read` / `after_edit` / `before_stop` | 三个 hook 调用的入口；harness 自己的文件工具走同一套路径规则 |
| `FigureToolkit.capture` | 解析、渲染、测量、检查，再记一个版本；工具调用和 PostToolUse hook 都会触发 |
| `FigureToolkit.verdict` | 硬门槛：场景检查（含规格覆盖和尺寸）、规格是否被改过、打印 PDF 的导出检查 |
| `FigureSpec` | 组件、关系、分组、阅读方向、宽高比、出处、草图差异、快速版提示词；pydantic 严格校验 |
| `Planner.solve` | 驱动 agent 直到它结束会话；finish 一律以 `toolkit.finish_result` 为准；不设轮数、时长、花费上限 |

## 扩展入口

| 目标 | 位置 |
|---|---|
| 新检查 | `paperharness/canvas/checks.py` 里用 `register_check(name, gate_class)` 注册，再加进 `FIGURE_CHECKS`；要读规格的检查放在 `figure/gate.py` |
| 新 agent 后端 | `paperharness/planner/` 下实现 `Planner` 和 `from_context`，见 `.agents/skills/add-planner` |
| 新输入类型 | `paperharness/sources/`，再在 `figure/pipeline.py` 的 `create_pack` 里接上 |
| 新风格 | `styles/`（M4 定格式） |
