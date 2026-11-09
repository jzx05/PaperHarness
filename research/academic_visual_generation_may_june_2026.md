# 2026年5—6月 AI 学术配图与论文转海报：主来源检索记录

检索日期：2026-11-08。日期统一为 UTC，以 arXiv `published` / Submission history 的 **v1 首次提交日期**为准；不把 `updated`、会议年份、仓库发布日当论文首发日。下列方法与性能陈述均为论文作者报告，未进行独立复现。

## 核心结果

严格按2026年5月1日至6月30日首发，可确认下列7篇直接相关工作。海报方向并非没有：**Any2Poster**于6月1日首发。**LiveFigure、Crafter、DiagramRAG**更直接对应科研示意图生成；另外两篇主要是评价基准，S1-Omni-Image是统一模型。

| 首发日期 | 论文及主来源 | 关联、方法与输出 | 代码/项目及注意事项 |
|---|---|---|---|
| 2026-05-22 | [LiveFigure: Generating Editable Scientific Illustration with VLM Agents](https://arxiv.org/abs/2605.23527) | VLM代理规划蓝图、参考既有配图、生成绘图脚本，经PowerPoint接口输出可编辑矢量科研插图，并用视觉诊断迭代修订。直接相关。 | [代码](https://github.com/tsinghua-fib-lab/LiveFigure)。作者报告经17次人工修改达到80% publication-readiness；这是特定评测中的结果，不等同于任何论文都可直接投稿。 |
| 2026-05-27 | [DiagramRAG: A Lightweight Framework to Retrieve Scientific Diagram for Figure Generation](https://arxiv.org/abs/2605.27931) | 从用户粗略草图检索语义和拓扑兼容的科学图，知识图谱表示和嵌入匹配辅助下游补全、生成。适合“草图到论文方法图”。 | [匿名代码库](https://anonymous.4open.science/r/DiagramRAG-A262)、[数据](https://huggingface.co/datasets/anonymous-review-a262/DiagramSketch)。匿名托管链接来自论文摘要，未验证当前可访问性。 |
| 2026-05-28 | [Crafter: A Multi-Agent Harness for Editable Scientific Figure Generation from Diverse Inputs](https://arxiv.org/abs/2605.30611) | 多代理生成多种科研图和多种输入条件；配套CraftEditor将栅格图转成可编辑SVG；CraftBench涵盖3种图类型、4种输入条件。 | [代码与基准](https://github.com/HaozheZhao/Crafter)。注意生成系统Crafter与转换/编辑系统CraftEditor的区别。 |
| 2026-06-01 | [Any2Poster: Any-Source Poster Generation Across Modalities and Domains](https://arxiv.org/abs/2606.02915) | 直接覆盖论文到学术海报；支持PDF、URL、PPTX、DOCX、Markdown、LaTeX、notebook和video八种输入，五个内容域。解析、内容组织、版式规划、渲染、视觉反馈迭代；Any2Poster Bench联合测信息保真与视觉质量。 | [代码](https://github.com/Any2Poster/Any2Poster)、[项目页](https://any2poster.github.io)。README描述HTML/CSS+Playwright，输出PDF、PNG和HTML；源图优先保留，无合适图时可选生成。README记载代码2026-05-27首次公开，但论文v1为2026-06-01 21:41:21 UTC，须区分。 |
| 2026-06-04 | [Faithful, Enriched, and Precise: Benchmarking Natural-Science Illustration Generation by T2I models](https://arxiv.org/abs/2606.05949) | FEPBench：以细粒度atom set标注测自然科学插图的指令忠实度、推理丰富度、语义精确度，区分视觉、文字、关系与布局。评测型工作。 | 摘要称数据、标注和代码将发布，未在abs页看到对应正式仓库。v2是6月5日，首发应写6月4日。 |
| 2026-06-23 | [S1-Omni-Image: A Unified Model for Scientific Image Understanding, Generation, and Editing](https://arxiv.org/abs/2606.24441) | 基于S1-VL-32B，将科学图像理解、生成和编辑统一到think-before-generate范式；支持科研插图、逻辑图、关系对比、数据图等，以及多轮编辑。模型路线。 | 摘要称公开权重、推理代码、SciGenEdit-10K，训练数据SciGenEdit共314K；这些为作者的发布声明，未逐项下载核验。 |
| 2026-06-24 | [Can AI Draw Science? A Benchmark for Evaluating Scientific Figure Generation by Text-to-Image and Multimodal Models](https://arxiv.org/abs/2606.28406) | SciDraw-Bench：32项生成任务，8种图类型、10个学科；测文本忠实、语义正确、结构质量和学科绘图惯例。评测型工作。 | 摘要明确称human-rating validation仍在进行、code-to-figure baseline为计划扩展；宜视为pilot，避免把早期结果读成充分人工验证的结论。 |

## 海报方向的时间澄清与邻近工作

若记忆线索是“5、6月发表、论文直接生成poster、多个代理、可编辑PPTX”，很可能想找的是2025年的Paper2Poster；若是HTML海报，也可能是P2P。两者都不是2026年首发。

| v1首发 | 工作 | 与需求的关系 |
|---|---|---|
| 2025-05-21 | [P2P: Automated Paper-to-Poster Generation and Fine-Grained Benchmark](https://arxiv.org/abs/2505.17104) | 三代理分别处理视觉元素、内容生成、组装，checker迭代；输出HTML海报。含30,000+条P2PInstruct指令数据、121对paper-poster的P2PEval。 |
| 2025-05-27 | [Paper2Poster: Towards Multimodal Poster Automation from Scientific Papers](https://arxiv.org/abs/2505.21497) | PosterAgent解析、规划、Painter-Commenter视觉反馈，输出可编辑.pptx海报；PaperQuiz测海报保留论文信息的能力。[代码](https://github.com/Paper2Poster/Paper2Poster)。2025-10-30是v2修订日期。 |
| 2025-08-24 | [PosterGen: Aesthetic-Aware Multi-Modal Paper-to-Poster Generation via Multi-Agent LLMs](https://arxiv.org/abs/2508.17188) | 论文到学术海报，相关但超出时间范围。 |
| 2025-08-29 | [PosterForest: Hierarchical Multi-Agent Collaboration for Scientific Poster Generation](https://arxiv.org/abs/2508.21720) | 学术海报生成，相关但超出时间范围。 |
| 2025-11-27 | [SciPostGen: Bridging the Gap between Scientific Papers and Poster Layouts](https://arxiv.org/abs/2511.22490) | 论文到海报布局，相关但超出时间范围。 |
| 2026-01-08 | [APEX: Academic Poster Editing Agentic Expert](https://arxiv.org/abs/2601.04794) | 学术海报编辑，超出时间范围。 |
| 2026-07-03 | [PosterHarness: Turning Scientific Poster Generation into an Auditable Instruction-Following Benchmark](https://arxiv.org/abs/2607.03006) | 紧邻时间窗，重点是保留真实源论文图、使用空白占位符以避免编造科学图的可审计评测。 |
| 2026-07-05 | [ResearchStudio-Reel: Automate the Last Mile of Research from Paper to Poster, Video, and Blog](https://arxiv.org/abs/2607.04438) | 紧邻时间窗，论文到可编辑poster、video、blog的工作流。 |

## 扩展的技术示意图工作

以下也在时间窗内，但不是核心“学术论文配图/海报”定位，供扩展检索：

- [PhyDrawGen: Physically Grounded Diagram Generation from Natural Language](https://arxiv.org/abs/2605.30512)，2026-05-28：从文本生成符合物理约束的力学、光学、电磁学示意图；LLM场景图+确定性物理/几何求解+VLM校验。
- [GeoSVG-RL: Geometry-Aware Reinforcement Learning for Layout-Constrained Text-to-SVG Diagram Generation](https://arxiv.org/abs/2605.25447)，2026-05-25：面向SVG技术图的布局计划、几何反馈和GRPO强化学习，强调箭头锚点、文字容纳和图连通性。
- [Helping Figures Tell their Story! Paper-Grounded Video Generation Explaining Complex Scientific Figures](https://arxiv.org/abs/2606.12576)，2026-06-10：输入已有论文图，生成解释视频，任务是图解释，不是生成静态论文配图。

## 排除与检索范围

- [simpleposter](https://arxiv.org/abs/2605.08784)，2026-05-09：产品广告海报，不列为论文转学术海报。
- [PosterCraft](https://arxiv.org/abs/2506.10741)，2025-06-12：一般审美海报，不直接等同于论文转学术海报。
- 标题含“Poster:”但实为会议展示类型的论文均排除；图像检测、图表数据提取、caption生成也不等同于配图生成。

主检索是arXiv官方API；对核心七篇中的六篇、P2P与Paper2Poster打开abs页面核对Submission history，S1-Omni-Image读取官方API元数据。另读取Any2Poster官方README确认代码发布记录和输出形式。检索式包括：

```text
(ti:poster OR abs:"scientific poster" OR abs:"academic poster")
AND submittedDate:[202605010000 TO 202606302359]

(all:poster AND (all:generation OR all:automation OR all:academic))
AND submittedDate:[202605010000 TO 202606302359]

(ti:figure OR ti:illustration OR ti:diagram)
AND (ti:generation OR ti:scientific OR ti:paper)
AND submittedDate:[202605010000 TO 202606302359]

ti:poster AND (abs:generation OR abs:agent)
```

第一式5条结果；第二式73条，逐条浏览标题后筛查直接相关摘要；第三式18条；第四式82条，用于发现时间窗外邻近poster工作。另用科学插图/figure标题全局检索补充。

检索限制：未覆盖所有期刊/会议数据库，不能据此宣称穷尽。Google命令行访问仅返回重定向，DuckDuckGo要求验证码，Bing本次返回明显无关结果，因此未将搜索引擎结果作为证据。未独立复现论文性能，也未核验所有权重/数据下载。arXiv编号月份与v1日期有时不完全一致，已优先采用实际v1日期。

机器可读原始检索记录位于同目录：`poster_search_raw.json`、`poster_all_may_june_2026.json`、`poster_verified_pages.json`。
