# 论文转 poster / slides / 多产物：机制级调研（方向 02）

调研日期：2026-11-08。范围：paper→poster、paper→slides、paper→多产物（poster / slides / video / web / blog）、poster 与 slides 的编辑与版式生成、素材复用。

约定：
- v1 日期取自 arXiv abs 页 Submission history 的 `[v1]` 行（本次逐篇抓取核对）。个别论文的 arXiv 编号月份与 v1 日期不一致（如 2609.00226 的 v1 为 2026-08-31），以 v1 日期为准。
- 表中所有数字均为作者报告，未复现。
- "是否依赖生图模型"按下列定义标注：
  - 纯代码/版式渲染：默认流程不调用图像生成模型生成页面主体、版式或文字。复用源图、图表、程序化图形、TTS 与数字人不计入生图。
  - 生图为主：版式、文字或整张页面主体由图像模型生成。
  - 混合：代码排版为主，生图用于素材（背景、示意图、图表等）。生图为可选开关时标注"（可选）"。
  - 未能核实：一手来源无法确认。
  - 评测或数据集条目标注"不适用（评测）"。
- 注意：协调者的消息写"四类之一"但只列了三类。本文采用三类加"未能核实"作为第四类。

---

## 1. 范围与检索方法

### 1.1 检索式与日期（检索日期 2026-11-08）

- arXiv API（`https://export.arxiv.org/api/query`，http 会 301 到 https）。窗口为 `submittedDate:[202605010000 TO 202611082359]`，按 submittedDate 降序，最多 200 条。
  - 海报：`ti:poster OR abs:"scientific poster" OR abs:"academic poster" OR abs:"poster generation" OR abs:"poster layout" OR abs:"poster editing"`，26 条，人工筛出约 8 条相关。
  - 幻灯片：`ti:slide OR ti:slides OR ti:presentation OR ti:PowerPoint OR ti:pptx OR abs:"slide generation" OR abs:"slides generation" OR abs:"presentation generation" OR abs:"PowerPoint" OR abs:"pptx"`，200 条，正则过滤后 119 条。大量误命中（whole-slide image、presentation attack、数学 presentation），人工筛出约 15 条相关。
  - 论文转 X：`abs:"paper-to-poster" OR abs:"paper-to-slides" OR abs:"paper-to-video" OR abs:"paper-to-web" OR abs:"paper2poster" OR abs:"paper2video" OR abs:"paper2web" OR abs:"paper2slides"`，16 条。
  - 多产物与编辑：`abs:"poster" AND (abs:"slides" OR abs:"video" OR abs:"webpage" OR abs:"web page")`，10 条；编辑式查询 200 条，过滤后 30 条。
  - 视频与网页子查询（`abs:"presentation video" OR abs:"talk video" OR ...`、`abs:"paper-to-web" OR abs:"academic webpage" OR ...`）第二次重试后，网页子查询返回空（0 字节），视频子查询只返回无关的 talking-avatar 工作。因此 2026-07-01 至 11-08 窗口内的 paper-to-web 与 paper-to-video 新工作未能核实（见第 7 节）。
- 线索源（一手仓库或官方页面）：
  - Paper2Poster 仓库的 `awesome-paper2poster.md`（列出 methods、benchmarks、agent skills、paper-to-slides、paper-to-video、paper-to-webpage）。
  - Any2Poster、PosterMELD、Paper2Poster、PPTAgent、Paper2Video、HKUDS/Paper2Slides 的 README。
  - anthropics/skills 中 pptx/SKILL.md。
  - WebSearch 仅用于线索，凡是进入结论的事实都回到 arXiv 原文或仓库核对。
- 逐篇核对：对约 50 个 arXiv ID 抓取 abs 页与 arXiv HTML（`https://arxiv.org/html/<id>`），去标签后做关键词检索（图像生成、扩散、T2I、渲染栈），并读取命中句的上下文。1 篇没有 HTML（PosterForest，404），其 PDF 也无法用 pdftotext 解析。

### 1.2 与已有笔记的关系

- 已有笔记 `academic_visual_generation_may_june_2026.md` 中的 v1 日期均得到确认（Any2Poster 2026-06-01、P2P 2025-05-21、Paper2Poster 2025-05-27、PosterGen 2025-08-24、PosterHarness 2026-07-03、ResearchStudio-Reel 2026-07-05、APEX 2026-01-08）。
- 本次新增的 2026 工作包括 PosterMELD、AutoDesign、PROS、Compo（Spatial Canvas）、RAP、OmniPresent、SLIDEFORGE、ConvDeck、ReDeck、PPTBench、SlideLab、InfoVis、Building Presentation Intelligence、ArcDeck（2026-04）、X+Slides（2026-06）、EfficientPosterGen（2026-02）。
- 已有笔记中的排除项（如 PosterCraft）沿用，本次未重新核实。

### 1.3 局限

- 只覆盖 arXiv 与公开仓库，未检索会议官网与 ACM DL，不能宣称穷尽。
- 2026 年多数论文为近期 v1，版本可能已变化。
- 数字未复现；部分细节只核实到摘要（已在表中标注）。

---

## 2. 工作总表

图例：PPTX = 原生 PowerPoint 对象；HTML = HTML/CSS（多数配 Playwright 渲染）。"是否依赖生图模型"列为三类加"未能核实"。

### 2.1 学术海报（paper → poster）

| v1 日期 | 工作 | 输入→输出 | 表示与渲染器 | 流程（内容/布局/素材/反馈/修复） | 编辑支持 | 评测（作者报告，未复现） | 是否开源 | 是否依赖生图模型 | 与用户设想的关系 |
|---|---|---|---|---|---|---|---|---|---|
| 2016-04-05 | [Learning to Generate Posters of Scientific Papers (Qiang et al.)](https://arxiv.org/abs/1604.01219) | 论文文本与图 → 海报 | 数据驱动的面板版式与元素合成；渲染器未核实 | 学习面板布局与属性，推断后合成面板内元素（摘要） | 无 | 未核实（仅读摘要与引言） | 未核实 | 纯代码/版式渲染 | 早期版式基线 |
| 2024-04-01 | [PosterLlama](https://arxiv.org/abs/2404.00995) | 内容感知版式生成 | 未核实（仅据题目与摘要判断为版式模型） | 版式生成 | 无 | 未核实 | 未核实 | 纯代码/版式渲染（仅据题目） | 版式生成基线 |
| 2024-05-30 | [PostDoc](https://arxiv.org/abs/2405.20213) | 长多模态文档 → 海报 | 未核实 | 深度 submodular 优化（标题） | 无 | 未核实 | 未核实 | 未能核实 | 内容选择基线 |
| 2024-06-05 | [PosterLLaVA](https://arxiv.org/abs/2406.02884) | 图文约束 → 版式 | 结构化 JSON 版式，渲染为海报（正文） | LLM 与视觉指令微调生成版式，背景图作为条件（正文） | 无 | 版式数据集 64,520 条（正文） | 有：[posterllava/PosterLLaVA](https://github.com/posterllava/PosterLLaVA)（正文链接，未克隆） | 纯代码/版式渲染 | JSON 版式中间表示 |
| 2025-05-21 | [P2P](https://arxiv.org/abs/2505.17104) | 论文 PDF → HTML 海报 | HTML/CSS（正文 HTML 27 次；PosterMELD 对比表标为 Editable: No） | 多代理（含 Orchestrate Agent，正文 §2）；正文未见自身生图步骤 | 无 | P2PEval：121 对 paper–poster；Universal 与 Fine-grained 双评测；LLM-as-judge 加人工 checklist；用 XGBoost 拟合人工标注 | 有：[multimodal-art-projection/P2P](https://github.com/multimodal-art-projection/P2P)（正文链接，未克隆） | 纯代码/版式渲染 | HTML 路线代表；HTML 不等于原生可编辑对象 |
| 2025-05-27 | [Paper2Poster](https://arxiv.org/abs/2505.21497) | 论文 PDF → 可编辑 PPTX | python-pptx 代码渲染草稿（正文）；Parser 用 Marker 与 Docling 逐页转 Markdown，再由 LLM 结构化（正文） | Parser 建资产库；Planner 用二叉树版式，按估计内容长度分配面板，保留阅读顺序；Painter–Commenter 渲染草稿并由 VLM 反馈消除溢出（正文） | 无（生成式） | PaperQuiz（问答保留率，题型 verbatim/interpretive；作者称它反映展示质量，不只是内容量）；VLM-as-Judge；统计指标（README） | 有：[Paper2Poster/Paper2Poster](https://github.com/Paper2Poster/Paper2Poster)（README 已读） | 纯代码/版式渲染（正文把扩散模型列为另一家族并专门讨论其失败，附录 K；4o-Image 为基线） | 原生 PPTX 路线，源图直接复用，最接近用户设想的已有实现 |
| 2025-08-24 | [PosterGen](https://arxiv.org/abs/2508.17188) | 论文 → PPTX 海报 | PPTX（Renderer 输出；正文论证 PPTX 比 LaTeX、HTML 更易用） | 多代理，含 StylistAgents（配色与字体）与 Renderer（正文） | 无 | VLM-as-Judge 与人工评测；与 GPT-4o-Image 对比，作者称后者幻觉与乱码 | 有：[Y-Research-SBU/PosterGen](https://github.com/Y-Research-SBU/PosterGen)（正文链接，未克隆） | 纯代码/版式渲染（GPT-4o-Image 为基线） | PPTX 路线，与 Paper2Poster 同族 |
| 2025-08-29 | [PosterForest](https://arxiv.org/abs/2508.21720) | 论文 → 海报（摘要：层级多代理） | 未能核实（HTML 404，PDF 无法解析） | 未能核实 | 未能核实 | 未能核实 | 未能核实 | 未能核实 | 仅确认题目与摘要 |
| 2025-11-27 | [SciPostGen](https://arxiv.org/abs/2511.22490) | 论文 → 海报版式 | 版式框（渲染器未核实） | 检索增强的版式生成：先检索与论文一致的版式，再作为引导（标题与引言） | 无 | 数据集与版式生成评测（指标细节未核实） | 未核实（正文仅见 OCR 与 Nougat 工具链接） | 纯代码/版式渲染（无生图；扩散版式模型仅为相关工作） | 版式规划的数据与方法，不负责渲染 |
| 2026-01-08 | [APEX](https://arxiv.org/abs/2601.04794) | 已有海报 + 自然语言编辑指令 → 修改后的 PPTX | PPTX，分层 API（低层元素操作与高层分区操作），沙箱执行（正文） | 语义解析与元素序列化 → 规划执行 → Review and Adjustment（VLM 比较渲染结果、原图、API 序列与用户请求，输出修正 API 序列）（正文） | NL 编辑，允许后续手动修改（作者定义） | APEX-Bench：514 条指令，59 对 paper–poster，2023–2025 顶会（正文）；VLM 评分 I.F.、M.S.、V.C.；再生成类方法（直接图像生成、XML 生成）的修改范围分数显著更低（正文） | 有：[Breesiu/APEX](https://github.com/Breesiu/APEX)（论文链接，未克隆） | 纯代码/版式渲染（直接图像生成作为基线） | 最直接的编辑证据：局部 API 编辑对比整图再生成 |
| 2026-02-25 | [EfficientPosterGen](https://arxiv.org/abs/2603.00155) | 论文 → HTML 海报 | HTML（正文 15 次）；"视觉化上下文压缩"（正文 §3.1 标题，具体做法未逐句核实） | 视觉化上下文压缩 → 面板生成（§3.3.2）→ 无代理版式违规检测（§3.4） | 无 | 未核实（正文 §4 指标未读） | 有：[vinsontang1/EfficientPosterGen-Code](https://github.com/vinsontang1/EfficientPosterGen-Code)（正文链接，未克隆） | 纯代码/版式渲染 | 效率路线，与代码直出不冲突 |
| 2026-06-01 | [Any2Poster](https://arxiv.org/abs/2606.02915) | 8 类输入（PDF、DOCX、PPTX、LaTeX、MD、ipynb、HTML、视频）→ PDF + PNG + HTML | HTML/CSS + Playwright，文字确定性渲染（README 与正文均称字符级保真）；每个面板为一个 HTML 块（正文） | Docling 解析 → 两遍 LLM 分析 → 3 列网格规划，规划器决定保留源图还是合成 → 面板级 HTML/CSS → Playwright 渲染 + 面板级 VLM 反馈（固定错误码词表）（README 与正文） | 无（生成式） | Any2Poster Bench（8 种输入、5 个内容域）；BenchQuiz（PaperQuiz 启发的多选阅读理解）；VLM-as-Judge 6 项 | 有：[Any2Poster/Any2Poster](https://github.com/Any2Poster/Any2Poster)（README 已读；README 记 2026-05-27 公开 v0.3.0，早于论文 v1）；项目页 https://any2poster.github.io | 混合（源图优先；无合适图的面板可选 AI 生成，README 中为 Gemini 3 Pro，--generate-visuals 开关） | 混合路线的代表：代码排版加选择性生图 |
| 2026-07-03 | [PosterHarness](https://arxiv.org/abs/2607.03006) | 论文 → 海报（图像模型生成版式与文字，真实图由代码替换） | 文本富集图像模型（图像生成后端）；占位符加确定性 compositor（正文） | 8 阶段：摄取、领域分类、规划、图像生成、模板 critic 与重生成、占位符检测与几何验证、确定性图替换、最终 QA（正文） | 无 | 试点基准；指令遵循契约与失败分类；信息传递用 PosterQuiz 式问答；审美为盲测成对 VLM 排序（正文标注为草稿） | 有：[tyy99phy/paper_poster_harness](https://github.com/tyy99phy/paper_poster_harness)（论文链接，未克隆） | 生图为主（图像模型负责排版、字体、配色与背景；数据图由代码插入，正文 §6.1） | 与用户设想相反的路线，可作为"生图 vs 代码"的对照基准 |
| 2026-07-05 | [ResearchStudio-Reel](https://arxiv.org/abs/2607.04438) | 论文 PDF → 可编辑 PPTX 海报、PPTX 视频幻灯、DOCX 博客、HTML 总览 | PPTX 与 DOCX 原生对象 + HTML viewer（正文） | Paper2Assets 一次抽取，生成共享 bundle（稳定 section ID、图句柄、claim 锚点）；Paper2Poster、Paper2Video、Paper2Blog 消费同一 bundle；Paper2Reel 收束（正文） | 原生文件可手动修改；未见自然语言编辑 | 与单次前沿 VLM 生成及 Poster Pipeline 对比（指标细节未核实） | 有：[microsoft/ResearchStudio](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Reel/skills/paper2poster/README.md)（经 Paper2Poster 仓库 awesome 列表指向，未直接核实） | 纯代码/版式渲染（正文无生图步骤） | 与用户"三任务共享表示"最接近的已有工作之一（在共享 bundle 层面） |
| 2026-08-03 | [PosterMELD](https://arxiv.org/abs/2608.02218) | 论文 PDF → 可编辑 PPTX 与 PNG 预览 | PPTX 原生对象；24 个模板（16 横版、8 竖版）；MinerU 解析，Marker 回退（README） | 模板优先：先选模板，再按槽位写内容，放置图表，导出 PPTX；几何与 VLM 检查后定点修复（README） | 原生对象可编辑；未见自然语言编辑 | PRR（全部请求）、CHE（以可印刷输出为条件）、Universal Score、Keypoint BERTScore。README 表：PosterMELD PRR 81.3%；GPT-Image-2 PRR 85.2%（Editable: No，$0.18/请求）；Codex+Skill 82.8%（Editable: Yes，$10.78/请求）；P2P 24.2%（Editable: No）（作者报告） | 有：[imhaojie/PosterMELD](https://github.com/imhaojie/PosterMELD)（README 已读，MIT）；论文正文给出 [Shannon4Science/PosterMELD](https://github.com/Shannon4Science/PosterMELD)，两者关系未核实 | 混合（可选：teaser 与 background 生图为可开关工具，README 手动示例默认关闭） | 摘要直接陈述动机："direct image generation is not element-editable, while coding-agent workflows are costly"。数字上与用户设想有张力（见第 6 节） |
| 2026-08-13 | [AutoDesign](https://arxiv.org/abs/2608.13560) | 论文 → 海报（正文以海报为主任务） | 可编辑生成 + 渲染（格式未核实） | 元 harness 优化器引导 code agent 迭代改进设计 harness（摘要报告 54 次 harness 更新）；Designer + 渲染 + 规则验证 + 视觉 critic 做局部修订（摘要） | 设计 harness 内的局部修订 | PosterBench：源忠实度、密集科学信息、渲染可用性（摘要）；成本–性能权衡（正文） | 有：[Yaxin9Luo/AutoDesign](https://github.com/Yaxin9Luo/AutoDesign)（正文链接，未克隆） | 纯代码/版式渲染（推断：摘要为"editable generation with rendering"；未核实是否调用生图） | 直接相关于用户的 harness 设想：code agent 为执行体，harness 本身可被优化 |
| 2026-09-01 | [PROS（Beyond Instruction-Driven Editing）](https://arxiv.org/abs/2609.01813) | 已有科研海报（PPTX）→ 修改后的 PPTX | 原生对象 PPTX 编辑与验证（正文 pptx 32 次） | 三层诊断（运行时顺序）→ 来源依据的候选问题 → 用户决定哪些成为修复目标 → 受控修复并验证（摘要与正文） | 直接交互编辑（E1）；诊断引导修复（E2、E3）；盲测自动修复 uplift（E4）（正文） | PROS-Bench；E1–E4；VLM 评审使用 Gemini 3.1 Pro（作者报告） | 未核实 | 纯代码/版式渲染 | 与用户"编辑"设想最接近：先发现问题，再由用户治理修复 |
| 2026-09-15 | [PosterVisor](https://arxiv.org/abs/2609.17326) | 论文 → HTML/CSS 与可编辑 PPTX 两个实例 | HTML/CSS（PosterVisor-HTML）与 PPTX（PosterVisor-PPT）；Playwright 渲染测量（正文） | 递归语义–几何契约（SGC）加 RCE 检查；先产契约，再逐模块验证与局部修复；检查点状态防止修复回归（摘要与正文 TOC） | 无 | 100 篇 Paper2Poster 基准上的 poster-grounded QA：PosterVisor-PPT 64.47% vs PosterGen 58.53%（摘要，作者报告） | 未核实 | 纯代码/版式渲染（正文生图相关提及 2 处，上下文未逐句核实） | "契约 + 限定修复"与用户"约束检查与局部修复"最相关 |
| 2026-10-08 | [Spatial Canvas / Compo](https://arxiv.org/abs/2610.12230) | 空间画布 + 文本规范 → 海报图像 | 空间画布（人可操作的结构化中间表示）；Compo 基于 MMDiT 扩散 Transformer（正文 §3.2） | 规划空间画布与文本规范 → Compo 两阶段训练（SFT + RL）生成最终海报（正文） | 人可在画布上调整布局（作者定义）；输出为图像 | 可控性、实例相似度、版式遵循、视觉质量；对比 Qwen-Image-Edit-2511 与 CreatiDesign（作者报告） | 未核实 | 生图为主 | 结构化中间表示 + 生成模型：与用户"表示"设想相关，但最终产物是像素图 |
| 2026-10-16 | [RAP](https://arxiv.org/abs/2610.23230) | 论文 → HTML 海报（声明式标记） | 声明式 HTML 标记（正文 HTML 63 次）；由人工范例经 derendering 得到标记（正文附录 B.2） | Planner → HTML Generator → Content Mapper（正文提示词分节） | 无 | 与 Nano Banana（图像基线）、P2P、Paper2Poster、PosterGen 对比（作者报告） | 未核实 | 纯代码/版式渲染（Nano Banana 为图像基线） | 范例驱动的数据与表示路线 |

### 2.2 幻灯片（paper / document → slides，含编辑）

| v1 日期 | 工作 | 输入→输出 | 表示与渲染器 | 流程（内容/布局/素材/反馈/修复） | 编辑支持 | 评测（作者报告，未复现） | 是否开源 | 是否依赖生图模型 | 与用户设想的关系 |
|---|---|---|---|---|---|---|---|---|---|
| 2021-01-28 | [DOC2PPT](https://arxiv.org/abs/2101.11796) | 文档 → PPTX | PPTX（正文 pptx 41 次） | 文档摘要 + 图文检索 + 幻灯片结构与版式预测 + 图表后处理（正文） | 无 | 人工与主题感知评测（正文） | 未核实 | 纯代码/版式渲染（以检索为主） | 早期检索加版式基线 |
| 2025-01-01 | [AutoPresent](https://arxiv.org/abs/2501.00912) | 文本指令 → 结构化视觉与幻灯片（程序化生成） | 程序化（代码）生成；端到端图像生成作为对照（正文） | 代码生成与迭代自我改进（正文 §4.3） | 无 | 提出 SlidesBench（3 个任务设置，参考型与无参考型评测）；程序化方法优于端到端图像生成（正文） | 有：[para-lost/AutoPresent](https://github.com/para-lost/AutoPresent)（正文链接，未克隆） | 纯代码/版式渲染（端到端图像生成为对照） | 2025 年即有 code 对 image 的直接对比证据 |
| 2025-01-07 | [PPTAgent](https://arxiv.org/abs/2501.03936) | 文档 → PPTX（模板式） | PPTX（模板；渲染 API 未逐行核实） | 两阶段（Stage I 与 Stage II；Stage II 含大纲与幻灯片生成）；自校正（正文 TOC 与 §5.4） | 无（生成式，有自校正） | PPTEval：Content、Design、Coherence 三维（摘要）；与人工偏好的一致性（正文 §5.5，作者报告） | 有：[icip-cas/PPTAgent](https://github.com/icip-cas/PPTAgent)（README 已读） | 纯代码/版式渲染 | 模板 PPTX 生成与 PPTEval 的来源 |
| 2025-05-27 | [PreGenie](https://arxiv.org/abs/2505.21660) | 文本或文档 → Slidev 幻灯片 | Slidev（Markdown 结构，HTML 渲染）（正文） | 未核实（正文未逐段核实） | 未核实 | 未核实 | 未核实 | 纯代码/版式渲染（正文称扩散类方法把文字嵌入图像，作为动机） | 动机与用户设想一致 |
| 2025-05-16 | [Talk to Your Slides](https://arxiv.org/abs/2505.11604) | 已有幻灯片 + NL 编辑指令 → 编辑后的幻灯片 | 结构化数据操作，"rather than relying on the image modality"（摘要） | 语言驱动的结构化数据操作（摘要） | NL 编辑（作者称高效，相比 GUI 型 MLLM 代理） | 未核实（仅摘要） | 未核实 | 纯代码/版式渲染 | 与用户编辑设想直接相关：有意放弃图像模态 |
| 2025-06-09 | [SlideCoder](https://arxiv.org/abs/2506.07964) | 设计图或参考幻灯片 → PPTX（代码生成） | python-pptx 代码生成与 SlideMaster（正文 TOC） | 颜色梯度分割 → 分层检索增强代码生成 → 布局感知 prompt（正文 TOC） | 无 | 未核实（正文 §5 未读） | 有：[vinsontang1/SlideCoder](https://github.com/vinsontang1/SlideCoder)（正文链接，未克隆） | 纯代码/版式渲染 | LLM 写 python-pptx 代码，与用户"coding agent 写代码"设想一致 |
| 2025-12-04 | [SlideGen](https://arxiv.org/abs/2512.04529) | 科研论文 → 可编辑 PPTX | 正文多次提及 JSON 与 PPTX（json 24、pptx 21 次；具体渲染链未逐句核实） | 多代理：大纲、图–论断配对、讲稿与版式（摘要） | 无 | GAD（几何感知密度：杂乱、稀疏、碎片化），作者报告其与人工判断一致；自建基准（规模未核实） | 未核实 | 纯代码/版式渲染（正文无生图步骤） | GAD 直接度量"信息密度–可读性"权衡 |
| 2026-04-13 | [ArcDeck](https://arxiv.org/abs/2604.11969) | 论文 → 可编辑 PPTX | 修正后的 JSON 经 python-pptx 渲染（正文 §3.3） | 解析为 discourse tree 与全局 commitment 文档 → 叙事大纲 → 多代理迭代批评修订 → Slide Deck Constructor 选图表 → Aesthetics Refiner（摘要与正文） | 无 | ArcBench（论文–幻灯片基准，多学术会议来源）；多维指标（作者报告） | 论文正文未给仓库；Paper2Poster 仓库的 awesome 列表指向 RehgLab/ArcDeck（未核实） | 纯代码/版式渲染 | 叙事结构先行，对"内容提炼"有参考 |
| 2026-08-31 | [ConvDeck](https://arxiv.org/abs/2609.00226) | 论文 PDF + 可选用户输入 → PPTX | LLM 生成 JavaScript，经 [PptxGenJS](https://github.com/gitbrent/PptxGenJS) 编译为 PPTX，并保留结构化可编辑视图；Docling 解析（正文图 2 及相关段落） | 预处理 → 大纲 → 对话式阶段反馈 → 幻灯片构建 → 美学精修；Speak–Act 细化（附录 E） | 按阶段的对话式反馈与编辑函数（附录 F） | ArcBench；3 个生成后端（GPT-5、Gemini 3 Pro、Qwen3-VL-32B）；两个 VLM 评审（GPT-5、Gemini 3 Pro）交叉，作者称用于缓解 LLM 评审的自偏好（作者报告） | 未核实（正文仅链接 PptxGenJS 库） | 纯代码/版式渲染 | "coding 写代码 + PPTX + 对话式编辑"，与用户设想最接近的组合之一 |
| 2026-08-31 | [ReDeck](https://arxiv.org/abs/2609.00194) | 文档 → HTML 渲染的幻灯片（附录 H 测试 PPTX 迁移） | HTML/CSS 渲染（正文 html 15、pptx 13） | 步级渲染接地细化：局部空间修复 + 轮级反思（正文 Fig.1） | 自动细化（非用户编辑） | PresentBench（分领域）、DeckQuiz、VLM 评审验证、45 任务盲测人工研究（作者报告） | 未核实 | 纯代码/版式渲染 | "渲染反馈 → 局部修复"的细粒度设计 |
| 2026-09-02 | [SLIDEFORGE](https://arxiv.org/abs/2609.03109) | 已有幻灯片 + 风格或编辑指令 → 编辑后的 PPTX | 可执行的 slide state（外观、可编辑文档结构等）；PPTX（正文） | 结构化状态上的 LLM 代理：替换、风格适配、受众适配、跨页一致性修复（摘要） | 可控编辑（NL） | 与 AutoPresent、GPT-Image-2 + Claude（图像优先基线）对比，1–10 分；SSIM、LPIPS、CLIP 等（作者报告） | 有：[UIUC-MONET/SLIDEFORGE](https://github.com/UIUC-MONET/SLIDEFORGE)（正文链接，未克隆） | 纯代码/版式渲染（图像优先基线作参照） | 与用户"结构化表示 + NL 编辑"最接近的 slides 工作之一 |
| 2026-09-13 | [SlideLab](https://arxiv.org/abs/2609.30294) | 论文 → HTML 渲染的科研幻灯片 | HTML + Playwright 逐页渲染为 PNG；图由图像生成器（gpt-image-2）生成后放入视觉槽位（正文） | 多模态 LLM 的 LayoutDebugger 逐页视觉检查，返回修正后的 HTML（正文） | 未核实 | 与 DeepPresenter 等对比，人工评论（作者报告） | 有：[insait-institute/SlideLab](https://github.com/insait-institute/SlideLab)（正文链接，未克隆） | 混合（生成图放入视觉槽位） | 混合路线加视觉检查回路的示例 |
| 2026-10-12 | [InfoVis](https://arxiv.org/abs/2610.16784) | 幻灯片图像 + 指令 → 幻灯片图像（生成或编辑） | 图像；以 FLUX.2-klein-base-9B 为起点做 slide 专用后训练；数据引擎由可编辑 PPTX 的受控改动生成三元组（正文） | 端到端图像生成与编辑 | 图像级编辑（标题为 "Unified Slide Image Generation and Editing"） | SlidesGen-Bench：10 个系统中美学第二；总分 7.94，对照 Nano-Banana-2 为 7.99；专门后训练 +1.6（作者报告） | 有：[VectorSpaceLab/InfoVis](https://github.com/VectorSpaceLab/InfoVis)（正文链接，未克隆） | 生图为主 | 与用户设想相反的路线；数据引擎依赖 PPTX，可作为"图像模型 + 结构化数据"的桥梁 |
| 2026-10-22 | [Building Presentation Intelligence](https://arxiv.org/abs/2610.30888) | 文档或主题 → HTML 幻灯片（推断） | HTML 渲染（正文 html 61 次；正文把代码生成、HTML 渲染、直接生图列为三种范式） | 教师增强的训练框架（SFT + RL），在 Qwen-3.6 系列上训练（正文） | 无 | 内容与美学；SFT 分别提升 7.45 与 9.35 分（作者报告） | 正文声明发布完整代码库，链接未核实 | 纯代码/版式渲染（HTML，推断） | 训练式生成路线，不是代理工程 |

### 2.3 多产物、视频与网页

| v1 日期 | 工作 | 输入→输出 | 表示与渲染器 | 流程（内容/布局/素材/反馈/修复） | 编辑支持 | 评测（作者报告，未复现） | 是否开源 | 是否依赖生图模型 | 与用户设想的关系 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-07-01 | [OmniPresent](https://arxiv.org/abs/2607.02590) | 论文 → 海报、幻灯片、视频的演示套件 | 统一的可渲染 HTML 表示（摘要） | 集中式内容规划 + 自校正 verify-and-repair 闭环，解决跨模态冲突（摘要） | 未核实 | 未核实（正文评测节未读） | 未核实 | 纯代码/版式渲染（HTML，依据摘要） | 与用户"三任务共用底层表示"最直接相关（仅摘要级核实） |
| 2025-10-06 | [Paper2Video](https://arxiv.org/abs/2510.05096) | 论文 → 学术展示视频 | Beamer 幻灯片（正文 latex 9、beamer 8）；字幕、TTS、光标定位、数字人渲染（摘要） | Tree Search Visual Choice；逐页并行生成（摘要） | 无 | Paper2Video 基准，101 篇论文（摘要） | 有：[showlab/Paper2Video](https://github.com/showlab/Paper2Video)（README 已读） | 纯代码/版式渲染（幻灯片）；语音与数字人为生成式媒体，不计入生图 | 视频路线，幻灯片层为代码 |
| 2025-07-05 | [PresentAgent](https://arxiv.org/abs/2507.04036) | 长文档 → 旁白式演示视频 | 渲染的幻灯片式视觉帧；LLM 旁白；TTS（摘要） | 分段 → 规划并渲染视觉帧 → 旁白生成 → TTS（摘要） | 无 | 未核实 | 有：[AIGeeksGroup/PresentAgent](https://github.com/AIGeeksGroup/PresentAgent)（正文链接） | 纯代码/版式渲染（正文未见生图步骤） | 视频路线 |
| 2026-05-12 | [PresentAgent-2](https://arxiv.org/abs/2605.11363) | 用户查询 → 演示视频 | 幻灯片加检索得到的文本、图、GIF、视频（摘要） | 深度研究 → 幻灯片构建 → 生成演示视频（摘要） | 未核实 | 未核实 | 有：[AIGeeksGroup/PresentAgent-2](https://github.com/AIGeeksGroup/PresentAgent-2)（正文链接） | 纯代码/版式渲染（检索素材，正文未见生图步骤） | 视频路线的新版本 |
| 2025-09-14 | [VideoAgent](https://arxiv.org/abs/2509.11253) | 论文 → 个性化科学视频 | 实现代码；可选视觉摘要 | 意图驱动规划；启用视觉摘要时调用 Nano Banana 生成主题视觉摘要（正文） | 未核实 | 未核实（表中有多模型对比，指标未逐一核实） | 未核实 | 混合（可选：视觉摘要生图） | 视频路线；生图为可选件 |
| 2025-10-17 | [Paper2Web](https://arxiv.org/abs/2510.15842) | 论文 → 学术项目网页 | HTML（正文 html 36） | 版式感知与交互网页；对比直接 LLM 生成、模板与直接 HTML 转换（摘要） | 无 | Paper2Web 基准与多维评估，含规则指标（如 Connectivity）（摘要，作者报告） | 正文链接 [YuhangChen1/Paper2All](https://github.com/YuhangChen1/Paper2All)（与 Paper2Web 的对应关系未核实） | 纯代码/版式渲染 | 网页输出的代码路线 |
| 2025-10-22 | [AutoPage](https://arxiv.org/abs/2510.19600) | 论文 → HTML 页面（人–代理协作） | HTML（正文 html 15；抽查的生图关键词命中均为参考文献） | 未核实（仅有检索摘要：PDF 解析 → 内容生成 → HTML 渲染） | 未核实 | 未核实 | 未核实 | 纯代码/版式渲染（依据正文） | 网页路线 |

### 2.4 工具与官方资源（非论文）

| 日期 | 工作 | 输入→输出 | 表示与渲染器 | 流程 | 编辑支持 | 评测 | 是否开源 | 是否依赖生图模型 | 与用户设想的关系 |
|---|---|---|---|---|---|---|---|---|---|
| 未核实（仓库） | [Anthropic pptx skill](https://github.com/anthropics/skills/tree/main/skills/pptx) | 官方 skill：创建与编辑 PPTX | 创建：pptxgenjs 脚本；编辑：解包 OOXML，修改 slideN.xml，重新打包（SKILL.md 第 13–14、57–62 行） | 验证脚本（schema 与关系检查）；渲染为图像做视觉检查 | 编辑路线为 XML 级 | 无 | 有（官方仓库，文件已读） | 纯代码/版式渲染（SKILL.md 中未见图像生成步骤；图标为 SVG 渲染后插入） | 官方路线本身就是"代码 + XML 编辑" |
| 未核实（仓库） | [HKUDS/Paper2Slides](https://github.com/HKUDS/Paper2Slides) | PDF → slides 或 poster（PDF 输出） | 逐页图像生成，默认 gemini-3-pro-image-preview（经 OpenRouter）；README 注明多页一次性输出"story-like"，改为单图迭代（README 已读） | 解析 → RAG → 规划 → 生图（README 模块说明） | 支持 Regenerate images（README） | 无 | 有（README 已读） | 生图为主 | 图像优先路线的开源实现，用于对照 |

### 2.5 相邻工作与排除

- 图级可编辑化，与素材复用相关（不计入上表）：
  - [One Figure, Every Canvas](https://arxiv.org/abs/2610.06852)，2026-10-05：同一流程图需要适配论文栏、16:9 幻灯片、竖版海报、1:1 与 9:16 等画布；以 Parse、Style、Layout 三阶段加 critic 做 aspect-ratio 自适应重排（摘要）。
  - [DrawAI](https://arxiv.org/abs/2608.00548)，2026-08-01：把栅格图转为可编辑组件（摘要）。
  - [Back2Struct](https://arxiv.org/abs/2609.37016)，2026-09-29：把结构化图（图表、流程图）从栅格恢复为可编辑格式（摘要）。
- 非学术海报（生图为主，不计入学术海报总表）：[PosterOmni](https://arxiv.org/abs/2602.12127)，2026-02-12，图到艺术海报生成（摘要）。
- 排除（不是论文转学术产物）：[PosterText](https://arxiv.org/abs/2608.16289)（电商海报）、[TextRefine](https://arxiv.org/abs/2608.19637)（产品海报）、[simpleposter](https://arxiv.org/abs/2605.08784)（产品广告海报）、[Look Over There!](https://arxiv.org/abs/2610.41645)（AI 旁白幻灯片的视觉引导，不是生成）、AISSA（学生幻灯片评分）。

### 2.6 评测与数据集（生图分类标注为"不适用（评测）"）

| v1 日期 | 基准 | 所在工作 | 测什么 | 数据规模（作者报告） | 是否开源 |
|---|---|---|---|---|---|
| 2024-07-29 | [SciPostLayout](https://arxiv.org/abs/2407.19787) | 海报版式分析与生成数据集 | 版式分析与版式生成 | 未核实 | [omron-sinicx/scipostlayout](https://github.com/omron-sinicx/scipostlayout)（正文链接） |
| 2025-02-24 | [PosterSum](https://arxiv.org/abs/2502.17540) | 海报摘要基准 | 从海报生成摘要 | 未核实 | 未核实 |
| 2023-11-03 | [PPTC](https://arxiv.org/abs/2311.01767) | 多轮 PowerPoint 任务完成（创建与编辑，API 调用） | LLM 的 PPT 创建与编辑能力 | 未核实 | [gydpku/PPTC](https://github.com/gydpku/PPTC)（正文链接） |
| 2024-03-06 | [PPTC-R](https://arxiv.org/abs/2403.03788) | PPTC 的鲁棒性版本 | 指令扰动下的稳健性 | 未核实 | 未核实 |
| 2025-05-21 | P2PEval（[P2P](https://arxiv.org/abs/2505.17104)） | P2P | 海报的 Universal 与 Fine-grained 评测 | 121 对 paper–poster | 同 P2P |
| 2025-05-27 | PaperQuiz（[Paper2Poster](https://arxiv.org/abs/2505.21497)） | Paper2Poster | 问答式信息保留（verbatim 与 interpretive） | 100 篇（PosterVisor 引用） | 同 Paper2Poster |
| 2025-01-07 | PPTEval（[PPTAgent](https://arxiv.org/abs/2501.03936)） | PPTAgent | Content、Design、Coherence 三维 | 未核实 | 同 PPTAgent |
| 2025-01-01 | SlidesBench（[AutoPresent](https://arxiv.org/abs/2501.00912)） | AutoPresent | 3 个任务设置，参考型与无参考型 | 未核实 | 同 AutoPresent |
| 2025-12-04 | GAD（[SlideGen](https://arxiv.org/abs/2512.04529)） | SlideGen | 几何感知密度（杂乱、稀疏、碎片化） | 未核实 | 未核实 |
| 2025-11-27 | SciPostGen 数据与版式评测（[SciPostGen](https://arxiv.org/abs/2511.22490)） | SciPostGen | 版式生成 | 未核实 | 未核实 |
| 2026-04-13 | ArcBench（[ArcDeck](https://arxiv.org/abs/2604.11969)；ConvDeck 亦用） | ArcDeck、ConvDeck | 论文–幻灯片覆盖与叙事 | 未核实 | 未核实 |
| 2026-06-01 | Any2Poster Bench（[Any2Poster](https://arxiv.org/abs/2606.02915)） | Any2Poster | 8 种输入、5 个内容域；BenchQuiz 与 VLM-as-Judge 6 项 | 未核实 | 有（README） |
| 2026-06-17 | X+Slides（[arXiv](https://arxiv.org/abs/2606.19256)） | 受众条件化幻灯片生成基准 | 四项指标：Audience Coverage 等，基于 source-grounded probes | 113 主题、7 场景、8,133 个 probes | 有：[OpenDataBox/X-SlidesBench](https://github.com/OpenDataBox/X-SlidesBench)（正文链接） |
| 2026-01-08 | APEX-Bench（[APEX](https://arxiv.org/abs/2601.04794)） | APEX | 海报编辑指令的执行与修改范围 | 514 条指令，59 对 | 未核实 |
| 2026-07-03 | PosterHarness 试点基准（[arXiv](https://arxiv.org/abs/2607.03006)） | PosterHarness | 指令遵循契约、信息传递、审美（草稿） | 试点，规模未核实 | 有（论文链接） |
| 2026-08-13 | PosterBench（[AutoDesign](https://arxiv.org/abs/2608.13560)） | AutoDesign | 源忠实度、科学信息密度、渲染可用性 | 未核实 | 未核实 |
| 2026-09-01 | PROS-Bench（[PROS](https://arxiv.org/abs/2609.01813)） | PROS | E1–E4 编辑与修复 | 8 篇论文，每模型 24 张海报（正文 §6） | 未核实 |
| 2026-06-26 | A Good Talk 的 PresentationScorer（[arXiv](https://arxiv.org/abs/2606.28531)） | 评测 paper-to-video talk 的 takeaways | 讲解是否教会读者，而非只是摘要 | 未核实 | 未核实 |
| 2026-08-31 | PPTBench（[arXiv](https://arxiv.org/abs/2609.29718)） | 编码代理把图像重建为可编辑幻灯片 | 500 个任务，18,000 次打分；最佳配置 77.34/100 | 500 任务 | 未核实 |
| 2026-09-16 | ReFigBench（[arXiv](https://arxiv.org/abs/2609.18844)） | 科研图重建为原生 PPTX | 1,000 张 arXiv 论文的总览图（overview figures） | 1,000 图 | 未核实 |
| 2026-09-05 | SLATE（[arXiv](https://arxiv.org/abs/2609.06212)） | 语言教学幻灯片的教学效果与学习者知识获取 | 90 个单元，1,133 个可评估条目 | 90 单元 | 未核实 |
| 2025-10-06 | Paper2Video 基准（[Paper2Video](https://arxiv.org/abs/2510.05096)） | 论文转视频 | 101 篇论文 | 101 篇 | 有（README） |
| 2025-10-17 | Paper2Web 基准（[Paper2Web](https://arxiv.org/abs/2510.15842)） | 论文转网页 | 规则指标与多维评估 | 未核实 | 未核实 |

---

## 3. 表示选择对可编辑性和反馈的影响

**3.1 原生 PPTX 对象：编辑粒度最细，反馈依赖渲染**
- 证据：SLIDEFORGE 原文称 "A slide deck is not simply a sequence of rendered images in pixel spaces: it is a structured artifact composed of editable text, figures, shapes, charts, tables, groups, themes, z-ordering..."（[arXiv:2609.03109](https://arxiv.org/abs/2609.03109)）。PosterGen 论证 PPTX 比 LaTeX、HTML 更易用（[arXiv:2508.17188](https://arxiv.org/abs/2508.17188)）。PosterMELD 的表把 Paper2Poster（PPTX）标为 Editable: Yes，把 P2P（HTML）标为 No（[README](https://github.com/imhaojie/PosterMELD)）。
- 反馈：Paper2Poster 的 Painter–Commenter 把草稿渲染后交给 VLM 检查溢出（[arXiv:2505.21497](https://arxiv.org/abs/2505.21497)）。这类检查依赖渲染，PPTX 本身不提供排版测量。

**3.2 HTML/CSS + Playwright：文字保真与几何可测，但不等于原生可编辑**
- 证据：Any2Poster 原文称 "all poster text is rendered in real HTML/CSS, which gives character-level fidelity that image-based text rendering often cannot guarantee"（[arXiv:2606.02915](https://arxiv.org/abs/2606.02915)）。PosterVisor 的 HTML 实例含渲染后几何校验（TOC，[arXiv:2609.17326](https://arxiv.org/abs/2609.17326)）。SlideLab 逐页渲染 PNG 后检查（[arXiv:2609.30294](https://arxiv.org/abs/2609.30294)）。
- 注意：PosterMELD 把 HTML 输出的 P2P 标为不可编辑（[README](https://github.com/imhaojie/PosterMELD)）。"代码直出"不自动等于"可编辑"，关键是是否输出稳定的对象结构。

**3.3 LaTeX/Beamer**
- Paper2Video 以 Beamer 作为幻灯片层（[arXiv:2510.05096](https://arxiv.org/abs/2510.05096)）。PosterGen 认为 LaTeX 与 HTML 对普通用户不如 PPTX 易用（[arXiv:2508.17188](https://arxiv.org/abs/2508.17188)）。

**3.4 JSON 或声明式中间表示：便于 NL 编辑，需要 schema**
- ArcDeck 将修正后的 JSON 经 python-pptx 渲染（[arXiv:2604.11969](https://arxiv.org/abs/2604.11969)）。PosterLLaVA 输出 JSON 版式（[arXiv:2406.02884](https://arxiv.org/abs/2406.02884)）。RAP 使用声明式 HTML 标记（[arXiv:2610.23230](https://arxiv.org/abs/2610.23230)）。SLIDEFORGE 使用可执行 slide state（[arXiv:2609.03109](https://arxiv.org/abs/2609.03109)）。Talk to Your Slides 直接操作结构化数据（[arXiv:2505.11604](https://arxiv.org/abs/2505.11604)）。APEX 以分层 API 实现 NL 编辑（[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)）。

**3.5 图像作为输出：风格自由，编辑需要重生成或图像修补**
- APEX 的再生成类方法（直接图像生成、XML 生成）在修改范围上显著更低，并附有 "Text Distortion and Visual Artifacts in Direct Image Generation" 示例（[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)，作者报告）。
- PosterMELD 表中 GPT-Image-2 为 Editable: No（[README](https://github.com/imhaojie/PosterMELD)）。
- SLIDEFORGE 对 "GPT-Image-2 + Claude" 基线的描述是 "renders a full slide with GPT-Image-2, then decomposes it back into editable pptx... recovers editability only post-generation"（[arXiv:2609.03109](https://arxiv.org/abs/2609.03109)）。
- InfoVis 的编辑是图像级编辑（[arXiv:2610.16784](https://arxiv.org/abs/2610.16784)）。Compo 的最终产物为海报图像（[arXiv:2610.12230](https://arxiv.org/abs/2610.12230)）。
- PosterHarness 把图像模型的遵循失败做成分类（摘要），并设有 "What the Benchmark Does and Does Not Prove" 一节（[arXiv:2607.03006](https://arxiv.org/abs/2607.03006)，作者报告）。

**3.6 反馈回路与修复：有四种常见形式**
- 渲染后 VLM 检查：Paper2Poster（[arXiv:2505.21497](https://arxiv.org/abs/2505.21497)）、Any2Poster 的错误码词表（[arXiv:2606.02915](https://arxiv.org/abs/2606.02915)）、APEX 的 Review and Adjustment（[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)）。
- 几何与契约检查：PosterVisor 的 SGC 与 RCE（[arXiv:2609.17326](https://arxiv.org/abs/2609.17326)）；PosterMELD 的几何检查加 VLM 定点修复（[README](https://github.com/imhaojie/PosterMELD)）；PosterHarness 的占位符检测与几何验证（[arXiv:2607.03006](https://arxiv.org/abs/2607.03006)）。
- 渲染接地的局部修复：ReDeck 的步级渲染接地（[arXiv:2609.00194](https://arxiv.org/abs/2609.00194)）；SlideLab 的 LayoutDebugger（[arXiv:2609.30294](https://arxiv.org/abs/2609.30294)）；AutoDesign 的规则验证加视觉 critic（[arXiv:2608.13560](https://arxiv.org/abs/2608.13560)）。
- 诊断加用户确认：PROS 先列出来源依据的候选问题，由用户决定哪些成为修复目标（[arXiv:2609.01813](https://arxiv.org/abs/2609.01813)）。在本次核实的工作中，PROS 是唯一明确把用户确认设为修复门槛的（摘要）。

---

## 4. 素材复用与跨产物一致性

**4.1 PDF 解析工具（只记录正文或 README 中出现、且上下文可确认的）**

| 系统 | 工具（出处） | 素材策略 | 何时生图 |
|---|---|---|---|
| Paper2Poster | Marker 与 Docling 逐页转 Markdown，再由 LLM 结构化（[arXiv:2505.21497](https://arxiv.org/abs/2505.21497)） | 源图直接放入（Painter 渲染） | 未见 |
| PosterGen | Marker 转 Markdown 并把视觉资产存为 PNG（[arXiv:2508.17188](https://arxiv.org/abs/2508.17188)） | 源图 | 未见 |
| Any2Poster | Docling（[README](https://github.com/Any2Poster/Any2Poster) 与 [arXiv:2606.02915](https://arxiv.org/abs/2606.02915)） | 源图优先，通过分辨率与 caption 相关性检查后保留；规划器决定保留或合成 | 无合适图的面板，可选 AI 生成 |
| PosterMELD | MinerU，Marker 回退（[README](https://github.com/imhaojie/PosterMELD)） | 图表放入 PPTX 原生对象 | teaser 与 background 可选，README 称其为展示素材而非证据 |
| ConvDeck | Docling（[arXiv:2609.00226](https://arxiv.org/abs/2609.00226)） | 资产字典（图表与标题） | 未见 |
| ResearchStudio-Reel | Paper2Assets 自研抽取（工具名未核实） | 共享 bundle（稳定 section ID、图句柄、claim 锚点），被多个生成器消费（[arXiv:2607.04438](https://arxiv.org/abs/2607.04438)） | 未见 |
| PosterHarness | 正文出现 PyMuPDF（用途未核实）；真实图由确定性替换（Stage 7） | 占位符加真实图插入 | 图像模型生成版式与背景，数据图不生成（[arXiv:2607.03006](https://arxiv.org/abs/2607.03006)） |
| ArcDeck、SlideGen、EfficientPosterGen、OmniPresent、SciPostGen | 正文出现 Marker、Docling、MinerU 或 Nougat（用途未核实） | 未核实 | 未核实 |

**4.2 素材选择与版式比例**
- 面板比例：Paper2Poster 按估计内容长度分配面板并保留阅读顺序（[arXiv:2505.21497](https://arxiv.org/abs/2505.21497)）。PosterVisor 的 TOC 含 "Adaptive Global Geometry Plan"（[arXiv:2609.17326](https://arxiv.org/abs/2609.17326)）。One Figure, Every Canvas 针对图的 aspect ratio 做重排（[arXiv:2610.06852](https://arxiv.org/abs/2610.06852)）。
- 未发现直接按图像内容估计海报面板宽高比的工作（限于本次检索的 poster 相关条目）。这一判断是推断。

**4.3 跨产物一致性：有机制，但未见一致性指标**
- OmniPresent 以统一可渲染 HTML 表示做集中规划，并用 verify-and-repair 闭环处理跨海报、幻灯片、视频的冲突（[arXiv:2607.02590](https://arxiv.org/abs/2607.02590)，摘要）。
- ResearchStudio-Reel 的共享 bundle 只在抽取层共享；生成器各自渲染（[arXiv:2607.04438](https://arxiv.org/abs/2607.04438)）。
- Paper2Video 要求 slides、字幕、语音、讲者等多路通道对齐（[arXiv:2510.05096](https://arxiv.org/abs/2510.05096)）。
- 以上工作都声明了一致性目标，但本次核实的正文或摘要中，没有任何一篇报告"跨产物一致性"的量化指标。

**4.4 图级素材的可编辑化**
- DrawAI、Back2Struct 与 One Figure, Every Canvas 三篇讨论图级可编辑性与跨画布重排（见第 2.5 节）。它们与海报系统的交接点尚未被论文验证。

---

## 5. 评测基准、指标及已知缺陷

| 基准或指标 | 测什么 | 已知缺陷或注意（均来自原文或 README） |
|---|---|---|
| PaperQuiz（[Paper2Poster](https://arxiv.org/abs/2505.21497)） | 问答式信息保留，题型 verbatim 与 interpretive | 作者称它"不只是内容量，展示质量也重要"，并设有 brevity penalty，说明内容量与可读性之间存在权衡（正文）。依赖 VLM 读者，读者模型类别（开源与闭源）会影响结果（正文表 8） |
| P2PEval（[P2P](https://arxiv.org/abs/2505.17104)） | Universal 与 Fine-grained 双评测，121 对 paper–poster | 使用 LLM-as-judge 与人工 checklist；需要用 XGBoost 拟合 LLM 评分与人工标注（正文），说明 LLM 评分需要校准 |
| PPTEval（[PPTAgent](https://arxiv.org/abs/2501.03936)） | Content、Design、Coherence | 作者报告与人工偏好的一致性（正文 §5.5）。在 A Good Talk 中，作者把 PPTEval 作为基线，并报告其与人工效用排序的一致性低于其自提出的 PresentationScorer（[arXiv:2606.28531](https://arxiv.org/abs/2606.28531)，作者报告） |
| SlidesBench（[AutoPresent](https://arxiv.org/abs/2501.00912)） | 程序化生成与端到端图像生成的比较 | 作者称程序化方法更优（正文）。仅 2025 年的结论，未对 2026 年的图像模型重新检验 |
| GAD（[SlideGen](https://arxiv.org/abs/2512.04529)） | 杂乱、稀疏、碎片化 | 直接度量"信息密度–可读性"的权衡。作者报告与人工判断一致（摘要），但需要独立复核 |
| Any2Poster Bench（[Any2Poster](https://arxiv.org/abs/2606.02915)） | BenchQuiz 与 VLM-as-Judge | 评审为 VLM 读者，存在与 PaperQuiz 相同的读者依赖问题；论文附有 Limitations 附录（G 节，正文未逐句核实） |
| APEX-Bench（[APEX](https://arxiv.org/abs/2601.04794)） | 编辑指令执行与修改范围 | 评分为 VLM 多维评审（I.F.、M.S.、V.C.），修改范围本身靠 VLM 判断，没有人工编辑时间或次数的测量 |
| PosterHarness 试点（[arXiv:2607.03006](https://arxiv.org/abs/2607.03006)） | 指令遵循契约、信息传递 | 审美项为盲测成对 VLM 排序，正文表格写明本草稿采用该方式（作者报告）。论文单设 "What the Benchmark Does and Does Not Prove" 一节 |
| PosterMELD 指标（[README](https://github.com/imhaojie/PosterMELD)） | PRR、CHE、Universal、Keypoint BERTScore | README 明确："PRR is computed over all requests. CHE is conditional on print-ready outputs, while Universal Score keeps missing generations in the full-benchmark aggregate."。不同指标的分母不一致，缺失输出会以不同方式影响分数 |
| PROS-Bench（[PROS](https://arxiv.org/abs/2609.01813)） | E1–E4 编辑与修复 | 视觉评审使用 Gemini 3.1 Pro，并用于 E2 与 E4（正文）。E4 为盲测自动修复 uplift，作者报告 |
| ConvDeck 的评审设计（[arXiv:2609.00226](https://arxiv.org/abs/2609.00226)） | 生成后端与评审两个 VLM 的交叉 | 作者明确引用 LLM 评审的 self-preference bias，并用不同评审模型交叉以缓解（正文） |
| PPTBench（[arXiv:2609.29718](https://arxiv.org/abs/2609.29718)） | 编码代理的幻灯片重建 | 作者通过 10,000 次 bootstrap 报告排名稳定性（500 任务时 Kendall 0.956），这是本次核实中少数报告排名稳定性的工作（正文） |
| X+Slides（[arXiv:2606.19256](https://arxiv.org/abs/2606.19256)） | 受众条件化覆盖 | 评测以 source-grounded probes 为基础，权重随受众变化（摘要）；被测系统包括 DeepPresenter 与 NotebookLM 等 PPTX 生成系统（正文 Table 7） |

**跨基准的共性缺陷（有证据支持的部分）**
- VLM 评审偏差：ConvDeck 与 PosterHarness 都显式处理或标注了评审偏差问题（见上表）。
- 指标聚合的分母问题：PosterMELD 的 README 明确说明了 PRR、CHE 与 Universal 的分母不同。
- 信息密度与可读性的权衡：PaperQuiz 的 brevity penalty、SlideGen 的 GAD 与 SLATE 的 "visual polish and actual instructional effectiveness" 错位（[arXiv:2609.06212](https://arxiv.org/abs/2609.06212)）。
- 参考答案来源：P2PEval 与 Paper2Poster 数据集以人工海报为参考（正文）；PosterMELD 的 "Human reference" 行 PRR 为 98.7%（README，作者定义的参考）。人工海报既是参考又是上限，作者海报的风格与密度不一定是最佳答案。这一点是推断，本次没有找到直接反驳的证据。
- 编辑评测稀缺：APEX 与 PROS 是本次核实中仅有的两个编辑评测，且都依赖 VLM 或作者定义的修改范围。没有任何一篇直接测量用户修改所需的时间与次数。

---

## 6. 已被做过 vs 仍空白

区分"有证据支持"与"推断"。

### 6.1 有证据支持：已被做过

- 论文转 PPTX 或 HTML 海报并带视觉反馈回路：Paper2Poster、PosterGen、P2P、Any2Poster、PosterVisor、APEX（见第 2.1 节）。
- 自然语言编辑海报：APEX（API 级，514 条指令，[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)）；PROS（诊断加用户治理，[arXiv:2609.01813](https://arxiv.org/abs/2609.01813)）。
- 自然语言编辑幻灯片：Talk to Your Slides（不依赖图像模态，[arXiv:2505.11604](https://arxiv.org/abs/2505.11604)）；SLIDEFORGE（结构化状态，[arXiv:2609.03109](https://arxiv.org/abs/2609.03109)）；ConvDeck（阶段式对话反馈，[arXiv:2609.00226](https://arxiv.org/abs/2609.00226)）。
- 多产物共享素材：ResearchStudio-Reel 的共享 bundle（[arXiv:2607.04438](https://arxiv.org/abs/2607.04438)）；OmniPresent 的统一 HTML 表示（[arXiv:2607.02590](https://arxiv.org/abs/2607.02590)，摘要）。
- 图像模型与代码路线的直接对比：AutoPresent（程序化优于端到端生图，2025，[arXiv:2501.00912](https://arxiv.org/abs/2501.00912)）；APEX（再生成的修改范围更低，[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)）；PosterMELD（GPT-Image-2 与 Codex+Skill 的数字对比，[README](https://github.com/imhaojie/PosterMELD)）。
- 图级编辑与重排：DrawAI、Back2Struct、One Figure, Every Canvas（见第 2.5 节）。

### 6.2 仍空白或弱覆盖

- 有证据支持的空白：
  - 编辑成本的直接测量。没有论文测量用户修改海报或幻灯片所需的时间与次数（见第 5 节末尾）。
  - 跨产物一致性的量化指标。OmniPresent 与 ResearchStudio-Reel 都声明了一致性目标，但没有量化结果（见第 4.3 节）。
  - 面板宽高比的直接估计：Paper2Poster 按内容长度分配，PosterVisor 有几何计划，但都不是按图像内容与画布比例估计（见第 4.2 节）。
- 推断（无直接证据，需要实验验证）：
  - 三任务（图、poster、slides）共用同一对象图并保持 NL 编辑后的一致性：最接近的是 ResearchStudio-Reel 的共享 bundle 与 OmniPresent 的统一 HTML 表示。但它们的共享发生在抽取或规划层，编辑后的同步尚无证据。
  - 图像模型输出的可编辑性补救：InfoVis 的数据引擎依赖 PPTX，但没有证据表明可把图像输出映射回对象结构。
  - 生图路线在艺术风格和非矩形版式上的优势：PosterOmni 与 Compo 的摘要表明图像模型可以生成风格化或高度可控的版式（作者报告），但是否优于代码路线，本次未找到学术海报上的直接对比。

### 6.3 对用户定位的检验："现有工作主要靠生图模型，我们让 coding agent 直接写代码（HTML/SVG/PPTX 等），所以更方便编辑"

**结论：在 poster 与 slides 方向，前半句"现有工作主要靠生图模型"不成立；后半句"更方便编辑"只有部分成立，且证据是作者报告的代理指标。**

**(a) 不成立的部分（有证据）**
- 2.1 与 2.2 节共 34 个 poster 与 slides 系统条目中，纯代码或版式渲染 26 个（其中 PosterLlama 仅据题目判断），生图为主 3 个（InfoVis、Compo、PosterHarness），混合 3 个（Any2Poster、PosterMELD（可选）、SlideLab），未能核实 2 个（PosterForest、PostDoc）。加上 2.4 节的 HKUDS Paper2Slides（生图为主），生图为主共 4 个；视频系统 VideoAgent 为混合（可选）。
- Any2Poster 的 README 自称："Unlike prior work that pipes text through image generation models, Any2Poster guarantees zero typography hallucination"，并在对比表中把 Paper2Slides 的文字渲染列为 "AI image generation"（[README](https://github.com/Any2Poster/Any2Poster)）。该表是作者的对比，未复现。
- HKUDS/Paper2Slides 的 README 显示其默认生图模型为 gemini-3-pro-image-preview，并以单图迭代生成幻灯片（[README](https://github.com/HKUDS/Paper2Slides)）。
- 图像模型在多个代码路线论文中是基线而非主流方案：AutoPresent（[arXiv:2501.00912](https://arxiv.org/abs/2501.00912)）、PosterGen 与 GPT-4o-Image（[arXiv:2508.17188](https://arxiv.org/abs/2508.17188)）、Paper2Poster 的 4o-Image（[arXiv:2505.21497](https://arxiv.org/abs/2505.21497)）、APEX 的直接图像生成（[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)）、RAP 的 Nano Banana（[arXiv:2610.23230](https://arxiv.org/abs/2610.23230)）、SLIDEFORGE 的 GPT-Image-2 + Claude（[arXiv:2609.03109](https://arxiv.org/abs/2609.03109)）。

**(b) 成立的部分（有证据，但为作者报告）**
- 图像优先的输出编辑性弱：SLIDEFORGE 称图像优先基线 "recovers editability only post-generation"（[arXiv:2609.03109](https://arxiv.org/abs/2609.03109)）；PosterMELD 把 GPT-Image-2 标为 Editable: No（[README](https://github.com/imhaojie/PosterMELD)）；APEX 的再生成类方法修改范围分数显著更低（[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)）。
- 结构化表示支持 NL 编辑：Talk to Your Slides 有意不依赖图像模态（[arXiv:2505.11604](https://arxiv.org/abs/2505.11604)）；APEX 以 API 级操作完成 NL 编辑（[arXiv:2601.04794](https://arxiv.org/abs/2601.04794)）。
- LLM 写代码的路线在 slides 中已有多个实现：AutoPresent、SlideCoder、ConvDeck（LLM 生成 JavaScript，经 PptxGenJS 生成 PPTX）、ArcDeck（JSON 经 python-pptx）、PPTBench 的编码代理设置（[arXiv:2609.29718](https://arxiv.org/abs/2609.29718)）。

**(c) 需要修正的部分（有证据）**
- "代码"不等于"可编辑"。PosterMELD 的表中，HTML 输出的 P2P 为 Editable: No，PPTX 输出的 Paper2Poster 为 Yes（[README](https://github.com/imhaojie/PosterMELD)）。可编辑性取决于是否输出稳定的原生对象，而非语言本身。
- 多数代码系统并非"自由 coding agent"。APEX 用分层 API，Paper2Poster 用固定的 python-pptx 渲染，PosterMELD 用模板槽位，SLIDEFORGE 用可执行 slide state。自由代码生成的代表是 PosterMELD 的 Codex+Skill 基线，其单次成本为 $10.78，而 GPT-Image-2 为 $0.18（[README](https://github.com/imhaojie/PosterMELD)，作者报告）。
- 质量上不是单向优势。PosterMELD 表中 GPT-Image-2 的 PRR（85.2%）与 Universal（4.948）高于 Codex+Skill（82.8%，4.876）（[README](https://github.com/imhaojie/PosterMELD)，作者报告）。"代码路线更好"的证据只在可编辑性与成本方向，在输出质量上并不成立。

**(d) 未被测量的部分（推断）**
- "更方便编辑"从未被直接测量。现有证据是二元标签（Editable: Yes/No）、修改范围分数（APEX，VLM 评）与修复 uplift（PROS，E4）。没有任何一篇测量用户的编辑时间、次数或成功率。
- 生图路线在视觉自由度上的优势未被消除。InfoVis、Compo 与 PosterOmni 显示图像模型可做风格化版式；PosterHarness 把图像模型的遵循失败做成分类，但没有与代码路线在同一基准上的头对头比较。

**(e) 对用户设想的改写建议（推断，供参考）**
- 将定位改为："在 poster 与 slides 上，代码化或结构化表示是主流；生图主要用于视觉素材，部分工作把生图作为主体（InfoVis、Compo、PosterHarness）。"
- 把"可编辑"操作化为原生对象级：稳定 ID、可单独修改、导出可打开的 PPTX，并用修改次数与修改范围越界率测量。
- 论文中应同时报告代码路线的成本代价（PosterMELD 的 $10.78 对 $0.18）与质量差距，避免只引用编辑性的一方。

---

## 7. 未能核实

- PosterForest（[arXiv:2508.21720](https://arxiv.org/abs/2508.21720)）：HTML 404，PDF 无法用 pdftotext 解析（xref 错误）。只核实了题目与摘要。
- PostDoc、PosterLlama、Qiang 2016 的方法与评测细节：只读了题目、摘要或引言。
- SciPostGen 的指标与开源状态；PresentAgent、VideoAgent、PresentAgent-2 的表示与评测细节。
- AutoPage 的流程：只有检索摘要，正文未逐段核实。
- X+Slides 被测系统的表示与生图情况：只确认 DeepPresenter 与 NotebookLM 出现在 Table 7。
- OmniPresent 的评测数值与一致性度量；RAP、Compo、PosterVisor、PROS 的开源状态。
- Building Presentation Intelligence 的代码发布（正文声明，链接未核实）。
- ArcDeck 的仓库：仅 Paper2Poster 仓库的 awesome 列表指向 RehgLab/ArcDeck，论文正文未给出。
- ReFigBench、PPTBench 的指标细节；Talk to Your Slides 的评测与实现（只读了摘要）。
- DeepPresenter 与 NotebookLM 的表示。
- PosterOmni 的细节（只读了摘要，且为非学术海报）。
- 同名的其他 "Paper2Slides" 项目：[takashiishida/paper2slides](https://github.com/takashiishida/paper2slides)（Beamer 路线）与 [whats2000/paper2slides-plus](https://github.com/whats2000/paper2slides-plus)，仅见于 WebSearch，未直接核实。
- 2026-07-01 至 11-08 窗口内是否有新的 paper-to-web 与 paper-to-video 工作：窗口内的网页子查询返回空，视频子查询只返回无关条目。
- PosterCraft 等沿用的排除项，本次未重新核实。
- 海报工作 PosterGen 的 CVPR 2026 Findings 录用信息：来自 Paper2Poster 仓库的 awesome 列表，未在 arXiv 页核实。
- 论文 PosterMELD 正文给出的仓库 Shannon4Science/PosterMELD 与 README 所在的 imhaojie/PosterMELD 的关系未核实。
- EfficientPosterGen 的评测数值，以及 PPTEval 与人工一致性的具体数值（只核实到定性描述）。
