# 论文到学术海报：现有系统调研（供 Figo poster 任务参考）

- 核查日期：2026-11-24
- 范围：Paper2Poster / PosterAgent、P2P、PosterGen、PosterForest、PPTAgent、ResearchStudio-Reel 的 paper2poster，以及 2026 年的 Any2Poster、PosterVisor、PosterMELD、RAP。
- 核查方式：论文正文读的是 arXiv HTML 版（下载后抽文字，只读了与下列问题相关的段落）；GitHub 星数、许可证、最近推送日期来自 GitHub API（2026-11-24 查询）；Reel 的部分读的是本仓库 `reference/reel/paper2poster/` 的 `README.md`、`SKILL.md` 与 `scripts/`、`html2pptx/` 的文件头部说明和阈值常量，没有运行任何代码。所有系统的代码都没有运行过，下面关于"检查了什么"的结论来自论文和文档的描述，不是实测。
- 凡标"未核实"的，是没能从上述来源确认的内容。
- 与本仓库的关系：`docs/design.md` 写明 v1 只做方法图，paper2poster 暂停，以后读素材包重写；本文是重写前的背景调研，`docs/design.md` 与此冲突时以后者为准。

## 1. 先看结论

1. 渲染格式分成两派：python-pptx 直出 PPTX（Paper2Poster、PosterGen、PosterMELD、PosterVisor-PPT），和 HTML/CSS 经浏览器渲染（P2P、Any2Poster、RAP、PosterVisor-HTML、Reel）。Reel 是唯一把 HTML 再转成原生可编辑 PPTX 的（`html2pptx`）。
2. P2P 论文的消融（Claude-3.7-Sonnet）里 HTML 优于 SVG 和 LaTeX，理由是"LLM 写 HTML 更熟练"，不是几何上的理由。这是该论文自己的结论，规模小，不应过度外推。
3. "版面检查"的做法有三档：(a) 只让 VLM 看图（Paper2Poster 的 Commenter、Any2Poster）；(b) 用估高算法在写入前预防溢出（PosterGen、PosterMELD 的 slot contract）；(c) 用浏览器量真实几何后给出带数字的裁决（Reel 的 `slack`/`polish`，PosterVisor-HTML 的 Playwright 几何校验，PosterMELD 的确定性门）。只有 (c) 与 Figo "环境判定、发现要点名对象和数量"一致。
4. 最新的 PosterMELD 与 PosterVisor 都明确写出"VLM 不能推翻确定性失败"（PosterMELD："a VLM cannot waive a deterministic failure"；PosterVisor："Only executable validators determine contract compliance"）。这与 Figo 的硬门原则同向。
5. 评测上，PaperQuiz（让 VLM 只看海报答论文题）已成为事实标准，被 Any2Poster 沿用；PosterMELD 提出了请求级的 Print-Ready Rate（PRR），把失败的请求计入分母，这一点 Figo 值得借用。
6. Reel 的 paper2poster 最终检查确实偏弱（见 3.7），但它的 fill loop 里的 `slack`/`polish`/`preflight` 是本次调研里最接近"环境判定"的现成实现，且只依赖 Playwright。

## 2. 各系统

### 2.1 Paper2Poster / PosterAgent（CAMEL-AI 一线，NeurIPS 2025）

- 来源：arXiv [2505.21497](https://arxiv.org/abs/2505.21497)（Pang, Lin, Jian, He, Torr）；代码 [Paper2Poster/Paper2Poster](https://github.com/Paper2Poster/Paper2Poster)（MIT，约 4055 star，最近推送 2026-11-11）；项目页 paper2poster.github.io 与 Hugging Face 数据集 Paper2Poster/Paper2Poster（后两者来自搜索结果，未打开）。
- 注：任务描述里写的"CAMEL-AI"，我在论文作者单位里看到的是 University of Waterloo、Oxford、Vector Institute；与 CAMEL-AI 的关系（PosterAgent 基于 OWL/CAMEL 工具包的可能性）本次未核实。论文基线里有 OWL，但那是对照组。
- 输入：完整论文 PDF。输出：可编辑 `.pptx`。
- 流程：
  1. Parser：Marker 与 Docling 把每页转 Markdown，LLM 生成"章节标题 -> 段落摘要"的文字库，和"图/表标题 -> 图像文件"的视觉库。
  2. Planner：LLM 把每个视觉资产匹配到最相关的章节；再用二叉树（binary-tree）布局，按估计的内容长度（词数、图尺寸）分配面板，保持阅读顺序和宽高比。论文说明"让 LLM 直接预测坐标不稳定"，所以改用二叉树把层级约束转成框。
  3. Painter-Commenter：Painter 的一部分是 LLM（把章节摘要压成要点），另一部分是确定性代码生成器（python-pptx + 预定义辅助函数），执行后渲染出该面板的图；Commenter 是 VLM，对面板区域放大（zoom-in），并附两张参考图（一张严重溢出、一张理想），给出 "overflow"、"too blank"、"good to go" 之类的反馈，循环到通过或达到最大轮数。
- 版面检查：只有 Commenter 这个 VLM。附录 H.4 承认 PPTX 没有严格的父子裁剪，PosterAgent 仍会出现文字溢出面板，Qwen 版更严重。没有确定性的几何检查（至少论文没有描述；代码未读，未核实）。
- 评测（自建基准 Paper2Poster，100 对论文-作者海报，来自 PosterSum 测试集的 ICML/NeurIPS/ICLR 2022-2024）：
  - 视觉质量：AltCLIP 与作者海报的相似度（Visual Similarity）；图与对应文字的 CLIP 相关度（Figure Relevance）。
  - 文字连贯：Llama-2-7b 的困惑度（PPL）。
  - VLM-as-Judge：六项（Element Quality、Layout Balance、Engagement 等属美学；其余属信息），1-5 分。
  - PaperQuiz：o3 为每篇论文生成 100 道选择题（50 逐字、50 解释型），六个 VLM 只看海报作答，另有按海报字数惩罚的 density-augmented 分数。
  - 论文称 PaperQuiz 与人评相关；用的 GPT-4o 与 Qwen-2.5 变体。
- 声称成本：论文摘要称约 0.005 美元把一篇论文转成 pptx（具体论文页数在我抽取的文本里是缺失的）。
- 外部对它的评价：PosterMELD 在 621 篇上测得 Paper2Poster 只有 0.2% 的请求通过 PRR（见 2.9）；这与原论文自评相差很大，可能与评测口径有关，不能直接下结论。

### 2.2 P2P（ByteDance 与 M-A-P，ICLR 2026）

- 来源：arXiv [2505.17104](https://arxiv.org/abs/2505.17104)；代码 [multimodal-art-projection/P2P](https://github.com/multimodal-art-projection/P2P)（MIT，56 star，最近推送 2025-06-06）。
- 输入：论文 PDF。输出：HTML 海报。
- 流程：三个 Agent，各配一个 Checker 做反思循环。Figure Agent 提取图表并生成描述；Section Agent 写带图索引的 Markdown 文字，Section Checker 查连贯、覆盖、忠实、图引用；Orchestrate Agent 用 HTML/CSS（flexbox 响应式列）组装，Poster Checker 看渲染结果，修"间距不平衡、元素错位"。
- 版面检查：Poster Checker 是 VLM 式的反思，论文没有描述确定性几何检查（未核实代码）。论文附录给了不加反思时的版面统计（列数、最高列高度、列高平衡），这是评测用的统计，不是生成时的门。
- 数据与评测：P2PInstruct 超过 30,000 条指令数据；P2PEval 121 对论文-海报（ACL 2022-2024 与 SciPostLayout/F1000Research），1738 条人工清单项（775 条涉及视觉元素）。两种评测：Universal（0-5 分多项，满分 50）与 Fine-Grained（清单，满分 100）；另有 ROUGE、BERTScore。
- 格式选择实验（Claude-3.7-Sonnet）：HTML 优于 SVG 与 LaTeX；原因写的是浏览器渲染能力和 LLM 对 HTML 更熟。

### 2.3 PosterGen（CVPR 2026 Findings）

- 来源：arXiv [2508.17188](https://arxiv.org/abs/2508.17188)（Zhang 等）；代码 [Y-Research-SBU/PosterGen](https://github.com/Y-Research-SBU/PosterGen)（MIT，约 265 star，最近推送 2026-06-01）。
- 输入：论文 PDF。输出：PPTX（python-pptx），再用 LibreOffice headless 转 PNG 用于检查与评测。
- 流程：ParserAgent（Marker 转 Markdown；抽成 ABT 叙事结构、每节最多 1000 词、按叙事角色给视觉资产分类）-> CuratorAgent（叙事故事板）-> LayoutAgent -> StylistAgents（ColorAgent 从机构 logo 或关键图取主题色；FontAgent）-> Renderer。
- 版面：固定三列网格，垂直对齐。LayoutAgent 是混合式：第 1、3 阶段是过程式计算坐标，第 2 阶段由 LLM 的 Balancer 调整各列利用率（提示里的目标是每列 85-95%，宁可欠填也不溢出）。关键工具：
  - 元素高度估计算法（Algorithm 1）：先二分搜索"不会触发渲染引擎缩字号的最小文本框高度"，再按换行符数量做补偿，弥补 python-pptx（只是 XML 编辑器）与 PowerPoint 实际渲染之间的差距；
  - CSS 式盒模型（margin、padding）精确控制留白。
- 检查：写入前靠估高预防溢出；最终靠 PNG 和评测的 VLM。我没有看到渲染后的确定性几何门（论文没写，代码未读）。
- 评测：自建 VLM-as-Judge 量表（内容：信息分层、覆盖、深度、完整；叙事：ABT、流畅、简洁；美学：网格、留白、锚点、平衡、配色、层级、对比、字体、强调、可读性；严格度），30 篇海报，GPT-4.1 与 Claude Sonnet 4 做评委；另有 30 人 x 10 题的用户研究，PosterGen 版面 4.15、配色 4.20、字体 4.17，对比人工 4.32、4.32、4.21。
- 安装需要 LibreOffice（README 要求）。

### 2.4 PosterForest（ACL 2026）

- 来源：arXiv [2508.21720](https://arxiv.org/abs/2508.21720)（Choi 等，KAIST）；代码 [kaist-cvml/poster-forest](https://github.com/kaist-cvml/poster-forest)（GitHub API 显示无许可证文件，14 star，最近推送 2026-06-12）。
- 核心：Poster Tree，一个层级化中间表示，同时编码文档结构和图文关系；Content、Layout、Feedback 三类 Agent 在节点级做"分析-协作-定稿"，再对整棵树迭代遍历，每轮用视觉反馈检查布局失衡、文字溢出、信息密度，直到满足约束或到最大轮数。
- 与前述方法的区别：论文强调前人（Paper2Poster、P2P）早早固定布局，只改局部；PosterForest 让内容与布局联合迭代。
- 评测：人评总体偏好 59.2%（来自搜索摘要，原文数字未逐项核对）。渲染格式与确定性检查：未核实。

### 2.5 PPTAgent（EMNLP 2025）

- 来源：arXiv [2501.03936](https://arxiv.org/abs/2501.03936)；代码 [icip-cas/PPTAgent](https://github.com/icip-cas/pptagent)（MIT；搜索结果显示，星数未查）。
- 性质：论文到幻灯片，不是海报，是 Paper2Poster 的基线之一。两阶段：先分析参考 PPT 提取"slide 模式"，再按模式生成并用反思修正；PPTEval 从内容、设计、连贯性三维评分。
- 对海报的意义：它说明"参考样例 + 模式抽取"路线（后来的 PosterMELD、RAP 也走这条路），以及 python-pptx 路线下缺少真实几何反馈的老问题。Paper2Poster 论文中 PosterAgent-4o 的 VLM 评分 3.72 对 PPTAgent-4o 的 2.11（来自搜索摘要）。本次没有细读其代码，其余细节未核实。

### 2.6 Any2Poster（2026-06）

- 来源：arXiv [2606.02915](https://arxiv.org/abs/2606.02915)（Vinaykumar 等，Princeton 等）；代码链接：论文里没有找到自己的仓库（只出现 HKUDS/Paper2Slides、Marker），未核实是否开源。
- 输入：八种来源（PDF、URL、PPTX、DOCX、Markdown、LaTeX、notebook、视频）。输出：HTML/CSS 海报，浏览器导出 PDF 与 PNG，图片以 data URI 内嵌。
- 流程：统一解析 -> 内容自适应的海报规划 -> HTML/CSS 渲染 -> 可选的 VLM 视觉反馈。
- 版面检查：VLM 裁剪每个面板，输出粗标签（overflow、too blank、visual too small、visual too large、good），再映射成确定的修复动作（溢出时缩字号并可删掉最不重要的最后一条要点；空白时加大视觉或间距；小图加大 flex 分配）。注意：检测靠 VLM，修复靠确定性规则。
- 数据校验：对条形图、折线图、表格这类由数据生成的图，只保留源文本明确支持的数据点。
- 评测：BenchQuiz（每个来源 20 道逐字 + 20 道解释题，选项随机打乱，读者不确定时答 NA）、VLM-as-Judge，也沿用 PaperQuiz；在 PaperQuiz 口径下 Overall 72.58，对 PosterAgent-4o 的 51.06-51.33；消融：去掉视觉反馈从 72.58 降到 55.50，去掉统一解析降到 58.00。

### 2.7 PosterVisor（2026-09）

- 来源：arXiv [2609.17326](https://arxiv.org/abs/2609.17326)（Li 等，百度系作者）；代码：未找到链接，未核实。
- 核心：Semantic-Geometric Contract（SGC）：把论断、来源、必需视觉、字数预算和空间承诺编译成可执行断言；Recursive Contract Enforcement（RCE）在各检查点跑断言，修复之后只复查受影响的断言（依赖闭包，必要时全量复查），防止"修一处坏另一处"。
- 检查器分两类：确定性验证器（结构与几何）和任务范围内的模型谓词（覆盖、图文一致、渲染内容质量）；合同合规只由可执行验证器决定，修复预算耗尽时返回最新产物并记录剩余违规，不假装通过。
- 实例：PosterVisor-HTML 检查内容、DOM 结构和 Playwright 渲染的几何（650 词预算、至少三张必需视觉、最多两轮内容与 DOM 修复、三次布局-渲染-检查）；PosterVisor-PPT 检查面板蓝图、可编辑 PPTX 几何和 LibreOffice 渲染结果，最多三轮。
- 评测：Paper2Poster 的 100 篇上，PPT 版问答准确率 64.47%，对 PosterGen 58.53%，人评偏好 72.5%（摘要）。消融：去掉 Geometry Verifier 后 VLM Overall 从 3.818 降到 3.573（Repair Guard 降到 3.496）。

### 2.8 RAP（2026-10）

- 来源：arXiv [2610.23230](https://arxiv.org/abs/2610.23230)（Han 等，清华）；仓库链接 VincentHancoder/RAP（许可证未核实）。
- 思路：把论文到海报看成"视觉代码"任务。从 2022-2026 年 ML 会议的 25K+ 对论文-海报"去渲染"成带类型化可填充槽的 HTML/CSS；保留 150 篇测试集。PosterRAG（免训练）：ParserAgent -> 三级 RetrievalAgent 级联（领域/任务/方法标签过滤，叙事摘要重排）-> MappingAgent 填槽 -> ReviewerAgent 迭代；另有 SFT + RL 训练的专用模型。
- 检查：程序化填充后有安全通道（清除未映射图片，扫除残留模板资源），按槽容量调整字号；ReviewerAgent 提出的 CSS 修复要过 CSS Safety Guard 规则表，拦截 `display:none`、`font-size` 小于模板原值、文字块 `overflow:hidden`、`white-space:nowrap`、省略号等"靠隐藏问题来过检查"的修法。
- 评测：多样性（LPIPS、DINOv2 余弦距离、DISTS）和类人度（FID、FDiD，相对 RAP-25K 的分布）。没有用 PaperQuiz。

### 2.9 PosterMELD（2026-08）

- 来源：arXiv [2608.02218](https://arxiv.org/abs/2608.02218)；代码 [Shannon4Science/PosterMELD](https://github.com/Shannon4Science/PosterMELD)（MIT，10 star，最近推送 2026-10-20）。
- 输入：PDF + 一个控制元组（模板、风格、密度、是否生成配图、种子等）。输出：原生可编辑 PPTX + PNG + 来源清单。
- 流程：先固定结构再写内容（template-first）。模板库从作者海报挖掘：MinerU 切块 -> VLM 合并为语义块 -> 只用空间特征做 Ward 层次聚类 -> 24 个拓扑（16 横、8 竖，4-10 个槽，均值 6.1）。每个槽有"槽合同"：归一化几何、阅读序、突出度、字数区间、要点预算、最小视觉占位、可容纳文本/图/表。五个 Agent：Content、Template、Layout、Visual，加一个循环的 Review Agent。
- 版面检查（本次调研里最完整的一份清单）：
  - 确定性门：产物存在且可重新打开、PPTX 能渲染成 PNG、画布边界、章节几何、重叠、车道溢出（lane overflow）、最小字号、素材完整性、块占用率；
  - VLM 评审：图的可读性、视觉层级、事实依据、阅读顺序、明显留白或拥挤；
  - 规则：VLM 不能豁免确定性失败；问题被规范成含区域、严重度、类别、证据、允许动作的记录；有限修复动作集（rewrite、reflow、resize、rerender），每次只动失败的方面；预算耗尽的请求记为失败，不返回。
- 评测：621 篇（新采 AAAI 2026 的 101、CVPR 2025 的 100、NeurIPS 2025 的 200，加重标注的 P2PEval 121 和 Paper2Poster 99）。指标：请求级 Print-Ready Rate（几何、可读性、素材完整、无明显事实错误，由固定的 GPT-5.5 评委判定；评委与人工标注的准确度 0.840）、对通过者的 CHE 条件分（Craftsmanship、Harmony、Expressiveness）、Universal 十项（沿用 P2P）、BERTScore、成本。
- 作者报告的结果：PRR 为 PosterMELD 81.3%、P2P 24.2%、PosterGen 15.8%、Paper2Poster 0.2%、Codex+Skill 82.8%、GPT-Image-2 85.2%、人工 98.7%。均成本 0.38 美元/请求（Codex+Skill 为 10.78）。这是作者自己的实验，所有基线都用 GPT-4o 跑，基线的低 PRR 可能与口径有关，需要独立复现。

### 2.10 ResearchStudio-Reel 的 paper2poster（本仓库 `reference/reel/paper2poster/`）

- 来源：论文 arXiv [2607.04438](https://arxiv.org/abs/2607.04438)；代码 [microsoft/ResearchStudio](https://github.com/microsoft/ResearchStudio)（本仓库 `research/reel_architecture.md` 记录为 MIT，3,555 star，推送 2026-09-21，本次未重查）。
- 形态：不是 Agent 框架，是一份 86 KB 的 `SKILL.md`（Claude Code 技能）加确定性 Python 脚本。
- 输入：paper2assets 的素材包：`manifest.json`、`assets/meta/paper_spec.md`（9 节结构化摘要）、`text.txt`、`figures.json`、`metadata.json`、`assets/figures/*.png`、可选 logo 与二维码。
- 输出：`poster.html`（单页固定画布）、`poster.pdf`（Chromium 打印）、`poster.png`、`poster.pptx`（html2pptx，原生文本和形状）、每节旁白音频（Edge TTS）。
- 流程（SKILL.md 的 Step 序）：核对素材 -> 选图（`select_figures.py`，读上游 `figure_semantics`）-> 组合模板（`references/compose_poster.py`：布局 x 样式 x 页眉 x 主题，横版 60x36 in，竖版 A0 33.1x46.8 in；11 种样式、9 种配色，种子可复现）-> 先渲染只含必要文字的精简版 -> 测量填充循环 -> 旁白 -> 页眉 logo 打包（`fit_logos.py`）-> `render_poster.py` 出 PDF/PNG 并"烘焙"扩展结果 -> html2pptx -> `verify-final` -> `deliverables`。
- 渲染格式：固定画布 HTML/CSS（Playwright + Chromium）；PPTX 由 html2pptx 走真实 DOM（块级文本框、行内加粗斜体成 run、`object-fit` 图片、带背景的块成形状、原生项目符号、pyphen 断字），再用 LibreOffice 转 PDF 与 PNG 做目视核对。
- 版面检查（确定性，真实浏览器几何）：
  - `slack`（`scripts/utils/slack.py`，1444 行）：每节卡片的 `fullRatio = (内容底边 - 卡片顶边) / 卡片高`，对所有后代做深度并集，所以溢出中间容器的子元素也会被量到。分档：大于 1.10 为 OVERFLOW，1.00-1.10 为 SPILLAGE，0.90-1.00 为 FULL，0.70-0.90 为 SPARSE，小于 0.70 为 EMPTY；报告给每节所需增减的像素（`needPx`）。
  - `polish`（`polish.py`，1219 行）：图在卡片内至少一轴占 90%（`FIG/NARROW`）；数字符号孤行；列内 space-between 造成的大块空白；卡片尾部空白（`CARD/TRAILING`、`CARD/INNER-VOID`）；内容样式多样性（Gate H，至少 5 个组件族）。默认只告警，`--strict` 才非零退出。
  - `preflight`（`preflight.py`）：静态 lint，LaTeX 残留、`$...$` 中裸 `<`、本地图片不存在、未知的 `data-measure-role`；并硬失败于页面里解析不出 poster、column、card 角色，防止对"0 个图 0 个列"的空页面报绿。
  - `verify-final`（`verify_final.py`）：对 PDF 用 `pdfinfo`，页数为 1、尺寸与 `@page` 声明在 ±0.05 in 内、文件大小上限。
  - 迭代预算：`.fill_budget.json` 记录连续未收敛次数，超过 `--max-iterations`（默认 80）退出码 3（CIRCUIT BREAKER），SKILL.md 另写了"约 12 轮/20 分钟"的软上限。
- 最终检查偏弱的证据：`scripts/utils/deliverables.py` 只检查四个文件是否存在且大于下限：`paper_spec.md` 2,000 字节、`poster.html` 20,000、`poster.pdf` 50,000、`poster.png` 20,000；文件头注释自己写明"不审内容质量，那是 slack/polish/verify-final 的事"。另外：
  - 填充达标（所有节 FULL，所有图 90% 以上）只写在 SKILL.md 的"Mandatory finishing gates"里，`deliverables` 并不重跑；`slack` 的 FULL 阈值在代码里可由环境变量 `POSTER_FULL_THRESHOLD` 改，README 与代码常量里还出现 0.99 与 0.90 两处边界（`SPILLAGE_THRESHOLD = 0.99` 对文档里的 1.00），这与 `docs/design.md` 所说"阈值在文档和代码里也不一致"一致。
  - PPTX 方面没有检查 PPTX 本身是否有文字溢出：`auto_correct_loop.py` 的文件头说明里写着，早期用 PIL 估字宽收缩字号的闭环与 soffice 实际渲染脱钩，2026-06-05 已删除；`vision_audit.py`（HTML 真值与 PPT 渲染对比）是"识别差异而不修"的审计，需要模型，不在最终检查链里（我没有核实它是否被 SKILL.md 默认调用）。
- 自动验证与交给模型的分界：确定性的是几何分档、图填充、静态 lint、PDF 页数尺寸；交给模型的是内容压缩、选图（有确定性的预选，但可能再人工）、每次填充时用什么 CSS 杠杆去调（SKILL.md 给了 `needPx` 数值指引）、视觉美感。
- 评测：Reel 的 paper2poster 没有自带评测指标；论文层面的评测见 arXiv 2607.04438，本次未读。

## 3. 比较表

| 系统 | 输入 | 渲染格式 | 内容抽取 | 布局规划 | 版面检查（自动的） | 版面检查（交给模型的） | 评测 | 代码与许可 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Paper2Poster / PosterAgent（2025） | PDF | PPTX（python-pptx），面板图用于反馈 | Marker + Docling -> LLM 摘要库 | LLM 匹配素材，二叉树分配面板 | 无（论文未描述，代码未读） | VLM Commenter 看面板（overflow、too blank） | PaperQuiz、CLIP 视觉相似、PPL、VLM 评委；100 对 | 开源，MIT，约 4055 star |
| P2P（2025，ICLR 2026） | PDF | HTML/CSS | 多 Agent，图描述 + 章节写作 | flexbox 列，LLM 生成 | 无（未描述） | Section/Poster Checker 反思 | P2PEval 121 对，Universal + 1738 条清单，ROUGE/BERTScore | 开源，MIT，56 star |
| PosterGen（2025，CVPR 2026 Findings） | PDF | PPTX（python-pptx），LibreOffice 转 PNG | Marker -> ABT 叙事 + 角色分类 | 三列网格，过程式坐标 + LLM Balancer | 写入前估高（二分搜索）、盒模型 | 评测时 VLM | 自建 VLM 量表 + 30 人用户研究 | 开源，MIT，约 265 star |
| PosterForest（2025，ACL 2026） | PDF | 未核实 | 层级 Poster Tree | 内容与布局 Agent 联合迭代 | 无（论文只写视觉反馈） | 视觉反馈查失衡、溢出、密度 | 人评、定量（细节未核实） | 开源，无许可证文件，14 star |
| PPTAgent（2025，EMNLP） | 文档 + 参考 PPT | PPTX | 参考页模式抽取 | 按模式 | 无 | 反思 | PPTEval（内容、设计、连贯） | 开源，MIT |
| Any2Poster（2026-06） | 八种来源 | HTML/CSS，浏览器导出 PDF/PNG | 统一解析 | 内容自适应规划 | 数据图校验 | VLM 标 overflow 等，规则映射成修复 | BenchQuiz、PaperQuiz、VLM 评委 | 未核实 |
| PosterVisor（2026-09） | PDF | HTML 与 PPTX 两种 | 论断与来源绑定 | 合同中的几何承诺 | Playwright 几何、PPTX 几何、断言复查 | 模型谓词仅用于难形式化的属性 | QA 准确率、VLM 评委、人评 | 未核实 |
| RAP / PosterRAG（2026-10） | LaTeX 或 PDF | HTML/CSS 槽模板 | ParserAgent | 检索相似海报模板 + 填槽 | 安全通道、CSS Safety Guard | ReviewerAgent（VLM） | 多样性、FID、FDiD | 仓库已找到，许可未核实 |
| PosterMELD（2026-08） | PDF + 控制元组 | 原生 PPTX + PNG | MinerU，槽合同约束写作 | 24 个挖掘模板，槽合同 | 十类确定性门，VLM 不能豁免 | VLM 评审（可读性、层级、留白） | PRR、CHE、Universal、成本；621 篇 | 开源，MIT，10 star |
| Reel paper2poster（2026） | paper2assets 素材包 | 固定画布 HTML -> PDF/PNG；html2pptx -> PPTX | 上游 paper_spec.md（9 节） | 布局 x 样式 x 页眉 x 主题组合 | `slack`、`polish`、`preflight`、`verify-final` | 内容压缩、CSS 调法 | 无自带指标 | 开源，MIT |

## 4. 对 Figo 的启示

### 4.1 契合 Figo 原则的机制

1. 用浏览器量真实几何，给出带对象和数值的发现。Reel 的 `slack` 给出"哪一节、fullRatio、还差多少像素"；PosterVisor-HTML 同样用 Playwright 量几何。这与 Figo "发现要点名对象和数量"完全同构，且 Figo 已有 `figo/canvas/` 的浏览器渲染与测量，可以复用而不是引入新工具。
2. VLM 只做辅助，不能推翻确定性失败。PosterMELD 与 PosterVisor 都这样写；Paper2Poster、Any2Poster 则把 VLM 作为主要检测器，这与 Figo "环境判定，agent 声称"相反，不建议照搬。
3. 修复要有边界与保护。RAP 的 CSS Safety Guard（禁止隐藏元素、缩字号、`overflow:hidden` 来"过检查"）、PosterMELD 的有限修复动作集、PosterVisor 的"修后只复查受影响断言"，都对应 Figo 的"硬门管最终产物"：门要查的是产物本身，不是 agent 的自述，所以必须堵住"用隐藏换通过"的路。
4. 预算耗尽就记失败，不假装通过（PosterMELD、PosterVisor、Reel 的 CIRCUIT BREAKER）。
5. 容量先行：PosterMELD 的槽合同（字数区间、要点预算、最小视觉占位）和 PosterGen 的估高，都是在写之前就把版面容量交给写作者，避免写完再硬塞。对应 Figo 已有的"冻结的 spec"思路：poster 的容量合同可以在 spec 阶段一次写定。
6. 素材包只读一次（paper2assets -> paper2poster）：Reel 与 Figo 的 `docs/design.md` 一致。
7. 依赖：Playwright、python-pptx 是 Figo 允许的成熟工具。需要注意：PosterGen、PosterVisor-PPT、Reel 的 html2pptx 都依赖 LibreOffice 来渲染 PPTX 做核对，而 CLAUDE.md 明确"不用 LibreOffice 等系统特定二进制"，所以这一环不能直接采用，见 4.2。

### 4.2 需要用户决定的开放问题

1. 版面的表示（最关键）。可选：
   - (a) HTML/CSS（Reel、P2P、Any2Poster、RAP）：量几何最方便，Playwright 即可；但 PPTX 要靠 DOM 到 PPTX 的转换器（Reel 的 html2pptx 有 3114 行，是个大块）。
   - (b) 直接 PPTX（Paper2Poster、PosterGen、PosterMELD）：编辑性最好，但 python-pptx 只写 XML，没有渲染引擎，文字溢出无法在本机量到（Paper2Poster 论文自己承认 PPTX 缺父子裁剪）；PosterGen 只能用估高来预防。
   - (c) SVG：与 Figo 方法图同一套表示契约（`docs/representation.md`、`svg.py`），量几何也能用同一个渲染器；本次调研没有发现以 SVG 为主渲染格式的海报系统（P2P 的消融里 SVG 不如 HTML，但那是 LLM 熟练度的比较，用的是 Claude-3.7，不一定适用于今天的模型）。这是个没有先例的选项，风险是文字换行要自己做（SVG 无自动换行）。
   - 这决定 PPTX 怎么产出，也决定能否不依赖 LibreOffice。
2. PPTX 的核对手段。不能用 LibreOffice 的话，PPTX 是否溢出怎么查？可选：只在 HTML/SVG 里量，再要求导出器逐块保真并在导出时断言（文本框尺寸来自测量值）；或在 PPTX 里给文本框设自动适配并接受差异；或把 PPTX 与 PDF 的一致性降为"尽力而为"，只把 PDF 当硬门。
3. 门检查的清单与阈值。可借的现成项：画布边界、重叠、最小字号、章节填充率（Reel 的分档与 `needPx`）、图填充率、素材完整性（图文件存在、没被缩得看不清）、PDF 页数与尺寸、占位文字残留。要决定：哪些是硬门、哪些只是告警（Reel 的 `polish` 默认只告警）；阈值写在代码里一处（Reel 的文档与代码不一致是前车之鉴）；字号下限按海报尺寸怎么定。
4. 内容忠实性怎么进门。几乎所有系统都靠 LLM 评委；PosterVisor 把"论断-来源-必需视觉"编成断言，PosterMELD 的 PRR 含"无明显事实错误"（评委判定）。Figo 的 spec 冻结原则可以让"spec 里的论断与图是否都出现在海报上"成为确定性覆盖检查，但"是否忠实"仍需评委；要决定覆盖检查做到什么粒度。
5. 评测。选项：PaperQuiz（O(100) 题，成本高但已是标准，可对比 Paper2Poster 的 100 对与 Any2Poster）、PRR（请求级，把失败计入分母，与 Figo 的硬门直接对应）、VLM 评委量表（PosterGen、PosterMELD 的 CHE）。Figo 已有 `figo/evaluation/`，是否复用其评委配置，以及是否需要 Paper2Poster 数据集上的回归集，由用户决定。
6. 单页海报的风格多样性要不要做（Reel 的 11 种样式 x 9 种配色种子化组合；PosterMELD 的 864 个控制组合；RAP 的检索模板）。这与 Figo 的"每个方向有范例集与共享风格"的机制是否复用有关。
7. 是否需要旁白、二维码、logo 这类 Reel 特有的附加物，以及是否继续沿用 paper2assets 的 9 节摘要结构还是用 Figo 的 spec。

### 4.3 我没有核实的

- Paper2Poster 与 CAMEL-AI 的关系；PosterAgent 在代码里是否有任何确定性的溢出检查。
- P2P、PosterGen、PosterForest 代码里是否有论文没提到的几何检查（只读了论文和 README，没读源码）。
- Any2Poster、PosterVisor 是否开源；RAP 仓库的许可证；PPTAgent 的星数。
- Reel 的 `vision_audit` 是否在默认流程中被调用；Reel 论文 2607.04438 的海报评测。
- PosterMELD 与各基线数字的独立复现。

## 5. 来源

- Paper2Poster：<https://arxiv.org/abs/2505.21497>，<https://github.com/Paper2Poster/Paper2Poster>
- P2P：<https://arxiv.org/abs/2505.17104>，<https://github.com/multimodal-art-projection/P2P>
- PosterGen：<https://arxiv.org/abs/2508.17188>，<https://github.com/Y-Research-SBU/PosterGen>，CVPR 2026 Findings 页：<https://openaccess.thecvf.com/content/CVPR2026F/html/Zhang_PosterGen_Aesthetic-Aware_Multi-Modal_Paper-to-Poster_Generation_Via_Multi-Agent_LLMs_CVPRF_2026_paper.html>
- PosterForest：<https://arxiv.org/abs/2508.21720>，<https://github.com/kaist-cvml/poster-forest>
- PPTAgent：<https://arxiv.org/abs/2501.03936>，<https://github.com/icip-cas/pptagent>
- Any2Poster：<https://arxiv.org/abs/2606.02915>
- PosterVisor（Semantic-Geometric Contracts）：<https://arxiv.org/abs/2609.17326>
- RAP：<https://arxiv.org/abs/2610.23230>，<https://github.com/VincentHancoder/RAP>
- PosterMELD：<https://arxiv.org/abs/2608.02218>，<https://github.com/Shannon4Science/PosterMELD>
- 搜索结果里出现但本次未读的相关工作：APEX（海报编辑，<https://arxiv.org/abs/2601.04794>）、PosterHarness（<https://arxiv.org/abs/2607.03006>）、源码感知的海报修复（<https://arxiv.org/abs/2609.01813>）。
- ResearchStudio-Reel：<https://arxiv.org/abs/2607.04438>，<https://github.com/microsoft/ResearchStudio>；本仓库副本 `reference/reel/paper2poster/`。
