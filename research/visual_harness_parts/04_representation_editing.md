# 可编辑图形表示、布局引擎与双向编辑：调研报告（方向 04）

调研日期：2026-11-08（UTC）。研究对象：科研视觉创作 harness 的图形表示、布局、代码与画布双向编辑、连续编辑一致性。

**证据约定**：arXiv 论文给出 v1 首发日期（API 的 `published` 与 abs 页的 `citation_date` 一致）。会议与期刊信息取自 arXiv 元数据注释、journal_ref、Crossref、官方页或论文 PDF 页眉。所有性能数字均标注"作者报告，未复现"。工具与产品能力标注"查阅 2026-11-08"。只来自 WebSearch 的断言不作为事实，归入第 9 节。

**与已有调研的关系**：沿用 `figure_harness_research_proposal.md` 中的"共享表示"设想，以及"整张 PNG 嵌入 SVG/PPTX 不构成对象级可编辑"的判断。其余已有文件与其他三个并行方向不在此重复综述。

---

## 1. 范围与检索方法

**范围**：(a) 候选表示对比；(b) 声明式/约束式图示与 LLM 结合；(c) 双向编辑与直接操作；(d) agent 可调用的编辑器生态；(e) 连续编辑一致性；(f) 可编辑性的定义与评测。

**检索路径**
- arXiv API（`export.arxiv.org/api/query`），以 `submittedDate:[202607010000 TO 202611082359]` 限定窗口。按 TikZ、SVG、图与流程图 DSL、布局与 mental map、双向编辑、slides/PPTX、编辑局部性、diff 格式等主题做约 20 组查询，再对命中的约 100 篇候选核对摘要。API 曾返回 HTTP 429，之后摘要改从 arxiv.org/abs 页面的 citation meta 读取。`all:` 加引号的短语匹配不稳定，结果经人工筛选。
- 历史工作（不限日期）按题名或作者单独检索。
- 官方 GitHub 仓库经 `gh api` 读取：anthropics/skills 的 pptx 与 canvas-design SKILL.md；excalidraw/excalidraw-mcp、jgraph/drawio-mcp、figma/mcp-server-guide、tldraw/agent-template、Any2Poster/Any2Poster 的 README。
- 官方文档经 curl 取回后抽取文本并 grep 核对：Figma Plugin API 与 MCP 文档、Google Slides MCP 配置页、Graphviz、D2、Mermaid、Typst、Office.js PowerPoint 参考页、Excalidraw JSON schema、tldraw、SVG 2、Vega-Lite。
- PDF（Penrose 补充材料、Bluefish、Cassowary）下载到 `/tmp/repr_research/web` 后用 pdftotext 只读提取，未执行其中任何内容。
- Crossref API 核对 Misue 1995、Cassowary 2001、Archambault & Purchase 的元数据。
- WebSearch 仅作线索使用。

**局限**：arXiv 不覆盖期刊与会议全库；未使用 Google、DDG、Bing。Penrose 主论文 PDF 在下载链路中被截断，其语言结构与优化表述分别由补充材料和 SIGGRAPH 历史页摘要核实。Misue 1995 全文不可得，仅核实元数据。

### 1.1 2026-07-01 至 2026-11-08 窗口内的主要新工作（arXiv v1 日期）

**LLM 生成/编辑图示代码与 DSL**
- Edit2TikZ（v1 2026-08-13）：科学图 TikZ 编辑基准，同时要求完成请求并保留无关内容。[arXiv:2608.13441](https://arxiv.org/abs/2608.13441)
- EdiTikZ（v1 2026-09-01）：从修订轨迹挖掘 391K 组 TikZ 编辑对。[arXiv:2609.01409](https://arxiv.org/abs/2609.01409)
- Figures as Programs / FigTree（v1 2026-09-01）：递归生成 SVG 程序形式的可编辑科学图。[arXiv:2609.01006](https://arxiv.org/abs/2609.01006)
- Where LLMs Fail with Visualization DSLs（v1 2026-10-01）：10 个 JSON 式可视化 DSL、41 个任务、3 个 LLM，归纳四类重复失败模式。[arXiv:2610.01873](https://arxiv.org/abs/2610.01873)
- HistGramBench（v1 2026-10-18）：历史几何图重绘为 TikZ 的结构恢复评测。[arXiv:2611.00081](https://arxiv.org/abs/2611.00081)
- PairCoder++（v1 2026-07-02）：以工具链作为验证信号的 pair programming，覆盖 TikZ 等结构化工件。[arXiv:2607.01883](https://arxiv.org/abs/2607.01883)
- UML→PlantUML 奖励回路（v1 2026-07-31）。[arXiv:2607.28987](https://arxiv.org/abs/2607.28987)
- Diagram-MMU（v1 2026-08-12）：图→代码解析与编辑基准。[arXiv:2608.12262](https://arxiv.org/abs/2608.12262)
- SVGLM（v1 2026-09-24）：以 SVG 原语作为推理中的图文桥。[arXiv:2609.30130](https://arxiv.org/abs/2609.30130)

**可编辑矢量表示与对象化**
- Chart2SVG（v1 2026-08-27）：栅格图表→结构化 SVG，并构建 Chart Structure Graph。[arXiv:2608.26544](https://arxiv.org/abs/2608.26544)
- GenGA（v1 2026-08-05）：矢量元素层级生成，并提出 SIC 指标。[arXiv:2608.05478](https://arxiv.org/abs/2608.05478)
- VectorHarness（v1 2026-09-09）：栅格→原生可编辑对象，并附带评测。[arXiv:2609.13294](https://arxiv.org/abs/2609.13294)
- Back2Struct（v1 2026-09-29）：图像→对象级 SVG/XML，可导入 PowerPoint。[arXiv:2609.37016](https://arxiv.org/abs/2609.37016)
- Editable Visual Design（v1 2026-09-03）：编码 agent 编写原生 HTML/CSS 的分层设计。[arXiv:2609.04034](https://arxiv.org/abs/2609.04034)
- MM-SVGEdit（v1 2026-09-05）：自然语言与直接操作并用的 SVG 编辑。[arXiv:2609.06116](https://arxiv.org/abs/2609.06116)
- SVG-Score（v1 2026-09-03）：文本到 SVG 的人类对齐评测。[arXiv:2609.03806](https://arxiv.org/abs/2609.03806)

**结构化 IR 与图编辑**
- SAGE（v1 2026-07-01）：Draw.io 与 Mermaid 式图的结构化编辑工具。[arXiv:2607.01102](https://arxiv.org/abs/2607.01102)
- One Figure, Every Canvas（v1 2026-10-05）：流程图多画布 relayout，输出 mxGraph XML。[arXiv:2610.06852](https://arxiv.org/abs/2610.06852)
- Weave（v1 2026-07-04）：SPICE 网表→LTspice 原理图，并做往返连通性校验。[arXiv:2607.03835](https://arxiv.org/abs/2607.03835)
- Flint（v1 2026-07-22）：可视化中间语言，编译到多种 grammar。[arXiv:2607.20775](https://arxiv.org/abs/2607.20775)
- SeaSlides（v1 2026-08-04）：幻灯片语义抽象层，HTML 与 Typst 两个后端。[arXiv:2608.03298](https://arxiv.org/abs/2608.03298)
- RAGE-Vis（v1 2026-08-12）：图表位图→参数化 IR，按视觉编码关系定位受影响字段。[arXiv:2608.11581](https://arxiv.org/abs/2608.11581)
- ChemXRG（v1 2026-09-21）：带持久原子 ID 的 DSL 与约束生成。[arXiv:2609.24457](https://arxiv.org/abs/2609.24457)
- WidgetGen（v1 2026-08-12）：直接生成可执行 JSX，与结构化管线对比。[arXiv:2608.12611](https://arxiv.org/abs/2608.12611)

**画布、直接操作与 agent 接口**
- CanvasObs（v1 2026-10-19）：2D 无限画布编辑 agent 的结构化观察。[arXiv:2610.27176](https://arxiv.org/abs/2610.27176)
- ASIL（v1 2026-08-27）：结构化状态与语义动作替代截屏点击。[arXiv:2608.26991](https://arxiv.org/abs/2608.26991)
- Plottery（v1 2026-10-09）：Jupyter 中的图形交互实时写回代码。[arXiv:2610.14306](https://arxiv.org/abs/2610.14306)
- Compo（v1 2026-10-08）：空间画布式海报生成接口。[arXiv:2610.12230](https://arxiv.org/abs/2610.12230)
- Interactive Mascot（v1 2026-07-17）：场景中心的可视化交互语法。[arXiv:2607.15523](https://arxiv.org/abs/2607.15523)
- Figma Make RCT（v1 2026-09-22）：提示到设计工具的随机对照实验。[arXiv:2609.26725](https://arxiv.org/abs/2609.26725)
- 确定性最小 diff（v1 2026-08-31）：LLM 只产出结构化意图，确定性替换文件中的目标片段（GitOps 领域）。[arXiv:2609.00227](https://arxiv.org/abs/2609.00227)
- Precedent or Intent?（v1 2026-10-28）：coding agent 对既有代码先例的遵循。[arXiv:2610.38244](https://arxiv.org/abs/2610.38244)

**编辑基准、一致性与评测**
- ChartRevise（v1 2026-09-29）：按程序的图表精确编辑协议。[arXiv:2609.38642](https://arxiv.org/abs/2609.38642)
- VAO-Bench（v1 2026-10-12）：像素、代码与 agent 三类范式的视觉工件操作。[arXiv:2610.16444](https://arxiv.org/abs/2610.16444)
- VeriEdit-Bench（v1 2026-10-03；标题为 Beyond Plausibility）：结构化资产上的确定性细粒度编辑评测。[arXiv:2610.04381](https://arxiv.org/abs/2610.04381)
- LayerWiseBench（v1 2026-09-08）：图表的图层理解与编辑。[arXiv:2609.08657](https://arxiv.org/abs/2609.08657)
- PPTBench（v1 2026-08-31）：科研流程图→可编辑 PPTX。[arXiv:2609.29718](https://arxiv.org/abs/2609.29718)
- ReFigBench（v1 2026-09-16）：科研总览图→可编辑 PPTX 的重建评测。[arXiv:2609.18844](https://arxiv.org/abs/2609.18844)
- SLIDEFORGE（v1 2026-09-02）：幻灯片作为结构化工件的可控编辑。[arXiv:2609.03109](https://arxiv.org/abs/2609.03109)
- PROS（v1 2026-09-01）：海报的问题发现、局部修复与结果分离评测。[arXiv:2609.01813](https://arxiv.org/abs/2609.01813)
- OOXML evidence forks（v1 2026-08-26）：同一 OOXML 文件被不同消费者读出不同"证据视图"。[arXiv:2608.25880](https://arxiv.org/abs/2608.25880)
- PosterVisor（v1 2026-09-15）：语义-几何契约约束海报生成。[arXiv:2609.17326](https://arxiv.org/abs/2609.17326)
- 评审器的 mutation 测试（v1 2026-08-14）。[arXiv:2608.14315](https://arxiv.org/abs/2608.14315)

窗口内未检索到 Penrose 与 LLM 结合的新工作。Feynman 是 2026-03 的窗口前工作，见第 3 节。

---

## 2. 候选表示对比

说明：表中"未核实"表示本轮没有找到一手证据，不代表该能力不存在。

| 表示 | 语义层级（对象/关系/约束） | 自动布局 | LLM 熟练度证据 | 手动编辑工具 | 往返保真 | 可测量性 | poster 复用 | 主要来源 |
|---|---|---|---|---|---|---|---|---|
| TikZ/PGF | 对象与连线为显式语句；约束能力弱（推断，未核实 PGF 手册） | 未核实 | AutomaTikZ（ICLR 2024；v1 2023-09-30）；DeTikZify（v1 2024-05-24）；TikZero（v1 2025-03-14）。Edit2TikZ 报告专有模型平均编译成功率 75%（作者报告，未复现） | TikZiT：原生格式为 PGF/TikZ 子集（查阅 2026-11-08） | TikZiT 原生格式是 TikZ 子集；任意 TikZ 代码的 GUI 往返未核实 | 编译后渲染可测；对象级 bbox 未核实 | LaTeX 生态；与 PPTX 互转未核实 | [AutomaTikZ](https://arxiv.org/abs/2310.00367)；[Edit2TikZ](https://arxiv.org/abs/2608.13441)；[TikZiT](https://tikzit.github.io/) |
| SVG | 原语加 `<g>` 分组与 id；SVG 2 规定作者可用 `data-*` 属性（[§5.11.7](https://www.w3.org/TR/SVG2/struct.html)）；语义类别需自定约定 | SVG 本身只定义绘制与坐标（推断，未逐条核实规范措辞）；布局由生成程序计算 | SVGEditBench（CVPR 2024 GDUG workshop；v1 2024-04-21）；SVGEditBench V2（v1 2025-02-26）；VectorEdits（v1 2025-06-18）：27 万对（作者报告，未复现）。StarVector（v1 2023-12-17）、OmniSVG（v1 2025-04-08）仅核实标题与日期 | 未核实（Inkscape、Illustrator 未查） | 未核实；`data-*` 与 `id` 能否在编辑器中保留需逐一测试 | SVG 2 定义 [`getBBox()`](https://www.w3.org/TR/SVG2/types.html)；SVGEditBench 以渲染 PNG 的 MSE 评测 | Back2Struct 指出生成的 SVG/XML 可导入 PowerPoint | [SVGEditBench](https://arxiv.org/abs/2404.13710)；[VectorEdits](https://arxiv.org/abs/2506.15903)；[Back2Struct](https://arxiv.org/abs/2609.37016) |
| HTML/CSS | DOM 树与 class/id；关系与约束由 CSS 布局规则表达（推断） | 浏览器布局引擎（未核实具体文档） | Design2Code（v1 2024-03-05）：484 个真实网页，截图→代码（[arXiv:2403.03163](https://arxiv.org/abs/2403.03163)）；Editable Visual Design（v1 2026-09-03）写原生 HTML/CSS 并依渲染反馈迭代 | 未核实 | 未核实 | Any2Poster 用 Playwright 渲染，以 VLM 检查溢出与空白，并对失败面板做确定性 CSS 修改（[README](https://github.com/Any2Poster/Any2Poster)，查阅 2026-11-08） | Any2Poster 输出 PDF 与 PNG（同 README） | [Design2Code](https://arxiv.org/abs/2403.03163)；[Any2Poster](https://github.com/Any2Poster/Any2Poster) |
| Graphviz（DOT） | 节点、边、子图；`pos` 与 `pin` 固定节点位置（neato/fdp 下 pin 为真时节点不移动，[pin](https://graphviz.org/docs/attrs/pin/)） | 多引擎；neato 为 spring model 布局（[neato](https://graphviz.org/docs/layouts/neato/)，查阅 2026-11-08） | LegalViz（v1 2025-02-10）：用 DOT 生成法律图，23 种语言、7,010 对（[arXiv](https://arxiv.org/abs/2502.06147)） | 未核实 | 文本源；`pos`/`pin` 可保留手工位置（文档语义）；与编辑器往返未核实 | `bb` 给出绘图外接框（[bb](https://graphviz.org/docs/attrs/bb/)） | 未核实 | [pin](https://graphviz.org/docs/attrs/pin/)；[LegalViz](https://arxiv.org/abs/2502.06147) |
| ELK / elkjs | 分层图模型（端口、边标签等，未逐项核实）；选项页列出 `interactive`、`interactiveLayout` 等键（[ELK options](https://eclipse.dev/elk/reference/options.html)） | 作为引擎被采用：Mermaid 自 v12.0.0 起默认 ELK（[Mermaid](https://mermaid.js.org/config/layouts.html)）；D2 可选 ELK（[D2](https://d2lang.com/tour/layouts/)） | 未检索到直接证据 | 不适用（布局引擎，非编辑器） | 未核实 | 输出坐标（字段未核实） | 依赖渲染后端（未核实） | [ELK options](https://eclipse.dev/elk/reference/options.html) |
| Mermaid | 文本声明式图（流程、时序、类等）；约束能力有限（推断） | v12.0.0 起默认 ELK，此前为 dagre（[Mermaid](https://mermaid.js.org/config/layouts.html)） | MermaidSeqBench（v1 2025-11-18）：NL→Mermaid 时序图基准（[arXiv](https://arxiv.org/abs/2511.14967)）；SAGE 处理 Mermaid 式图的编辑 | draw.io MCP 支持 Mermaid 作为输入格式（[README](https://github.com/jgraph/drawio-mcp)，查阅 2026-11-08） | Mermaid 与 draw.io 之间的往返未核实 | 未核实 | 未核实 | [MermaidSeqBench](https://arxiv.org/abs/2511.14967)；[Mermaid](https://mermaid.js.org/config/layouts.html) |
| D2 | 文本声明式图（细节未核实） | dagre（默认）、ELK、TALA 三种引擎（[D2](https://d2lang.com/tour/layouts/)） | 未检索到直接证据 | 未核实 | 未核实 | 未核实 | 未核实 | [D2](https://d2lang.com/tour/layouts/) |
| PlantUML | UML 类图、活动图等，语义较强（推断） | 未核实 | CAS2UML（v1 2026-08-07）：557 张手绘 UML 与 PlantUML 配对，附验证脚本（[arXiv](https://arxiv.org/abs/2608.07036)）；UML→PlantUML 奖励回路（v1 2026-07-31）：作者报告编译性与转换质量提升，但奖励阶段收益仍待确认（[arXiv](https://arxiv.org/abs/2607.28987)） | 未核实 | 未核实 | CAS2UML 提供语法验证工具（同上） | 未核实 | [CAS2UML](https://arxiv.org/abs/2608.07036)；[UML 奖励回路](https://arxiv.org/abs/2607.28987) |
| Typst（CeTZ / fletcher） | 程序化内容（函数与内容块） | `measure()` 返回内容的布局尺寸（[Typst](https://typst.app/docs/reference/layout/measure/)）；fletcher 提供节点与箭头绘图（[fletcher](https://typst.app/universe/package/fletcher)）；CeTZ 的 API 受 TikZ 启发（[CeTZ](https://typst.app/universe/package/cetz)） | TeXFix-Bench（v1 2026-08-07）覆盖 LaTeX、Typst、Markdown 源码修复（[arXiv](https://arxiv.org/abs/2608.07617)）；未检索到 Typst 图生成基准 | 未核实 | 未核实 | `measure()` 直接测量尺寸（同上） | SeaSlides 以 Typst 作为后端之一（[arXiv](https://arxiv.org/abs/2608.03298)） | [Typst](https://typst.app/docs/reference/layout/measure/)；[TeXFix-Bench](https://arxiv.org/abs/2608.07617) |
| Penrose | Domain（类型）、Substance（实例与关系）、Style（视觉映射）三语言；Substance 按 Domain 参数化，按 Style 可视化（[补充材料](https://penrose.ink/media/Penrose_SIGGRAPH2020_Supplemental_Grammars.pdf)） | 图由约束的数值优化生成（[SIGGRAPH 2020 摘要](https://history.siggraph.org/learning/penrose-from-mathematical-notation-to-beautiful-diagrams-by-ye-ni-krieger-maayan-wise-et-al/)） | Feynman（v1 2026-03-13）：LLM 产出 Penrose 声明式程序，MLLM 评审后迭代；摘要称生成超过 10 万个对齐样本（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2603.12597)）。未检索到其他 LLM+Penrose 工作 | 未核实 | 单向（程序→图）为 Feynman 流程所示（推断）；图→程序未核实 | 未核实 | 未核实 | [Penrose 补充材料](https://penrose.ink/media/Penrose_SIGGRAPH2020_Supplemental_Grammars.pdf)；[Feynman](https://arxiv.org/abs/2603.12597) |
| Bluefish | 声明式关系（relations）组合图元；JSX 语法编译为 compound scenegraph（[PDF v4](https://arxiv.org/pdf/2307.00146v4)） | 论文含 layout 阶段；作者报告布局时间随 scenegraph 大小线性增长（作者报告，未复现） | 正文仅在引言与相关工作中提到 LLM 自动生成，未见 LLM 实验（同 PDF） | 未核实 | 未核实 | 未核实 | 未核实 | [arXiv:2307.00146](https://arxiv.org/abs/2307.00146)（v1 2023-06-30；页眉为 UIST '24） |
| Cassowary 类约束求解 | 线性等式与不等式约束（[TOCHI 2001 PDF](https://constraints.cs.washington.edu/solvers/cassowary-tochi.pdf)；[DOI](https://doi.org/10.1145/504704.504705)） | 增量算法，基于对偶单纯形（同 PDF） | 未检索到直接证据 | 不适用（求解器） | 不适用 | 约束违反量可直接计算（推断） | 适合作为版式求解后端（推断） | [Cassowary](https://constraints.cs.washington.edu/solvers/cassowary-tochi.pdf) |
| Vega-Lite（及 Flint IR） | 声明式 JSON 语法，"高层 grammar of interactive graphics"（[Vega-Lite](https://vega.github.io/vega-lite/)，查阅 2026-11-08）；Flint 以数据语义模型描述字段（[arXiv](https://arxiv.org/abs/2607.20775)） | 图形布局由编译器或渲染器决定（推断）；Flint 声称自动推导配置（作者报告） | "Where LLMs Fail with Visualization DSLs"（v1 2026-10-01）分析 10 个 JSON 式 DSL；是否包含 Vega-Lite 未核实 | 未核实 | 未核实 | 渲染后可检查（未核实） | 导出为图（未核实） | [Vega-Lite](https://vega.github.io/vega-lite/)；[Flint](https://arxiv.org/abs/2607.20775)；[DSL 失败分析](https://arxiv.org/abs/2610.01873) |
| draw.io（mxGraph XML） | 对象与连线（mxGraph 结构细节未核实）；SAGE 将其映射为图结构并校验修复 XML（[arXiv](https://arxiv.org/abs/2607.01102)） | One Figure 以 agentic pipeline 生成 mxGraph XML 并做 relayout（[arXiv](https://arxiv.org/abs/2610.06852)）；draw.io 内置布局能力未核实 | One Figure：100 张流程图、5 种宽高比，作者报告内容保真 68.6%，先前工作为 11.2–41.4%（作者报告，未复现；Gemini 3.1 Pro 评审，经人工校验）。draw.io 官方 MCP 支持 XML、CSV、Mermaid 生成（[README](https://github.com/jgraph/drawio-mcp)） | draw.io 编辑器；官方 MCP 提供"Open in draw.io"（同 README，查阅 2026-11-08） | SAGE 报告生成的 XML 存在需修复的结构问题；往返保真未单独测量 | 未核实 | One Figure 面向幻灯片与海报等多画布（同摘要） | [SAGE](https://arxiv.org/abs/2607.01102)；[One Figure](https://arxiv.org/abs/2610.06852)；[draw.io MCP](https://github.com/jgraph/drawio-mcp) |
| Excalidraw JSON | 元素数组，含 id 与几何字段（如 width、height）（[JSON schema](https://docs.excalidraw.com/docs/codebase/json-schema)） | 无自动布局证据（未核实） | 白板数据集（v1 2026-03-26）：24 段 Excalidraw 演示与旁白，元素带毫秒级创建时间戳（[arXiv](https://arxiv.org/abs/2603.25870)） | Excalidraw 编辑器；官方 excalidraw-mcp 为 MCP App，支持流式渲染与全屏交互编辑（[README](https://github.com/excalidraw/excalidraw-mcp)，查阅 2026-11-08） | 官方规定：编辑、改类型、撤销/重做时保留 ID；复制粘贴或插入时生成新 ID（[schema](https://docs.excalidraw.com/docs/codebase/json-schema)） | 几何字段可直接读取（同上） | 未核实 | [schema](https://docs.excalidraw.com/docs/codebase/json-schema)；[excalidraw-mcp](https://github.com/excalidraw/excalidraw-mcp) |
| tldraw 数据模型 | records、shape，以及连接形状的 binding（如箭头）（[docs](https://tldraw.dev/docs/shapes)） | 提供对齐、分布、堆叠等多对象操作（[agent-template](https://github.com/tldraw/agent-template)，查阅 2026-11-08）；未见约束求解布局（推断） | 官方 starter kit 让 agent 创建、更新、删除 shape（同 README）；未检索到 tldraw 的 LLM 基准 | tldraw SDK 与画布编辑器 | 未核实 | 未核实 | 未核实 | [tldraw docs](https://tldraw.dev/docs/shapes)；[agent-template](https://github.com/tldraw/agent-template) |
| PPTX / OOXML（python-pptx、Office.js） | 形状、占位符、分组、图表；Office.js 参考页列出 PowerPoint.Shape、ShapeCollection、ShapeGroup 等类型（[Office.js](https://learn.microsoft.com/en-us/javascript/api/powerpoint?view=powerpoint-js-preview)，查阅 2026-11-08） | 绝对坐标，无约束求解（推断） | PPTBench（v1 2026-08-31）：500 个科研流程图任务、36 种配置，作者报告最佳 77.34、中位 24.38（作者报告，未复现）；ReFigBench（v1 2026-09-16）；SLIDEFORGE（v1 2026-09-02）；PROS（v1 2026-09-01） | PowerPoint；Office.js 可编程操作 | OOXML 有 21 处证据分歧，13 个抽取工具中均至少出现一处（[arXiv](https://arxiv.org/abs/2608.25880)）；python-pptx 的 `text_frame.text` 会折叠格式（[Anthropic pptx SKILL](https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md)） | LibreOffice 渲染做溢出检查（同 SKILL）；ReFigBench 使用确定性检查（[arXiv](https://arxiv.org/abs/2609.18844)） | 直接输出可编辑 PPTX 海报（PosterMELD，v1 2026-08-03，[arXiv](https://arxiv.org/abs/2608.02218)；PROS） | [PPTBench](https://arxiv.org/abs/2609.29718)；[ReFigBench](https://arxiv.org/abs/2609.18844)；[OOXML forks](https://arxiv.org/abs/2608.25880) |
| Figma（节点树） | 节点树，含 frames、components、variables、auto layout（[MCP guide](https://github.com/figma/mcp-server-guide)，查阅 2026-11-08）；节点 id 在文档内唯一（[Plugin API](https://developers.figma.com/docs/plugins/api/figma/)） | 支持 auto layout（MCP guide 提及；规则细节未核实） | Figma Make RCT（v1 2026-09-22）：完成时间约缩短 20%（作者报告，未复现；随机对照实验）；AI Prototyper（v1 2026-07-16）：Figma 插件加 RAG（[arXiv](https://arxiv.org/abs/2607.14830)） | Figma 编辑器 | 未核实 | 插件 API 可用 id 取节点（`figma.getNodeByIdAsync`）；几何字段未核实 | 未核实 | [Figma Plugin API](https://developers.figma.com/docs/plugins/api/figma/)；[Figma Make RCT](https://arxiv.org/abs/2609.26725) |

---

## 3. 声明式/约束式图示系统与 LLM 结合的证据

### 3.1 设计思想与已有证据
- **Penrose**：三语言分离（Domain、Substance、Style），图由约束的数值优化生成（[SIGGRAPH 2020 摘要](https://history.siggraph.org/learning/penrose-from-mathematical-notation-to-beautiful-diagrams-by-ye-ni-krieger-maayan-wise-et-al/)；[补充材料](https://penrose.ink/media/Penrose_SIGGRAPH2020_Supplemental_Grammars.pdf)）。Feynman（v1 2026-03-13）是本轮核实到的唯一 LLM 直接写 Penrose 程序的工作。其流程是：LLM 枚举领域概念并规划，写出声明式程序，由 Penrose 渲染，再由 MLLM 评审迭代。摘要称优化式渲染"注入新的随机性"以获得多样性，并称生成超过 10 万个对齐样本（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2603.12597)）。
- **Bluefish**：JSX 声明式关系，编译为 scenegraph 后布局（[PDF](https://arxiv.org/pdf/2307.00146v4)）。论文正文把 Penrose 与 Basalt 作为对比对象。未见 LLM 实验。
- **Cassowary**：增量求解线性约束，适用于 UI 布局（[TOCHI 2001 PDF](https://constraints.cs.washington.edu/solvers/cassowary-tochi.pdf)）。未见 LLM 工作。
- **DiagrammerGPT**（v1 2023-10-18；COLM 2024）：LLM 生成并审核 diagram plan，再由 DiagramGLIGEN 生成图像（[arXiv](https://arxiv.org/abs/2310.12128)）。输出是图像，不是可编辑对象，是本方向的反例边界。

### 3.2 "规划—结构化中间表示—渲染"的 2026 证据
- **Flint**（v1 2026-07-22）：以语义化数据模型描述可视化，编译到 Vega-Lite、ECharts、Chart.js，并声称人与 AI agent 都能使用（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2607.20775)）。
- **SeaSlides**（v1 2026-08-04）：模型只写结构化内容，版式、样式与渲染由模板负责。分别实现 HTML 与 Typst 后端，并设三个反馈阶段，定位构建错误、约束违反与视觉缺陷（[arXiv](https://arxiv.org/abs/2608.03298)）。
- **ChemXRG**（v1 2026-09-21）：DSL 中有持久原子 ID 与反应约束，并配合执行检查。作者报告编译器接受率与程序一致性提升（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2609.24457)）。
- **WidgetGen**（v1 2026-08-12）：直接生成可执行 JSX，不依赖固定 UI schema。作者报告在多数视觉重建指标上优于结构化的 Widget2Code 管线（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2608.12611)）。这说明通用 IR 的表达覆盖与可靠性之间存在取舍。

### 3.3 LLM 对 DSL 的熟练度
- **Where LLMs Fail with Visualization DSLs**（v1 2026-10-01）：评测 10 个 JSON 式可视化 DSL、41 个任务、3 个 LLM，用 JSON 与渲染检查，并对失败案例做定性编码，归纳四类重复失败模式，并将其链接到具体 DSL 特征（[arXiv](https://arxiv.org/abs/2610.01873)）。摘要未给出数字；是否包含 Vega-Lite 未核实。
- **LegalViz**（v1 2025-02-10）与 **MermaidSeqBench**（v1 2025-11-18）分别给出 DOT 与 Mermaid 生成的基准（[LegalViz](https://arxiv.org/abs/2502.06147)；[MermaidSeqBench](https://arxiv.org/abs/2511.14967)）。

### 3.4 小结
- **证据**：LLM 能写 Penrose 声明式程序（Feynman，作者报告）；DSL 设计会改变 LLM 的失败模式（[arXiv](https://arxiv.org/abs/2610.01873)）；通用 IR 有覆盖代价（WidgetGen）。
- **推断**：Penrose 类优化渲染的多样性与连续编辑所需的稳定性存在张力，需要固定位置的机制（如 Graphviz 的 pin）。

---

## 4. 双向编辑、直接操作与代码同步

### 4.1 奠基工作
- **Sketch-n-Sketch**（arXiv v1 2019-07-24；arXiv 注释标注 UIST 2019）提出 output-directed programming：对输出图形的直接操作对应程序修改，鼠标无法完成的编辑则通过文本编辑完成（[arXiv](https://arxiv.org/abs/1907.10699)）。
- **Programmatic and Direct Manipulation, Together at Last**（v1 2015-07-10；arXiv 注释标注 PLDI 2016）：用户写程序生成 SVG 画布，直接操作画布后系统推断程序更新（[arXiv](https://arxiv.org/abs/1507.02988)）。

### 4.2 2026 年的同类机制
- **Plottery**（v1 2026-10-09）：Jupyter 扩展，用 API 类型注释为 Matplotlib 加上图形界面，界面交互立即写回用户代码。用户研究显示参与者在模态间切换：图形界面用于直接视觉修改，代码用于快速编辑与复制，AI 用于宽泛支持。这是质性结论，参与人数未核实（[arXiv](https://arxiv.org/abs/2610.14306)）。
- **MM-SVGEdit**（v1 2026-09-05）：两阶段（视觉定位→修改），同时支持自然语言与鼠标键盘直接操作。在 14,476 个 QA 对上训练与评测，作者报告精度、效率与用户感知控制均提升（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2609.06116)）。
- **SAGE**（v1 2026-07-01）：浏览器工具，把 Draw.io 与 Mermaid 式图映射为图结构。自然语言先转为结构化编辑意图，再转为图操作，并校验与修复 Draw.io XML，输出版本化工件。评测指标包括结构有效性、编辑成功率、无关元素保持率与失败原因（[arXiv](https://arxiv.org/abs/2607.01102)）。
- **CanvasObs**（v1 2026-10-19）：为 2D 无限画布 agent 提供结构化观察，包括身份与状态、可见性与结构、关系、画布外对象边界。在 1,200 次浏览器试验中，正确目标选择率从 16.5% 升到 48.3%，完整任务成功率从 4.3% 升到 25.0%（作者报告，未复现；附 95% 置信区间）（[arXiv](https://arxiv.org/abs/2610.27176)）。
- **ASIL**（v1 2026-08-27）：以结构化 JSON 观察与代码可执行的语义动作替代截屏点击，覆盖 15 个应用。作者报告其严格成功率比 LibreOffice UNO API 高 28–38 个百分点（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2608.26991)）。
- **Interactive Mascot**（v1 2026-07-17）：把图表的标记、编码与坐标轴作为一等对象，交互建模为信息流（[arXiv](https://arxiv.org/abs/2607.15523)）。

### 4.3 写回机制的已核实模式
- **确定性写回**（[arXiv:2609.00227](https://arxiv.org/abs/2609.00227)，v1 2026-08-31，GitOps 领域）：LLM 只产出结构化字段修改意图。确定性流程借助解析器的节点位置定位目标标量的字符区间，只替换该区间，文件不重新序列化，因此 diff 最小，格式与注释保留。文中报告：统一 diff 在 GNU patch 下应用率为 96%，但约 1/7（14–20%）静默误用；整文件重写则依赖模型能力，小模型会破坏文件（作者报告，未复现）。
- **格式选择**（[Diff-XYZ](https://arxiv.org/abs/2510.12487)，v1 2025-10-14，代码领域）：作者报告 search-replace 格式对较大模型在多数任务上表现最好，小型开源模型从格式选择中获益很少（作者报告，未复现）。
- **先例依赖**（[Precedent or Intent?](https://arxiv.org/abs/2610.38244)，v1 2026-10-28，代码领域）：在 5,625 次试验中，agent 在先例与默认实现冲突时几乎总是遵循仓库先例（359/360）。三个同类本地文件带来 96% 的采纳率，兄弟资源文件仅 4%（作者报告，未复现）。

### 4.4 小结（推断）
混合工作流可分解为三条路径：画布直接操作→程序补丁（Sketch-n-Sketch、Plottery）；自然语言→结构化意图→图或片段操作（SAGE、RAGE-Vis、确定性写回）；agent 读取结构化观察（CanvasObs、ASIL）。把三者串起来需要三个不变量：单一真源、稳定 ID、确定性写回加渲染检查。各组件有证据，这三个不变量的组合本身是推断。

---

## 5. Agent 可调用的编辑器生态

查阅日期均为 2026-11-08。仓库更新时间来自 `gh` 元数据。

| 产品 | 官方 agent 接入 | 对象与 ID | 读写能力（官方描述） | 说明 |
|---|---|---|---|---|
| draw.io | [jgraph/drawio-mcp](https://github.com/jgraph/drawio-mcp)（官方组织；仓库最近更新 2026-11-08）：四种接入方式。MCP App 在对话中内嵌渲染；MCP Tool Server 在浏览器中打开；支持 XML、CSV、Mermaid | mxGraph XML（ID 与几何结构未核实） | 生成与打开；"Open in draw.io" 可编辑 | README 未描述读取现有对象的接口 |
| Excalidraw | [excalidraw/excalidraw-mcp](https://github.com/excalidraw/excalidraw-mcp)（官方组织；最近更新 2026-11-07）：MCP App，流式渲染，视口控制，全屏交互编辑；远程端点为 mcp.excalidraw.com | 元素含 id 与几何字段；编辑保留 id（[schema](https://docs.excalidraw.com/docs/codebase/json-schema)） | 渲染与交互编辑；工具清单未核实 | 写入语义需以 schema 为准 |
| tldraw | [tldraw/agent-template](https://github.com/tldraw/agent-template)（官方组织；最近更新 2026-10-28）：starter kit。默认 agent 可创建、更新、删除 shape，做对齐、分布、堆叠，移动视口，写待办；需模型 API key | records、shapes、bindings（[docs](https://tldraw.dev/docs/shapes)） | 读写画布 | starter kit 不是现成产品 |
| Figma | [figma/mcp-server-guide](https://github.com/figma/mcp-server-guide)（官方；最近更新 2026-11-07）与 [开发者文档](https://developers.figma.com/docs/figma-mcp-server/)：远程服务 https://mcp.figma.com/mcp。写入画布仅远程服务可用，写非草稿内容需 Full seat，当前 beta 免费。读取类工具受速率限制，写入类免除 | 节点 id 在文档内唯一；插件 API 支持 `figma.getNodeByIdAsync`（[Plugin API](https://developers.figma.com/docs/plugins/api/figma/)） | 读取设计上下文；写入画布（beta）；写入依赖官方 skills | 插件 API 中 `currentPage` 在 dynamic-page 模式下只读，需用 `setCurrentPageAsync` |
| Microsoft Office | Office.js PowerPoint 参考页列出 Shape、ShapeCollection、ShapeGroup 等类型（[link](https://learn.microsoft.com/en-us/javascript/api/powerpoint?view=powerpoint-js-preview)） | 形状对象（ID 语义未核实） | 可编程读写，走加载项路线 | **官方 PowerPoint MCP：未能核实。** GitHub 的 microsoft 组织下按 powerpoint 与 office 关键词的 MCP 搜索无结果；一次 WebSearch 线索亦称无。加载项路线见 [Office Add-ins 概览](https://learn.microsoft.com/en-us/office/dev/add-ins/overview/office-add-ins)（仅 WebSearch 线索，未直接核实） |
| Google Slides | [Slides MCP 配置页](https://developers.google.com/workspace/slides/api/guides/configure-mcp-server)（官方；页面最后更新 2026-11-05）：Developer Preview；端点 https://slidesmcp.googleapis.com/mcp/v1；工具为 read_presentation、read_slide_page、read_slide_page_thumbnail、update_presentation；页面称可修改版式、幻灯片与元素 | 幻灯片与元素结构（字段未核实） | 读取与修改 | OAuth 客户端需勾选"Use this client for an AI-powered agent"。官方页未给出截止日期；WebSearch 线索称 2026-11-11/12，未能核实 |
| Anthropic skills：pptx | [SKILL.md](https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md)（仓库最近推送 2026-11-06）：编辑已有 deck 的做法是解包、修改 `ppt/slides/slideN.xml`、重新打包。`scripts/office/validate.py` 做 schema 与关系检查；`thumbnail.py` 生成幻灯片网格；LibreOffice 渲染做视觉 QA。列出 python-pptx 的三项限制 | OOXML 结构 | 对象级读写（经 XML） | 视觉 QA 依赖渲染，不是对象级断言 |
| Anthropic skills：canvas-design | [SKILL.md](https://github.com/anthropics/skills/blob/main/skills/canvas-design/SKILL.md)：输出为 .md（设计哲学）与 .pdf、.png 静态作品 | 无对象级结构 | 无对象级编辑接口 | 视觉检查为人工清单式要求，不适合作为可编辑工件的生成器 |

**结论**：官方接口的深度差别很大。Figma 与 Google Slides 提供对象级读写；draw.io 与 Excalidraw 的官方 MCP 偏向渲染与生成；Office 目前只能确认对象模型与加载项路线；canvas-design 不产出可编辑工件。

---

## 6. 连续编辑一致性：机制与证据

### 6.1 机制
1. **稳定 ID 与可寻址对象**：Excalidraw 规定编辑保留 id（[schema](https://docs.excalidraw.com/docs/codebase/json-schema)）；Figma 节点 id 在文档内唯一（[Plugin API](https://developers.figma.com/docs/plugins/api/figma/)）；ChemXRG 使用持久原子 ID（[arXiv](https://arxiv.org/abs/2609.24457)）；SAGE 先把图映射为结构再做操作（[arXiv](https://arxiv.org/abs/2607.01102)）。
2. **最小改动与补丁**：2609.00227 的片段替换（见 4.3）；Diff-XYZ 的格式比较（[arXiv](https://arxiv.org/abs/2510.12487)）；SAGE 的"结构化意图→图操作"（[arXiv](https://arxiv.org/abs/2607.01102)）。
3. **整段重生成的风险**：2609.00227 报告整文件重写可能静默丢失字段或改动邻近内容（作者报告，未复现；GitOps 领域）。
4. **约束保持与局部修复**：
   - PosterVisor 把论断、来源与版式要求编译为 Semantic-Geometric Contract，以避免需求跨模块漂移，以及已通过的检查被静默失效（[arXiv](https://arxiv.org/abs/2609.17326)）。
   - ReDeck 在每个编辑步骤做渲染反馈，定位溢出、重叠、裁切（[arXiv](https://arxiv.org/abs/2609.00194)）。
   - One Figure 的 critic 结合确定性连通性检查，防止连接被静默破坏（[arXiv](https://arxiv.org/abs/2610.06852)）。
   - Weave 以逐网比较的连通性往返作为正确性证书（[arXiv](https://arxiv.org/abs/2607.03835)）。
   - RAGE-Vis 依据视觉编码与结构关系找出受影响字段（[arXiv](https://arxiv.org/abs/2608.11581)）。
5. **增量与稳定布局（mental map）**：
   - 布局调整与心智图的经典文献是 Misue、Eades、Lai、Sugiyama，*Layout Adjustment and the Mental Map*，JVLC 1995，卷 6 期 2，183–210 页（Crossref 元数据，[DOI](https://doi.org/10.1006/jvlc.1995.1010)）。全文未读。
   - 动态图的 mental map 要求相邻时间步的布局之间保持心智图（[arXiv:1202.6042](https://arxiv.org/abs/1202.6042)，v1 2012-02-27）。
   - Archambault 与 Purchase 的 *Mental Map Preservation Helps User Orientation in Dynamic Graphs* 发表于 Graph Drawing（LNCS，Crossref 记录年份 2013，[DOI](https://doi.org/10.1007/978-3-642-36763-2_42)）。仅据题目引用，全文未读。
   - Graphviz 的 `pin` 在 neato 与 fdp 中可以固定已给定位置的节点（[pin](https://graphviz.org/docs/attrs/pin/)）；ELK 选项页列出 interactive 相关键（[ELK](https://eclipse.dev/elk/reference/options.html)）。
   - **推断**：优化式渲染的随机性（Feynman 所述）与心智图稳定性相冲突，需要单独度量。
6. **代理的先例依赖**：Precedent or Intent? 显示 agent 强烈遵循既有结构（359/360，作者报告，未复现；代码领域）（[arXiv](https://arxiv.org/abs/2610.38244)）。在连续编辑中，已有结构会强烈影响后续输出。这既是一致性的来源，也可能传播错误（推断，需在图表领域验证）。

### 6.2 编辑基准中的局部性、回归与无关改动

| 基准（v1 日期） | 任务 | 是否显式度量局部性或无关改动 | 作者报告的主要结论 |
|---|---|---|---|
| [CanItEdit](https://arxiv.org/abs/2312.12450)（2023-12-11） | 105 个手工编辑问题，带隐藏测试套件；度量正确性与 ExcessCode（不必要代码量） | 是（ExcessCode，代码域） | 开源模型与闭源模型差距明显（摘要） |
| [SVGEditBench](https://arxiv.org/abs/2404.13710)（2024-04-21；CVPR 2024 GDUG workshop） | 6 类 SVG 编辑任务；渲染为 72×72 PNG 后与参考图比较 MSE | 否（整图比较，未单独度量无关改动） | GPT-4 在六项任务上均优于 GPT-3.5（摘要与正文） |
| [SVGEditBench V2](https://arxiv.org/abs/2502.19453)（2025-02-26） | 原图、目标图与指令三元组 | 否 | 作者称"仍有很大提升空间" |
| [ChartEdit](https://arxiv.org/abs/2505.11935)（2025-05-17） | 1,405 条指令，233 张图；代码与图两层评测 | 否 | 最佳模型得分 59.96（作者报告，未复现） |
| [ChartEditVista / ChartEditor](https://arxiv.org/abs/2511.15266)（2025-11-19） | 规则化的布局指标（位置、尺寸、颜色）与文字指标 | 部分（逐元素比较布局与文字） | 摘要称经大量实验与人工评测验证，具体数字未核实 |
| [Edit2TikZ](https://arxiv.org/abs/2608.13441)（2026-08-13） | 1,548 个样本，含多步编辑；人工对齐框架度量"请求完成且无关内容保留" | 是 | 专有模型平均编译成功率 75%（作者报告，未复现） |
| [ChartRevise](https://arxiv.org/abs/2609.38642)（2026-09-29） | 92,438 条记录，344 类编辑；度量原子需求完成、gratuitous changes、missed coupled updates，并结合执行成功 | 是（最直接） | 本轮只读取了摘要前半，模型对比数字未核实 |
| [VAO-Bench](https://arxiv.org/abs/2610.16444)（2026-10-12） | 1,573 个任务，9 类工件；直接编辑准确率、依赖更新、内容保留等 | 是 | 代码型系统更擅长依赖更新，像素型编辑器更快；显式声明依赖可提升两类范式（作者报告，未复现） |
| [VeriEdit-Bench](https://arxiv.org/abs/2610.04381)（2026-10-03） | 1,740 例，由 153 个 SVG、图表、网页与幻灯片的源码受控编辑得到；四轴确定性评测 | 是（目标是判定请求执行了多少，以及意外改动发生在何处） | 摘要为动机陈述，具体数字未核实 |
| [LayerWiseBench](https://arxiv.org/abs/2609.08657)（2026-09-08） | 2,800 张图，53,791 个编辑变体；含可见性约束编辑 | 是（可见性约束） | 四个图像编辑器在可见性约束编辑上的 mIoU 为 0.37–2.00%（作者报告，未复现） |
| [SAGE](https://arxiv.org/abs/2607.01102)（2026-07-01） | 单元测试与一个 Kubernetes 架构案例；保持为运行级通过或不通过 | 是（运行级） | 3 次编辑均为 Pass，未报告保持率数值（见 editing_consistency_prior_art.md §1.1） |
| [GenGA](https://arxiv.org/abs/2608.05478)（2026-08-05） | SIC 度量局部修改的传播程度 | 是（传播） | 作者称 SIC 与人工编辑成本相关（作者报告，未复现） |
| [VectorHarness-Bench](https://arxiv.org/abs/2609.13294)（2026-09-09） | 渲染保真、栅格回退覆盖、可执行对象编辑、关系保持编辑 | 是（关系保持） | 作者报告可执行编辑成功率与关系保持均提升（作者报告，未复现） |

**小结（证据）**：多数编辑基准以"任务正确"或"渲染匹配"为主。2026 年的 ChartRevise、VAO-Bench、Edit2TikZ、VeriEdit-Bench 与 SAGE 显式测量无关改动或依赖更新。CanItEdit 的 ExcessCode 是代码域较早的替代指标。

---

## 7. "可编辑性"如何定义与评测

### 7.1 已有工作的定义维度（证据）
- **对象存在性**（原生对象 vs 栅格回退）：VectorHarness-Bench 度量栅格回退覆盖（[arXiv](https://arxiv.org/abs/2609.13294)）；Back2Struct 以对象级 SVG 代替像素矢量化（[arXiv](https://arxiv.org/abs/2609.37016)）。
- **可执行性**：Edit2TikZ 的编译成功率（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2608.13441)）；PPTBench 的工件有效性（[arXiv](https://arxiv.org/abs/2609.29718)）。
- **局部性与无关改动**：ChartRevise 的 gratuitous changes（[arXiv](https://arxiv.org/abs/2609.38642)）；SAGE 的无关元素保持（[arXiv](https://arxiv.org/abs/2607.01102)）；VAO-Bench 的内容保留（[arXiv](https://arxiv.org/abs/2610.16444)）。
- **依赖与传播**：GenGA 的 SIC（[arXiv](https://arxiv.org/abs/2608.05478)）；VAO-Bench 的依赖更新；RAGE-Vis 的受影响字段（[arXiv](https://arxiv.org/abs/2608.11581)）。
- **人工成本**：LiveFigure（v1 2026-05-22，窗口前）报告 17 次人工修改达到 80% publication-readiness，对照组 NanoBanana 为 24%（作者报告，未复现）（[arXiv:2605.23527](https://arxiv.org/abs/2605.23527)）。Figma Make RCT 报告完成时间约缩短 20%（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2609.26725)）。GenGA 的 SIC 与人工成本相关（作者报告，未复现）。
- **往返保真**：Weave 的网表连通性往返（[arXiv](https://arxiv.org/abs/2607.03835)）；2609.00227 的格式与注释保留（[arXiv](https://arxiv.org/abs/2609.00227)）；OOXML 证据分歧（[arXiv](https://arxiv.org/abs/2608.25880)）；TikZiT 的原生格式为 TikZ 子集（[TikZiT](https://tikzit.github.io/)）。
- **视觉与语义忠实**：ReFigBench 结合确定性检查、两个模型族的自动评分与人工盲评（[arXiv](https://arxiv.org/abs/2609.18844)）。HistGramBench 以两个不同提供商模型的共识事实检验重绘（[arXiv](https://arxiv.org/abs/2611.00081)）。
- **评测器本身**：SVG-Score 指出 CLIP 分数对颜色、数量、空间关系等错误几乎不敏感，VLM 评审对不同错误类型与风格的敏感度不均（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2609.03806)）。PROS 主张"问题发现、局部修复、最终结果"应分开评测，其中 14.8% 的可评估已接受目标结果下降（作者报告，未复现）（[arXiv](https://arxiv.org/abs/2609.01813)）。2608.14315 用受控语义缺陷注入（mutation）检验 LLM 评审器（[arXiv](https://arxiv.org/abs/2608.14315)）。

### 7.2 建议的指标组合（推断）
1. 请求完成率（原子需求通过率，参照 ChartRevise）。
2. 无关改动率（非目标对象的几何或像素变化量）。
3. 耦合更新召回率（依赖对象是否同步修改，参照 VAO-Bench）。
4. 可执行与渲染有效率。
5. 往返一致性（代码→对象模型→代码，ID 与语义保持）。
6. 原生对象占比（栅格回退面积）。
7. 人工编辑次数与时间（需要人工实验设计）。
8. 评审器校准（mutation 注入检验）。

---

## 8. 对用户"三任务共享底层表示"的建议

### 8.1 有证据支持的事实
- 语义层与渲染层分离、由模板或组件负责版式，可降低版式漂移（[SeaSlides](https://arxiv.org/abs/2608.03298)；[PROS](https://arxiv.org/abs/2609.01813) 的原生 PPTX 写回）。
- 原生对象与栅格回退需要分开度量（[VectorHarness-Bench](https://arxiv.org/abs/2609.13294)；[ReFigBench](https://arxiv.org/abs/2609.18844)；[GenGA](https://arxiv.org/abs/2608.05478)）。
- 写回应为确定性、范围最小的替换，LLM 只产出结构化意图（[arXiv:2609.00227](https://arxiv.org/abs/2609.00227)；[SAGE](https://arxiv.org/abs/2607.01102)）。
- 编辑局部性需要显式指标，只看任务成功会掩盖无关改动（[ChartRevise](https://arxiv.org/abs/2609.38642)；[VAO-Bench](https://arxiv.org/abs/2610.16444)；[VeriEdit-Bench](https://arxiv.org/abs/2610.04381)）。
- 结构化观察能提升 agent 选择目标的准确率（[CanvasObs](https://arxiv.org/abs/2610.27176)；[ASIL](https://arxiv.org/abs/2608.26991)）。
- DSL 设计会改变 LLM 的失败模式（[arXiv](https://arxiv.org/abs/2610.01873)）；稳定 ID 与约束可以参与生成（[ChemXRG](https://arxiv.org/abs/2609.24457)）。
- 动态图文献把心智图保持作为连续布局的要求（[arXiv:1202.6042](https://arxiv.org/abs/1202.6042)；Misue 等的题名；Graphviz `pin`）。

### 8.2 推断
- 共享表示宜分四层：论文证据层（论断→来源）、语义图层（节点、边、分组、文本、资产引用，并带稳定 ID）、布局约束层（对齐、相对位置、页面约束）、渲染后端映射。论文配图与 poster 复用语义图与证据层，布局层分别求解。这与已有调研的"共享表示"设想一致。
- 目前没有单一系统同时覆盖三任务。SeaSlides、One Figure、PROS 等只覆盖其中一部分。

### 8.3 候选架构

**A. 语义图为真源，多后端编译**（Flint、SeaSlides 式）
- 结构：语义图 → 布局层 → SVG、TikZ、Typst、HTML、PPTX 后端。
- 证据：Flint 编译到多种 grammar；SeaSlides 实现 HTML 与 Typst 两个后端；VectorHarness 产出原生对象（均见前文）。
- 优点：一套 ID 与编辑语义服务三任务，poster 复用直接。
- 取舍：通用 IR 会限制表达（WidgetGen 的对比）；每个后端的保真需单独验证；新 IR 的 LLM 熟练度未知，DSL 设计直接影响失败模式（Where LLMs Fail）。

**B. 代码为真源，加侧表（sidecar）与确定性写回**（最贴近第一阶段"直接代码绘图"）
- 结构：SVG、TikZ、Typst 或 Python 代码为真源。为每个对象分配稳定 ID，并记录其代码片段位置。自然语言或手动编辑先转为结构化意图，再做片段级替换，写回后做渲染检查。
- 证据：2609.00227 的片段替换；Sketch-n-Sketch 与 Plottery 的代码画布同步；SAGE 的"意图→图操作→XML 校验修复"；ReDeck 的逐步渲染反馈；Edit2TikZ 与 VAO-Bench 显示代码型对依赖更新更有利、像素型更快。
- 优点：继承代码的可审计性与 LLM 熟练度，便于 diff 与版本控制。
- 风险：多次编辑后代码片段位置会漂移，需要 ID 锚点。Plottery 的写回依赖 API 类型注释（推断，其覆盖面有限）。布局仍依赖外部引擎。

**C. 声明式约束层加优化式渲染**（Penrose、Bluefish、Cassowary 式）
- 结构：领域声明（Domain）加实例（Substance）加视觉映射（Style），经约束求解后渲染。可用类似 Graphviz `pin` 的机制固定节点。
- 证据：Penrose 的约束数值优化；Feynman 的 LLM 写 Penrose 程序（作者报告，未复现）；Bluefish 的关系式布局；Cassowary 的增量求解。
- 优点：对齐、间距与相对位置等版式约束表达力强，便于做版式一致性检查。
- 风险：优化式渲染引入随机性，与连续编辑的稳定性冲突（推断）。目前没有证据显示 LLM 在这些系统上的编辑稳定性。学习与维护成本高。

### 8.4 推荐路径（推断）
- **第一阶段**：以 B 为主，SVG 或 TikZ 作为主要后端，Typst 作为排版友好的备选。加入稳定 ID 与渲染检查，采用 ChartRevise 式的编辑协议，并使用第 7.2 节的指标。
- **第二阶段（poster 复用）**：引入 A 的语义图作为共享层，以 PPTX 与 HTML 作为 poster 后端，参照 PROS 的"问题发现→用户授权→原生对象写回"流程。
- **C** 暂不作为主干，除非先验证其在连续编辑中的稳定性。

---

## 9. 未能核实

- **Penrose**：主论文 PDF 在下载链路中被截断，无法全文核对。Domain/Substance/Style 的结构来自补充材料，"约束数值优化"来自 SIGGRAPH 历史页摘要。Penrose 自带的图形编辑界面与图→程序回写能力未核实。
- **Misue 等（1995）**：全文未取得，仅核实 Crossref 元数据。Archambault 与 Purchase 全文未读，结论未核实。
- **Google Slides** agent OAuth 截止日期（2026-11-11 或 11-12）：官方页未给出，只见于 WebSearch 线索。
- **官方 PowerPoint MCP**：未能核实是否存在（GitHub 组织搜索与一次 WebSearch 均无结果）。
- **Figma 插件 API** 的节点几何字段（x、y、width、height）：文档页面 404，未核实。
- **Excalidraw MCP** 的读写工具清单与元素写入语义：README 只描述渲染与交互编辑，未核实。
- **draw.io** 的 mxGraph 几何结构与内置布局：未核实。
- **SVG 编辑器**（Inkscape、Illustrator）的往返保真：未查。
- **TikZ** 的布局库（graphdrawing）与 positioning 文档：tikz.dev 页面 404，未核实。
- **HTML/CSS、Mermaid、D2、Graphviz** 的手动编辑工具与往返保真：未核实。
- **ELK、D2、Penrose、tldraw** 的 LLM 证据：本轮未检索到。仅 Feynman 直接涉及 Penrose。
- **StarVector**（v1 2023-12-17）、**OmniSVG**（v1 2025-04-08）、**Chat2SVG**（v1 2024-11-25）：仅核实标题与日期，摘要未读。
- **DeTikZify、TikZero** 的会议录用：未核实。
- **Bluefish** 的会议录用：由论文页眉得出 UIST '24，未在会议官方页核对。
- **Feynman** 的数据规模（约 106,930 对、10,693 个程序）：来自 WebSearch 片段，未在论文文本中核对；本文仅引用摘要中的"超过 10 万"。
- **Diagram-MMU** 论文提到的 OpenAI Prism 功能：未核实该产品。
- **Plottery** 用户研究的参与人数与统计：未核实。
- **ChartRevise** 与 **ChartEditor** 的模型对比数字：本轮只读取了摘要前半，未核实。
- **SAGE、One Figure、Weave、Flint、SeaSlides** 的数字结论以摘要为准，全文未核对。所有性能数字均为作者报告，未复现。
- **检索覆盖**：arXiv API 曾限流（HTTP 429），窗口检索覆盖有限，不能声称穷尽。
- 本报告未运行任何被调研的系统或基准。
