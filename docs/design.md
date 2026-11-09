# 设计决策

本文记录 2026-11-09 设计讨论的结论和对 Harness VLA 的观察，用来指导接下来的实现。描述现状的部分以代码为准；标为"计划"的部分还没有实现，实施顺序见 [roadmap.md](roadmap.md)。

## 1. 目标与范围

- **两条生成线**：论文 → 方法图（SVG）；论文 → 学术海报（HTML，导出 PDF、PNG、PPTX）。
- **两条线相互独立**：海报使用论文原图；生成的方法图单独评估，以论文原图作参照。
- **暂不做连续编辑**：多轮自然语言修改、人工修改后由 agent 接着改，相关代码已删除。
- **贡献是 harness 的整体架构**，参照 Harness VLA 的设计思想。"代码画的图比生图好改"不作为卖点：多数配图和海报系统已经在用代码生成。生图只作为对比参照，或用来生成局部素材（见 §4.2）。

## 2. Harness VLA 的设计要点

来源：论文 [arXiv 2607.08448](https://arxiv.org/abs/2607.08448)；实现 [RLinf/RPent](https://github.com/RLinf/RPent)，包括文档 `docs/source-zh/rst_source/resources/harnessvla.rst` 和 `rpent/memory/` 等代码。

- **冻结的 VLA 被当作一个 primitive。** VLA 权重不更新，封装成可重试的 Action Primitive，只负责需要接触的操作：抓取、受约束的放置、按压、开抽屉和门。
- **其余操作交给一小组固定的解析型 primitive**：预置位、搬运、姿态调整、夹爪、导航、释放。部署时不扩充 primitive 库。
- **编程 agent 当 planner。** 它根据当前 RGB-D 观测重新确定目标物体和区域，为 VLA 创造合适的接手条件，检查每次执行结果。失败后重新安排步骤，只在需要的地方有针对性地重试。
- **成败由环境判定。** RPent 以仿真器给出的 `terminated` 作为成功依据，planner 调用 finish 只算它自己的声明。
- **记忆只学"怎么用已有的 primitive"。**
  - Task-Specific Memory 存验证过、可参数化的 primitive 组合。部署时按当前观测重新填入参数，不照搬旧坐标。
  - Global Memory 存跨任务的成功规则、失败模式和恢复办法。
  - RPent 的代码在两者之间还有一层 task-family。
  - 探索阶段在种子任务上写入记忆，评测阶段只读。模型权重始终不变。
- **RPent 实现里应避免的问题**（只读核查，RPent commit `c41c0e6`）：
  - 记忆的"已验证"靠计数判断：至少 3 次独立运行、涉及 2 个任务。这不等于在新样本上复验过。
  - 合并记忆时不检查任务是否成功，这道门槛只写在提示词里。
  - 有了更短、更可靠的新成功轨迹，旧轨迹也不会被自动替换。

## 3. 架构：四层

| 层 | Harness VLA | PaperHarness | 状态 |
|---|---|---|---|
| Planner | 编程 agent | Claude Code、Codex、DeepSeek Harness，原样使用 | 已实现（planner 注册表） |
| 解析型 primitive | 预置位、搬运、夹爪等 | 基于浏览器等成熟工具，覆盖观测、判定、操作、版本、输入、输出（§4.1） | 部分实现 |
| 模型型 primitive | 冻结 VLA | `generate_asset`：用冻结的生图模型画配图里的局部素材 | 计划 |
| 观测 | RGB-D | 渲染图、ID 叠加图、对象场景、检查报告、海报的填充测量（`measure_fill`） | 已实现 |
| 环境判定 | `terminated` | verdict（确定性检查）；计划加交付门禁 | verdict 已实现 |
| 记忆 | task-specific、global | 全局、任务族、单任务三层经验 | 读写权限框架已实现；三层经验内容和发布流程等 primitive 稳定后再做 |

原则：

- **primitive 少而固定。** 新能力由开发者做成新的 primitive，agent 运行时不能自行扩充。
- **优先封装现成的成熟工具，不自己重写。** 能用浏览器做的就用浏览器。
- **每个 primitive 只有一份实现**，注册成 MCP 工具，按 profile 开放给 agent。
- **成败由环境判定**，不看 agent 自己怎么说。

## 4. Primitive 分类

### 4.1 解析型（确定性）

planner 的闭环是"看 → 查 → 改 → 存或退"，对应前四类；输入和输出各只在开头、结尾用一次。

| 类别 | 作用 | 已有 | 计划 |
|---|---|---|---|
| 观测（看） | 把产物当前的样子交给 planner | `render`（浏览器渲染成 PNG，同时测每个元素的框；HTML 还测溢出和字号）、ID 叠加图、`inspect_objects`、`view_revision`；海报的 `measure_fill`：每个面板和栏的填充比、差多少像素，只返回不达标面板的源码原文。不叫 `measure`，是为了避免和任务内部把源码转成 scene 的 `CanvasToolkit.measure()` 重名 | — |
| 判定（查） | 做确定性检查，汇总成 verdict | 配图 15 项、海报 11 项检查（重叠、文字溢出与碰撞、越界、连线端点、字号、缺素材等）、finish 守卫 | Reel 的填充分档、预检（LaTeX 残留、缺图）、交付门禁（文件齐全，用 `pdfinfo` 校验画布尺寸） |
| 操作（改） | 修改产物 | agent 自带的文件读写；配图语义操作 `add_node`、`connect`、`move_objects`、`set_text`、`set_attributes`、`delete_objects`；海报的 `import_figure` | 海报语义操作：补一段备用内容、删掉可选 section、调整图片高度上限 |
| 版本（存或退） | 每次渲染存一版，可以对比、回退 | `restore_revision`、`diff_revisions`（按图元 ID 对比） | — |
| 输入 | 把论文变成素材包；每篇论文做一次，冻结后共用 | 读取 `.md`、`.tex`、`.txt`、`.pdf` | 接入 paper2assets：用 PyMuPDF 抽文字和图，用 Pillow 裁图、去白边，另取 logo、生成二维码。方法图还要能直接接收"方法那一节 + 图注 + 宽高比"，这是 PaperBanana-Bench 给的输入 |
| 输出 | 生成交付物 | `print_pdf`：浏览器按画布尺寸打印一页 PDF，存进 revision，命令行入口是 `paperharness export` | PNG 缩略图、html2pptx（用 python-pptx 生成原生 PPT 对象） |

工具选择：

- **浏览器负责渲染、测量和打印。** 用 Playwright 驱动浏览器，整个会话共用一个实例。优先用 Playwright 自带的 Chromium，没有时退回系统 Chrome，也可以用 `PAPERHARNESS_BROWSER` 指定。
  - SVG 和 HTML 都在浏览器里渲染。CairoSVG 渲染器已去掉；单元测试用不出图的 null 渲染器。
  - Reel 的测量逻辑也搬进这个实例，不再由它的脚本另起浏览器。
- **html2pptx 会改动用户目录。** 它往 `~/.local/share/fonts` 安装字体，还会写一个强制替换字体的 fontconfig 配置，需要隔离运行（见 `skills/README.md`）。

### 4.2 模型型

- `generate_asset(区域, 描述, 风格)`（计划）：调用冻结的生图模型，画图标、示意插画等代码画不好的素材，放进配图里指定的框。planner 看渲染结果，不满意就重试。
- 海报直接用论文原图，用不到它。
- 具体用哪个生图模型还没定。

### 4.3 哪些最常用、最重要

- **调用最频繁的**是闭环里的四类：`render`、测量和检查、修改，必要时回退。输入只在开头跑一次，输出只在结尾跑一次，`generate_asset` 只在需要图标和插画时才用。
- **对质量影响最大的**，按已有证据有四项（数字均为作者报告）：
  - **渲染反馈**：去掉视觉反馈或视觉批评后，MatPlotAgent 从 61.16 降到 53.44，PaperBanana 从 60.2 降到 45.6。
  - **测量后给出分档结论和像素差**：Reel 的填充循环靠它收敛。
  - **只返回出问题的片段**：避免把 100 KB 的海报文件整份塞进 agent 的上下文（Reel）。
  - **环境门禁**：防止 agent 跳过渲染就宣布完成（Reel）。
- **两条线共用的**：观测、判定、版本、输出。各自专属的：语义操作（配图一套、海报一套）、填充测量（海报）、`generate_asset`（配图）。

## 5. 消融阶梯

每一档比上一档多给 agent 一样东西；各档记录 revision、计算 verdict 的方式完全相同。

**配图**（已实现）：

| 档 | 比上一档多什么 |
|---|---|
| `code` | 起点：只写代码，过程中看不到渲染图 |
| `render` | 渲染图 |
| `inspect` | 对象场景、检查报告、ID 叠加图、finish 守卫 |
| `ops` | 语义操作 |

**海报**（`code` 到 `fill` 已实现，`ops` 计划）：

| 档 | 比上一档多什么 |
|---|---|
| `code` | 起点：只写代码，过程中看不到渲染图 |
| `render` | 渲染图 |
| `inspect` | 检查报告和 ID 叠加图 |
| `fill` | 每个面板和栏的填充档位和差多少像素，只返回不达标面板的源码原文 |
| `ops` | 海报语义操作 |

- **所有档共用、不参与消融**：Reel 的组合式版式（栏布局 × 主题 × 标题带 × 扫码区），以及最后一次渲染。
- **默认档位**：命令行不指定 `--profile` 时用该任务的全套工具（方法图 `ops`，海报 `fill`），更低的档位只在消融实验里显式指定。这对应 Harness VLA 的做法：能力由固定的 primitive 决定，每一步做什么由 agent 选择，组件开关只用来做对照（RPent 的 `enable_direct_action` 也是这类开关）。
- **单独做对照的两个开关**：交付门禁（检查不通过就拒绝结束）；轮数上限（到上限就停，交付测得最好的一版）。

## 6. 借鉴 ResearchStudio-Reel

- **原版保留作对照。** `skills/` 下原样保留 Reel 的 `paper2assets` 和 `paper2poster`（MIT 许可），只把写死的脚本路径换成 `$PAPERHARNESS_SKILLS`，用来原样跑一遍 Reel 作对照。
- **机制并进 `tasks/poster`**：分档填充和只返回不达标片段已经实现（`measure_fill`）；组合式版式和交付门禁待做。
- **`SKILL.md` 拆开使用。** 海报那份有 651 行，不整份交给 agent，而是分成三部分：
  - **能由环境强制的规则，改成 primitive 和门禁的行为。** 例如：
    - "不要整读、整写文件"：由 `measure_fill` 只返回片段来保证；
    - "不许改画布尺寸"：由 harness 校验；
    - "填满不等于完成"：由交付门禁把关。
  - **操作步骤，写成简短的任务指南**，放在 `tasks/poster/guides/`。
  - **经验性规则，作为经验层的初始条目。** 例如：所有 logo 用同一高度；图多于三张换成三栏；学术海报默认浅色；每节放一个视觉组件。
- **素材包只抽一次。** 每篇论文用固定配置（Claude Code + Opus 5.5）跑一次 paper2assets，人工抽查裁图后冻结，所有 agent、所有档共用。这样实验中的差异只来自生成阶段。

## 7. 经验层

读写权限框架已经有了，照 RPent 的做法：`--memory-dir` 指定经验目录，`--memory-access` 分三档（`none`、`read_only`、`inbox_write`），已发布的语料只读，新写的经验先进 inbox。

还没有的是三层经验的内容和发布流程，等 primitive 稳定之后再做。经验记录的是怎么组合、调用已有的 primitive，primitive 还在改的时候写下的经验很快会过时。

- 沿用 RPent 的三层：全局、任务族（如方法图、某种海报版式）、单任务。
- 探索阶段可写，评测阶段只读。
- 吸取 §2 的教训：
  - "被引用了几次"和"在新样本上复验成功了几次"分开计数；
  - 任务是否成功由代码判定，不靠提示词约束。
- Reel 的经验性规则作为初始条目。

## 8. Agent 与模型

| Agent | 模型 | 说明 |
|---|---|---|
| Claude Code | Claude Opus 5.5 | 可选：用 Sonnet 5.5 跑一部分，看结论在小模型上是否成立 |
| Codex | GPT-5.5 | 以运行时能用的最新看图模型为准 |
| DeepSeek Harness | `deepseek-flash` | DeepSeek 只有这个模型能看图；SDK 默认的 `deepseek-v4-flash` 会被当成纯文本模型，渲染图会被丢掉 |

Gemini 不参与生成，只作评审。这样评审模型和三个生成模型都不是同一家。

## 9. 未决事项

- `generate_asset` 用哪个生图模型。
- 用哪些公开基准、哪种评审方式来检验 harness。已核查的事实见 `research/benchmarks_protocols.md`：
  - PaperBanana-Bench 只给方法那一节、图注和宽高比；
  - Paper2Poster 给论文 PDF；
  - 分数很依赖评审模型，和已发表的数字比较时，所有系统都要用同一个评审模型重新打分。
- 经验条目的格式，等 primitive 稳定后再定。

## 10. 现状与差距（2026-11-09）

真实的 agent 会话暂时不跑，先用 scripted planner 和离线测试验证。下面几项按 [roadmap.md](roadmap.md) 的顺序补齐：

1. **海报**：还是一个模板加 11 项检查，以及 `fill` 档的填充测量。Reel 的组合式版式、海报语义操作、交付门禁都还没合进来。
2. **输入**：素材包还没接上；方法图也还不能直接接收基准给的输入。
3. **`generate_asset`**：还没有。
4. **dsh 默认模型**：planner 没有指定模型时，用的是 SDK 默认的纯文本模型 `deepseek-v4-flash`，要改成 `deepseek-flash`。
5. **汇总脚本**：还没有。
6. **经验层**：只有读写权限框架，没有三层经验内容和发布流程。
