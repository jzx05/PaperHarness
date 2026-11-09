# 科研视觉 harness：相关工作综述与第一阶段实验建议

- 调研日期：2026-11-08
- 2026-11-09 补充核查：近邻系统的能力与评测见 `neighbors_capability_matrix.md`，与本文冲突时以它为准。连续编辑方向已于 2026-11-09 暂停，相关的三份核查（编辑一致性先验工作、HCI 人机交替编辑、SVG 编辑器往返）归档在 `paused_editing/`。
- 输入：`/home/erejin/research/visual_harness_parts/` 四份分稿（01 代码配图、02 poster 与 slides、03 harness 与渲染反馈、04 表示与编辑）；`figure_harness_research_proposal.md`、`academic_visual_generation_may_june_2026.md`、`harness_vla_memory_notes.md`。
- PaperHarness 代码：`/home/erejin/Awesome_codes/PaperHarness`，只读核对，未修改、未运行。快照时间 2026-11-08 21:57；核对期间仓库仍在变动（`tasks/figure`、`tasks/poster`、`tests/` 在 21:48–21:56 之间出现），本文结论以该快照为准。

约定：性能数字均为作者报告，未复现。"推断"指由证据推出、未被直接证明的判断。"代码阅读"指只读核对源码，未运行。路线分类沿用分稿：生图为主 / 混合 / 生图后再矢量化 / 代码（矢量）路线；评测类条目按其评测对象标注。

## 1. 结论先行

1. **定位只部分成立。** "现有工作主要靠生图"只对少数工作成立：方法图为 DiagrammerGPT、PaperBanana、DiagramRAG；poster 与 slides 为 InfoVis、Compo、PosterHarness。分稿 02 的 34 个 poster/slides 条目中 26 个为纯代码或版式渲染（其中部分仅凭摘要判定）。近期的 LiveFigure、FigTree、One Figure 已是代码生成加渲染或视觉反馈。
2. **"更方便编辑"有证据，但集中在结构层。** 依赖更新（VAO-Bench）、编辑局部性（ChartRevise、Edit2TikZ、SAGE）、对象级可编辑（PosterMELD 的 Editable 标签、APEX 的修改范围）支持它。质量与速度的证据方向不一。没有工作直接测量用户的编辑时间或次数。
3. **建议改写定位，但要具体化。** 从"生图 vs 代码"改为"可编辑、可验证的 harness + 连续编辑中的局部性与一致性"可以辩护。只说"harness 架构"与 Crafter、ResearchStudio-Reel、PosterVisor 难以区分，应落在对观测接口、操作接口、反馈类型的受控消融上。
4. **检索范围内可辩护的空白（有限证据）。** 绘图领域中三类接口的分离消融；多轮（自然语言加手动）编辑的局部性与一致性协议；图到 poster 的对象级一致性指标。
5. **渲染反馈有正向消融，但多为"有无"式、作者自报。** One Figure 87.04→61.85，PaperBanana 60.2→45.6，MatPlotAgent 61.16→53.44。VLM 批评有位置偏差、过度接受与自偏好；空间关系与箭头方向是稳定弱点。
6. **最大新颖性风险。** Crafter、LiveFigure、FigTree、ResearchStudio-Reel、PosterVisor 已覆盖"agent + 领域工具或 skill + 可编辑 + 多产物"的主要组合。仅"用 Claude Code 或 Codex 写绘图代码"不构成贡献。
7. **PaperHarness 快照中 `tasks/figure`（含 `ops` 档）已实现，但未运行验证。** 有三处会污染消融：(a) `.paperharness/revisions/*/report.json` 对 agent 可读，code 与 render 档会泄漏检查结果；(b) `--renderer auto` 可能静默降为几何近似，文字类检查随之降为 warning；(c) `edge_anchors` 只产生 warning，连线错位不影响任何档的 verdict。另外 `ops` 档不禁用自由编辑。
8. **第一阶段建议。** 先封堵泄漏、固定 Playwright、单列连线指标；再以四档加因子化补充做 pilot（约 20–30 题 × 4 档 × 2–3 次）估计效应量。若要检出 15 个百分点的通过率差，独立设计约需每臂 170 题（推断，基准率 50%）。

## 2. 定位检验

### 2.1 逐句核对

| 用户原句 | 判断 | 依据 |
|---|---|---|
| "现成的他们都是用主要的生图模型" | 不成立作为总括；只对少数工作成立 | 分稿 01 §6.1（约 20 个方法型工作中生图为主 4 个）；分稿 02 §6.3(a)（34 个条目中生图为主 3 个，加 HKUDS Paper2Slides 共 4 个） |
| "我们是把 agent 接入到 coding 模型里面直接做" | 不构成差异，已有先例 | LiveFigure、FigTree、One Figure（分稿 01 §6.1）；Crafter 为多 agent 科研图 harness（笔记 figure_harness）；ResearchStudio-Reel 以 Claude Code 与 Codex 的 skills 构建多产物（笔记，分稿 02 仅核到仓库路径） |
| "这样更加方便编辑" | 部分成立：限于依赖更新、局部性与对象结构；人工编辑成本未测 | VAO-Bench；APEX（再生成的修改范围分数显著更低，VLM 评）；PosterMELD（Editable 二元标签）；分稿 02 §6.3(d) |

### 2.2 分方向的路线归类

样本偏向代码路线与近期工作（分稿 01 §6.1 已注明选择偏差），表中只能说明"已存在哪些路线"，不能用来估计各路线的占比。

| 方向 | 生图为主 | 混合 | 生图后再矢量化 | 代码（矢量）路线 |
|---|---|---|---|---|
| 论文到方法图 / 框架图 | [DiagrammerGPT](https://arxiv.org/abs/2310.12128)（LLM 规划 + 扩散）；[PaperBanana](https://arxiv.org/abs/2601.23265)；[DiagramRAG](https://arxiv.org/abs/2605.27931) | [AutoFigure](https://arxiv.org/abs/2602.03828)；[AutoFigure-Edit](https://arxiv.org/abs/2603.06674)（图标为位图） | [Crafter](https://arxiv.org/abs/2605.30611)（生图主干加 CraftEditor） | [FigTree](https://arxiv.org/abs/2609.01006)；[LiveFigure](https://arxiv.org/abs/2605.23527)；[GenGA](https://arxiv.org/abs/2608.05478)；[DiagramAgent](https://arxiv.org/abs/2411.11916) |
| 流程图与物理示意图 | [S1-Omni-Image](https://arxiv.org/abs/2606.24441)（统一模型，模型路线） | — | — | [One Figure](https://arxiv.org/abs/2610.06852)（draw.io XML）；[PhyDrawGen](https://arxiv.org/abs/2605.30512)（神经符号加确定性渲染）；[Draw with Thought](https://arxiv.org/abs/2504.09479)（mxGraph） |
| 图表、TikZ、SVG | — | [Chat2SVG](https://arxiv.org/abs/2411.16602)（LLM 模板加扩散优化） | [Chart2SVG](https://arxiv.org/abs/2608.26544)；[Back2Struct](https://arxiv.org/abs/2609.37016)；[VectorHarness](https://arxiv.org/abs/2609.13294)（仅矢量化段） | [Edit2TikZ](https://arxiv.org/abs/2608.13441)；[EdiTikZ](https://arxiv.org/abs/2609.01409)；[DeTikZify](https://arxiv.org/abs/2405.15306)；[ChartEdit](https://arxiv.org/abs/2505.11935)；[MatPlotAgent](https://arxiv.org/abs/2402.11453) |
| 论文到 poster | [Compo](https://arxiv.org/abs/2610.12230)（像素图输出）；[PosterHarness](https://arxiv.org/abs/2607.03006)（图像模型排版，真实图由代码替换） | [Any2Poster](https://arxiv.org/abs/2606.02915)（源图优先，生图可选）；[PosterMELD](https://arxiv.org/abs/2608.02218)（生图为可选开关） | — | [Paper2Poster](https://arxiv.org/abs/2505.21497)；[P2P](https://arxiv.org/abs/2505.17104)（HTML）；[PosterVisor](https://arxiv.org/abs/2609.17326)；[AutoDesign](https://arxiv.org/abs/2608.13560)；编辑类 [APEX](https://arxiv.org/abs/2601.04794)、[PROS](https://arxiv.org/abs/2609.01813) |
| 论文到 slides 与多产物 | [InfoVis](https://arxiv.org/abs/2610.16784)（图像级生成与编辑）；[HKUDS/Paper2Slides](https://github.com/HKUDS/Paper2Slides)（默认生图，许可未记录） | [SlideLab](https://arxiv.org/abs/2609.30294)（生成图放入视觉槽位） | — | [AutoPresent](https://arxiv.org/abs/2501.00912)；[ConvDeck](https://arxiv.org/abs/2609.00226)；[SLIDEFORGE](https://arxiv.org/abs/2609.03109)；[ResearchStudio-Reel](https://arxiv.org/abs/2607.04438)；[OmniPresent](https://arxiv.org/abs/2607.02590)（仅摘要） |

分稿 01 把"生图后再矢量化"与"混合"分开，本表照此。PosterMELD 的生图为可选开关，列入混合。

### 2.3 直接对比证据（方向不一，作者报告）

| 比较 | 结论 | 方向 | 来源 |
|---|---|---|---|
| ScImage：科学风格图，代码输出与直接栅格 | 代码输出总体更好；图像模型数值理解最弱 | 代码胜 | [ScImage](https://arxiv.org/abs/2412.02368)（分稿 01 §3.3） |
| AutoPresent（2025）：slides，程序化与端到端图像 | 程序化方法更优 | 代码胜 | [AutoPresent](https://arxiv.org/abs/2501.00912)（分稿 02） |
| PhyDrawGen：物理示意图 | 代码与符号路线的物理正确性胜 GPT-5-image 等基线 | 代码胜 | [PhyDrawGen](https://arxiv.org/abs/2605.30512)（分稿 01） |
| GENFIG1：Figure 1 生成，文生图与 SVG | 文生图设置整体优于 SVG；最弱的文生图设置也超过最佳 SVG 方法 | 生图胜 | [GENFIG1](https://arxiv.org/abs/2604.04172)（分稿 01 §3.3） |
| PaperBanana §6.2：统计图 | 生图在可读性与美观上占优；忠实度与简洁落后 | 分项 | [PaperBanana](https://arxiv.org/abs/2601.23265)（分稿 01） |
| VAO-Bench：像素、代码、agent 三范式 | 代码更擅长依赖更新；像素编辑器更快，视觉质量更高 | 分项 | [VAO-Bench](https://arxiv.org/abs/2610.16444)（分稿 01、04） |
| PosterMELD：GPT-Image-2 与 Codex+Skill | PRR 85.2% 对 82.8%；Universal 4.948 对 4.876；单请求 $0.18 对 $10.78（约 60 倍） | 生图质量略高；代码贵约 60 倍 | [PosterMELD README](https://github.com/imhaojie/PosterMELD)（分稿 02） |
| APEX：局部 API 编辑与再生成 | 再生成类（直接图像、XML）的修改范围分数显著更低（VLM 评） | 结构胜（编辑） | [APEX](https://arxiv.org/abs/2601.04794)（分稿 02） |
| SLIDEFORGE：图像优先基线 | 该基线 "recovers editability only post-generation" | 结构胜（编辑性） | [SLIDEFORGE](https://arxiv.org/abs/2609.03109)（分稿 02） |

ScImage 与 GENFIG1 在分稿 01 中并列且结论相反。两者任务设定不同（数值与结构，对 Figure 1 的忠实度与信息覆盖），不能合并为单一结论。

### 2.4 对改写定位的判断（推断）

同意改写方向，但需要具体化。建议的定位可写成三句：

- 结构化与代码表示在科研图和 poster 上已是主流之一；生图在视觉自由度上仍有优势；两路线的质量结论随任务与指标翻转（2.3）。
- 本工作的差异在于：在同一对象级表示上，对观测接口（图像、结构化报告、ID 叠加图）、操作接口（自由编辑与语义操作）、反馈类型（视觉、规则检查、VLM 批评）做受控消融，并度量连续多轮编辑中的局部性与一致性。
- 生图作为可替换的素材后端；它带来的编辑粒度问题（混合路线）纳入研究范围，但不作为主线。

应避免的三种说法：(a) "现有工作主要靠生图"；(b) "用 coding agent 写绘图代码本身就是新的"；(c) "代码路线更方便编辑"（需限定到依赖更新、局部性与对象结构，并给出测量）。

## 3. 相关工作全景

收录标准：与设想直接相关，或作为基线、反例与指标来源。每张表只列最相关的条目；v1 日期取分稿所列。

### 3.1 论文图生成（方法图、框架图）

| 工作 | v1 | 路线 | 与设想的关系 |
|---|---|---|---|
| [DiagrammerGPT](https://arxiv.org/abs/2310.12128) | 2023-10-18 | 生图为主 | 反例边界；栅格输出，不可编辑 |
| [PaperBanana](https://arxiv.org/abs/2601.23265) | 2026-01-30 | 生图为主（Critic 多轮） | 强生图基线；Overall 60.2（3 轮）、51.8（1 轮）、45.6（无 Critic），作者报告 |
| [DiagramRAG](https://arxiv.org/abs/2605.27931) | 2026-05-27 | 生图为主（检索加生图） | 近邻；无渲染闭环 |
| [AutoFigure-Edit](https://arxiv.org/abs/2603.06674) | 2026-03-03 | 混合 | "可编辑"先例，但不是纯代码；图标为位图 |
| [Crafter](https://arxiv.org/abs/2605.30611) | 2026-05-28 | 生图后再矢量化（多 agent harness） | 直接相关；完整 50.34，去 refinement loop 为 44.86（作者报告） |
| [FigTree](https://arxiv.org/abs/2609.01006) | 2026-09-01 | 代码（递归 SVG 程序加 render-critic） | 核心参照；1–10 分，完整 8.38，去 render-critic 为 7.86（作者报告） |
| [One Figure, Every Canvas](https://arxiv.org/abs/2610.06852) | 2026-10-05 | 代码（draw.io XML，分阶段 critic） | 核心参照；去掉全部 critic 为 87.04→61.85（作者报告） |
| [LiveFigure](https://arxiv.org/abs/2605.23527) | 2026-05-22 | 代码（PowerPoint 脚本加视觉诊断） | 最直接先例；人工编辑中位 8 步，17 步时 80% 的图可采纳；Nano Banana 的采纳率 24% 很可能是不改直接可用的比例，与 17 步口径不同（作者报告；核查见 neighbors_capability_matrix.md §2.2） |
| [GenGA](https://arxiv.org/abs/2608.05478) | 2026-08-05 | 代码（层级 SVG，素材由用户提供） | 提出 SIC 编辑简便性指标 |
| [PhyDrawGen](https://arxiv.org/abs/2605.30512) | 2026-05-28 | 代码（神经符号） | 物理正确性对照（作者报告） |
| [DiagramAgent](https://arxiv.org/abs/2411.11916) | 2024-11-18 | 代码（Plan、Code、Check Agent） | 含编辑任务；会议归属未核实 |
| [Compo](https://arxiv.org/abs/2610.12230) | 2026-10-08 | 生图为主（空间画布加 MMDiT） | 结构化中间表示加生成模型；产物为像素图 |

### 3.2 代码绘图：SVG、TikZ、矢量

| 工作 | v1 | 路线 | 与设想的关系 |
|---|---|---|---|
| [AutomaTikZ / DaTikZ](https://arxiv.org/abs/2310.00367) | 2023-09-30 | 代码 | 代码路线先例 |
| [DeTikZify](https://arxiv.org/abs/2405.15306) | 2024-05-24 | 代码加 MCTS（编译与感知奖励） | 编译与视觉反馈先例；MCTS 消融数值未核实 |
| [TikZilla](https://arxiv.org/abs/2603.03072) | 2026-03-03 | 代码（训练期 RL） | 人评较基座 +1.5–2 分（作者报告） |
| [Edit2TikZ](https://arxiv.org/abs/2608.13441) | 2026-08-13 | 代码（编辑基准） | 直接相关；专有模型平均编译成功率 75%（作者报告） |
| [EdiTikZ](https://arxiv.org/abs/2609.01409) | 2026-09-01 | 代码（SFT 加 RL 编辑） | 9B 模型人评高于 GPT-5.6-Sol（作者报告） |
| [Imperfect visual verification（TikZ 修改）](https://arxiv.org/abs/2606.15693) | 2026-04-09 | 代码加视觉 verifier | 反馈有效性证据；verifier F1 最高 0.815；仓库 404 |
| [Constrained iterative refinement（SVG）](https://arxiv.org/abs/2608.28678) | 2026-08-26 | 代码（渲染、VLM、结构化编辑） | 反面证据：VLM 自我纠错不足（无数字） |
| [IR4RL](https://arxiv.org/abs/2609.34587) | 2026-09-28 | 代码（RL，中间渲染奖励） | 训练式渲染反馈；数字未抽取 |
| [PairCoder++](https://arxiv.org/abs/2607.01883) | 2026-07-02 | 代码加工具链验证 | 编译错误作为验证信号（DaTikZ、Plot2Code 任务） |
| [RefineSVG](https://arxiv.org/abs/2607.27699) | 2026-07-30 | 代码（渲染、差分图、单轮修正，RL） | 训练式渲染闭环；多轮未解决（分稿 03 子任务报告） |
| [Editable Visual Design](https://arxiv.org/abs/2609.04034) | 2026-09-03 | 代码（原生 HTML/CSS 分层设计） | 近邻：编码 agent 写可编辑的原生设计 |
| [StarVector](https://arxiv.org/abs/2312.11556)；[OmniSVG](https://arxiv.org/abs/2504.06263) | 2023-12-17；2025-04-08 | 代码（SVG 生成） | 基线；仓库未核实 |

### 3.3 图表与图编辑

| 工作 | v1 | 路线 | 与设想的关系 |
|---|---|---|---|
| [MatPlotAgent](https://arxiv.org/abs/2402.11453) | 2024-02-18 | 代码加 GPT-4V 视觉反馈 | 直接相关；去视觉反馈 61.16→53.44（作者报告） |
| [METAL](https://arxiv.org/abs/2502.17651) | 2025-02-24 | 代码加分离式视觉与代码批评 | 分离批评比单一批评 +5.6%（作者报告） |
| [ChartEdit](https://arxiv.org/abs/2505.11935) | 2025-05-17 | 代码（编辑基准） | SOTA 59.96（作者报告）；仓库无许可证 |
| [ChartRevise](https://arxiv.org/abs/2609.38642) | 2026-09-29 | 代码（编辑协议） | 度量无关改动与耦合更新遗漏，指标定义可借鉴 |
| [SVGEditBench](https://arxiv.org/abs/2404.13710)；[V2](https://arxiv.org/abs/2502.19453) | 2024-04-21；2025-02-26 | 代码（SVG 编辑） | 整图 MSE，不度量无关改动 |
| [VAO-Bench](https://arxiv.org/abs/2610.16444) | 2026-10-12 | 评测（像素、代码、agent） | 核心证据：依赖更新代码胜，像素编辑器更快、视觉更好 |
| [VeriEdit-Bench](https://arxiv.org/abs/2610.04381) | 2026-10-03 | 评测（确定性；路线待核，见 C2） | 四轴确定性评测，区分任务完成与意外改动 |
| [Vector-Bench](https://arxiv.org/abs/2607.19056) | 2026-07-21 | 评测（SVG 指令编辑：改动与保持） | 对象级确定性保持率（Pres/UCR），单轮，40 个任务（已回读原文，见 editing_consistency_prior_art.md §1.2） |
| [SAGE](https://arxiv.org/abs/2607.01102) | 2026-07-01 | 结构化 IR 编辑（draw.io、Mermaid） | 保持为运行级通过或不通过，只有 3 次编辑，未报告保持率数值（见 editing_consistency_prior_art.md §1.1） |
| [Plottery](https://arxiv.org/abs/2610.14306) | 2026-10-09 | 代码与画布双向写回（Jupyter） | 双向同步机制；用户研究人数未核实 |
| [LayerWiseBench](https://arxiv.org/abs/2609.08657) | 2026-09-08 | 评测（图像编辑器，可见性约束） | 生图编辑局部性的对照（作者报告，mIoU 0.37–2.00%） |
| [确定性写回（GitOps 领域）](https://arxiv.org/abs/2609.00227) | 2026-08-31 | 写回机制（非科研图） | 统一 diff 应用率 96%，但约 14–20% 静默误用（作者报告） |

### 3.4 paper 到 poster、slides 与多产物

| 工作 | v1 | 路线 | 与设想的关系 |
|---|---|---|---|
| [Paper2Poster](https://arxiv.org/abs/2505.21497) | 2025-05-27 | 代码（python-pptx 渲染加 Painter–Commenter） | 原生 PPTX 路线；PaperQuiz 保留率 |
| [Any2Poster](https://arxiv.org/abs/2606.02915) | 2026-06-01 | 混合（HTML 加 Playwright，生图可选） | 文字确定性渲染；面板级 VLM 错误码 |
| [PosterVisor](https://arxiv.org/abs/2609.17326) | 2026-09-15 | 代码（语义–几何契约加检查点） | 与"约束检查与限定修复"最相关；笔记指出已有实现 |
| [AutoDesign](https://arxiv.org/abs/2608.13560) | 2026-08-13 | 代码（推断；设计 harness 由元优化器改进） | "harness 本身可优化"，与本设想相关 |
| [APEX](https://arxiv.org/abs/2601.04794) | 2026-01-08 | 代码（分层 API 编辑加 VLM 复核） | 最直接的编辑证据（作者报告） |
| [PROS](https://arxiv.org/abs/2609.01813) | 2026-09-01 | 代码（PPTX 诊断、用户确认、受控修复） | 唯一把用户确认设为修复门槛的工作（摘要） |
| [ResearchStudio-Reel](https://arxiv.org/abs/2607.04438) | 2026-07-05 | 代码（共享 bundle 到 PPTX、DOCX、HTML） | 最接近"三任务共享表示"；共享止于抽取层 |
| [OmniPresent](https://arxiv.org/abs/2607.02590) | 2026-07-01 | 代码（统一 HTML 表示） | 有一致性目标，无量化结果（仅据摘要） |
| [ConvDeck](https://arxiv.org/abs/2609.00226) | 2026-08-31 | 代码（JS 经 PptxGenJS，对话式阶段反馈） | 用两个 VLM 评审交叉以缓解自偏好 |
| [SLIDEFORGE](https://arxiv.org/abs/2609.03109) | 2026-09-02 | 代码（可执行 slide state，NL 编辑） | 结构化表示加 NL 编辑，最接近 |
| [ReDeck](https://arxiv.org/abs/2609.00194) | 2026-08-31 | 代码（HTML，逐步渲染接地细化） | 反馈粒度参照 |
| [InfoVis](https://arxiv.org/abs/2610.16784) | 2026-10-12 | 生图为主（图像级生成与编辑） | 反例；数据引擎依赖 PPTX |
| [SlideLab](https://arxiv.org/abs/2609.30294) | 2026-09-13 | 混合（生图入视觉槽位，加 LayoutDebugger） | 视觉检查回路的示例 |

PosterMELD 与 AutoPresent 的对比数字见 2.3。

### 3.5 agent harness 与 ACI

| 工作 | v1 | 路线 | 与设想的关系 |
|---|---|---|---|
| [SWE-agent](https://arxiv.org/abs/2405.15793) | 2024-05-06 | ACI 消融 | 去掉编辑命令 −7.7 pp，去掉 linter −3.0 pp（作者报告，单次运行） |
| [Agentless](https://arxiv.org/abs/2407.01489) | 2024-07-01 | 固定流水线 | 必要对照：先建立固定的生成、渲染、检查流水线 |
| [CodeAct](https://arxiv.org/abs/2402.01030) | 2024-02-01 | 可执行代码作为动作 | 支持直接写代码的动作空间（非绘图基准） |
| [AgentOccam](https://arxiv.org/abs/2410.13825) | 2024-10-17 | 收窄动作加精简观察 | 14.2% 到 34.7%（WebArena 190 题子集，作者报告） |
| [CanvasObs](https://arxiv.org/abs/2610.27176) | 2026-10-19 | 2D 画布的结构化观察 | 正确目标选择 16.5% 到 48.3%（作者报告） |
| [ASIL](https://arxiv.org/abs/2608.26991) | 2026-08-27 | 结构化状态加语义动作，替代截屏点击 | 比 LibreOffice UNO API 高 28–38 pp（作者报告） |
| [3DHarnessBench](https://arxiv.org/abs/2609.06535) | 2026-09-06 | 观测接口作为研究变量 | 与本设想最接近的接口消融（分稿 03 子任务报告，数值未抄录） |
| [How Far Can Coding Agents Go in Visual Generation?](https://arxiv.org/abs/2610.19025) | 2026-10-13 | 代码绘图的 harness 层级 | 含 "Generation without Visual Feedback"（§5.1.1），直接检验视觉反馈；数值未抄录 |
| [OmniHarness](https://arxiv.org/abs/2609.16057) | 2026-09-13 | 视觉生成 harness（符号策略） | 名称最接近，需核对是否含配图任务 |
| [Harness design（Anthropic）](https://www.anthropic.com/research/harness-design-long-running-apps) | 2026-03-24 | 生成者与评审者分离 | 同文称完整 harness 约为单次运行成本的 22 倍（$200 对 $9，作者报告）；无分离前后对照 |
| [Effective harnesses（Anthropic）](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) | 2025-11-26 | 外部化完成判据与进度文件 | 定性论述；无消融 |
| [SeaSlides](https://arxiv.org/abs/2608.03298) | 2026-08-04 | 结构化内容加模板渲染；三阶段反馈 | 语义与版式分离；HTML 与 Typst 两个后端 |

### 3.6 渲染反馈与 VLM 评审

| 工作 | v1 | 路线 | 与设想的关系 |
|---|---|---|---|
| [MLLM-as-a-Judge](https://arxiv.org/abs/2402.04788) | 2024-02-07 | 评审方法研究 | 成对比较与人接近；绝对打分与批量排序偏离（摘要） |
| [ChartJudgeBench](https://arxiv.org/abs/2609.24210) | 2026-09-21 | 评审器可靠性（chart-to-code、编辑） | 位置偏差、过度判"接受"等系统性缺陷（作者报告） |
| [DEEPCHART](https://arxiv.org/abs/2608.26757) | 2026-08-27 | VLM rubric 评审（数据科学图表） | 条目准确率 94.1%，κ 0.852（作者报告；样本数冲突，见 C4） |
| [UML 箭头方向](https://arxiv.org/abs/2607.02853) | 2026-07-03 | VLM 读取箭头方向 | 箭头反转后平均下降 33.48%（作者报告）；连线方向交给规则检查 |
| [BLINK](https://arxiv.org/abs/2404.12390) | 2024-04（日期未经 API 核对） | 空间与感知 VQA | 人类 95.70%，GPT-4V 51.26%（摘要） |
| [SVGFaith](https://arxiv.org/abs/2611.06048) | 2026-11-04 | 忠实度指标元评测 | 空间关系与属性绑定较弱（作者报告） |
| [SVG-Score](https://arxiv.org/abs/2609.03806) | 2026-09-03 | 文本到 SVG 的人类对齐指标 | CLIP 类指标对颜色、数量、空间错误不敏感（作者报告） |
| [WebGen-Agent](https://arxiv.org/abs/2509.22644) | 2025-09-26 | 截图评审与 GUI 测试分开消融 | 截图主要抬外观，GUI 测试主要抬功能（作者报告） |
| [SceneCraft](https://arxiv.org/abs/2403.01248) | 2024-03-02 | 3D 渲染内层循环 | 去掉后约束分下降 38.4（作者报告） |
| [Self-Refine](https://arxiv.org/abs/2303.17651) | 2023-03-30 | 同源自评修正 | 反馈与修改同源；不能只用模型自评作停止条件 |
| [Mutation 检验评审器](https://arxiv.org/abs/2608.14315) | 2026-08-14 | 注入语义缺陷检验 LLM 评审器 | 评审器校准方法 |
| [ReDeck](https://arxiv.org/abs/2609.00194) | 2026-08-31 | 逐步渲染观测（溢出、重叠、裁切） | 以观测替代整体评语；目前只有设计论证 |

### 3.7 评测指标（基准的可获得性见 6.3）

| 工作 | v1 | 路线 | 与设想的关系（可用指标） |
|---|---|---|---|
| [VAO-Bench](https://arxiv.org/abs/2610.16444) | 2026-10-12 | 评测（像素、代码、agent） | 依赖更新与内容保留；作者自定义，依赖集需人工标注（推断） |
| [ChartRevise](https://arxiv.org/abs/2609.38642) | 2026-09-29 | 评测协议（代码） | gratuitous changes 与 missed coupled updates；数据与代码未核实 |
| [Edit2TikZ](https://arxiv.org/abs/2608.13441) | 2026-08-13 | 评测（代码，TikZ） | 请求完成度与无关内容保留；TikZ，与 SVG 表示不同 |
| [GenGA](https://arxiv.org/abs/2608.05478) | 2026-08-05 | 指标（SVG） | SIC 编辑简便性；作者称与人工成本相关，未独立验证 |
| [VectorHarness-Bench](https://arxiv.org/abs/2609.13294) | 2026-09-09 | 评测（矢量化） | 原生对象占比与关系保持；作者自定义 |
| [PosterMELD](https://github.com/imhaojie/PosterMELD)（README） | 2026-08-03 | 指标（poster） | PRR、CHE、Universal；分母不同（README 自述） |
| [Paper2Poster](https://arxiv.org/abs/2505.21497) | 2025-05-27 | 评测（poster） | PaperQuiz 信息保留；依赖 VLM 读者，作者称含 brevity penalty |
| [SlideGen](https://arxiv.org/abs/2512.04529) | 2025-12-04 | 指标（slides） | GAD 几何感知密度；作者报告与人工一致，需独立复核 |

## 4. 与本设想的重叠与空白

### 4.1 有证据支持的重叠（已有相近工作）

- coding agent 写科研图并做渲染反馈：LiveFigure、FigTree、One Figure、PosterVisor、Paper2Poster（分稿 01、02）。
- 科研图、TikZ、SVG、图表的编辑基准与评测：Edit2TikZ、EdiTikZ、ChartEdit、ChartRevise、SVGEditBench、VeriEdit-Bench、VAO-Bench（分稿 01、04）。
- 结构化表示加自然语言编辑：APEX、SLIDEFORGE、Talk to Your Slides、SAGE、MM-SVGEdit（分稿 02、04）。
- 多产物共享素材：ResearchStudio-Reel（共享止于抽取层）、OmniPresent（仅摘要）（分稿 02）。
- 图像路线与代码路线的直接对照：ScImage、AutoPresent、GENFIG1、PaperBanana §6.2、VAO-Bench、PosterMELD（分稿 01、02）。
- 渲染反馈的消融：One Figure、PaperBanana、Crafter、FigTree、MatPlotAgent、METAL、WebGen-Agent（分稿 01、03）。
- 确定性写回与双向编辑：GitOps 领域的片段替换（2609.00227）、Plottery、Sketch-n-Sketch（2019，分稿 04）。
- 结构化观察与语义动作：CanvasObs、ASIL（分稿 04）。

笔记指出的新颖性风险同样有效：Crafter 本身就是"生图 harness"的反例；ResearchStudio-Reel 与"已有 agent 加领域 skills 加多产物"高度重叠；PosterVisor 已有"论文依据、语义与几何约束、限定修复、受影响约束复查"（figure_harness 笔记）。

### 4.2 有证据支持的空白（检索范围内未见；"未见"不等于"不存在"）

- 绘图领域中，观测接口、操作接口与反馈类型的分离消融。分稿 03 §4.5 列为"仍缺证据"；§4.3 未找到规则检查与 VLM 批评的定量对照；分稿 01 §4 指出"几乎没有直接的头对头消融"。
- 同模型、同预算下"无渲染反馈对有渲染反馈"的独立对照，以及修改回归率与过度修改率（分稿 03 §4.5）。
- 跨产物（图到 poster）一致性的量化指标。分稿 02 §4.3 称"没有任何一篇报告跨产物一致性的量化指标"。
- 测量用户编辑时间或次数的 poster 与 slides 编辑研究（分稿 02 §5 末尾、§6.2）。
- best-of-N 加视觉 verifier 的 N、成本、收益曲线（分稿 03 §4.4，未找到已核实的论文）。
- 多轮（自然语言加手动）编辑的代码路线科研图基准。分稿 01 §6.3 称窗口内检索"未见直接对应"；分稿 04 的多步编辑只见 Edit2TikZ 一例，且与分稿 01 冲突（C1）。

### 4.3 推断（需实验验证）

- 空白可能在混合路线的编辑协议：AutoFigure-Edit、Crafter 的编辑粒度受分割或矢量化质量限制。若先以代码定义结构、让生图只出局部素材，编辑性可能更好（分稿 01 §6.3）。
- Harness 的价值可能在经验复用，即"适用条件、失败症状、修复操作、观测结果"的记忆。科研图上尚未见以跨任务复用为主要贡献的工作。但笔记认为这条主线"不足以单独支撑新颖性"，且 RPent 的记忆实现有已知缺口（7.3）。
- 连续修改的一致性更可能依赖稳定 ID、编辑事务与回归检查，而不是 agent 的记忆（分稿 03 §7.2）。
- 优化式渲染（Penrose 类）的随机性与连续编辑的稳定性可能冲突（分稿 04 §3.4、§8.3）。
- 图表与图的"可编辑"需要区分组件级（文字、框、箭头）与素材级（位图图标）（分稿 01 §6.1）。

## 5. harness 设计依据

### 5.0 平台挂载点（分稿 03 §2；Claude Code 依据官方文档，Codex 依据本地 CLI 与源码）

| 挂载点 | Claude Code 与 Agent SDK | Codex | 对本框架的含义 |
|---|---|---|---|
| 渲染与检查作为工具输出 | 进程内 SDK MCP 工具（`create_sdk_mcp_server`）；工具结果可含 image 块 | 经 MCP（HTTP 或 stdio）接入；图像结果是否进入模型未核实 | 当前渲染放在 toolkit 的 `observe()` 中，两平台共用，建议保持 |
| 自动渲染 hook | PostToolUse 可用 `updatedToolOutput` 替换结果；`additionalContext` 超过 10,000 字符改写为文件，仅给 2,000 字符预览 | PostToolUse 源码中未见替换结果的字段，只能注入文本或阻断 | 不把渲染主路径放进 hook；hook 只用于门禁（见 5.3） |
| hook 生效条件 | `--bare` 跳过 hooks；PaperHarness 的 Claude 规划器设 `setting_sources=[]`（`planner/claude_code.py:86`），设置文件中的 hooks 不会加载（代码阅读推断） | hook 需要受信；`--dangerously-bypass-hook-trust` 仅限已审核的自动化 | 若要用 hook，须经 SDK 选项直接传入（推断，参数名未核实） |
| 预算与回合 | `--budget-usd`（`cli/main.py:94`）与 SDK 的 `max_turns`、`max_budget_usd` | 按回合截断（`planner/codex.py:142,162–170`）；无预算参数 | 同预算对照在 Codex 上只能按回合近似 |

设计原则（来自 Harness VLA 与笔记）：完成判定以环境为准。RPent 的 solved 取自环境的 terminated 状态，而不是 planner 的文本（笔记 `harness_vla_memory_notes.md`），与本框架的 verdict 与 finish 分离一致。Harness VLA 的"学习"是外部经验文件，不是训练（[论文](https://arxiv.org/html/2607.08448v5)；笔记）。

### 5.1 状态表示

证据：
- 截图单独使用时表现较低。OSWorld 中 GPT-4o 截图 5.03%，a11y 树 11.36%（作者报告）。SeeAct 中 HTML 文本选择 39.1，图像标注 20.3（作者报告）。Set-of-Mark 的增益小且不稳定（VisualWebArena 中相对同模型其他视觉输入约 +1.4 pp，单次运行，分稿 03 §5.1）。
- 矢量图的对象树可直接取自源结构，无需像素解析；matplotlib 与 TikZ 需要在渲染时导出 ID 映射（分稿 03 §7.2，推断）。
- 稳定 ID 是编辑保持的前提。Excalidraw 的官方 schema 规定编辑保留 id，复制粘贴生成新 id；Figma 的节点 id 在文档内唯一（分稿 04 §2）。
- 布局稳定性：Graphviz 的 [`pin`](https://graphviz.org/docs/attrs/pin/) 可固定节点位置（分稿 04 §6.1）。

建议（对 PaperHarness）：
- 状态 = 源码（真源）+ 对象树（来自 `id` 与 `data-ph-role`，编辑后 ID 不变）+ 运行时几何（Playwright 测量的 bbox 与连线端点）+ 渲染 PNG（审美与全局）+ 可选的 ID 叠加图。现有 `scene.json`、`report.json`、`render.png`、`overlay.png` 已覆盖这些。
- 补一个缺口：编辑后显式检测 ID 变化。`diff_scenes` 会把改名计为"删除加新增"，应单独报告。
- `inspect` 档的 scene 摘要只返回按角色计数（`canvas/toolkit.py:190`）；对象细节需要调用 `inspect_objects`（上限 200 个）。两者都计入上下文成本。

### 5.2 操作暴露

证据：
- SWE-agent：去掉编辑命令（改用 shell 编辑）−7.7 pp，去掉 linter 门 −3.0 pp；观察窗口 100 行优于 30 行（−3.7 pp）与整文件（−5.3 pp）。单一配置、单次运行，无显著性检验（作者报告，分稿 03 §3.1）。
- 收窄动作空间：AgentOccam 从 14.2% 经去除低效用动作 25.8%、禁用滚动 30.0%，到精简观察 34.7%（作者报告，WebArena 190 题子集）。
- 语义动作对原始接口：ASIL 比 LibreOffice UNO API 高 28–38 pp；CanvasObs 的正确目标选择从 16.5% 到 48.3%（作者报告）。
- 写回：片段级替换优于整文件重写。GitOps 领域报告统一 diff 应用率 96%，但约 14–20% 静默误用；整文件重写可能静默丢字段（作者报告，推断适用于 SVG）。Diff-XYZ 报告 search-replace 对较大模型最好，小模型获益少（作者报告）。

现状（代码阅读，`tasks/figure/ops.py`）：
- `ops` 档注册 6 个 ID 寻址操作：`set_text`、`set_attributes`、`move_objects`、`delete_objects`、`add_node`、`connect`。每次操作都经 `observe()` 渲染与检查；未知 ID、重复 ID、受保护属性会返回结构化错误。
- 局限一：`move_objects` 不重路由相连的边（其 docstring 自述，`tasks/figure/ops.py:111`）。移动节点后，连线端点检查只产生 warning（见 6.1）。
- 局限二：重新序列化会归一化格式（自闭合标签写法、XML 声明等），文件不再逐字节保持；对象级指标不受影响。
- 局限三：`ops` 不禁用自由编辑。提示词写明"无法表达的修改直接编辑文件"（`tasks/figure/prompts/system.py:59–63`），因此这一对比测的是"增加操作接口"，而不是"强制操作接口"。

建议：
- 增加"强制操作"臂（禁用 Edit、Write，只留语义操作），与"可选操作"臂对照；记录两者的使用比例（`tool_calls` 已记录）。
- 每次操作返回受影响对象的前后状态（ID 级 diff）与当场的检查结果（推断，参照 SWE-agent 的编辑回显）。
- 大图的观察分页：按对象或区域查询，不整段注入（分稿 03 P3）。

### 5.3 渲染反馈与 VLM 评审

证据（作者报告，多为"去掉某组件"的消融）：
- One Figure：完整 87.04；去掉全部 critic 61.85；去掉 parse critic 63.33；去掉 layout critic 60.00；直接提示 50.74（分稿 01 §4）。
- PaperBanana：3 轮 60.2；1 轮 51.8；无 Critic 45.6。
- Crafter：完整 50.34；去 refinement loop 44.86；去 directive critic 45.30；去 plan exploration 41.78；去 corrective layer 41.44（分稿 01 §2.5）。
- FigTree：完整 8.38 对去 render-critic 7.86。MatPlotAgent：61.16 对 53.44（去视觉反馈）。SceneCraft：去掉内层循环后约束分下降 38.4。
- WebGen-Agent：加截图反馈后准确率 +0.7、外观 +0.6；加 GUI 测试后准确率 +3.3，但外观从 3.6 降到 3.4（分稿 03 §4.2）。

注意：多数消融移除的是整个组件，没有分离"视觉图、规则检查、VLM 批评"（分稿 01 §4 注意 1）。

VLM 批评的可靠性：
- 成对比较与人接近，绝对打分与批量排序偏离（MLLM-as-a-Judge，摘要）。
- ChartJudgeBench 报告位置偏差与过度判"接受"（作者报告）。自偏好在文本场景有证据（2404.13076，分稿 03）。
- TikZ 视觉 verifier 的 F1 最高 0.815（作者报告）。
- 空间关系与箭头方向是稳定弱点：BLINK 中人类 95.70% 对 GPT-4V 51.26%；UML 箭头反转后平均下降 33.48%（作者报告）。
- 迭代不总是有效：约束迭代 refinement 显示 VLM 的自我纠错不足（2608.28678，无数字）。

建议：
- **hooks 自动渲染：不建议作为主路径。** 渲染已在 `observe()` 中随每次编辑发生，无需 hook；而且 hook 存在平台不对等（5.0）。hook 更适合做门禁，例如拒绝写入 `.paperharness/`、拒绝非法 ID。若用于附加 Claude 专属摘要，须在所有档位对称使用，否则破坏可比性。
- **VLM 批评的用法：**
  1. 只判语义与审美；几何、连线、重叠、溢出、对齐交给确定性检查（`FIGURE_CHECKS` 已如此设计）。
  2. 输出二值 rubric，并引用对象 ID。
  3. 由独立上下文或独立模型执行，不由生成 agent 自评。
  4. 用人工标注子集量化假阳性与假阴性，不默认其可靠。
  5. 不作为 `finish` 的唯一门槛。当前守卫依赖确定性检查，但两次拒绝后会放行（`tools/toolkit.py:41`）。
  6. 若做 best-of-N 选优，应与 verifier-free 选择比较（如 CAD consensus，2608.09706，分稿 03 子任务报告，未核实）。

### 5.4 连续编辑的一致性

证据：
- 局部性与无关改动：ChartRevise（gratuitous changes、missed coupled updates）；Edit2TikZ（请求完成与无关内容保留）；SAGE（无关元素保持）；VAO-Bench（依赖更新）；VeriEdit-Bench（请求执行量与意外改动位置）。
- 先例依赖：[Precedent or Intent?](https://arxiv.org/abs/2610.38244) 报告代码 agent 在 5,625 次试验中 359/360 次遵循仓库先例；同目录的本地文件带来 96% 的采纳率，兄弟资源文件仅 4%（作者报告，代码领域）。这既是一致性的来源，也可能传播错误（推断）。
- 约束与检查点：PosterVisor 用契约与检查点防止修复回归（分稿 02 §3.6）；PROS 主张诊断、用户确认、受控修复分开评测，并报告 14.8% 的已接受目标结果下降（作者报告）。
- 布局稳定：Graphviz `pin`、ELK `interactive` 选项；动态图的 mental map 文献（Misue 等，1995；Archambault 与 Purchase，全文未读，分稿 04 §6.1）。
- 现有 poster 复用是整图复制：`import_figure` 把 SVG 复制到 `assets/`，返回 `<img>` 标签，并记录 `matches_latest_revision`（`tasks/poster/toolkit.py`）。代码阅读未见自动同步机制；图更新后 poster 不会跟随变化，也不是对象级共享。

建议（PaperHarness）：
- 每轮记录"目标集与实际改动集"（`preservation` 与 `off_target_changes` 已实现，`session/runner.py:112,195`）。
- 增加依赖集标注（哪些对象应同步变化），计算耦合更新召回（推断，参照 ChartRevise、VAO-Bench）。
- 回归检测：编辑后相对前一修订新增的 error 数（需逐修订比较 `report.json`）。分稿 03 指出"修改回归率与过度修改率"缺证据。
- 布局保持：未编辑对象的坐标保持不变；`move_objects` 之后的连线需要重路由，目前没有这一步。

## 6. 第一阶段实验建议

### 6.1 PaperHarness 现状核对（代码阅读，快照 2026-11-08 21:57；未运行）

| 检查项 | 现状 | 位置 | 对实验的影响 |
|---|---|---|---|
| 任务包 | `tasks/figure` 与 `tasks/poster` 已存在；按代码应可通过 `--task figure` 解析 | `tasks/figure/spec.py:34`；`tasks/poster/toolkit.py` | 可以开始 pilot，但需先跑通一次端到端 |
| ops 档 | `semantic_ops=True` 时注册 6 个 ID 寻址操作；自由编辑仍可用 | `tasks/figure/toolkit.py:21–24`；`tasks/figure/prompt_bundle.py:23–24` | ops 对比的是"增加操作接口"（见 5.2） |
| 读取泄漏 | `read_roots` 包含整个 workspace 根，`.paperharness/revisions/rNNN/` 下的 `scene.json`、`report.json` 可被 `read_text_file`、`list_dir` 以及 Claude 的 Read、Glob、Grep 读取；`protected` 只拦截写入 | `tasks/figure/spec.py:63,65`；`tools/common.py:26,28–40`；`planner/claude_code.py:52,82`；`canvas/workspace.py:5–13`；`tasks/figure/prompts/system.py:17` | code 与 render 档可能拿到检查结果，档位差异被污染。pilot 前须封堵（例如把 revisions 移出 agent 可读目录，或拒绝该路径的读取），并用 `transcript.jsonl` 审计 |
| 渲染器 | `--renderer auto` 依次尝试 Playwright、cairosvg、null；后两者几何为 approx，文字类检查降为 warning | `canvas/render.py:285–307`；`canvas/checks.py:150`；`cli/main.py:88` | 实验须固定 `--renderer playwright`，并核对最终修订 `report.json` 中 `geometry` 为 `exact`（`RunRecord.verdict` 本身不含 geometry）。本机默认位置未找到 Playwright 浏览器缓存（`~/.cache/ms-playwright`，`PLAYWRIGHT_BROWSERS_PATH` 未设置），auto 很可能降级，需先验证 |
| 几何测量与 rasterize | Playwright 无论 `rasterize` 取值都测量盒子；cairosvg 与 null 不测量 | `canvas/render.py:148,197–220`；`canvas/svg.py:170` | 同一渲染器下四档的 verdict 可比 |
| 连线检查 | `edge_anchors` 的发现全部为 warning；`edge_references` 只检查端点 ID 是否存在（error）；verdict 的 `passed` 只看 error；`move_objects` 不重路由边 | `canvas/checks.py:285–310`；`tasks/figure/ops.py:110–111`；测试 `tests/unit_tests/paperharness/canvas/test_checks_and_diff.py:59` | 连线几何错位不会使任何档的 verdict 失败。实验应单列 `edge_anchors` 的 warning 数，或预先注册"连线 warning 计为失败"的严格口径 |
| finish 守卫 | `strict_finish`（inspect、ops）对 success 最多拒绝 2 次，之后放行 | `tools/toolkit.py:41,238–247` | 分析以 verdict 为准，不以 agent 声明为准；拒绝次数从 `trace.jsonl` 的 `finish_refused` 统计 |
| 修订与人工编辑 | 修订带 action（baseline、manual_edit、verdict、final，以及工具名）；会话之间的手动修改记为 manual_edit；会话中途的手动修改会并入下一次工具修订（代码阅读推断） | `canvas/toolkit.py:95–138`、`:140–147` | 迭代次数只计 agent 工具动作；人工编辑次数在回合之间统计 |
| 观察体量 | inspect 档的 scene 只返回按角色计数；报告最多 25 条发现；图像每次修订 1–2 张 | `canvas/toolkit.py:173–193` | 各档 token 成本不同，需记录 usage 与 elapsed_s |
| 预算 | Claude 有 `--budget-usd`；Codex 只按回合截断 | `cli/main.py:94`；`planner/codex.py:142,162–170` | 同预算对照在 Codex 上只能按回合近似 |
| 文档与测试 | `docs/`（`canvas/scene.py:4` 引用的 `docs/representation.md`）与 `README.md`（`pyproject.toml:9` 引用）不存在；tests 覆盖工具契约、checks 与 diff，未覆盖 ops、profile 阶梯与泄漏 | `tests/unit_tests/` | 缺 README 时 setuptools 构建可能失败（推断）；ops 与泄漏需补测试 |

补充：四档共用同一份表示契约（`tasks/figure/prompts/system.py:25–33`），只有反馈与工具不同，这对公平性有利。`ops` 与 `inspect` 的守卫都依赖确定性检查；code 与 render 档不做守卫。

### 6.2 四档阶梯与因子化补充

| 档 | agent 看到的反馈 | 可调用的工具（代码现状） | 待检验的假设（推断） |
|---|---|---|---|
| code | 仅 parse 与 render 错误 | render、restore_revision、文件读写、finish；有论文时加论文工具 | 基线（无视觉、无检查） |
| render | 加渲染 PNG | 加 view_revision | 视觉反馈的效应（对比 code） |
| inspect | 加 scene 摘要、检查发现、ID 叠加图、finish 守卫 | 加 inspect_objects、diff_revisions | 结构化状态与守卫的效应；四项捆绑，需拆开 |
| ops | 同 inspect | 加 6 个语义操作（自由编辑仍可用） | 操作接口的效应（对比 inspect）；需"强制操作"臂才能干净比较 |

四档之外的因子化补充（建议，推断）：
- render 加 report：只加检查发现与 scene 摘要，无叠加图、无守卫。区分"结构化报告"与"图像"。
- render 加 overlay：只加 ID 叠加图。
- inspect 去掉守卫（关闭 strict_finish）：区分守卫的作用与成本。
- ops 强制臂（禁用 Edit、Write）：检验"强制操作"。

各档的工具数量与描述长度不同，应记为协变量；必要时加入无关功能的占位工具做长度匹配（推断）。

与 figure_harness 笔记的五臂对应：
- 笔记臂 1（现成 agent 加同样工具）约等于 code。
- 笔记臂 2（加静态 skills）：当前所有档都包含 guides（`svg_conventions.md`、`figure_style.md`，提示词要求先读），因此 skills 没有被隔离，需要新增"无 guides"臂（推断）。
- 笔记臂 3（加结构化状态、执行检查、局部修复，无记忆）约等于 inspect；局部修复的操作化见 ops。
- 笔记臂 4（完整方法加记忆）：第一阶段不做，memory 默认关闭。
- 笔记臂 5（同预算重复生成或挑选）：代码中没有 best-of-N 运行器，需要新增。

假设（推断，供预注册）：
- H1 通过率：inspect > render > code（生成任务）。
- H2 局部性：强制操作 > inspect > render > code（编辑任务的保持率与无关改动）。
- H3 claim–verdict 不一致率：严格档更低，但成本更高（拒绝次数）。
- H4 图像与报告：两者各自对增益的贡献需分开估计。

### 6.3 基准与数据集（可获得性与许可证以分稿核实的情况为准）

| 基准 | 任务 | 规模（分稿） | 获取与许可 | 用途 |
|---|---|---|---|---|
| [Edit2TikZ](https://arxiv.org/abs/2608.13441) | TikZ 编辑：完成度与无关内容保留 | 1,548 样本，14 个 MLLM | 代码 [Solunny/Edit2TikZ](https://github.com/Solunny/Edit2TikZ)，Apache-2.0（gh 核实）；数据"将发布"，未核实 | 编辑局部性主基准候选；但它是 TikZ，PaperHarness 是 SVG（见 6.1） |
| [EdiTikZ / DaEdiTikZ-Bench](https://arxiv.org/abs/2609.01409) | TikZ 编辑（训练式对照） | 690 例人工精修 | 代码 [NL2G/EdiTikZ](https://github.com/NL2G/EdiTikZ)，**未声明许可证**；论文 CC BY-SA 4.0 | 上界参照；不宜直接复用代码 |
| [ChartEdit](https://arxiv.org/abs/2505.11935) | 图表代码级与图级编辑 | 1,405 条指令，233 张图 | [xxlllz/ChartEdit](https://github.com/xxlllz/ChartEdit)，**未声明许可证** | 图表编辑对照（非 SVG） |
| [VeriEdit-Bench](https://arxiv.org/abs/2610.04381) | 结构化资产的确定性编辑 | 1,740 例（分稿 04） | [flare200020/VeriEdit-Bench](https://github.com/flare200020/VeriEdit-Bench)，MIT（gh 核实，2026-10-03 推送）；路线分类待核（C2） | 确定性局部性评测候选 |
| [SVGEditBench V1](https://arxiv.org/abs/2404.13710) | SVG 编辑（6 类任务） | 未抽取 | [mti-lab/SVGEditBench](https://github.com/mti-lab/SVGEditBench)，MIT（gh 核实；最后推送 2024-10） | SVG 编辑基线；无局部性度量，需自加 |
| [Vector-Bench](https://arxiv.org/abs/2607.19056) | SVG 指令编辑：改动与保持 | 40 个任务、202 处标注修复 | [yug-space/vector-edit-gym](https://github.com/yug-space/vector-edit-gym)，MIT（GitHub API） | 单轮 SVG 保持率先例，UCR 定义可直接沿用 |
| [FigCodeBench](https://arxiv.org/abs/2610.10066) | 图到代码复现 | 未抽取 | [zijianchen98/FigCodeBench](https://github.com/zijianchen98/FigCodeBench)，MIT（gh 核实；2026-10-13 推送） | 首次生成质量 |
| [FigureBench](https://arxiv.org/abs/2602.03828) | 长文本到科学插图 | 3,300 对 | 代码 [ResearAI/AutoFigure](https://github.com/ResearAI/AutoFigure)，MIT（gh 核实）；数据许可未核实 | 生成端；AutoFigure 可作为混合基线候选（未运行） |
| [APEX-Bench](https://arxiv.org/abs/2601.04794) | poster 编辑指令 | 514 条指令，59 对 | 代码 [Breesiu/APEX](https://github.com/Breesiu/APEX)（论文链接，未克隆）；数据未核实 | 阶段二 poster 编辑 |
| [ChartRevise](https://arxiv.org/abs/2609.38642) | 图表精确编辑协议 | 92,438 条记录（分稿 04 摘要） | 数据与代码未核实 | 指标定义参照 |
| [PPTC](https://arxiv.org/abs/2311.01767) | 多轮 PPT 创建与编辑（API 调用） | 未核实 | [gydpku/PPTC](https://github.com/gydpku/PPTC)（论文链接，许可未核实） | 多轮编辑的非视觉参照 |
| [X+Slides](https://arxiv.org/abs/2606.19256) | 受众条件化 slides | 113 主题，8,133 probes | [OpenDataBox/X-SlidesBench](https://github.com/OpenDataBox/X-SlidesBench)（论文链接，许可未核实） | 阶段二 slides 评测 |
| [Paper2Poster / PaperQuiz](https://arxiv.org/abs/2505.21497) | poster 信息保留 | 100 篇（PosterVisor 引用） | 代码 [Paper2Poster/Paper2Poster](https://github.com/Paper2Poster/Paper2Poster)（README 已读；许可分稿未记录） | 阶段二 poster 基线 |
| [PosterMELD](https://arxiv.org/abs/2608.02218) | poster 生成（代码路线的候选基线） | README 表 | [imhaojie/PosterMELD](https://github.com/imhaojie/PosterMELD)，MIT（README 已读） | 阶段二基线与指标 |

许可注意：
- Edit-Banana 为 AGPL-3.0（gh 核实，分稿 01 §5.1），只能作为对比引用；若直接使用其代码，需按 AGPL 评估。
- 下列仓库未声明许可证，默认不宜复用或再分发，只能作为研究内运行的基线，需确认：LiveFigure、FigTree、ChartEdit、ChartMimic、EdiTikZ、ScImage、FigMirror、TikZilla（分稿 01、04）。
- 生图路线缺少可直接运行的开源基线：分稿中的 PaperBanana、DiagramRAG 均未给出可访问仓库。可替代的是 HKUDS/Paper2Slides（许可未记录），以及分稿引用的商用生图接口（GPT-Image-2、Nano Banana Pro），需注明可得性与成本。

### 6.4 指标

| 指标 | 计算方式 | 现有字段 | 注意 |
|---|---|---|---|
| verdict（主结果） | 最终修订的 passed（无 error） | `RunRecord.verdict`；`report.json` 的 geometry | 只在 geometry 为 exact 时可比；另报 warning 数 |
| 连线错位 | `edge_anchors` 的发现数 | `report.json` 的 findings | 不计入 verdict，需单列（6.1） |
| claim–verdict 不一致 | agent 报 success 但 verdict 未通过 | `agent_finish` 与 `verdict` | 量化守卫的作用与局限 |
| 守卫拒绝次数 | `finish_refused` 次数 | `trace.jsonl` | 守卫的成本 |
| 局部性与保持率 | 非目标对象中未改动的比例；`off_target_changes` | `rounds[].edit`、`metrics.session_edit`（`preservation`） | 目标需预先标注（`--edit-target`）；ID 变化计为删除加新增 |
| 耦合更新召回 | 应同步变化的对象中被正确修改的比例 | 无（需新增依赖标注） | 参照 ChartRevise、VAO-Bench |
| 回归率 | 编辑后相对前一修订新增 error 的比例 | 逐修订比较 `report.json`（需脚本） | 分稿 03 指出缺证据 |
| 人工编辑次数与时间 | 达到可接受结果所需的人工修改次数与时间 | `manual_edit` 修订（回合之间）；时间需人工记录 | 需人工实验协议；会话中途的手动修改无法可靠归因 |
| 工具与迭代 | render 次数、各工具计数 | `tool_calls`、`trace.jsonl` | 排除 verdict、final、baseline 修订 |
| 成本与延迟 | 墙钟时间、tokens、Claude 的 total_cost_usd | `elapsed_s`、`planner_stats` | 各档工具描述长度不同，记为协变量 |
| 成对偏好（人或 VLM） | 胜、平、负 | 无（外部） | 见 6.6 |

### 6.5 对照组与公平性

- 同一 planner、模型、effort、max_turns、预算、renderer（playwright）、论文与指令；只改变档位。
- 任务规格（需求清单、必需标签）写入所有档的提示词，只改变反馈与工具。
- 泄漏封堵后，用 `transcript.jsonl` 审计 code 与 render 档是否读取了 `.paperharness/`；读取过的样本按预先注册的规则剔除或计为失败。
- 同预算 best-of-N：每档各跑 N 次，按 verdict 选优（或用 verifier-free 选择），总成本与更丰富的档对齐。分稿 03 §4.4 未找到已核实的同类对照，这一对照本身有价值。
- 生图基线：同一论文与指令，用生图模型生成，用同一判据（成对偏好加人工）评测。编辑对比按 APEX 的分类使用"再生成"，若可用也用局部重绘。生图输出没有对象级 verdict 与 preservation，需用成对评估或像素级指标替代（推断）。
- 混合基线：AutoFigure（MIT 代码，混合路线，未运行）。
- 数据划分：按论文划分开发集与测试集，同一论文的多图与 poster 不跨集合（figure_harness 笔记的建议）。
- 不把 agent 自评作为真值（figure_harness 笔记）。
- 随机性：每个题目至少运行 2–3 次，并报告方差（推断）。

### 6.6 样本量与评审协议

样本量（推断，标准两比例公式，基准率 50%，α = 0.05 双侧，检验力 0.8，未用任何实验数据）：
- 检出 10 个百分点的差异：每臂约 385 题。
- 检出 15 个百分点的差异：每臂约 170 题。
- 配对设计（同一题在两档中都运行）可减少所需题数，但取决于不一致对的比例，需要 pilot 估计。
- 成对偏好要检出 60/40：约 190 对。

pilot（推断）：20–30 题 × 4 档 × 2–3 次，估计效应量、不一致率与单次成本。

评审协议（推断，依据分稿 01 与 03）：
1. 成对比较，A/B 顺序随机化（ChartJudgeBench 报告位置偏差）。
2. 至少两个来自不同模型家族的 VLM 评审交叉，以缓解自偏好（参照 ConvDeck 的做法）。
3. 人工子集（建议 10–20%）计算评审与人的一致率。
4. 二值 rubric 替代 1–10 分的绝对打分。
5. 空间、连线、重叠类由几何规则判定；VLM 只判语义与审美。
6. 用 mutation 注入检验评审器的灵敏度（2608.14315 的思路）。
7. 评审者与生成者分离，不让 agent 评自己的输出。

### 6.7 推进顺序（推断）

1. 修复 6.1 中的读取泄漏、渲染器固定与连线口径；补 README；做一次 figure 端到端冒烟测试。
2. pilot：SVG 编辑子集（自建 10–20 题，或由 TikZ 基准转换）× 4 档 × 2 次，估计效应量与成本。
3. 主实验：先比 code、render、inspect（效应最可能大），再比 ops 的强制臂与可选臂；按 pilot 结果定样本量。
4. 第二批：同预算 best-of-N、生图与混合基线；图到 poster 的复用（阶段二）。

## 7. 未能核实、分稿冲突与风险

### 7.1 分稿与笔记之间的冲突（并列，不取舍）

| 编号 | 冲突 | 说法 A | 说法 B | 建议 |
|---|---|---|---|---|
| C1 | Edit2TikZ 是否多步 | 分稿 01 §6.3："单次或少量步骤编辑" | 分稿 04 §6.2："1,548 个样本，含多步编辑" | 回读 [arXiv 2608.13441](https://arxiv.org/abs/2608.13441) |
| C2 | VeriEdit-Bench 的路线 | 分稿 01 §2.7、§5.1："结构化资产上的图像编辑"，生图为主（待核） | 分稿 04 §6.2：由 153 个 SVG、图表、网页、幻灯片的源码受控编辑得到，确定性评测 | 回读原文；若属后者，对 PaperHarness 直接可用 |
| C3 | FigTree 的最大降幅 | 分稿 01 §2.4：去掉 render-critic 为 7.86（Δ −0.52），"验证记忆去掉后下降最大" | 分稿 01 §4："渲染维度下降最多（Δ −0.89）" | 可能是总分与维度两种口径；回读 HTML Table 3 |
| C4 | DEEPCHART 的规模与角色 | 分稿 03：VLM judge，2,339 个条目级判断，准确率 94.1%，κ 0.852 | 分稿 03 子任务另称 1,482 个实例；分稿 01 将其列为数据科学图表生成系统（仅摘要） | 样本数未核实；角色以原文为准 |
| C5 | 代码与生图的质量方向 | ScImage（代码总体更好）、AutoPresent（程序化更优）、PhyDrawGen（代码物理正确性胜） | GENFIG1（文生图整体胜 SVG）、PosterMELD（GPT-Image-2 的 PRR 与 Universal 略高）、PaperBanana §6.2（生图的可读性与美观占优） | 并列；任务与指标不同，不能合并为单一结论 |
| C6 | SWE-agent 的差值范围 | 分稿 03 §7.1 第 1 条："约 1.7 至 7.7 个百分点" | 分稿 03 正文表中最小差值为 2.3（无搜索），未找到 1.7 的来源 | 以表为准 |
| C7 | PosterHarness 的类型 | 分稿 02：生图为主的系统（图像模型负责排版、字体、配色与背景） | 笔记 academic_visual：题为"可审计的指令遵循基准"；分稿 02 同时称"试点基准" | 分类口径不统一；以论文原文为准 |
| C8 | Crafter 的覆盖范围 | 笔记 figure_harness：覆盖论文图、poster、信息图 | 分稿 01 §2.5：仅记录科研图（CraftBench 3 类图 × 4 种输入条件），未见 poster | 已回读原文（neighbors_capability_matrix.md §3）：CraftBench 279 条中 109 条是 poster 式图，分稿 01 的“未见 poster”有误；但 Crafter 不生成整张海报，笔记的“覆盖 poster”只在图件类型的意义上成立 |
| C9 | AutoFigure-Edit 的"可编辑" | 笔记 figure_harness：列为"可编辑 SVG 科研图"的先例 | 分稿 01：整图由生图模型画出，图标为位图，属混合路线 | 可编辑性须区分组件级与素材级（口径差异，非数字冲突） |

### 7.2 未能核实（按来源汇总）

分稿 01（§7）：
- Sketch2Diagram 与 SkeTikZ（ICLR 2025）无 arXiv 预印本；WebSearch 的二手摘要称 3,231 条，同源 PDF 表格为 2.6K；作者与许可未核实。
- DiagramAgent 的 CVPR 2025 归属与 AutoFigure 的 ICLR 2026 归属未核实；AutoFigure-Edit 是否与 ResearAI/AutoFigure 为同一代码未核实。
- TikZero、StarVector、OmniSVG 等的仓库与许可；CharlyReux/verifier_problem 返回 404。
- DaTikZ、FigureBench、PaperBananaBench、SridBench 的数据许可与公开性。
- DeTikZify 的 MCTS 消融数值；GENFIG1、SciDraw-Bench、FEPBench、SridBench、ScImage 的完整结果表。
- PaperBanana-Interact 的生成后端（标注为生图为主属于推断）；Text to Automata Diagrams 的两条路径数字（原句截断）。
- 窗口检索为关键词召回，非穷尽；ID 月份与 v1 不一致的条目已按 v1 处理。

分稿 02（§7）：
- PosterForest（HTML 404，PDF 无法解析，仅据题目与摘要）；PostDoc、PosterLlama、Qiang 2016 仅读题目或摘要（分稿 02 计入"26 个纯代码"的条目中包含这些）。
- SciPostGen 的指标与开源状态；PresentAgent、VideoAgent、PresentAgent-2 的细节；AutoPage 的流程。
- X+Slides 的被测系统表示；OmniPresent 的评测数值与一致性度量；RAP、Compo、PosterVisor、PROS 的开源状态。
- Building Presentation Intelligence 的代码；ArcDeck 的仓库；ReFigBench 与 PPTBench 的指标细节。
- PosterMELD 的两个仓库（imhaojie 与 Shannon4Science）之间的关系；EfficientPosterGen 与 PPTEval 的数值。
- 2026-07-01 至 11-08 窗口内的 paper-to-web 与 paper-to-video 新工作（网页子查询返回空）。

分稿 03（§8）：
- OpenAI harness engineering 原文（HTTP 403，未核实；仅有二手 InfoQ 报道）。
- OmniParser 的 ScreenSpot 数字；OSWorld、SeeAct、VisualWebArena 的数字来自文本抽取；AgentOccam 190 题子集与主结果的口径关系。
- Claude 的图片数量与尺寸限制（子任务报告的 600 张、8,000 px、5 MB 未复核）；SDK 进程内工具是否受 25,000 token 上限约束。
- Codex 的 AGENTS.md 32 KiB 上限、exec 默认沙箱、subagent 调用方式、MCP 图片结果。
- MCP Apps 在 Claude Code 与 Codex 中的渲染。
- 子任务报告的若干数字未经主编辑复核：VisJudge-Bench 的 MAE 与相关系数；Self-Refine 的"约 20%"（摘要截断）；MatPlotAgent 与人评的相关系数；ManimCode 的 52.6% 基线；RefineSVG 的 6 项指标；Chat2SVG 去模板后的 FID；CAD consensus（2608.09706）；Judging the Judges 的 75% 与 80%；Visual Sketchpad 的 math +12.7%；Counterexamples as Feedback（2609.02892）。
- BLINK 与 What's up 的日期未经 API 核对。

分稿 04（§9）：
- Penrose 主论文 PDF 截断（结构来自补充材料，"约束数值优化"来自 SIGGRAPH 历史页摘要）。
- Misue 等（1995）与 Archambault、Purchase 的全文未读。
- Google Slides agent 的 OAuth 截止日期（仅 WebSearch 线索）。
- 官方 PowerPoint MCP 未能核实；Figma 插件 API 的几何字段页面 404；Excalidraw MCP 的工具清单未核实。
- draw.io 的 mxGraph 几何与内置布局；SVG 编辑器（Inkscape、Illustrator）的往返保真；TikZ graphdrawing 文档 404。
- HTML、Mermaid、D2、Graphviz 的手动编辑与往返保真。
- ELK、D2、Penrose、tldraw 的 LLM 证据未检索到。
- StarVector、OmniSVG、Chat2SVG 的摘要未读；DeTikZify、TikZero 的录用未核实；Bluefish 的录用由页眉推断。
- Feynman 的数据规模（来自 WebSearch 片段）；Diagram-MMU 中提到的 OpenAI Prism 功能；Plottery 的用户研究人数；ChartRevise 与 ChartEditor 的模型对比数字；SAGE、One Figure、Weave、Flint、SeaSlides 的全文数字。

笔记（本次补充）：
- figure_harness 笔记称 Harness VLA 的公开实现"已证明一种接入方式"。应理解为"存在可运行的接入实现"，不等于效果已被证明。
- AutoFigure-Edit 的可编辑性（C9）需要回读原文。C8 已于 2026-11-09 回读并更正（见 7.1 表）。

### 7.3 项目风险

1. **新颖性（高）。** 若对外表述为"agent 加 skills 加多产物"，审稿人会直接对照 Crafter、ResearchStudio-Reel、PosterVisor、LiveFigure。
2. **评测口径（高）。** 读取泄漏（6.1）、渲染器降级（6.1）、连线只告警（6.1）、守卫两次后放行（6.1）任一未处理，都会让档位差异或 verdict 失真。
3. **ops 对比的含义（中高）。** 可选操作与强制操作的差别（5.2）。在加入强制臂之前，结论只能是"增加操作接口的效应"。
4. **评审器偏差（中高）。** 位置偏差、过度接受、自偏好、空间盲区。未校准前不宜使用绝对分。
5. **基准不匹配（中）。** Edit2TikZ 与 EdiTikZ 为 TikZ，PaperHarness 为 SVG；多数 SVG 基准没有局部性指标；ChartRevise 的数据未核实。
6. **许可（中）。** 多数相关代码未声明许可证，Edit-Banana 为 AGPL-3.0。仅可作为研究内运行的基线，不宜复用或再分发（需法务确认）。
7. **成本（中）。** 论文普遍不报告成本。PosterMELD 显示代码路线单次成本约为生图的 60 倍（作者报告）；Anthropic 的完整 harness 约为单次运行的 22 倍（作者报告）。预算需按档位预估。
8. **作者报告偏差（中）。** 多数数字未复现；多数消融是"去掉整个组件"。笔记指出 RPent 的 Flash 模式选的是 retrospective best-card，而非独立 held-out 验证。实验中不得在同一批 seed 上挑选最优卡。
9. **Harness VLA 的借鉴风险（中）。** 笔记指出 RPent 的"人审后合并"（提示词）与默认 auto-merge（代码）不一致；solved 门控主要靠提示词；corroboration 通路未闭合；已有轨迹不会自动择优替换。照搬其记忆设计会继承这些缺口。
10. **命名（低）。** `PosterHarness`（arXiv 2607.03006）与本项目同名，检索与引用时易混淆（推断）。

---

本文件未经人工复核。PaperHarness 相关结论均为代码阅读所得，以 2026-11-08 21:57 快照为准，尚未运行验证。
