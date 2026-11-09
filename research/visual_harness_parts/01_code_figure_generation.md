# 代码生成/编辑科研配图：方向 01 调研（代码绘图 / 生图 / 混合）

调研日期：2026-11-08。范围：用代码（TikZ、SVG、Python 绘图、draw.io/mxGraph、PPTX 脚本）、生图（文生图、图像编辑）及二者混合生成科研图，以及生成图的自然语言编辑基准。仅补充 `/home/erejin/research/` 下三份已有笔记未覆盖的部分；已覆盖工作只列链接并补充新机制或数字。

**口径说明**：所有性能数字均为作者报告，未复现。v1 日期取 arXiv abs 页 Submission history 的 `[v1]`（与 arXiv API `published` 一致）。"主体视觉是否依赖生图模型"按协调者的四类口径标注：纯代码/矢量；生图为主；生图后再矢量化；混合（代码搭结构，生图出局部素材）。评测型工作按其评测对象标注，两路线并列的评测单独注明。

---

## 0. 结论先行

1. **用户定位只部分成立。** "现有科研图工作主要靠生图模型，我们让 coding agent 直接写绘图代码，所以更方便编辑"这一说法，在"生图为主"的代表（DiagrammerGPT、PaperBanana、DiagramRAG）上成立；但在 2026 年的近期工作中，代码/矢量路线已相当多（LiveFigure、FigTree、One Figure Every Canvas、GenGA、PhyDrawGen），"用代码编辑科研图"本身不是空白。逐项判断见第 6 节。
2. **编辑优势有证据，但主要在结构化与依赖更新，不在视觉质量或速度。** VAO-Bench 报告：可执行代码系统更擅长依赖更新，像素编辑器更快且视觉质量更强（[2610.16444](https://arxiv.org/abs/2610.16444)）。PaperBanana §6.2 也显示生图在呈现质量上占优、在内容忠实度上落后（[2601.23265 HTML §6.2](https://arxiv.org/html/2601.23265)）。
3. **渲染反馈的消融证据较强，但都是作者自报的组件消融。** One Figure 去掉全部 critic 后 Overall 从 87.04 降到 61.85（[2610.06852](https://arxiv.org/html/2610.06852)）；PaperBanana 去掉 Critic 后从 60.2 降到 45.6（[2601.23265](https://arxiv.org/html/2601.23265)）。VLM 批评本身有偏差（[ChartJudgeBench](https://arxiv.org/abs/2609.24210)），TikZ 视觉 verifier 的 F1 最高仅 0.815（[2606.15693](https://arxiv.org/abs/2606.15693)）。
4. **"生图后再矢量化"与"代码搭结构+生图出素材"必须区分。** AutoFigure-Edit 不是纯代码路线：它先用生图模型画整图草稿，再分割并重建 SVG，图标仍是位图（[2603.06674 HTML §3.1](https://arxiv.org/html/2603.06674)）。

---

## 1. 范围与检索方法

- **检索源**：arXiv 官方 API（必须用 `https://export.arxiv.org/api/query`，http 会 301；请求过密时返回 429，之后改用 abs 页）；arXiv abs 与 HTML 页（curl 下载到 `/tmp/vh01_dl/`，仅做文本提取与 grep，未运行其中任何代码）；GitHub 元数据（`gh api`，核实许可证、最近推送、star）；WebSearch 补查 Sketch2Diagram、FigureBench；WebFetch 无法访问 ICLR 官方域名。
- **线索检索式（2026-11-08）**：`ti:AutomaTikZ OR ti:DaTikZ OR ti:DeTikZify OR ti:TikZero OR ti:SkeTikZ OR ti:DiagrammerGPT OR ti:StarVector OR ti:OmniSVG OR ti:LLM4SVG OR ti:Chat2SVG OR ti:VGBench OR ti:SVGenius OR ti:SVGEditBench OR ti:Plot2Code OR ti:ChartMimic OR ti:MatPlotAgent OR ti:VisCoder OR ti:METAL OR ti:ScImage OR ti:SridBench OR ti:PaperBanana OR ti:AutoFigure OR ti:FigureBench OR ti:DiagramAgent OR ti:DiagramGenBenchmark OR ti:Sketch2Diagram OR ti:ChartEdit OR ti:SGP-Bench OR ti:"Draw with Thought"`，另加 `abs:` 形式检索 LLM4SVG、SkeTikZ、DiagramGenBenchmark、FigureBench、"Symbolic Graphics Programs"。
- **窗口检索（2026-07-01 至 2026-11-08，按 v1 提交日期）**：`(ti:TikZ OR abs:TikZ) AND submittedDate:[202607010000 TO 202611082359]`；SVG/vector/graphics/diagram 与 generation/editing/LLM/benchmark/code/agent 的组合；illustration/figure/poster/chart/plot 与 scientific/academic/code/editable 的组合；abs 级术语组合（TikZ、SVG、scientific figure、diagram/chart generation/editing 等）。命中数分别为 9、137、316、103（去重前）。人工浏览了每式按时间倒序的前约 80–100 条标题及相关摘要。
- **日期口径**：以 abs 页 `[v1]` 为准。两处 ID 月份与 v1 不一致，已按 v1 记录：[2606.15693](https://arxiv.org/abs/2606.15693)（ID 为 2606，v1 为 2026-04-09）、[2611.00081](https://arxiv.org/abs/2611.00081)（ID 为 2611，v1 为 2026-10-18）。
- **局限**：窗口检索是关键词召回，不穷尽；多数非核心工作只核到摘要层面（表中已标注"摘要层面"）；性能数字未复现；闭源模型（GPT-Image-2、Nano Banana Pro 等）的调用细节以论文自述为准；ICLR 2025 的 Sketch2Diagram 无 arXiv 预印本，未能完整核实（见第 7 节）。

---

## 2. 工作总表

列说明：生成方式取 直接写代码 / 中间结构 / 文生图 / 混合；"反馈闭环"写明是否渲染、是否 VLM 批评、是否确定性检查、轮数（未核实处标"未核实"）。"与用户设想的关系"：支持 / 反例 / 已是代码路线 / 近邻 / 基准可用 / 对照证据。

### 2.1 TikZ 与科研图代码（含编辑）

| v1 | 工作 | 输入→输出 | 生成方式 | 反馈闭环 | 可编辑性声明与评测 | 评测数据与指标 | 代码/数据 | 与设想的关系 | 主体视觉是否依赖生图模型 |
|---|---|---|---|---|---|---|---|---|---|
| 2023-09-30 | [AutomaTikZ / DaTikZ](https://arxiv.org/abs/2310.00367) | 文本 → TikZ | 直接写代码（TikZ 作中间表示，微调 LLaMA；CLiMA 为多模态变体） | 无 | 源码可编辑；未专门评测编辑 | 人评与自动评测；作者报告 CLiMA/LLaMA 比 GPT-4、Claude 2 更接近人工图（[摘要](https://arxiv.org/abs/2310.00367)） | 代码 [potamides/AutomaTikZ](https://github.com/potamides/AutomaTikZ)（Apache-2.0，2025-03 最后推送，gh 核实）；论文 CC BY 4.0 | 支持（代码路线先例） | 纯代码/矢量 |
| 2024-05-24 | [DeTikZify](https://arxiv.org/abs/2405.15306) | 图/草图 → TikZ | 直接写代码 + MCTS 搜索 | 有：以编译器与感知相似度为奖励的 MCTS 迭代（[HTML §5](https://arxiv.org/html/2405.15306)）；作者称 MCTS 有效提升性能 | 源码可编辑 | 自动与人评；作者报告优于 Claude 3、GPT-4V（[摘要](https://arxiv.org/abs/2405.15306)）；MCTS 消融具体数值未核实 | 代码 [potamides/DeTikZify](https://github.com/potamides/DeTikZify)（Apache-2.0，2026-09-17 更新，1,828 star，gh 核实） | 支持（编译+视觉反馈先例） | 纯代码/矢量 |
| 2025-03-14 | [TikZero](https://arxiv.org/abs/2503.11509) | caption → TikZ（零样本） | 直接写代码（用未配对的图程序与带字幕栅格图对齐表示空间） | 无 | 摘要强调几何精度与可编辑性；未以编辑评测 | 作者报告（具体数字未抽取） | 论文称代码、数据、模型公开；HTML 中未找到其仓库链接，未核实 | 支持（数据稀缺下的代码路线） | 纯代码/矢量 |
| 2026-03-03（v3 为 2026-09-01） | [TikZilla](https://arxiv.org/abs/2603.03072) | 文本 → TikZ | 直接写代码（数据清洗、SFT、RL、LLM 调试） | 训练期：奖励模型与 LLM 调试；推理期无渲染循环（未见） | 未以编辑为主 | 超过 1,000 条人评（5 分制）：较基座 +1.5–2，超 GPT-4o 0.5，图像评测上与 GPT-5 持平（作者报告，[摘要](https://arxiv.org/abs/2603.03072)） | 代码 [NL2G/TikZilla](https://github.com/NL2G/TikZilla)（**GitHub 未声明许可证**）；论文 CC BY-SA 4.0 | 支持 | 纯代码/矢量 |
| 2026-03-09 | [Text to Automata Diagrams](https://arxiv.org/abs/2603.07936) | 学生手绘自动机图（扫描）→ VLM 描述 → 人工修订 → LLM → TikZ → 编译 | 直接写代码（TikZ）；论文同时对照"由描述直接生图" | 无自动渲染闭环；人工修订描述 | 未评编辑 | 摘要：VLM 直接从图生成的描述常错，人工修订显著改善；两条生成路径的比较数字见原文 §5（未完整抽取） | 论文 CC BY 4.0；代码未找到 | 相关（错误模式：描述阶段出错） | 纯代码/矢量 |
| 2026-08-13 | [Edit2TikZ](https://arxiv.org/abs/2608.13441) | TikZ + 编辑指令 → 编辑后 TikZ | 直接写代码（基准 + 训练） | 基准本身无；训练用"重建→编辑"课程学习 | 直接评测编辑：完成度与无关内容保留 | 1,548 样本，14 个 MLLM；专有模型平均编译成功率 75%；Qwen3.5-4B 编译率 45.35%→83.40%（作者报告） | 代码 [Solunny/Edit2TikZ](https://github.com/Solunny/Edit2TikZ)（Apache-2.0，2026-08-13 推送，gh 核实）；论文称数据将发布 | **直接相关（编辑基准）** | 纯代码/矢量 |
| 2026-09-01 | [EdiTikZ](https://arxiv.org/abs/2609.01409) | 已有 TikZ + 指令 → 编辑后 TikZ | 直接写代码（Qwen3.5 4B/9B；SFT + RL） | 训练期 RL 奖励：渲染保真与编辑应用 | 直接评测编辑 | DaEdiTikZ-Bench 690 例；自动评测 9B 超过全部基线；人评 9 人、4,320 次评分，9B 高于 GPT-5.6-Sol、与 Gemini-3.1-Pro 相当（作者报告） | 代码 [NL2G/EdiTikZ](https://github.com/NL2G/EdiTikZ)（**未声明许可证**）；论文 CC BY-SA 4.0 | **直接相关（训练式编辑）** | 纯代码/矢量 |
| 2025-05-07 | [vTikZ（LLM Code Customization with Visual Results）](https://arxiv.org/abs/2505.04670) | 视觉结果导向的 TikZ 代码定制 | 直接写代码 | 作者提出视觉反馈方向（摘要） | 直接评测定制 | 数字未抽取 | 代码未找到 | 相关 | 纯代码/矢量 |
| 2026-04-09（ID 2606） | [Imperfect Visual Verification for Code Edition: TikZ](https://arxiv.org/abs/2606.15693) | TikZ 修改 | 直接写代码 + 迭代 refinement | 有：LLM/工具增强的视觉 verifier 反馈，人工标注轨迹 | 评测定制成功 | verifier F1 最高 0.815；反馈使 Qwen3-vl-30b 多 11–20 个完美定制，Gemini-3 多 5（作者报告，[摘要](https://arxiv.org/abs/2606.15693)） | 仓库 [CharlyReux/verifier_problem](https://github.com/CharlyReux/verifier_problem) 在 gh 返回 404，不可访问 | **直接相关（反馈有效性证据）** | 纯代码/矢量 |
| 2026-10-18（ID 2611） | [HistGramBench](https://arxiv.org/abs/2611.00081) | 历史数学图（扫描）→ TikZ 重绘 | 直接写代码 | 未核实 | 以结构恢复评测 | 摘要层面，数字未抽取 | 未核实 | 相关（图像→代码的结构保真） | 纯代码/矢量 |
| 2026-10-20 | [TriGeoBench](https://arxiv.org/abs/2610.27626) | 几何题图文 → 含 TikZ 的基准 | 代码（评测对象） | 未核实 | — | 摘要层面 | 未核实 | 基准可用 | 纯代码/矢量（评测对象） |
| 2026-08-12 | [Diagram-MMU](https://arxiv.org/abs/2608.12262) | 科学图 → TikZ 等（多模态基准） | 代码（评测对象） | — | — | 摘要层面（摘要称 Prism 类场景中图到 TikZ 是重要功能） | 项目页 vi-ocean.github.io/projects/diagram-mmu | 基准可用 | 纯代码/矢量（评测对象） |
| 2026-10-09 | [MathVis](https://arxiv.org/abs/2610.12954) | 数学题 + 参考图 → 可执行 TikZ 或 SVG | 代码（评测对象） | — | — | 512 题；每题含参考图、可执行代码、原子 rubric、错误码（摘要） | 未核实 | 基准可用 | 纯代码/矢量（评测对象） |
| 2026-08-09 | [Math-Vision Diagrams](https://arxiv.org/abs/2608.08964) | 数学文本 → 数学图（LLM） | 代码（待核） | — | — | 摘要层面 | 未核实 | 基准可用 | 纯代码/矢量（待核） |

### 2.2 SVG 与矢量代码

| v1 | 工作 | 输入→输出 | 生成方式 | 反馈闭环 | 可编辑性声明与评测 | 评测数据与指标 | 代码/数据 | 与设想的关系 | 主体视觉是否依赖生图模型 |
|---|---|---|---|---|---|---|---|---|---|
| 2023-12-17 | [StarVector](https://arxiv.org/abs/2312.11556) | 图/文 → SVG 代码（多模态 LLM） | 直接写代码 | 无 | SVG 源码天然可编辑；未以编辑为主评测 | SVG-Bench：10 数据集、3 任务（Image-to-SVG、Text-to-SVG、diagram generation，摘要） | 仓库未在 HTML 中找到，未核实 | 支持（SVG 代码基线） | 纯代码/矢量 |
| 2024-12-15 | [LLM4SVG（arXiv 标题 Empowering LLMs to Understand and Generate Complex Vector Graphics）](https://arxiv.org/abs/2412.11102) | SVG 理解与生成 | 直接写代码 | 无 | — | 摘要层面 | 未核实 | 相关 | 纯代码/矢量 |
| 2025-04-08 | [OmniSVG](https://arxiv.org/abs/2504.06263) | 文本/图像 → SVG | 直接写代码（SVG token 生成；方法部分未见生图依赖，扩散模型仅在相关工作与参考文献中提及） | 无 | — | 摘要层面 | 未核实 | 相关 | 纯代码/矢量 |
| 2024-11-25 | [Chat2SVG](https://arxiv.org/abs/2411.16602) | 文本 → SVG | 混合：LLM 生成 SVG 模板，图像扩散模型参与后续生成与优化（具体机制未逐条核实） | 有：扩散模型侧反馈（未细核） | 矢量输出 | 作者报告：视觉保真、路径规则性、语义对齐优于既有方法（摘要，无数字） | 项目页 chat2svg.github.io；代码仓库未核实 | 反例（混合路线） | 混合（代码搭结构，生图出局部素材） |
| 2024-04-21 | [SVGEditBench V1](https://arxiv.org/abs/2404.13710) | SVG + 编辑指令 → 编辑后 SVG | 直接写代码（LLM 直接编辑 SVG） | 无 | 直接评测编辑 | 编辑基准（作者报告，数字未抽取） | [mti-lab/SVGEditBench](https://github.com/mti-lab/SVGEditBench)（MIT，2024-10 最后推送，gh 核实） | **直接相关（编辑基准）** | 纯代码/矢量 |
| 2025-02-26 | [SVGEditBench V2](https://arxiv.org/abs/2502.19453) | 指令式 SVG 编辑 | 直接写代码 | 无 | 直接评测编辑 | 摘要层面（规模未抽取） | 未核实 | **直接相关（编辑基准）** | 纯代码/矢量 |
| 2025-06-03 | [SVGenius](https://arxiv.org/abs/2506.03139) | 理解/编辑/生成 SVG | 直接写代码 | 无 | 含编辑维度 | 2,377 条查询，8 类任务，18 项指标，22 个模型（摘要） | 未核实 | 基准可用 | 纯代码/矢量（评测对象） |
| 2024-07-15 | [VGBench](https://arxiv.org/abs/2407.10972) | 矢量图理解与生成 | 直接写代码（评测对象） | 无 | 不以编辑为主 | 4,279 理解样本、5,845 生成样本；LLM 两方面都较强，低层 SVG 格式表现较弱（摘要） | 未核实 | 基准可用 | 纯代码/矢量（评测对象） |
| 2024-08-15 | [Can LLMs Understand Symbolic Graphics Programs?（SGP-Bench）](https://arxiv.org/abs/2408.08313) | 符号图形程序（SVG、CAD、MNIST）理解 | 直接写代码（评测对象） | 无 | — | 摘要层面 | 未核实 | 基准可用（间接） | 纯代码/矢量（评测对象） |
| 2025-08-02 | [SketchAgent](https://arxiv.org/abs/2508.01237) | 手绘草图 → 结构化图（代码） | 直接写代码：Sketch-to-Code Agent、Editing Code Agent、Check Agent（[HTML 目录](https://arxiv.org/html/2508.01237)） | 有：Check Agent | 有编辑代理 | 数字未抽取 | 未核实 | 支持（草图→代码） | 纯代码/矢量 |
| 2026-09-28 | [IR4RL（RL from Intermediate Renders）](https://arxiv.org/abs/2609.34587) | 图 → SVG 或 TikZ | 直接写代码（RL 后训练） | 有：训练期 token 级渲染进度奖励（中间渲染） | 不以编辑为主 | 作者报告：优于 SFT 与标准 GRPO，达到开源 SOTA（摘要，数字未抽取） | 项目页 ir4rl.github.io；代码未核实；论文 CC BY 4.0 | **直接相关（渲染反馈）** | 纯代码/矢量 |
| 2026-08-26 | [Constrained Iterative Refinement for SVG（2608.28678）](https://arxiv.org/abs/2608.28678) | 文本/图 → SVG（现成 VLM） | 直接写代码 | 有：渲染 → VLM 视觉反馈 → 结构化编辑，多轮（[HTML §2.2](https://arxiv.org/html/2608.28678)） | 不以编辑为主 | 结论：约束解码提高编译成功率；迭代 refinement 暴露 VLM 视觉推理与自我纠错的不足（摘要，无数字） | 未核实 | **直接相关（反面证据）** | 纯代码/矢量 |
| 2026-08-31 | [CANVAS（2608.30689）](https://arxiv.org/abs/2608.30689) | 长文本 → SVG | 直接写代码 | 未核实 | — | 摘要层面 | 未核实 | 相关 | 纯代码/矢量 |
| 2026-09-21 | [RULER（2609.25270）](https://arxiv.org/abs/2609.25270) | SVG 生成 | 直接写代码 + RL（实例级 rubric 奖励） | 训练期奖励 | — | 摘要层面 | 项目页 hangyuran.github.io/RULER | 相关 | 纯代码/矢量 |
| 2026-09-05 | [MM-SVGEdit（2609.06116）](https://arxiv.org/abs/2609.06116) | 多模态驱动的 SVG 编辑（UI 设计） | 直接写代码（编辑） | 未核实 | 编辑任务 | 摘要层面 | 数据集 HF mobile-ui-design（论文给出链接） | 相关（编辑） | 纯代码/矢量 |
| 2026-09-03 | [SVG-Score（2609.03806）](https://arxiv.org/abs/2609.03806) | 文本→SVG 生成的人类对齐评测指标 | 评测对象 | — | — | 摘要层面 | 未核实 | 评测相关 | 纯代码/矢量（评测对象） |
| 2026-11-04 | [SVGFaith（2611.06048）](https://arxiv.org/abs/2611.06048) | 文本→SVG 忠实度指标的元评测 | 评测对象 | — | — | 摘要层面 | [Yukinonooo/SVGFaith](https://github.com/Yukinonooo/SVGFaith)（Apache-2.0，2026-11-06 推送，gh 核实） | 评测相关 | 纯代码/矢量（评测对象） |

### 2.3 图表与绘图代码

| v1 | 工作 | 输入→输出 | 生成方式 | 反馈闭环 | 可编辑性声明与评测 | 评测数据与指标 | 代码/数据 | 与设想的关系 | 主体视觉是否依赖生图模型 |
|---|---|---|---|---|---|---|---|---|---|
| 2024-05-13 | [Plot2Code](https://arxiv.org/abs/2405.07990) | 科学图（matplotlib）→ 代码 | 直接写代码（评测对象） | 无 | 不以编辑为主 | 132 张图、6 类；指标：代码通过率、GPT-4V 判断、文本匹配率（[HTML §3.4](https://arxiv.org/html/2405.07990)） | 未核实 | 基准可用 | 纯代码/矢量（评测对象） |
| 2024-06-14 | [ChartMimic](https://arxiv.org/abs/2406.09961) | 图表 → 代码（LMM） | 直接写代码（评测对象） | 无 | — | 4,800 个（图、指令、代码）三元组；3 个专有、14 个开源模型；GPT-4o 分数与文本/布局/类型/颜色子分（[HTML 附录 E](https://arxiv.org/html/2406.09961)） | 代码 [ChartMimic/ChartMimic](https://github.com/ChartMimic/ChartMimic)（**未声明许可证**） | 基准可用 | 纯代码/矢量（评测对象） |
| 2024-02-18 | [MatPlotAgent](https://arxiv.org/abs/2402.11453) | 科学数据可视化：描述 → matplotlib 代码 | 直接写代码（代理框架） | 有：GPT-4V 视觉代理反馈（[HTML Table 3–4](https://arxiv.org/html/2402.11453)） | 不以编辑为主 | MatPlotBench 100 例；GPT-4 直接解码 48.86，MatPlotAgent 61.16，去掉视觉反馈 53.44（作者报告） | 未核实 | **直接相关（反馈消融）** | 纯代码/矢量 |
| 2025-06-04 | [VisCoder](https://arxiv.org/abs/2506.03930) | 描述 → 可执行 Python 绘图代码 | 直接写代码（VisCode-200K 微调） | 有：执行反馈与自调试 | — | 执行通过率在有/无自调试两种设定下均优于 Qwen2.5-Coder 基线（Table 17，作者报告） | 未核实 | 相关（执行反馈） | 纯代码/矢量 |
| 2025-02-24 | [METAL](https://arxiv.org/abs/2502.17651) | 图表代码生成（多 agent VLM） | 直接写代码 | 有：分离式视觉评估与代码分析两路批评；test-time scaling | — | 相对当时最佳方法 +5.2%；分离批评比单一批评 +5.6%；测试预算 512→8,192 tokens 单调提升（作者报告，[摘要](https://arxiv.org/abs/2502.17651)） | 未核实 | **直接相关（反馈与推理时扩展）** | 纯代码/矢量 |
| 2025-05-17 | [ChartEdit](https://arxiv.org/abs/2505.11935) | 图表编辑（代码级与图级） | 直接写代码（编辑） | 无 | 直接评测编辑 | 1,405 条指令、233 张真实图、10 个 MLLM；SOTA 59.96（作者报告） | 代码 [xxlllz/ChartEdit](https://github.com/xxlllz/ChartEdit)（**未声明许可证**） | **直接相关（编辑基准）** | 纯代码/矢量 |
| 2026-09-29 | [ChartRevise（2609.38642）](https://arxiv.org/abs/2609.38642) | 代码级精确图表编辑 | 直接写代码（编辑） | 未核实 | 直接评测编辑：区分漏掉耦合更新与多余改动 | 摘要层面（指标设计，数据规模未抽取） | 数据与代码未核实 | **直接相关（评测协议）** | 纯代码/矢量 |
| 2026-08-18 | [REChart（2608.17414）](https://arxiv.org/abs/2608.17414) | 图表编辑（大推理模型） | 直接写代码（编辑） | 未核实 | 编辑 | 摘要层面 | 未核实 | 相关 | 纯代码/矢量 |
| 2026-08-12 | [RAGE-Vis（2608.11581）](https://arxiv.org/abs/2608.11581) | 自然语言图表编辑界面 | 直接写代码（生成式编辑界面） | 未核实 | 编辑 | 摘要层面 | 未核实 | 相关 | 纯代码/矢量 |
| 2026-09-21 | [ChartJudgeBench（2609.24210）](https://arxiv.org/abs/2609.24210) | 评测 LMM 作为 chart-to-code 与编辑的评审者 | 评测对象 | 聚焦 VLM 批评者可靠性 | — | 1,003 个 CPA 成对样本、650 个 CRJ 接受/拒绝样本；作者报告四类系统性缺陷，包括位置偏差与过度判"接受"（摘要） | 项目页 csu-jpg.github.io/chartjudge；许可未核实 | **直接相关（VLM 批评可靠性）** | 纯代码/矢量（评测对象） |
| 2026-08-27 | [DEEPCHART（2608.26757）](https://arxiv.org/abs/2608.26757) | 数据科学图表生成（代码） | 直接写代码 | 未核实 | — | 摘要层面 | [tangdouer1005/DeepChart](https://github.com/tangdouer1005/DeepChart)（许可证 NOASSERTION，gh 核实） | 相关 | 纯代码/矢量 |
| 2026-08-28 | [FigMirror（2608.28814）](https://arxiv.org/abs/2608.28814) | 科学图重建（ground → code → plot） | 直接写代码 | 未核实 | — | 摘要层面 | [VILA-Lab/FigMirror](https://github.com/VILA-Lab/FigMirror)（**未声明许可证**，568 star，gh 核实） | 相关 | 纯代码/矢量 |
| 2026-10-07 | [From Pixel to Coding（FigCodeBench）](https://arxiv.org/abs/2610.10066) | 图 → 代码复现（MLLM 基准） | 直接写代码（评测对象） | — | 不以编辑为主 | 摘要层面 | [zijianchen98/FigCodeBench](https://github.com/zijianchen98/FigCodeBench)（MIT，2026-10-13 推送，gh 核实） | **基准可用** | 纯代码/矢量（评测对象） |
| 2026-09-08 | [SciFigure2Code（2609.08155）](https://arxiv.org/abs/2609.08155) | 科学图 → 可编辑代码（AI 重建的基准） | 直接写代码（评测对象） | — | 评测"呈现恢复" | 摘要层面 | 未核实 | 基准可用 | 纯代码/矢量（评测对象） |

### 2.4 结构图、流程图与框图（代码路线与混合）

| v1 | 工作 | 输入→输出 | 生成方式 | 反馈闭环 | 可编辑性声明与评测 | 评测数据与指标 | 代码/数据 | 与设想的关系 | 主体视觉是否依赖生图模型 |
|---|---|---|---|---|---|---|---|---|---|
| 2023-10-18 | [DiagrammerGPT](https://arxiv.org/abs/2310.12128) | 文本 → 开放域图：LLM 规划布局，再由 GLIGEN 类扩散模型（DiagramGLIGEN）生成栅格图（[HTML 附录 C](https://arxiv.org/html/2310.12128)） | 文生图（LLM 规划 + 扩散） | 无 VLM 渲染循环（摘要未见） | 栅格，不可编辑 | 作者报告：比既有 T2I 模型更准确地生成图（摘要） | 未核实（HTML 仅见 GLIGEN 依赖链接） | 反例（生图路线先驱） | 生图为主 |
| 2024-11-18 | [From Words to Structured Visuals（DiagramAgent / DiagramGenBenchmark）](https://arxiv.org/abs/2411.11916) | 文本 → 结构化图（生成、编码、编辑三类任务） | 直接写代码：Plan Agent、Code Agent、Diagram-to-Code Agent、Check Agent（[HTML 目录](https://arxiv.org/html/2411.11916)） | 有：Check Agent | 有编辑任务（§6.3） | DiagramGenBenchmark，指标见 §5.2（数字未抽取） | 未找到代码链接；**CVPR 2025 的会议归属未核实** | **直接相关（代码路线 + 编辑）** | 纯代码/矢量 |
| 2025-04-13 | [Draw with Thought](https://arxiv.org/abs/2504.09479) | 科学图 → mxGraph（draw.io）XML | 直接写代码（免训练的链式推理） | 无 | XML 可编辑 | 作者发布 Plot2XML，247 张真实科学图及 XML 标注（摘要） | 未核实 | 支持（draw.io 路线） | 纯代码/矢量 |
| 2026-09-01 | [Figures as Programs（FigTree）](https://arxiv.org/abs/2609.01006) | 论文 → 分层 SVG 程序 | 直接写代码（多 agent：递归分解，逐区域生成短 SVG 程序） | 有：render-critic 循环，同时检查渲染结果与程序 | 作者称比栅格方法更有效地编辑；含迭代编辑评测（§4.4） | 1–10 分：完整 8.38，去掉 render-critic 为 7.86（Δ −0.52）；验证记忆去掉后下降最大（[HTML Table 3](https://arxiv.org/html/2609.01006)，作者报告） | [yepengliu/FigTree](https://github.com/yepengliu/FigTree)（**未声明许可证**，1 star） | **直接相关（核心参照）** | 纯代码/矢量 |
| 2026-10-05 | [One Figure, Every Canvas](https://arxiv.org/abs/2610.06852) | 栅格流程图 + 目标宽高比 → draw.io（mxGraph）XML | 直接写代码 + 分阶段 agent（Parse、Style、Layout） | 有：每阶段主 agent 配 critic，结合确定性约束检查与 VLM 视觉反馈；阶段数与轮数未核实 | 输出 draw.io 可编辑 XML；以内容保真评测 | 100 张流程图 × 5 种比例，Gemini 3.1 Pro 评判并与人评对照：内容保真 68.6%，先前工作 11.2–41.4%（摘要）；消融（30 张）：完整 87.04，去掉全部 critic 61.85，去掉 parse critic 63.33，去掉 layout critic 60.00，直接提示（parse 阶段）50.74（[HTML Table 4](https://arxiv.org/html/2610.06852)，作者报告） | 项目页 onefigureeverycanvas.vercel.app；代码未核实 | **直接相关（代码路线 + 反馈）** | 纯代码/矢量 |
| 2026-05-22 | [LiveFigure](https://arxiv.org/abs/2605.23527) | 文本 → 可编辑 PowerPoint 矢量科研图 | 直接写代码：执行 PowerPoint 脚本（skill 库 + experience 模块）；HTML 中未见外部位图插入 | 有：视觉诊断阶段（Stage III）迭代修订 | 是：人工编辑中位 8 步，17 步时 80% 的图可采纳；Nano Banana、gpt-image-1.5 的采纳率 24%、15% 很可能是不改直接可用的比例，与 17 步口径不同；对 Nano Banana 的人评胜率，正文 §4.5 写 69%，[摘要](https://arxiv.org/abs/2605.23527)写 60%，文内不一致（作者报告；核查见 neighbors_capability_matrix.md §2.2、§3） | 消融：去掉 skill 库，中位编辑步数升至 31（约 4 倍）；去掉经验模块，中位采纳延迟至 20 步（[HTML §4.4](https://arxiv.org/html/2605.23527)） | [tsinghua-fib-lab/LiveFigure](https://github.com/tsinghua-fib-lab/LiveFigure)（**未声明许可证**，24 star） | **已是代码路线，与设想高度重叠** | 纯代码/矢量 |
| 2026-05-25 | [GeoSVG-RL](https://arxiv.org/abs/2605.25447) | 文本 → 布局受限的 SVG 技术图 | 直接写代码（布局计划 + SVG + 几何反馈 + GRPO，据已有笔记） | 有：几何反馈（训练期，据笔记） | 据笔记：未以编辑为主 | 据已有笔记（未重新核对数字） | 未核实 | 支持（代码路线） | 纯代码/矢量 |
| 2026-05-28 | [PhyDrawGen](https://arxiv.org/abs/2605.30512) | 自然语言 → 物理示意图（力学、光学、电磁） | 神经符号：LLM 场景图 → PSLG 约束求解 → 每对象规范渲染（确定性渲染，后端待核） | 有：约束修正（SFT）与 VLM 校验（据笔记） | 不以编辑为主 | 1,449 题；作者报告显著优于 GPT-5-image、Gemini 2.5 Flash、Gemini 3 Pro（摘要） | 未核实；论文 CC BY-SA 4.0 | 支持（物理正确性优于生图基线，作者报告） | 纯代码/矢量 |
| 2026-08-05 | [GenGA](https://arxiv.org/abs/2608.05478) | 论文 + 用户提供的素材图 → 可编辑 SVG 图形摘要 | 直接写代码（层级 SVG；素材由用户提供，非生成） | 未核实 | 是：提出 SIC（结构独立系数）衡量编辑简便性，并称其与人工编辑成本相关（摘要） | 作者报告：编辑简便性优于常规方法，在简洁与语义对齐上超过人工图形摘要（摘要） | 未核实（HTML 无仓库链接） | **直接相关（可编辑性度量）** | 纯代码/矢量 |
| 2026-08-13 | [Towards Physics-Faithful Generation of Scientific Diagrams](https://arxiv.org/abs/2608.13112) | 文本 → 科学图（T2I） | 文生图（扩散） + 物理结构监督 | 未核实 | 栅格，不可编辑 | 摘要层面 | 未核实 | 反例（生图路线的物理忠实度问题） | 生图为主 |

### 2.5 生图路线与混合路线（含生图后矢量化）

| v1 | 工作 | 输入→输出 | 生成方式 | 反馈闭环 | 可编辑性声明与评测 | 评测数据与指标 | 代码/数据 | 与设想的关系 | 主体视觉是否依赖生图模型 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-01-30 | [PaperBanana](https://arxiv.org/abs/2601.23265) | 方法描述 + 图注 → 方法图（栅格） | 文生图为主：VLM 检索/规划/风格/可视化 + 图像生成模型渲染（Gemini-3-Pro、Nano-Banana-Pro）；统计图对照代码路线（§6.2） | 有：Critic 代理，3 轮迭代（[HTML Table 2](https://arxiv.org/html/2601.23265)） | 不可编辑（栅格）；文中把结构化修改交给 OCR+分割的重建管线 | PaperBananaBench 292 例（NeurIPS 2025 方法图）；消融：默认 Overall 60.2，1 轮 51.8，去掉 Critic 45.6（作者报告）；盲评对 Nano-Banana-Pro 胜/平/负为 72.7%/20.7%/6.6%（50 例、3 位评判，作者报告） | 未核实（论文未给出可访问的仓库链接） | 反例/近邻（生图路线的强基线） | 生图为主 |
| 2026-02-03 | [AutoFigure](https://arxiv.org/abs/2602.03828) | 长文本 → 科学插图（FigureBench 3,300 对） | 混合：多 agent 生成并自纠 SVG 符号布局（阶段一）→ 生图模型做美学渲染（阶段二，[HTML](https://arxiv.org/html/2602.03828)）→ OCR 擦除-修正文字 | 有：SVG 布局自纠 + OCR 交叉验证；阶段二文字修正做了消融（Table 7） | 最终输出为栅格；可编辑版见 AutoFigure-Edit | 作者报告：优于全部基线；去掉文字修正后视觉设计指标下降（Table 7，未逐项抽取数字） | [ResearAI/AutoFigure](https://github.com/ResearAI/AutoFigure)（MIT，2026-06-26 推送，1,952 star，gh 核实）；论文称数据与 HuggingFace space 已发布 | 相关（混合路线的代表） | 混合（代码搭结构，生图出成图） |
| 2026-03-03 | [AutoFigure-Edit](https://arxiv.org/abs/2603.06674) | 文本 + 风格参考图 → 可编辑 SVG | 混合：风格条件的文生图生成整图草稿（Gemini-3-Pro-Image-Preview，[HTML §3.1](https://arxiv.org/html/2603.06674)）→ 实例分割 → 结构化 SVG 重建；图标为抠出的 RGBA 位图素材 | 未核实（渲染对齐的细节待核） | 宣称组件级可编辑；评测为 FigureBench 200 条描述（编辑性指标待核） | 摘要：输出可编辑 SVG（未抽取数字） | 论文未给出独立仓库；其 v2 的 AutoFigure 论文称 AutoFigure-Edit 为"新版本"，是否与 ResearAI/AutoFigure 同一代码待核 | **与设想冲突：不是纯代码路线** | 混合（代码搭结构，生图出局部素材） |
| 2026-05-28 | [Crafter](https://arxiv.org/abs/2605.30611) | 多输入条件 → 多类科研图（栅格）→ CraftEditor 栅格转可编辑 SVG | 生图后再矢量化：Nano Banana 2 为生图主干（同一主干被所有 agentic 方法共用），CraftEditor 做栅格→SVG（[HTML §3.2–3.3](https://arxiv.org/html/2605.30611)） | 有：Verify-then-Refine 与 directive critic（所有 agentic 方法共用 Gemini 3.1 Pro 作为 VLM） | 有：Editable-Output Quality（§5.2.2） | CraftBench（279 条：学术图 140、poster 式图 109、信息图 30；4 种输入条件）；lenient win-rate（VLM 评判）；消融（§5.2.1，在 PaperBanana-Bench 上）：完整 50.34，去掉 plan exploration 41.78，去掉 corrective layer 41.44，去掉 refinement loop 44.86，去掉 directive critic 45.30（作者报告） | [HaozheZhao/Crafter](https://github.com/HaozheZhao/Crafter)（MIT，2026-06-20 推送，168 star，gh 核实） | **直接相关（生图 + 矢量化的代表）** | 生图后再矢量化 |
| 2026-05-27 | [DiagramRAG](https://arxiv.org/abs/2605.27931) | 草图/结构 → 检索参考 → 生成图 | 文生图为主：结构提示与风格提示联合输入 Nano Banana Pro 或 GPT-Image 2（[HTML 公式 (6)](https://arxiv.org/html/2605.27931)） | 无渲染闭环（检索与提示层） | 不可编辑（栅格） | F1 0.848（DiagramBank）与 0.802（FigureBench）；VLM 评判 7.170（作者报告，[摘要](https://arxiv.org/abs/2605.27931)） | 匿名仓库与数据（4open、HuggingFace）；可访问性未验证 | 近邻（检索增强的生图） | 生图为主 |
| 2026-08-31 | [PaperBanana-Interact](https://arxiv.org/abs/2608.30241) | 多轮人工反馈 → 修改科研图 | 生图为主（推断：沿用 PaperBanana 的生图流程；基线为 Nano Banana Pro、GPT-Image-2 与 PaperBanana-DirectRefine；未逐行核实） | 有：内部 critique-and-refine 循环（[摘要](https://arxiv.org/abs/2608.30241)） | 不可编辑（推断） | 引入 MTPaperBananaBench（多轮修改基准）；形成性用户研究 N=14（摘要） | 未核实 | 近邻（多轮修改，但在生图路线中） | 生图为主 |
| 2026-06-23 | [S1-Omni-Image](https://arxiv.org/abs/2606.24441) | 科学图像理解、生成与编辑（统一模型） | 生图为主（模型路线） | 无 | 支持图像编辑（非代码编辑） | 作者报告：在 GenExam、TechImage-Bench 等超过开源模型；四个编辑基准 SOTA（摘要） | 据已有笔记：权重与 SciGenEdit-10K 的发布声明，未逐项核验 | 反例（生图路线） | 生图为主 |
| 2026-06-04 | [FEPBench](https://arxiv.org/abs/2606.05949) | 自然科学插图的 T2I 评测 | 生图为主（评测对象） | 无 | 不评编辑 | 原子集标注（指令忠实、推理丰富、语义精确）；摘要称 GPT Image 2 与 Nano Banana Pro 仍有文字渲染瓶颈 | 据已有笔记：称将发布，未找到仓库 | 对照证据（生图的文字问题） | 生图为主（评测对象） |
| 2026-06-24 | [SciDraw-Bench](https://arxiv.org/abs/2606.28406) | 32 项科学图生成任务（T2I 与 MLLM） | 生图为主（评测对象） | 无 | — | 机器可检规格；8 类图、10 个学科（摘要）；人评验证仍在进行（据已有笔记） | 未核实 | 基准可用 | 生图为主（评测对象） |
| 2025-05-28 | [SridBench](https://arxiv.org/abs/2505.22126) | 科研插图生成（图像生成模型） | 生图为主（评测对象） | 无 | — | 1,120 例、13 个学科、6 项指标（摘要） | 未核实 | 基准可用 | 生图为主（评测对象） |
| 2024-12-03 | [ScImage](https://arxiv.org/abs/2412.02368) | 科学文本 → 图：代码输出（Python、TikZ）与直接栅格生成两种模式对照（[HTML](https://arxiv.org/html/2412.02368)） | 两路线并列评测，标题与主体为文生图 | 无 | — | 作者报告：代码输出总体优于直接生图（科学风格）；图像模型在数值理解上最弱；11 位科学家三维评分（摘要） | [Leixin-Zhang/ScImage](https://github.com/Leixin-Zhang/Scimage)（**未声明许可证**，gh 核实） | **直接对照证据（代码胜）** | 生图为主（评测对象，兼评代码输出） |
| 2026-04-05 | [GENFIG1](https://arxiv.org/abs/2604.04172) | Figure 1 生成：标题/摘要/引言/图注 → 图 | 两路线并列评测：零样本与 CoT 的图像生成、SVG 生成、Chain-of-Images | 无 | — | 作者报告（VLM 评判）：最弱的文生图设置（CoI）也超过最佳 SVG 方法（忠实度与信息覆盖，[HTML §4.3](https://arxiv.org/html/2604.04172)） | 未核实 | **反例（生图胜出）** | 生图为主（评测对象，兼评 SVG） |
| 2026-09-09 | [VectorHarness](https://arxiv.org/abs/2609.13294) | 科学图（位图）→ 可编辑 SVG/XML/PPTX（[摘要](https://arxiv.org/abs/2609.13294)） | 生图后再矢量化（仅矢量化段，本身不生图）；对比 AutoFigure-Edit、Edit-Banana、CraftEditor | 未核实 | 有：VectorHarness-Bench 评测渲染保真、栅格回退覆盖、可执行对象编辑、保持关系的编辑 | 作者报告：可执行编辑成功率与关系保持提高，栅格回退减少（摘要） | 未核实；Edit-Banana 仓库（AGPL-3.0）为对比基线，不是其代码 | 支持（图→可编辑表示的评测） | 生图后再矢量化 |
| 2026-09-29 | [Back2Struct](https://arxiv.org/abs/2609.37016) | 结构化图（位图）→ 可编辑 SVG/XML | 生图后再矢量化（仅矢量化段，不生图）；SFT + 复合奖励（编译性、长度一致、结构相似） | 训练期奖励 | 有：面向 PowerPoint 等工具的可编辑性评测（结构、流程、风格，[HTML B.2](https://arxiv.org/html/2609.37016)） | 作者报告：StructHub 数据集与基准（摘要） | 论文 CC BY 4.0；代码未核实 | 支持（反向重建路线） | 生图后再矢量化 |
| 2026-08-27 | [Chart2SVG](https://arxiv.org/abs/2608.26544) | 光栅图表 → 可编辑 SVG | 生图后再矢量化（仅矢量化段） | 未核实 | 支持程序化编辑（摘要） | 摘要层面 | [JinningCui/Chart2SVG](https://github.com/JinningCui/Chart2SVG)（MIT，2026-08-25 推送，gh 核实） | 支持（反向重建） | 生图后再矢量化 |
| 2026-09-13 | [Compositional SVG via VLM Parsing（2609.14657）](https://arxiv.org/abs/2609.14657) | 文本 → 生图（训练的文生图模型）→ 分层语义解析 → 分部件矢量化与修补 | 生图后再矢量化（[HTML 附录 B](https://arxiv.org/html/2609.14657)） | 未核实 | 语义组织的 SVG，便于人工操作（摘要） | 摘要层面 | 未核实 | 相关（生图后矢量化的完整链路） | 生图后再矢量化 |

### 2.6 与用户定位直接相关的评测（两路线并列）

| v1 | 工作 | 输入→输出 | 生成方式 | 反馈闭环 | 可编辑性声明与评测 | 评测数据与指标 | 代码/数据 | 与设想的关系 | 主体视觉是否依赖生图模型 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-10-12 | [Pixels or Code? VAO-Bench](https://arxiv.org/abs/2610.16444) | 图表、技术图、网页、文档的编辑指令 → 编辑后工件；像素、代码、agent 三类范式 | 两路线并列（评测） | 执行与确定性渲染用于追踪参考变换（摘要） | 直接评测编辑：直接编辑准确率、依赖更新、内容保留、领域有效性、视觉质量 | 1,573 个任务、9 类工件、3 个难度（摘要）；作者报告：代码系统更擅长依赖更新，像素编辑器更快且视觉质量更强；显式声明依赖可提升两类范式（摘要） | 未核实 | **直接相关（核心证据）** | 两路线并列（评测，见备注） |

### 2.7 窗口内（2026-07-01 至 2026-11-08）其他条目（摘要层面或待核）

| v1 | 工作 | 与本方向的关系 | 主体视觉是否依赖生图模型 |
|---|---|---|---|
| 2026-07-02 | [PairCoder++（2607.01883）](https://arxiv.org/abs/2607.01883) | 代码驱动的工件生成与验证，实验包含 DaTikZ、Plot2Code 任务（[HTML 附录](https://arxiv.org/html/2607.01883)）；编译错误修复、交叉审阅 | 纯代码/矢量 |
| 2026-08-28 | [UML Class Diagram Evaluation and Repair（2608.28800）](https://arxiv.org/abs/2608.28800) | LLM 评估与修复 UML 类图；失败与修复策略（摘要层面） | 纯代码/矢量（待核） |
| 2026-10-22 | [Tracing Hallucinations in UML Class Diagram Generation（2610.30946）](https://arxiv.org/abs/2610.30946) | 结构图生成的幻觉分类与缓解（摘要层面）；代码仓库 [MojdehRahmanian/HallucinationTaxonomy](https://github.com/MojdehRahmanian/HallucinationTaxonomy)（未声明许可证） | 纯代码/矢量（待核） |
| 2026-10-01 | [VisAudit（2610.02399）](https://arxiv.org/abs/2610.02399) | 多模态 agent 的视觉诊断与修复基准，可作为"渲染后检查"的参照（摘要层面） | 纯代码/矢量（评测对象，待核） |
| 2026-10-03 | [Beyond Plausibility: VeriEdit-Bench（2610.04381）](https://arxiv.org/abs/2610.04381) | 结构化资产上的可验证细粒度图像编辑（摘要层面）；仓库 [flare200020/VeriEdit-Bench](https://github.com/flare200020/VeriEdit-Bench)（MIT，2026-10-03 推送，gh 核实） | 生图为主（图像编辑，待核） |
| 2026-10-09 | [VETR（2610.13098）](https://arxiv.org/abs/2610.13098) | 符号图形推理的执行式自我改进 agent（非科研图，机制相关） | 纯代码/矢量（待核） |
| 2026-10-10 | [Learning after Execution（2610.14573）](https://arxiv.org/abs/2610.14573) | 执行后学习与动作级信用分配；是否含绘图任务待核（[仓库](https://github.com/tianyufengcn/Learning-after-Execution) 未声明许可证） | 待核 |
| 2026-09-24 | [Multimodal Thinking with Renderable Programs（2609.30130）](https://arxiv.org/abs/2609.30130) | 可渲染程序作为中间表示（摘要未细核） | 待核 |
| 2026-09-28 | [FigAct（2609.36190）](https://arxiv.org/abs/2609.36190) | 科学图转可交互画布，用于讲解而非生成（摘要层面） | 不适用（非生成） |
| 2026-11-05 | [Do You Miss the Nights We Spent Crafting Figures?（2611.08486）](https://arxiv.org/abs/2611.08486) | 生成式 AI 时代的 teaser 与 framework 图的讨论（摘要层面，可作用户动机的参考） | 生图为主（讨论，待核） |
| 2026-10-19 | [SciFigBench（2610.27087）](https://arxiv.org/abs/2610.27087) | 科学方法图的理解基准，非生成 | 不适用（理解） |
| 2026-10-20 | [SciDiagBench（2610.27841）](https://arxiv.org/abs/2610.27841) | 科学图的类型化人类对齐评测；摘要以图像生成智能体为出发点，代码路线与图像路线并列（[HTML 相关工作](https://arxiv.org/html/2610.27841)） | 生图为主（评测对象，待核） |
| 2026-08-09 | [Math-Vision Diagrams（2608.08964）](https://arxiv.org/abs/2608.08964) | 数学图生成基准（摘要层面，见 2.1） | 纯代码/矢量（待核） |

---

## 3. "直接代码绘图"的证据

### 3.1 能力证据（作者报告）

- **TikZ 作为中间表示可优于通用多模态模型**：DeTikZify 报告优于 Claude 3 与 GPT-4V；MCTS 进一步提升（[摘要](https://arxiv.org/abs/2405.15306)）。AutomaTikZ 报告 CLiMA/LLaMA 在人评与自动评测中都比 GPT-4、Claude 2 更接近人工图（[摘要](https://arxiv.org/abs/2310.00367)）。TikZilla 报告超过 1,000 条人评，较基座提升 1.5–2 分，超过 GPT-4o 0.5 分，图像评测上与 GPT-5 持平（[摘要](https://arxiv.org/abs/2603.03072)）。
- **编辑闭环的小模型可以接近大模型**：EdiTikZ 的 9B 模型在人评上高于 GPT-5.6-Sol，与 Gemini-3.1-Pro 相当（[摘要](https://arxiv.org/abs/2609.01409)）。
- **流程图与框图**：One Figure 的 draw.io XML 在 100 张流程图 × 5 种比例上报告 68.6% 内容保真，而先前工作为 11.2–41.4%（[摘要](https://arxiv.org/abs/2610.06852)）。FigTree 报告完整系统在 1–10 分的综合分为 8.38（[HTML Table 3](https://arxiv.org/html/2609.01006)）。
- **物理示意图**：PhyDrawGen 在 1,449 题上报告显著优于 GPT-5-image、Gemini 2.5 Flash、Gemini 3 Pro（[摘要](https://arxiv.org/abs/2605.30512)）。
- **科研图编辑的整体水平仍低**：Edit2TikZ 报告专有模型平均编译成功率仅 75%，小于 9B 的模型在指令遵循和完整生成上更弱（[摘要](https://arxiv.org/abs/2608.13441)）。ChartEdit 的 SOTA 在编辑基准上仅 59.96（[摘要](https://arxiv.org/abs/2505.11935)）。

### 3.2 失败模式（按文献报告归类）

| 失败模式 | 文献证据 |
|---|---|
| 编译或语法错误 | Edit2TikZ 的编译成功率（[摘要](https://arxiv.org/abs/2608.13441)）；受约束解码可提高编译率（[摘要](https://arxiv.org/abs/2608.28678)）；弱模型上的编译错误修复（[PairCoder++ 案例](https://arxiv.org/html/2607.01883)） |
| 指令遵循与无关内容保留 | Edit2TikZ 的"完成编辑 + 保留无关内容"评测（[摘要](https://arxiv.org/abs/2608.13441)）；ChartRevise 区分漏改耦合更新与多余改动（[摘要](https://arxiv.org/abs/2609.38642)） |
| 依赖更新（一处修改引起的连带更新） | VAO-Bench 报告依赖更新是两类范式的主要难点，代码系统在此更占优（[摘要](https://arxiv.org/abs/2610.16444)） |
| 连线与走线错误 | One Figure 在局限中列出 edge routing failures，并称 parse-then-render 系统会误路由边（[HTML §B](https://arxiv.org/html/2610.06852)；[摘要](https://arxiv.org/abs/2610.06852)） |
| 实体或关系幻觉 | One Figure 指出文生图式的 agent 会幻觉内容（[摘要](https://arxiv.org/abs/2610.06852)）；UML 类图的幻觉分类（[2610.30946](https://arxiv.org/abs/2610.30946)，摘要层面） |
| 物理约束违背 | PhyDrawGen 指出生成模型会系统性幻觉受力方向、忽略守恒律、违反几何约束（[摘要](https://arxiv.org/abs/2605.30512)） |
| 文字渲染 | FEPBench 摘要称 GPT Image 2 与 Nano Banana Pro 仍有文字渲染瓶颈（[摘要](https://arxiv.org/abs/2606.05949)）；AutoFigure 指出栅格生成中文字模糊，需要 OCR 擦除-修正（[HTML](https://arxiv.org/html/2602.03828)） |
| 数值与结构理解 | ScImage 指出图像模型在数值理解上最弱（[HTML](https://arxiv.org/html/2412.02368)） |
| 布局与宽高比适配 | One Figure：图像到图像模型会拉伸色块，极端比例下会拒绝（[摘要](https://arxiv.org/abs/2610.06852)） |
| 忠实度 | PaperBanana 承认相对人工参考在忠实度上仍有差距（[HTML §5.3](https://arxiv.org/html/2601.23265)） |

### 3.3 与生图的正面对比

| 比较 | 结论（作者报告） | 来源 |
|---|---|---|
| 代码 vs 直接栅格（ScImage，科学风格图） | 代码输出总体更好；图像模型在数值理解上最弱 | [HTML](https://arxiv.org/html/2412.02368) |
| 代码 vs 生图（GENFIG1，Figure 1 生成） | 文生图设置整体优于 SVG 设置，连最弱的文生图（CoI）也超过最佳 SVG 方法 | [HTML §4.3](https://arxiv.org/html/2604.04172) |
| 代码 vs 生图（PaperBanana §6.2，统计图） | 生图在可读性与美观上占优，在忠实度与简洁上落后 | [HTML §6.2](https://arxiv.org/html/2601.23265) |
| 代码 vs 像素（VAO-Bench） | 代码系统更擅长依赖更新；像素编辑器更快、视觉质量更高 | [摘要](https://arxiv.org/abs/2610.16444) |
| 代码 vs 栅格（FigTree 的动机） | 生图模型一步生成难以满意，栅格编辑困难（作者论述，未作对照实验） | [摘要](https://arxiv.org/abs/2609.01006) |
| 生图 vs 代码（PhyDrawGen） | 代码路线在物理正确性上胜过 GPT-5-image 等生图基线（作者报告） | [摘要](https://arxiv.org/abs/2605.30512) |

---

## 4. 渲染反馈与迭代修正的证据

以下均为作者报告的消融，未复现。"渲染"指把代码或图渲染后给 VLM 或规则检查；"VLM 批评"与"确定性检查"需分开看。

| 工作 | 反馈类型 | 对照设置 | 结果（作者报告） | 来源 |
|---|---|---|---|---|
| One Figure（2610.06852） | VLM 视觉反馈 + 确定性约束检查（每阶段 critic） | 完整 vs 去掉全部 critic / 去掉 parse critic / 去掉 layout critic / 直接提示 / Graphviz DOT 布局 | 完整 87.04；去掉全部 critic 61.85；去掉 parse critic 63.33；去掉 layout critic 60.00；直接提示 50.74；Graphviz DOT 35.19（30 张流程图） | [HTML Table 4](https://arxiv.org/html/2610.06852) |
| PaperBanana（2601.23265） | VLM Critic，多轮迭代 | 3 轮 vs 1 轮 vs 无 Critic | Overall 60.2 vs 51.8 vs 45.6（PaperBananaBench） | [HTML Table 2](https://arxiv.org/html/2601.23265) |
| Crafter（2605.30611） | Verify-then-Refine、directive critic、refinement loop | 完整 vs 各组件去除（PaperBanana-Bench） | 完整 50.34；去掉 refinement loop 44.86；去掉 directive critic 45.30；去掉 plan exploration 41.78；去掉 corrective layer 41.44 | [HTML §5.2.1](https://arxiv.org/html/2605.30611) |
| FigTree（2609.01006） | render-critic 循环 | 完整 vs 去掉 render-critic | 8.38 vs 7.86（1–10 分），渲染维度下降最多（Δ −0.89） | [HTML Table 3](https://arxiv.org/html/2609.01006) |
| MatPlotAgent（2402.11453） | GPT-4V 视觉反馈 | 有 vs 无视觉反馈 | MatPlotBench（GPT-4）61.16 vs 53.44；Qwen-Agent 可视化子集 70.5 vs 66.3 | [HTML Table 3–4](https://arxiv.org/html/2402.11453) |
| METAL（2502.17651） | 分离式视觉与代码批评 | 分离批评 vs 单一批评 | +5.6%（作者文本）；测试时预算单调提升 | [摘要](https://arxiv.org/abs/2502.17651)；[HTML](https://arxiv.org/html/2502.17651) |
| VisCoder（2506.03930） | 执行反馈 + 自调试 | 有/无自调试，四个规模 | 执行通过率在各规模上均优于 Qwen2.5-Coder 基线（Table 17，数字未逐项抽取） | [HTML Table 17](https://arxiv.org/html/2506.03930) |
| AutoFigure（2602.03828） | 文字擦除-修正（OCR） | 完整 vs 去掉文字修正 | 作者称视觉设计指标提升明显（Table 7，数字未逐项抽取） | [HTML](https://arxiv.org/html/2602.03828) |
| LiveFigure（2605.23527） | 视觉诊断 + skill 库 + experience 模块 | 去 skill 库 / 去经验模块 | 中位编辑步数 31（约 4 倍）；采纳延迟至 20 步 | [HTML §4.4](https://arxiv.org/html/2605.23527) |
| IR4RL（2609.34587） | token 级渲染进度奖励 | vs SFT 与标准 GRPO | 作者报告优于两者（数字未抽取） | [摘要](https://arxiv.org/abs/2609.34587) |
| DeTikZify（2405.15306） | 编译器与感知相似度奖励的 MCTS | 有/无 MCTS | 作者称 MCTS 有效提升（具体数值未核实） | [摘要](https://arxiv.org/abs/2405.15306) |
| Imperfect verification（2606.15693） | LLM/工具增强的视觉 verifier | 有/无反馈，不同模型 | verifier F1 最高 0.815；Qwen3-vl-30b 多 11–20 个完美定制；Gemini-3 多 5 个 | [摘要](https://arxiv.org/abs/2606.15693) |
| 约束迭代 refinement（2608.28678） | 渲染 + VLM 视觉反馈 + 约束解码 | 单轮 vs 多轮 vs 约束解码 | 约束解码提高编译率；迭代 refinement 暴露 VLM 自我纠错不足（无数字） | [摘要](https://arxiv.org/abs/2608.28678) |

**读这张表的注意事项**：

1. 确定性检查与 VLM 批评几乎没有直接的头对头消融。One Figure 同时使用两者，但其消融是"去掉整个 critic"，无法分离二者的贡献。TikZ 场景下作者明确指出，确定性 verifier 通常不存在（[2606.15693](https://arxiv.org/abs/2606.15693)）。
2. VLM 批评者本身不可靠。ChartJudgeBench 报告位置偏差与过度判"接受"等系统性问题（[摘要](https://arxiv.org/abs/2609.24210)）。因此，反馈收益可能部分来自评审者的偏差，需要在评测中单独校准。
3. 迭代不总是有效。约束迭代 refinement 的结果显示 VLM 的视觉推理与自我纠错不足（[摘要](https://arxiv.org/abs/2608.28678)）；2606.15693 也指出反馈只有在精确指出问题、给出可执行指导时才有效。

---

## 5. 第一阶段实验可用的基准、数据集与指标

### 5.1 基准与数据

| 基准 | 任务与路线 | 规模 | 指标 | 获取与许可（已核实 / 未核实） |
|---|---|---|---|---|
| [Edit2TikZ](https://arxiv.org/abs/2608.13441) | TikZ 编辑（代码） | 1,548 例 | 编译成功率；编辑完成度；无关内容保留 | 代码 [Solunny/Edit2TikZ](https://github.com/Solunny/Edit2TikZ)，Apache-2.0（gh 核实）；数据"将发布"（论文声明，未核实） |
| [EdiTikZ / DaEdiTikZ-Bench](https://arxiv.org/abs/2609.01409) | TikZ 编辑（代码），训练式 | DaEdiTikZ 39.1 万对、781K 指令；人工精修基准 690 例（摘要） | 自动评测；人评（9 人、4,320 次） | 代码 [NL2G/EdiTikZ](https://github.com/NL2G/EdiTikZ)，**未声明许可证**；论文 CC BY-SA 4.0 |
| [ChartEdit](https://arxiv.org/abs/2505.11935) | 图表编辑（代码与图级） | 1,405 条指令、233 张图 | 代码级与图级分数 | [xxlllz/ChartEdit](https://github.com/xxlllz/ChartEdit)，**未声明许可证** |
| [ChartRevise](https://arxiv.org/abs/2609.38642) | 精确图表编辑（代码） | 未抽取 | 漏改耦合更新、多余改动 | 未核实 |
| [VAO-Bench](https://arxiv.org/abs/2610.16444) | 像素/代码/agent 编辑 | 1,573 个任务、9 类工件 | 直接编辑准确率、依赖更新、保留、领域有效性、视觉质量 | 未核实（摘要称确定性渲染可追踪参考变换） |
| [ChartMimic](https://arxiv.org/abs/2406.09961) | 图表 → 代码 | 4,800 个三元组 | GPT-4o 综合分与子分（文本、布局、类型、颜色） | [ChartMimic/ChartMimic](https://github.com/ChartMimic/ChartMimic)，**未声明许可证** |
| [Plot2Code](https://arxiv.org/abs/2405.07990) | matplotlib 图 → 代码 | 132 张图 | 代码通过率、GPT-4V 判断、文本匹配率 | 未核实 |
| [FigCodeBench](https://arxiv.org/abs/2610.10066) | 图 → 代码复现 | 未抽取 | 未核实 | [zijianchen98/FigCodeBench](https://github.com/zijianchen98/FigCodeBench)，MIT（gh 核实） |
| [SVGEditBench V1](https://arxiv.org/abs/2404.13710) | SVG 编辑 | 未抽取 | 未核实 | [mti-lab/SVGEditBench](https://github.com/mti-lab/SVGEditBench)，MIT（gh 核实） |
| [SVGEditBench V2](https://arxiv.org/abs/2502.19453) | 指令式 SVG 编辑 | 未抽取 | 未核实 | 未核实 |
| [SVGenius](https://arxiv.org/abs/2506.03139) | SVG 理解、编辑、生成 | 2,377 条查询 | 18 项指标（摘要） | 未核实 |
| [VGBench](https://arxiv.org/abs/2407.10972) | 矢量图理解与生成 | 4,279 + 5,845 样本 | 未核实 | 未核实 |
| [SGP-Bench](https://arxiv.org/abs/2408.08313) | 符号图形程序（SVG、CAD） | 未抽取 | 未核实 | 未核实 |
| [StarVector 的 SVG-Bench](https://arxiv.org/abs/2312.11556) | 图/文 → SVG | 10 个数据集、3 类任务 | 未核实 | 未核实 |
| [DiagramGenBenchmark（DiagramAgent）](https://arxiv.org/abs/2411.11916) | 文本 → 图、编码、编辑 | 未抽取 | §5.2 指标 | 未核实 |
| [Plot2XML（Draw with Thought）](https://arxiv.org/abs/2504.09479) | 科学图 → XML | 247 张 | XML 标注匹配 | 未核实 |
| [ChartJudgeBench](https://arxiv.org/abs/2609.24210) | 评审可靠性（chart-to-code / 编辑） | 1,003 + 650 | 位置偏差、接受偏置等 | 项目页；许可未核实 |
| [VeriEdit-Bench](https://arxiv.org/abs/2610.04381) | 结构化资产上的图像编辑 | 未抽取 | 可验证编辑 | [flare200020/VeriEdit-Bench](https://github.com/flare200020/VeriEdit-Bench)，MIT（gh 核实） |
| [FigureBench（AutoFigure）](https://arxiv.org/abs/2602.03828) | 长文本 → 科学插图 | 3,300 对（来源含论文、综述、博客、教材，见 [HTML 数据表](https://arxiv.org/html/2602.03828)） | 视觉设计、沟通、内容质量（LLM 评分） | 代码 [ResearAI/AutoFigure](https://github.com/ResearAI/AutoFigure)，MIT（gh 核实）；数据集许可未核实 |
| [PaperBananaBench](https://arxiv.org/abs/2601.23265) | 方法图生成（生图路线） | 292 例（NeurIPS 2025） | 忠实度、简洁、可读、美观（VLM 评判） | 未核实 |
| [SridBench](https://arxiv.org/abs/2505.22126) | 科研插图（生图） | 1,120 例、13 个学科 | 6 项指标 | 未核实 |
| [ScImage](https://arxiv.org/abs/2412.02368) | 科学图：代码与栅格对照 | 未抽取 | 人评三维（正确性、相关性、科学准确性） | [Leixin-Zhang/ScImage](https://github.com/Leixin-Zhang/Scimage)，**未声明许可证** |
| [GENFIG1](https://arxiv.org/abs/2604.04172) | Figure 1 生成（生图 vs SVG） | 未抽取 | VLM 评判：忠实、信息覆盖、文字丰富度 | 未核实 |
| [FEPBench](https://arxiv.org/abs/2606.05949) | 自然科学插图（T2I） | 未抽取 | 原子集标注的三类指标 | 据已有笔记：称将发布，未找到仓库 |
| [SciDraw-Bench](https://arxiv.org/abs/2606.28406) | 科学图生成（T2I 与 MLLM） | 32 项任务 | 机器可检规格；人评（进行中） | 未核实 |
| [DiagramRAG 的 DiagramBank / DiagramSketch](https://arxiv.org/abs/2605.27931) | 草图 → 科学图 | 未抽取 | F1、VLM 评判 | 匿名 HuggingFace 数据链接，可访问性未验证 |

**许可证注意**：GitHub 元数据显示 Edit-Banana（BIT-DataLab）为 AGPL-3.0（[仓库](https://github.com/BIT-DataLab/Edit-Banana)，gh 核实）。它是 PaperBanana、AutoFigure-Edit、VectorHarness 等工作中引用的对比或参考工具；若直接使用其代码，需按 AGPL 评估。论文本身的 arXiv 许可证（CC BY 4.0 或 CC BY-SA 4.0）不等于数据或代码的许可证。

### 5.2 建议的第一阶段实验组合

- **代码路线的编辑能力**：Edit2TikZ（主基准）+ EdiTikZ/DaEdiTikZ-Bench（训练式对照）+ ChartEdit 或 ChartRevise（图表编辑）。指标：编译成功率、编辑完成度、无关内容保留、依赖更新正确率（参考 VAO-Bench）。
- **代码路线的生成质量**：FigCodeBench、ChartMimic、Plot2Code。指标：代码通过率、VLM 评分（需先做评审校准，参考 ChartJudgeBench）。
- **生图路线的对照**：FigureBench（代码可得，MIT），或 PaperBananaBench（可获得性未核实）。对照需固定同一输入与同一评测协议。
- **可编辑性度量**：GenGA 的 SIC、VectorHarness-Bench 的"可执行对象编辑成功率 + 关系保持 + 栅格回退覆盖"。这两类可直接作为第一阶段的编辑指标候选，但它们目前都是作者自定义指标，需要独立验证。
- **成本与延迟**：按每次编辑的 token 与调用次数记录（论文普遍不报告，需自测）。

---

## 6. 对用户设想的启示与空白

### 6.1 用户定位逐项核实

第 2 节"主体视觉是否依赖生图模型"一列为逐篇标注。下表列出与用户定位直接相关的代表工作，以及是否支持该定位。

| 工作 | 类别 | 对定位的含义 | 证据 |
|---|---|---|---|
| LiveFigure | 纯代码/矢量 | **已是代码路线**：直接写 PowerPoint 脚本，并以视觉诊断迭代，与设想几乎重叠。它是"代码绘图 + 可编辑"的最直接先例。 | [HTML](https://arxiv.org/html/2605.23527)："generates executable scripts that produce figures via the PowerPoint interface"；[摘要](https://arxiv.org/abs/2605.23527)（17 次人工修改、80%） |
| AutoFigure-Edit | 混合（代码搭结构，生图出局部素材） | **不是纯代码路线**：先由风格条件的生图模型画整图草稿，再分割并重建 SVG，图标是位图素材。它说明"可编辑"与"纯代码"不是同一件事。 | [HTML §3.1](https://arxiv.org/html/2603.06674)（Stage I 生成 raster draft；Stage II 实例分割与结构索引） |
| AutoFigure | 混合 | SVG 布局由代码完成，最终成图由生图模型渲染，文字由 OCR 修正。 | [HTML](https://arxiv.org/html/2602.03828)（阶段一 SVG 布局；阶段二美学渲染与文字修正） |
| Crafter | 生图后再矢量化 | 生图主干为 Nano Banana 2，再用 CraftEditor 转 SVG。它的"可编辑"依赖于生图质量与矢量化质量。 | [HTML §3.3](https://arxiv.org/html/2605.30611) |
| PaperBanana | 生图为主 | 图示由图像生成模型渲染；统计图对照代码路线，呈现与忠实度各有优劣。 | [HTML §6.2](https://arxiv.org/html/2601.23265) |
| DiagramRAG | 生图为主 | 检索参考后，由 Nano Banana Pro 或 GPT-Image 2 生成最终图。 | [HTML 公式 (6)](https://arxiv.org/html/2605.27931) |
| DiagrammerGPT | 生图为主 | LLM 规划布局，扩散模型生成。 | [HTML 附录 C](https://arxiv.org/html/2310.12128) |
| FigTree | 纯代码/矢量 | 递归生成 SVG 程序，支持局部修复，与设想一致。 | [摘要](https://arxiv.org/abs/2609.01006) |
| One Figure, Every Canvas | 纯代码/矢量 | 输出 draw.io XML，并用确定性检查与 VLM 反馈保证连接关系。 | [摘要](https://arxiv.org/abs/2610.06852) |
| GenGA | 纯代码/矢量 | 直接生成 SVG，并提出编辑简便性指标 SIC。 | [摘要](https://arxiv.org/abs/2608.05478) |
| PhyDrawGen | 纯代码/矢量 | 符号求解 + 规范渲染，作者报告胜过生图基线。 | [摘要](https://arxiv.org/abs/2605.30512) |
| Chat2SVG | 混合 | LLM 生成模板，扩散模型参与优化。 | [摘要](https://arxiv.org/abs/2411.16602) |
| Chart2SVG / Back2Struct / VectorHarness | 生图后再矢量化（仅矢量化段） | 不生图，把位图转为可编辑表示。 | [Chart2SVG](https://arxiv.org/abs/2608.26544)、[Back2Struct](https://arxiv.org/abs/2609.37016)、[VectorHarness](https://arxiv.org/abs/2609.13294) |
| GENFIG1（评测） | 生图为主（兼评 SVG） | 作者报告生图设置整体优于 SVG 设置。 | [HTML §4.3](https://arxiv.org/html/2604.04172) |
| ScImage（评测） | 生图为主（兼评代码） | 作者报告代码输出总体优于直接生图。 | [HTML](https://arxiv.org/html/2412.02368) |
| VAO-Bench（评测） | 两路线并列 | 代码更擅长依赖更新，生图更快、视觉质量更高。 | [摘要](https://arxiv.org/abs/2610.16444) |

**结论（按项）**：

1. **"现有工作主要靠生图模型"——不成立作为总括，只对一部分成立。** 在我核实的约 20 个方法型工作中（样本偏向代码与近期工作，有选择偏差），生图为主的有 4 个（DiagrammerGPT、PaperBanana、DiagramRAG，以及推断的 PaperBanana-Interact），混合 3 个（AutoFigure、AutoFigure-Edit、Chat2SVG），"生图后再矢量化" 2 个（Crafter、Compositional SVG），纯代码/矢量约 10 个（LiveFigure、FigTree、One Figure、GenGA、DiagramAgent、PhyDrawGen、Draw with Thought、SketchAgent、GeoSVG-RL 等）。近期（2026-05 以后）的方法型工作中，代码路线明显更多。
2. **"我们让 coding agent 直接写绘图代码"本身已经被做过。** LiveFigure（PowerPoint 脚本）、FigTree（SVG 程序）、One Figure（draw.io XML）都在做同一件事，并且做了编辑或修复相关的评测。因此，差异化不能只靠"用代码"，需要落在可验证的编辑协议、跨产物一致性或评测上（推断，见 6.3）。
3. **"更方便编辑"有证据，但范围有限。** 证据主要来自依赖更新（VAO-Bench）、编辑简便性度量（GenGA SIC）、迭代修改效率（LiveFigure 17 次编辑）。证据不支持代码路线在视觉质量、生成速度或开放式美学上一定占优：VAO-Bench 中像素编辑器更快、视觉质量更高；GENFIG1 中生图设置整体胜过 SVG；PaperBanana §6.2 中生图在呈现上更好。
4. **混合路线的编辑性是一个需要单独定义的问题。** AutoFigure-Edit 中，图标是位图，无法像代码对象那样参数化修改。若要声称"可编辑"，需要区分组件级（文字、箭头、框）与素材级（位图图标）的编辑。

### 6.2 有证据支持的启示

- 渲染反馈的消融普遍为正（One Figure、PaperBanana、Crafter、FigTree、MatPlotAgent、METAL），但全部来自作者自报的组件消融。
- 确定性检查（连接关系、溢出、对象存在）与 VLM 批评可以结合，但 VLM 批评者本身有偏差（ChartJudgeBench）。
- 代码路线的主要失败在编译、指令遵循与无关内容保留（Edit2TikZ），以及依赖更新（VAO-Bench）。
- 编辑评测已有可用的协议：完成度与保留（Edit2TikZ）、耦合更新与多余改动（ChartRevise）、依赖更新（VAO-Bench）、编辑简便性（GenGA SIC）。

### 6.3 推断（未被直接证明）

- **空白可能在"混合路线的编辑协议"**：AutoFigure-Edit 与 Crafter 都以生图为起点再做分割或矢量化，编辑的粒度受限于分割质量；若系统在第一步就以代码定义结构，再让生图只负责局部素材，编辑性可能更好。这需要实验验证。
- **Harness 的价值可能在经验复用**：把"渲染失败 → 修复操作 → 结果"记录下来并复用（One Figure 的 critic 规则、EdiTikZ 的修订轨迹）。这与已有笔记中 Harness VLA 的经验记忆思路一致，但在科研图上尚未见到以"跨任务复用"为主要贡献的工作。
- **多轮一致性的基准仍然少**：Edit2TikZ 与 EdiTikZ 为单次或少量步骤编辑；PaperBanana-Interact 有多轮修改，但在生图路线中。"连续编辑中内容、结构、布局保持一致"的代码路线基准，在窗口内检索中未见直接对应。
- **确定性检查的覆盖面**：文字溢出、连线错误、对齐与重叠可以用规则检查，但是否足以替代 VLM 批评，需要在 One Figure 式的消融中进一步分离。

---

## 7. 未能核实

1. **Sketch2Diagram / SkeTikZ（ICLR 2025）**：arXiv 无预印本（API 检索 SketikZ、ImgTikZ、Sketch2Diagram 均无结果）。ICLR 官方域名无法访问（WebFetch 拒绝，curl TLS 失败）。仅有 WebSearch 的二手摘要：作者 Itsumi Saito 等，数据集称 3,231 条，但同一来源的 PDF 表格中显示 2.6K，两者不一致。作者、规模、许可与数据发布均未核实。
2. **DiagramAgent / DiagramGenBenchmark 的 CVPR 2025 归属**：arXiv 页面未标注会议，未核实。
3. **AutoFigure 的 ICLR 2026 归属**：仅来自搜索结果中的 OpenReview 链接，未直接访问。
4. **AutoFigure-Edit 的代码仓库**：未在其 arXiv HTML 中找到独立仓库（仅引用 Edit-Banana）。是否与 ResearAI/AutoFigure 为同一代码未核实。
5. **TikZero 与 StarVector、OmniSVG、LLM4SVG、SGP-Bench、VGBench、SVGenius、SVGEditBench V2 的仓库与许可**：HTML 中未给出仓库链接，未核实。LLM4SVG 为线索中的名称，其 arXiv 标题为 "Empowering LLMs to Understand and Generate Complex Vector Graphics"，两者的对应关系未逐字核实。
6. **CharlyReux/verifier_problem**（2606.15693 中的链接）：gh 返回 404。
7. **DaTikZ 数据集许可、FigureBench 数据集许可、PaperBananaBench 与 SridBench 的公开性**：未核实。
8. **DeTikZify 的 MCTS 消融具体数值、AutomaTikZ 与 TikZero 的具体表格数值**：仅核到摘要层面的定性陈述。
9. **GENFIG1、SciDraw-Bench、FEPBench、SridBench、ScImage 的完整结果表**：仅读摘要与部分正文，未逐表核对。
10. **以下条目仅核到标题或摘要，未读全文**：2611.00081（HistGramBench）、2608.30689（CANVAS）、2608.21893（SVG 潜空间）、2608.28800（UML 修复）、2609.22647（Math2Visual-X）、2509.05208（Symbolic Graphics Programming）、2609.30130（Renderable Programs）、2610.14573（Learning after Execution）、2611.08486（Teaser 图讨论）。
11. **PaperBanana-Interact 的生成后端**：标注为"生图为主"是推断（基线与框架沿用 PaperBanana），未逐行核实。
12. **Text to Automata Diagrams 中两条生成路径（直接生图 vs TikZ）的比较数字**：原句被截断，未完整读取。
13. **窗口检索的完整性**：关键词召回，未穷尽。窗口内可能还有未命中的科研图工作，建议用 Semantic Scholar 或 OpenAlex 补充。

---

*（本文件仅含调研结果；未修改 `/home/erejin/research/` 下的其他文件，也未运行任何下载的代码。）*
