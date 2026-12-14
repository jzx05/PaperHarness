# 系统架构

本文描述 v1 的结构，以及 M1 之后代码里已经有的部分。决策理由见 [design.md](design.zh-CN.md)，实施顺序见 [roadmap.md](roadmap.zh-CN.md)。

## 分层

```text
 pi（终端，pi 扩展 /figo-paper）
   │  子进程 stdin/stdout 上的 JSON-lines 通道（见 pi.md）
   ▼
 figo CLI ─────────────────── new · resume · library · edit …
   │
   ▼
 Pipeline ─────────────────── 建素材包 · 规格会话 · 候选和蓝本 · 还原会话 · 交付 · 判定
   │                          并行变体 · 修订（M6）
   ├── Input pipeline ─────── PDF 解析 · idea · 草图（M1）· arXiv · LaTeX（M3）
   ├── Image model ────────── gpt-image · Gemini：整图候选（M3.5）· 局部素材（M5）
   ├── Blueprint ──────────── 提示词存 txt · OCR 初筛 · 挑选、以图改图、重画（M3.5）
   ├── Style system ───────── 本次参考图 · 喜好库 · 内置风格库 · 检索（M4）
   ▼
 Session runner ───────────── 写下提示词和工具声明 · 启动 planner · 计算最终门槛 · 写运行记录
   ▼
 Planner adapter ──────────── pi
   │  pi 事件钩子（三条强制规则）
   ▼
 Toolkits ─────────────────── 规格会话：读论文 · 裁草图 · submit_spec
   │                          还原会话：读蓝本 · 写并提交 layout（测样式、编译 SVG）· 渲染 · 查看对象 · 版本对比 · 语义编辑 · finish
   │  capture()：每次改动之后
   ▼
 Canvas env ───────────────── SVG → 场景 · 浏览器测量 · 检查与硬门槛 · ID 叠加图 · 打印 PDF
   │
   ▼
 Storage ──────────────────── <仓库>/{packs, cache, preferences, styles}

 模型：pi 里选中的模型（规划、评审）· gpt-image 和 Gemini 图像模型（蓝本候选、素材）· 别家的多模态模型（裁判：给范例库的图打标签、做分析，在 `figo/judge.py`，现在是 GPT-6-sol）
```

## 组件

| 组件 | 职责 | 代码 | 以后 |
|---|---|---|---|
| Pipeline | 把一个素材包从输入推到选定的蓝本；每一步的结果写进 `pack.json`，中断后能接着跑。SVG 的起稿、交付和你的决定在 `vector/pipeline.py` | `figure/pipeline.py`、`vector/pipeline.py`、`figure/report.py`、`cli/main.py` | M6 修订和变体 |
| Pack | 一次任务一个目录：布局、元数据、状态、只读范围 | `figure/pack.py` | M2 并发读写 |
| Input pipeline | 判断输入是什么；PDF 按节抽文字、每页渲染成图；LaTeX 工程读成章节、图注、作者和图片文件；arXiv 下载和缓存；遮挡运行（`figo new --mask`）时遮住论文里的一块区域，例如它自己的方法图；idea；草图 | `sources/`：`inputs.py`、`acquire.py`、`paper.py`、`tex_project.py`、`latex.py`、`authors.py`、`figures.py`、`latex_pack.py`、`arxiv.py` | M3 的嵌图和 PDF 精确裁图 |
| Spec | 图规格的字段和校验；冻结后只读 | `figure/spec.py`、`figure/spec_tools.py` | — |
| Image model | gpt-image（OpenAI 兼容，任意合法尺寸）和 Gemini（比例档位）两种接口；记下出处 | `imagegen.py` | M5 局部素材、透明背景 |
| Blueprint | 候选：每个模型 × 每个版式方向各出一张，完整提示词存成 txt；OCR 初筛；挑选、以图改图、重画；选定的复制成 `blueprint.png` | `figure/blueprint.py`、`ocr.py` | M4 风格参考图作为输入图 |
| Layout | 蓝本的 scene graph：结构和校验、从像素测样式、编译成初版 SVG、`read_blueprint` / `preview_layout` / `submit_layout` 三个工具；细看一块区域的 `compare_region` / `measure_region`；零件（网格、叠层、圆柱）从像素量完画成矢量，`parts` 和 `trace_part` | `vector/layout.py`、`canvas/measure.py`、`vector/compile.py`、`vector/layout_tools.py`、`vector/detail_tools.py`、`vector/parts/` | 测渐变和阴影 |
| Session runner | 一次 agent 会话：写下 agent 收到的内容，跑 planner，计算结束时的门槛，写 `result.json` | `session/runner.py`、`session/run_record.py` | — |
| Planner adapter | 驱动 agent：pi 用事件钩子执行三条强制规则 | `planner/` | — |
| Toolkit | 工具声明、参数严格校验、读写调度、调用后采集、finish 协议、打回计数 | `tools/` | — |
| Figure toolkit | SVG 测量、语义编辑、检查集合（含交叉检查和蓝本区域对比）、硬门槛、"蓝本 \| 渲染"并排图 | `vector/toolkit.py`、`vector/revision_tools.py`、`vector/object_tools.py`、`vector/gate.py` | M4 图标和评审 |
| Canvas env | SVG 解析成场景、浏览器渲染和测量、检查、对象级 diff、ID 叠加图、打印 PDF | `canvas/` | M7 PPTX |
| Storage | 素材包、喜好库、风格库 | `packs/`、`preferences/` | M4 风格库 |

## 一次运行的执行过程

1. **创建项目。** 先判断输入是什么、把它读完（下载、解包、解析 LaTeX 都在这一步，失败时还没有项目目录，不留残缺），再在 `packs/paper/` 下新建 `packs/paper/<论文>/`，写 `project.json`，并在 `figures/fig-method/` 建第一张图的 pack，复制输入。项目根共享论文文件和抽取：`input/paper.pdf`（或 `idea.md`）和 `extracted/` 只写一份；figure pack 的 `input/` 只放这张图的 `sketch.png` 和 `brief.json`，`extracted/` 是指向项目根的符号链接。PDF 按章节抽出文字，每页渲染成图片，写入项目根的 `extracted/`；遮挡运行（`figo new --mask`）先把被遮的区域（例如论文自己的方法图）从 PDF 里删掉（文字、图片、线条一起），素材包里只留删过的副本。LaTeX 工程（和有源码的 arXiv 论文）的文字来自 LaTeX，数学保留成 `$...$`，每张图渲染进 `extracted/figures/`（遮挡运行除外）；它没有 PDF 时没有页面图片。抽取只做一次，之后冻结。
2. **规格会话。** 第一个 agent 会话读论文（文字和页面图片）和草图，写出 `figure_spec.json`，调用 `submit_spec`。校验通过就冻结：哈希写进 `pack.json`，文件变成只读。草图是论文里的某张图时，agent 先用 `use_paper_figure` 把它裁成 `input/sketch.png`。打开"写完规格先停下"时，运行到这里结束；你改过规格再 `resume`，harness 校验后按你的版本冻结。
3. **候选和蓝本。** harness 把规格里每个版式方向的提示词接上结构约束，交给每个配置的生图模型（并行，失败重试一次）；完整提示词、图和出处写进 `blueprint/candidates/`。OCR 初筛后，你在 pi 的对话框里挑一张，或者写意见以图改图、选"重画"，直到选定；没人选时取推荐的那张。选定的复制成 `blueprint/blueprint.png`，OCR 结果写进 `blueprint/ocr.json`。一张都画不出来就报错停下。
4. **蓝本交付。** 选定蓝本后，paper 线到此为止：写一份只讲蓝本的 `report.md`（候选、OCR 筛选、spec、问答），把 `result.status` 记为 `blueprint_ready`。不跑 draw，不生成 SVG、PDF 或 draw.io。
5. **转向 SVG。** 用户对项目运行 `/figo-edit <project>`（或对某张图的 pack 运行），不需要 `--svg-only` 或 `--context`。`/figo-edit` 读取 `project.json` / `pack.json`，取选中的 blueprint，自动把 spec、brief、论文方法节选复制成编辑包的 `context/`，然后走 `reconstruct`：agent 照蓝本写 `layout.json`、编译 `figure.svg`、精修；最终 SVG 仍由硬门槛判定。上下文只解释小模块，蓝图是唯一标准。

## 项目布局

```text
packs/
├── paper/<paper-slug>/          新的 paper 项目
│   ├── project.json              项目索引：paper、figures、current
│   ├── input/                    共享论文：paper.pdf（遮挡运行时是遮过的副本）或 idea.md
│   ├── extracted/                共享抽取（冻结）：sections.json、paper.md、pages/pNN.png、
│   │                             figures/figNN.png（LaTeX 来源）
│   └── figures/
│       └── fig-method/
│           ├── input/            这一张图自己的输入：sketch.png、brief.json
│           ├── extracted -> ../../extracted
│           ├── figure_spec.json  图规格（冻结，哈希记在 pack.json）
│           ├── blueprint/        candidates/、blueprint.png（选定的蓝本）、ocr.json、style.json
│           ├── notes/            agent 自己的笔记（包括 brief.md）
│           ├── report.md         paper 线到蓝本为止的报告
│           ├── pack.json         这一张图的元数据：输入、选项、规格、蓝本、各次会话、结果
│           └── edits/            /figo-edit 的编辑包（versions、rounds、context、svg/vN/）
├── edit/<日期>-edit-<名字>/     独立的图片编辑包
├── poster/<日期>-poster-<名字>/  poster 运行
└── <旧 pack>/                    2026-11-26 前直接放在 packs/ 下的 pack，仍可读取
```

每个 figure pack 内部保留原有的 `layout.json`、`figure.svg`、`assets/`、`exports/`、`.figo/`：这些是 `/figo-edit` 重建后的产物。paper 线只写 `figure_spec.json`、`blueprint/`、`notes/` 和 `report.md`，并把 `result.status` 记为 `blueprint_ready`。

项目根也可以直接作为 `/figo-edit` 的输入，agent 会找到 `project.json` 里的当前 figure。项目里加第二张图用 `/figo-paper <project> --figure "名称"`，复用项目根的论文和 `extracted/`。

## 关键契约

| 契约 | 内容 |
|---|---|
| `@tool` | 由函数签名和 Google 风格 docstring 生成参数模型和 JSON Schema；`readonly=True` 的工具可以并发执行，调用后不采集 |
| `Toolkit.execute_tool` | 参数严格校验；异常转成结构化错误；改动状态的工具独占执行，执行完调用 `observe` |
| `Toolkit.stop_decision` | `finish` 和 Stop hook 共用的放行判断：门槛没过就打回并计数，满五次后放行 |
| `Toolkit.guard_edit` / `guard_read` / `after_edit` / `before_stop` | 三个 hook 调用的入口；harness 自己的文件工具走同一套路径规则 |
| `FigureToolkit.capture` | 解析、渲染、测量、检查，再记一个版本；工具调用和 PostToolUse hook 都会触发 |
| `FigureToolkit.verdict` | 硬门槛：任务给定的检查（重建：场景检查加忠实检查）、冻结文件是否被改过、图片出处、打印 PDF 的导出检查 |
| `FigureSpec` | 组件、关系、分组、阅读方向、宽高比、出处、草图差异、每个版式方向一条生图提示词；pydantic 严格校验 |
| `Layout` | 蓝本像素坐标里的节点、分组、边、文字、插画；`submit_layout` 校验（框和点在图内、引用存在、箭头不穿图片）后冻结，编译成初版 SVG |
| `Planner.solve` | 驱动 agent 直到它结束会话；finish 一律以 `toolkit.finish_result` 为准；不设轮数、时长、花费上限 |

## 扩展入口

| 目标 | 位置 |
|---|---|
| 新检查 | `figo/canvas/checks.py` 里用 `register_check(name, gate_class)` 注册，再加进 `FIGURE_CHECKS`；要读素材包的检查放在 `vector/gate.py`，重建对照原图的检查放在 `edit/reconstruct/gate.py` |
| 新 agent 后端 | `figo/planner/` 下实现 `Planner` 和 `from_context`，参照 `figo/planner/pi.py` |
| 新输入类型 | `figo/sources/`，再在 `figure/pipeline.py` 的 `create_pack` 里接上 |
| 新风格 | `styles/`（M4 定格式） |
