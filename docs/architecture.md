# 系统架构

本文描述 v1 的目标结构，以及它和现有代码（commit `25bbfe8`）的对应关系。决策理由见 [design.md](design.md)，实施顺序见 [roadmap.md](roadmap.md)。

## 分层

```text
 浏览器（Edge）
   │  HTTP + SSE（只监听 127.0.0.1）
   ▼
 Dashboard server ─────────── 新建任务 · 实时进度 · 结果 · 喜好库 · 历史 · 风格画廊
   │
   ▼
 Run manager ──────────────── 准备素材包 · 渲染提示词 · 启动 agent · 计算门槛 · 写运行记录
   │                          并行变体 · 修订
   ├── Input pipeline ─────── arXiv 下载 · LaTeX 解析 · PDF 解析 · 任务书
   ├── Style system ───────── 本次参考图 · 喜好库 · 内置风格库 · 检索
   ▼
 Planner adapter ──────────── claude_code（默认）· codex · dsh · scripted
   │  MCP 工具 + hooks（三条强制规则）
   ▼
 Figure toolkit ───────────── 渲染 · 查看对象 · 版本对比 · 语义编辑 · 图标 · 生图 · 评审 · finish
   │  capture()：每次改动之后
   ▼
 Canvas env ───────────────── SVG → 场景 · 浏览器测量 · 检查与硬门槛 · ID 叠加图 · 导出
   │
   ▼
 Storage ──────────────────── ~/PaperHarness/{packs, preferences, styles, devset, evaluations}

 模型：Claude（规划、评审子 agent）· gpt-image-2（素材）· Gemini（评测裁判）
```

## 组件

| 组件 | 职责 | 现状 | 计划 |
|---|---|---|---|
| Dashboard | 6 个页面，见 design §12 | 没有 | M2 起，参照 RPent 的 `rpent/dashboard/` |
| Run manager | 准备素材包、渲染提示词、启动 planner、计算门槛、写运行记录 | `session/runner.py`：单次会话，写 `result.json` | M1 改成按素材包运行；M6 加修订和变体 |
| Input pipeline | 4 种输入 → 素材包 → 任务书 | `sources/paper.py`：把 Markdown、LaTeX、TXT、PDF 文本按节切开 | M1 支持 idea；M3 支持 arXiv、LaTeX（pylatexenc）、PDF（PyMuPDF） |
| Style system | 参考图和风格分析、喜好库、内置风格库、参考图检索、图标库 | 没有 | M4 |
| Planner adapter | 驱动 agent；Claude 用 hooks 执行三条强制规则 | `planner/`：`claude_code`、`codex`、`dsh`、`scripted`；`setting_sources=[]` 时连不上中转站 | M0 认证；M1 hooks；M2 为 dashboard 输出事件流 |
| Toolkit | 工具声明、参数严格校验、读写调度、调用后采集、finish 协议 | `tools/`：还带着消融档位（`profile.py`） | M0 删除档位 |
| Figure toolkit | SVG 测量、语义编辑、检查集合、任务专属工具 | `tasks/figure/`：15 项检查，6 个语义编辑操作 | M1 规格覆盖和硬门槛；M4 图标和评审；M5 生图 |
| Canvas env | SVG 解析成场景、浏览器渲染和测量、检查、对象级 diff、ID 叠加图、打印 PDF | `canvas/`：Playwright 先找自带的 Chromium，再找 Chrome | M0 改成 Edge 优先并记录版本；M1 导出；M7 PPTX |
| Gate | design §8 的 6 类硬门槛 | `verdict()` 只查缺陷，空白模板也能通过；`finish` 拒绝两次就放行 | M1 |
| Storage | 素材包、喜好库、风格库、开发集、评测结果 | 每个 workspace 一个 `.paperharness/revisions/` | M1 |
| Poster task | — | `tasks/poster/` | 冻结；paper2poster 暂停 |

## 一次运行的执行过程（M1 之后）

1. **创建素材包。** 在 `~/PaperHarness/packs/` 下新建目录，保存原始输入。抽取章节、原图、图注和元数据，写入 `extracted/`。抽取只做一次，之后冻结。
2. **写任务书。** 由抽取结果加上意图选择题生成 `brief.json`。
3. **准备风格。** 按"本次参考图 > 喜好库 > 内置风格库"的优先级，确定风格来源和参考图，agent 写出 `references/style_analysis.md`。
4. **写图规格。** agent 写出 `figure_spec.json`。harness 记下它的哈希，之后只读。打开"只生成规格"时，运行到这里结束。
5. **绘图闭环。**
   - agent 用自己的文件工具改 `figure.svg`，或者调用语义编辑和生图工具。
   - 每次改动之后，PostToolUse hook 调用 `capture()`：解析、渲染、测量、检查，记一个版本，再把没过的检查项反馈给 agent。
   - 视觉评审子 agent 最多评 3 轮。
6. **结束判定。** agent 想结束时，Stop hook 计算硬门槛：没过就不让它停；过了，或者预算用完了，就放行。
7. **导出和收尾。** 导出 `exports/` 下的文件，写最终报告 `report.md` 和运行记录。dashboard 显示结果。

修订运行从第 5 步开始，起点是最新版本；变体是并行的多次运行，每次都从第 3 步开始。

## 素材包布局（M1）

```text
packs/<YYYYMMDD>-<slug>/
├── input/                    原始输入：paper.pdf、latex/、idea.md
├── extracted/                抽取结果（冻结）：sections.json、captions.json、metadata.json、figures/
├── references/               本次参考图、style_analysis.md
├── brief.json                任务书
├── figure_spec.json          图规格（冻结，哈希记在 pack.json）
├── figure.svg                唯一源码
├── assets/                   嵌入的图片：论文原图、图标、生成素材，以及 provenance.json
├── exports/                  figure.pdf、figure.png、figure.pptx
├── report.md                 最终报告：门槛结果、警告、生成素材清单
├── pack.json                 元数据：输入、选项、规格哈希、变体和修订的关系
└── .paperharness/            harness 专用，agent 只读
    ├── revisions/rNNN/       每个版本的源码快照、render.png、overlay.png、scene.json、report.json
    └── runs/<run-id>/        result.json、trace.jsonl、transcript.jsonl、system_prompt.md、tools.json
```

**现状**：workspace 只有 `figure.svg`、`assets/`、`paper/` 和 `.paperharness/revisions/`；运行记录写在命令行当前目录下的 `runs/<tag>/`。

## 关键契约

| 契约 | 内容 | 状态 |
|---|---|---|
| `@tool` | 由函数签名和 Google 风格 docstring 生成参数模型和 JSON Schema；`readonly=True` 的工具可以并发执行，调用后不采集 | 现有 |
| `Toolkit.execute_tool` | 参数严格校验；异常转成结构化错误；改动状态的工具独占执行，执行完调用 `observe` | 现有 |
| `CanvasToolkit.capture` | 解析、渲染、测量、检查，再记一个版本 | 现有；M1 起也由 PostToolUse hook 触发 |
| `CanvasToolkit.measure` | 任务对"如何观察源码"的唯一实现点 | 现有 |
| Gate | 对最终产物计算 6 类检查；`finish(success)` 和 Stop hook 都以它为准 | M1，替代 `verdict()` |
| Hooks | PreToolUse（保护规格和版本记录）、PostToolUse（采集）、Stop（门槛） | M1，Claude 专用；其他后端只在调用工具时把关 |
| `figure_spec.json` | 组件、关系、分组、阅读方向和出处；写完冻结 | M1 |
| `Planner.solve` | 驱动 agent 直到结束或预算用完；finish 一律以 `toolkit.finish_result` 为准 | 现有；M2 起接入 dashboard 的事件流 |
| `TaskSpec` | 任务名、源码文件名、提示词、命令行参数、选项解析、模板、guides | 现有 |

## 扩展入口

| 目标 | 位置 |
|---|---|
| 新检查 | `paperharness/canvas/checks.py` 里用 `register_check` 注册，再加进任务的检查集合 |
| 新渲染器 | `paperharness/canvas/render.py` 里写 `Renderer` 子类，加进 `RENDERERS` |
| 新 agent 后端 | `paperharness/planner/` 下实现 `Planner` 和 `from_context`，见 `.agents/skills/add-planner` |
| 新风格 | `~/PaperHarness/styles/`（M4 定格式） |
| 新素材类型（paper2assets 的其他产物） | `tasks/<name>/`，见 `.agents/skills/add-task` |
