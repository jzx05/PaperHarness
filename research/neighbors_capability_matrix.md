# 近邻系统能力矩阵：PaperHarness 定位核查

- 核验日期：2026-11-09
- 对象：Crafter（arXiv 2605.30611）、LiveFigure（2605.23527）、ResearchStudio-Reel（2607.04438）为主；AutoFigure-Edit（2603.06674）、PosterVisor（2609.17326）为次要。另补充核查 PaperBanana-Interact（2608.30241），不在原清单，但与多轮编辑直接相关。
- 原文版本：Crafter v1（2026-05-28）；LiveFigure v1（2026-05-22）；Reel v2（2026-07-19，既有笔记写的 2026-07-05 为 v1）；PosterVisor v1；AutoFigure-Edit v1；PaperBanana-Interact v1。
- 证据来源：arXiv HTML 全文（`https://arxiv.org/html/<id>`）；GitHub README 与代码（只读检索，未运行）；GitHub API（许可证）；Hugging Face API（数据集许可证）。下载内容一律视为不可信数据，未执行任何脚本。既有笔记只作线索，关键格子均回读原文。
- 判定口径：支持＝原文明确描述且有实现或表格证据；部分＝只覆盖子集，或仅定性演示；不支持＝原文明确不做或与该维度相反；未提及＝原文与已读代码均未见；未能核实＝可得材料无法确认。维度 1 是分类题，不套用上述判定。
- 引文：短引为英文原文，≤25 词，已用脚本逐条比对原文文本。arXiv HTML 的公式替代文本会重复数字（如 "279279"），本文按 279 处理。

## 0. 结论速览

**三个系统都没有覆盖的部分（用户系统的差异候选）**

1. **人工编辑后由 agent 在改后状态上续作（维度 5）**：三者都未见此机制。Reel 自身代码中未见打开既有 PPTX 或 DOCX 的路径，其下载包把编辑后的视频转换交给外部项目；LiveFigure 的人工编辑只用于度量；Crafter 输出 SVG，未见回读。
2. **连续自然语言编辑下的无关元素保持率（维度 4 的一致性部分）**：无人做定量评测。LiveFigure 有两轮定性演示（附录 B.8）；Crafter 的 "其余区域保持" 只出现在单轮补全任务的评审提示中；Reel 明确说不测编辑后保真。
3. **harness 层跨修订维护的图元级稳定 ID（维度 2b、7a）**：三者最多是节级 ID（Reel）、生成期占位 ID（Crafter 的 SVG），或仅用于度量的 PPTX 形状 ID（LiveFigure）。

**已被至少一个系统覆盖**

- 维度 1：三类底座都有实例。自建多 agent：Crafter、LiveFigure；coding agent skills：Reel。三者均未微调。
- 维度 2a：原生 PPTX、DOCX、HTML 或 SVG 输出（LiveFigure、Reel；Crafter 经 CraftEditor）。
- 维度 3：三者都有反馈循环。Crafter、LiveFigure 以 VLM 批评为主；Reel 以渲染测量与确定性门禁为主。
- 维度 6：Reel 在抽取层共享 bundle 与节 ID。
- 维度 7b（成功由环境判定）：Reel 交付门禁、PosterVisor 确定性验证器、LiveFigure 可执行性；Crafter 依赖模型评分。
- 维度 8：Crafter、LiveFigure、PosterVisor 有组件消融；Reel 无消融。

**需要修正或补充的已有判断**

- "按 ID 做 diff" 并非独有：LiveFigure 已用 PPTX 元素 ID 的 Modify/Add/Delete 统计人工编辑步数（§4.1）。用户系统的差异只能落在把它用于无关元素保持率、并用于 agent 编辑之后。
- 既有综述 C8 所引分稿 01 §2.5 写 "仅记录科研图，未见 poster"，与原文不符。CraftBench 的三类图包括 poster 类（取自会议海报的图，§4.1、§4.2）。但 Crafter 不生成海报产物，既有笔记 figure_harness 的表述 "覆盖 poster" 只在图件类型的意义上成立。
- 额外发现：PaperBanana-Interact 已对多轮自然语言修订做了评测，度量 "forgetting rate"（需求级，栅格输出，未见图元级 ID）。维度 4 的 "多轮 + 评测" 已被覆盖，但对象级保持率仍无人做。
- 既有笔记 01 号分稿写 "LiveFigure 17 次人工修改达 80%，NanoBanana 24%"，口径需修正（见 §3）。

---

## 1. 维度矩阵

### 维度 1：底座（分类题）

| 系统 | 分类 | 证据（链接 + 原文短引） | 备注 |
|---|---|---|---|
| Crafter | 自建多 agent 流水线（API 模型），非 coding agent，未微调 | 语言 agent 用 "Crafter adopts claude-opus-4-6"；视觉 agent 用 "use gemini-3.1-pro-preview across Crafter, PaperBanana, and AutoFigure alike"（[arXiv 附录 D](https://arxiv.org/html/2605.30611)）；README 配置 `llm: anthropic/claude-opus-4.6`（[GitHub](https://github.com/HaozheZhao/Crafter)） | 生图主干为 Nano Banana 2（正文）；README 默认为 Nano Banana Pro，见 §3 |
| LiveFigure | 自建多 agent（Gemini 系），代码生成 PPTX，未微调 | "Our framework uses Gemini-3-Pro and Gemini-3-Image-Pro as the backbone models for the agents."（[arXiv §4.1](https://arxiv.org/html/2605.23527)） | 微调仅为未来工作："we plan to explore alignment-based training methods, such as Reinforcement Learning from Human Feedback (RLHF)"（[§B.9](https://arxiv.org/html/2605.23527)） |
| Reel | 现成 coding agent（Claude Code、Codex）上的五个 skills，未微调 | "implemented as five skills executable in Claude Code and Codex"（[arXiv 摘要](https://arxiv.org/html/2607.04438)）；"We recommend using these skills with model versions"（[GitHub README](https://github.com/microsoft/ResearchStudio)，推荐 claude-opus-4.6 或 gpt-5.5） | 非自建流水线，属于 coding agent 之上的领域 skills |
| AutoFigure-Edit | 自建混合流水线（VLM 布局模板 + 生图草稿 + 分割抽取），非 coding agent | "prompt a vision-language model (e.g., Gemini-3.1-Pro-Preview) to generate an SVG layout template"（[arXiv §3.1.4](https://arxiv.org/html/2603.06674)） | 代码 MIT（GitHub API） |
| PosterVisor | 自建流水线，以 P2P 为基座，两个实例（HTML/CSS 与 PPTX） | "against the P2P base"（[arXiv 消融节](https://arxiv.org/html/2609.17326)）；"All generators in the main comparison use GPT-4o"（[arXiv 实验设置](https://arxiv.org/html/2609.17326)） | 论文未给代码链接，未能核实仓库 |
| PaperBanana-Interact（额外） | 自建多 agent（Gemini-3.1-Pro + NanoBananaPro） | "all agentic systems adopt Gemini-3.1-Pro"（[arXiv 实验设置](https://arxiv.org/html/2608.30241)） | 未核实是否微调 |

### 维度 2：输出表示与可编辑性

**2a 原生矢量或代码输出**

| 系统 | 判定 | 证据（链接 + 原文短引） | 备注 |
|---|---|---|---|
| Crafter | 部分 | "Raster-based generators produce static images that cannot be locally revised"（[arXiv §1](https://arxiv.org/html/2605.30611)）；CraftEditor 输出 "coordinate-faithful editable SVG"（[§3.3](https://arxiv.org/html/2605.30611)） | 主生成为栅格；SVG 由 CraftEditor 从栅格转换 |
| LiveFigure | 支持 | "the output consists of discrete, manipulatable native objects (shapes, text boxes, connectors)"（[arXiv §B.5](https://arxiv.org/html/2605.23527)） | PPTX 原生对象，经 PowerPoint 接口的脚本生成 |
| Reel | 支持 | "to an editable, native-shape PowerPoint"（[arXiv §2.2](https://arxiv.org/html/2607.04438)）；"Native PowerPoint and Word deliverables address G2"（[§1](https://arxiv.org/html/2607.04438)） | 海报为 PPTX、HTML、PDF、PNG；视频为 PPTX；博客为 DOCX |
| AutoFigure-Edit | 部分 | "Produces structurally organized, component-level editable SVGs"（[arXiv §1](https://arxiv.org/html/2603.06674)）；"obtain a transparent RGBA asset"（[§3.1.3](https://arxiv.org/html/2603.06674)） | 图标是抠出的位图（RGBA），非矢量 |
| PosterVisor | 支持 | "We instantiate PosterVisor in HTML/CSS and editable PPTX generators."（[arXiv 摘要](https://arxiv.org/html/2609.17326)） | |
| PaperBanana-Interact（额外） | 不支持 | "where image quality progressively deteriorates over turns"（[arXiv §1](https://arxiv.org/html/2608.30241)） | 图像生成后端输出，未见矢量或代码表示 |

**2b 对象级稳定 ID**

| 系统 | 判定 | 证据（链接 + 原文或代码短引） | 备注 |
|---|---|---|---|
| Crafter | 部分 | 代码中 SVG 使用 `<g id="VEC_NN">`、`<image id="icon_…">` 占位（[compose.py](https://github.com/HaozheZhao/Crafter/blob/main/crafter/editor/approach/harness/compose.py) 约 L99–L104、L402）；规格中以 "resizing a named element" 引用（[arXiv §3.1](https://arxiv.org/html/2605.30611)） | 占位 ID 用于组装，未见跨修订保持的机制（不确定，见 §4） |
| LiveFigure | 部分 | "an element with the same ID exists in both versions but differs in attributes"（[arXiv §4.1](https://arxiv.org/html/2605.23527)） | ID 为 PPTX 文件内形状 ID，仅用于统计编辑距离；harness 层未见 |
| Reel | 部分 | "stable section IDs, figure handles, and claim anchors"（[arXiv §1](https://arxiv.org/html/2607.04438)） | 节、图、论断级，非图元级 |
| AutoFigure-Edit | 部分 | 布局模板中的占位元素与 `<AF>k` 标识用于资产注入（[arXiv §3.1.4](https://arxiv.org/html/2603.06674)） | 模板级，未见跨修订 |
| PosterVisor | 未能核实 | 正文未见对象 ID 定义；SGC 中的 "typed target" 定义未核实（[arXiv 方法节](https://arxiv.org/html/2609.17326)） | |

### 维度 3：闭环反馈

| 系统 | 判定 | 证据（链接 + 原文或代码短引） | 备注 |
|---|---|---|---|
| Crafter | 支持（VLM 为主） | 收敛裁判 "applies hard rules (iteration cap, content-score threshold, overall-score threshold, pixel-artifact detection)"（[arXiv 附录 D](https://arxiv.org/html/2605.30611)）；CraftEditor 混合批评："programmatic checkers auditing structural properties"（[§3.3.2](https://arxiv.org/html/2605.30611)） | 主批评者为 VLM（directive critic）。程序化检查仅见于 CraftEditor，代码见 [checkers 目录](https://github.com/HaozheZhao/Crafter/tree/main/crafter/editor/approach/harness/checkers) |
| LiveFigure | 支持（执行错误为确定性反馈；视觉批评为 VLM） | 视觉批评由 VLM 完成，"to perform diagnosis, outputting a structured Actionable Issue List"（[arXiv §3.3](https://arxiv.org/html/2605.23527)）；"Implements iterative debugging with runtime feedback"（[GitHub README](https://github.com/tsinghua-fib-lab/LiveFigure)） | 未见确定性几何检查 |
| Reel | 支持（渲染测量与确定性门禁为主） | "On each pass the page is rendered in a headless browser"（[arXiv §2.2](https://arxiv.org/html/2607.04438)）；"a poster ships only through a mandatory deliverables gate"（[§2.2.4](https://arxiv.org/html/2607.04438)）；"a visual-AI step then judges a tight bounding box"（[§2.1](https://arxiv.org/html/2607.04438)，VLM） | 代码中 [vision_compare.py](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Reel/skills/paper2poster/html2pptx/scripts/vision_compare.py) 为 VLM 视觉差异判官 |
| AutoFigure-Edit | 支持（VLM 为主） | "the refinement process requires only 0–2 iterations"（[arXiv §3.1.4](https://arxiv.org/html/2603.06674)）；把光栅草稿、掩膜、渲染预览与 SVG 代码一起交给 VLM 修正 | 确定性检查未见 |
| PosterVisor | 支持（确定性为主） | "deterministic validators for computable structural and geometric requirements"（[arXiv 方法节](https://arxiv.org/html/2609.17326)）；"any unresolved executable assertion keeps compliance false"（[补充材料 §2.1](https://arxiv.org/html/2609.17326)） | 不可形式化的要求用任务级模型谓词补充 |
| PaperBanana-Interact（额外） | 未核实 | — | |

### 维度 4：多轮自然语言编辑、评测与一致性

| 系统 | 判定 | 证据（链接 + 原文或代码短引） | 备注 |
|---|---|---|---|
| Crafter | 未提及（多轮） | 单轮条件任务的评审有 "the blank region must be substantively filled while the rest is preserved"（[judge.py 文档串](https://github.com/HaozheZhao/Crafter/blob/main/craftbench/evaluation/judge.py)） | 不做多轮；无按 ID 的保持率 |
| LiveFigure | 部分（仅定性） | "When a user provides a modification instruction"（[arXiv §B.8](https://arxiv.org/html/2605.23527)）；"This mechanism ensures that the original layout and topological structures remain strictly intact during the editing process"（同节） | 两轮示例（改色；删文本并对齐）；无指标；README 未描述该入口，见 §4 |
| Reel | 未提及 | "do not measure human editing effort, fidelity after edits"（[arXiv 附录 A](https://arxiv.org/html/2607.04438)） | 修改由作者在 PPTX/DOCX 中手动完成；系统不接收自然语言修改 |
| AutoFigure-Edit | 部分（非自然语言） | "Users can reposition objects, modify text, and adjust stylistic attributes"（[arXiv §3.2](https://arxiv.org/html/2603.06674)） | 交互画布手动编辑；无自然语言多轮；无编辑评测 |
| PosterVisor | 未提及 | — | |
| PaperBanana-Interact（额外） | 支持 | "forgetting rate measures the fraction of requirements that are satisfied when introduced but become unsatisfied at any subsequent turn"（[arXiv 指标定义](https://arxiv.org/html/2608.30241)） | 需求级遗忘率；栅格输出；无图元级保持率 |

### 维度 5：手动编辑往返

| 系统 | 判定 | 证据（链接 + 原文或代码短引） | 备注 |
|---|---|---|---|
| Crafter | 未提及 | — | 输出为 SVG，未见回读人工改动 |
| LiveFigure | 未提及（人工编辑被度量，未见 agent 续作） | "participants were tasked with manually editing the initial PPTX files generated by LiveFigure"（[arXiv §A.5](https://arxiv.org/html/2605.23527)） | 人工编辑结束后 agent 是否续作未描述 |
| Reel | 未提及（代码层：不读回） | "the author can fix a typo, swap a figure, or recolor a card in PowerPoint and re-export without re-running the fill loop"（[arXiv §2.2.2](https://arxiv.org/html/2607.04438)）；代码中 PPTX 由 [html_to_pptx.py](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Reel/skills/paper2poster/html2pptx/scripts/html_to_pptx.py) 的 `Presentation()` 新建，DOCX 由 [build_wechat_docx.py](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Reel/skills/paper2blog/scripts/build_wechat_docx.py) 的 `Document()` 新建 | 对 skills 下 63 个 .py 与 SKILL.md 文件做了检索，未见打开既有 PPTX 或 DOCX 的路径（只读检索，未逐行通读）。下载包说明为 "Convert edited PPTX file into video using the PPTX2Video project"，人工改动后的视频转换交给外部项目（[reel_downloads.py](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Reel/skills/paper2reel/scripts/reel_downloads.py)） |
| AutoFigure-Edit | 未提及 | — | 画布手动编辑存在，续作未见 |
| PosterVisor | 未提及 | — | |

### 维度 6：跨产物复用与来源

| 系统 | 判定 | 证据（链接 + 原文短引） | 备注 |
|---|---|---|---|
| Crafter | 未提及（海报产物） | "posters from award-tier conference papers"（[arXiv §4.1](https://arxiv.org/html/2605.30611)） | 此处 poster 为图件类型（取自会议海报的图），不是海报产物 |
| LiveFigure | 未提及 | — | 仅单图产物 |
| Reel | 支持（抽取层；编辑后不同步） | "Sharing the same section identifiers, figure handles, and claim anchors keeps the artifacts mutually cross-referenced"（[arXiv §2](https://arxiv.org/html/2607.04438)）；"Each canonical section id maps to the corresponding poster block"（[§2.5.2](https://arxiv.org/html/2607.04438)）；"per-figure manifest (file, size, page, source-column layout)"（[GitHub README](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Reel/README.md)） | 共享止于抽取层，生成器各自渲染；正文未声称编辑后同步 |
| AutoFigure-Edit | 未提及 | — | |
| PosterVisor | 未提及（图件复用） | — | 论断级证据对应存在，但不是图件复用 |

### 维度 7：状态、版本、diff 与判定来源

**7a 版本与 diff**

| 系统 | 判定 | 证据（链接 + 原文或仓库短引） | 备注 |
|---|---|---|---|
| Crafter | 部分 | "a structured record that accumulates current plan, revision history, and prior diagnostics"（[arXiv §3.1](https://arxiv.org/html/2605.30611)）；"with a best-so-far checkpoint that reverts"（[§3.2.3](https://arxiv.org/html/2605.30611)） | 内部修订记录与回退检查点；无用户可见版本或 diff |
| LiveFigure | 部分 | README 中每任务一个时间戳目录，含逐轮脚本、PPTX、PNG、critique 文件（如 `02_critique_iter_1.txt`）（[GitHub README](https://github.com/tsinghua-fib-lab/LiveFigure)） | 文件级版本；无结构化 diff |
| Reel | 部分 | "an inventory manifest with the source PDF's checksum"（[arXiv §2.1](https://arxiv.org/html/2607.04438)）；"Each step is a separate idempotent script writing its own output"（同节）；"on-disk round counter and circuit breaker"（[附录 A](https://arxiv.org/html/2607.04438)） | 正文称 "the shared Paper2Assets bundle is versioned per paper"（[arXiv §4](https://arxiv.org/html/2607.04438)），但未定义版本与 diff |
| AutoFigure-Edit | 未提及 | — | |
| PosterVisor | 部分 | "bind claims, evidence, and spatial allocations into a persistent specification"（[arXiv §1](https://arxiv.org/html/2609.17326)）；"its checkpoint evidence"（[补充材料 §1.1](https://arxiv.org/html/2609.17326)） | 无用户可见版本 |

**7b 成功判定来源**

| 系统 | 判定 | 证据（链接 + 原文短引） | 备注 |
|---|---|---|---|
| Crafter | 不支持（模型评分为主） | 收敛裁判 "applies hard rules (iteration cap, content-score threshold, overall-score threshold, pixel-artifact detection)"（[arXiv 附录 D](https://arxiv.org/html/2605.30611)） | 硬规则加 VLM 分数，非环境判定 |
| LiveFigure | 部分 | "Executes generated Python code"（[GitHub README](https://github.com/tsinghua-fib-lab/LiveFigure)，PPTRenderer 组件）；"publication readiness" 由专家或 VLM 判定（[arXiv §A.5](https://arxiv.org/html/2605.23527)） | 可执行性为环境判定；发表可用性非环境判定 |
| Reel | 支持 | "a poster ships only through a mandatory deliverables gate"（[arXiv §2.2.4](https://arxiv.org/html/2607.04438)） | 门禁为确定性检查；VLM 评分只用于评测 |
| AutoFigure-Edit | 不支持（VLM 与人工） | "Win-Rate reflects blind pairwise human preference"（[arXiv 表 2](https://arxiv.org/html/2603.06674)） | |
| PosterVisor | 支持 | "any unresolved executable assertion keeps compliance false"（[补充材料 §2.1](https://arxiv.org/html/2609.17326)） | |

### 维度 8：消融

| 系统 | 判定 | 证据（链接 + 原文短引） | 备注 |
|---|---|---|---|
| Crafter | 支持 | "Mechanism ablation on PaperBanana-Bench"（[arXiv §5.2.1，表 3](https://arxiv.org/html/2605.30611)）；CraftEditor 另有两项消融（表 4） | 作者报告数字见 §2.1 |
| LiveFigure | 支持 | "Ablation study on the Experience, Skills, Refinement and Visual Prior modules"（[arXiv §4.4，表 2](https://arxiv.org/html/2605.23527)） | 另有逐阶段累积评测（§B.2） |
| Reel | 未提及（仅受控比较） | 作者称比较 "also changes prompting, the number of model calls, and inference budget and so does not isolate it"（[arXiv §3 Controlled comparisons](https://arxiv.org/html/2607.04438)） | 无组件消融 |
| AutoFigure-Edit | 部分 | 仅有、无风格参考对照："AutoFigure-Edit(w/o Ref.)"（[arXiv §4.1，表 2](https://arxiv.org/html/2603.06674)） | 无流水线组件消融 |
| PosterVisor | 支持 | "We conduct format-specific ablations."（[arXiv §4](https://arxiv.org/html/2609.17326)）；"remove one implementation component from the full system at a time"（同节） | |
| PaperBanana-Interact（额外） | 未核实 | — | |

---

## 2. 评测（按协调方要求新增）

三个系统的评测信息汇总如下。数字均为作者报告，未复现。

### 2.1 Crafter（2605.30611）

**1）评测集**

- CraftBench：279 条，三类图（学术图 140、poster 式图 109、信息图 30）× 四种任务（文生图 179；mask-completion 30；key-element composition 30；sketch-conditioned 40）（[arXiv §4.2](https://arxiv.org/html/2605.30611)）。
- 来源：arXiv 预印本（多个学科领域）、获奖会议海报、长篇研究博客；三阶段管线（"Samples are built by a three-stage pipeline"）（[§4.1](https://arxiv.org/html/2605.30611)）。
- 人工质检：参考条件类任务由三名研究生独立审核，仅在全票一致时入选（"accepted only on unanimous agreement"，[§4.1](https://arxiv.org/html/2605.30611)）。
- 公开性：HF 数据集 [BleachNick/CraftBench](https://huggingface.co/datasets/BleachNick/CraftBench) 可直接下载，无许可证声明（HF API）。代码 MIT（GitHub API）。
- PaperBanana-Bench（Zhu et al. 2026a）：292 个学术方法图，"comprising 292 test cases for methodology diagrams curated from NeurIPS 2025 publications"（[PaperBanana 原文](https://arxiv.org/html/2601.23265)）。HF 数据集 [dwzhu/PaperBananaBench](https://huggingface.co/datasets/dwzhu/PaperBananaBench) 公开，许可证 Apache-2.0（HF API）。

**2）指标**

- 自动（CraftBench）：Gemini 3.5 Flash 逐图独立打分，"scores the candidate and the target independently, one image at a time rather than side by side"（[§4.3](https://arxiv.org/html/2605.30611)）。代码中 `MODEL = "google/gemini-3.5-flash"`、`TIE_BAND = 0.30`、温度 0、固定种子（[judge.py](https://github.com/HaozheZhao/Crafter/blob/main/craftbench/evaluation/judge.py)）。
- 评分量规（代码文档串）："content_faithfulness and input_fidelity carry the most weight (3.0)"。文生图看内容忠实、可读性与风格格式；编辑类看输入忠实、内容忠实与可读性。
- 自动（PaperBanana-Bench）：Gemini 3.1 Pro 按其官方协议评审，正文未展开。
- 自动（CraftEditor）：三 VLM 集成，七维 0–10 分，取均值。附录 B.2 写 "The three judges are Gemini 3.1 Flash-Lite, GPT-5, and Doubao-Seed-2.0-Pro"（[arXiv 附录 B.2](https://arxiv.org/html/2605.30611)）；附录 F 写 GPT-5.4，同一论文内部不一致（见 §3）。
- 人工：三名研究生盲比较 60 例，"agrees with the majority human verdict" 占 72%，Cohen's κ = 0.58（[附录 I](https://arxiv.org/html/2605.30611)）。标注者间一致性未报告。

**3）可编辑性与多轮编辑**

- 可编辑性：CraftEditor 在 80 张 Crafter 输出上做 SVG 保真评测（七维 VLM 打分，[§5.2.2](https://arxiv.org/html/2605.30611)）。不测编辑操作成本，也不测对象级编辑。
- 多轮编辑：不评测。
- 无关元素保持：不做按 ID 的度量。

**4）基线与关键数字（作者报告，未复现）**

- PaperBanana-Bench 综合分（表 2）：Crafter（Nano Banana 2）50.34；PaperBanana（Nano Banana 2）33.73。
- CraftBench 综合分（表 2，已按样本数加权核对）：Crafter 50.20；PaperBanana 28.00；Nano Banana 2 单独 19.90。
- 消融（表 3，PaperBanana-Bench）：去 plan exploration 41.78；去 corrective layer 41.44；去 refinement loop 44.86；去 directive critic 45.30；完整 50.34。
- CraftEditor（表 4，SVG 保真，七维均值）：8.04；AutoFigure-Edit 6.91；Edit-Banana 3.69；去迭代组装 5.89。
- 基线构成：生图（GLM-Image、Qwen-Image、GPT-Image-2、Nano Banana 2 与 Pro）；agentic（AutoFigure、PaperBanana）；编辑（Edit-Banana、AutoFigure-Edit）。

**5）局限**

- 正文附录 J 自述："making the harness contribution conditional on proprietary-model access and judge biases"；基准 "remains small relative to training corpora"，信息图是最小的池子。
- 观察到的局限：固定种子、未报告多次运行的方差（"Random seeds for the harness loop are fixed across baselines"，[附录 B.1](https://arxiv.org/html/2605.30611)）；评审模型（Gemini）与生成器（Nano Banana，同属 Google）为同一家族，正文只泛泛提 "judge biases"；人工核验仅 60 对。

### 2.2 LiveFigure（2605.23527）

**1）评测集**

- 300 对：ICLR 2024、NeurIPS 2024、ICML 2024 各随机 100 对。"For each conference, we automatically extract 100 figure–text pairs"（[§4.1](https://arxiv.org/html/2605.23527)）。
- 任务：文生图（输入为 V1 仅 caption、V2 为 caption 加方法描述）。
- 来源筛选：GPT-4o 视觉筛选，GPT-5-mini 抽取上下文（[附录 A.6](https://arxiv.org/html/2605.23527)）。
- 公开性：未能核实。正文与 README 均未给数据链接，README 只要求自备 JSONL 数据路径（[GitHub README](https://github.com/tsinghua-fib-lab/LiveFigure)）；HF 搜索无结果。代码无许可证（GitHub API）。

**2）指标**

- 自动（VLM）：九指标、三维度（视觉设计、信息清晰、内容忠实）。以 "By assigning the model the persona of a" 开头的系统提示设定 Senior Scientific Reviewer 人设打分（[arXiv §A.5](https://arxiv.org/html/2605.23527)），绝对分而非成对比较。评审模型未在正文命名，未能核实。
- 自动（意图传达）：GPT-4o 先看图描述，GPT-5 再与原始意图比对，0–5 分（"we employ GPT-5 as an evaluator to compare the extracted visual descriptions against the user's original input intent"，[§B.1](https://arxiv.org/html/2605.23527)）。
- 编辑距离：人工在 PPTX 中编辑至出版可用，统计 XML 元素的 Modify、Add、Delete 次数（"we compute this metric by directly diffing the underlying XML representations of the figure before and after user editing"，[§4.1](https://arxiv.org/html/2605.23527)）。终止条件为专家主观确认（"the expert's subjective confirmation that the figure had reached a quality standard"，[§A.5](https://arxiv.org/html/2605.23527)）。
- 人工：七名博士做编辑距离研究（"The evaluation panel consisted of seven PhD researchers"，[§A.5](https://arxiv.org/html/2605.23527)）；成对盲评由 "Expert reviewers" 完成，人数与对数未报告；结果为 "adjusted win rate" 加 95% 置信区间（定义未能核实）。标注者间一致性未报告。

**3）可编辑性与多轮编辑**

- 可编辑性：以编辑距离为主指标。"achieving a median (50%) adoption rate at just 8 steps and reaching the 80% threshold at 17 steps"（[§4.2](https://arxiv.org/html/2605.23527)）。
- 多轮编辑：仅定性演示（[§B.8](https://arxiv.org/html/2605.23527)），无指标。
- 无关元素保持：未量化，仅称 "without affecting the surrounding elements"（同节）。

**4）基线与关键数字（作者报告，未复现）**

- 编辑距离：采纳率 "Nano Banana and gpt-image-1.5 achieve adoption rates of only 24% and 15%"（[§4.2](https://arxiv.org/html/2605.23527)）。图 3 说明写 "The right zoom panel details the modification-free adoption rates"，故 24% 与 15% 很可能对应 x=0 的无修改采纳率；此为推断，未看图确认。
- 人工成对：对 Nano Banana 胜率 "securing win rates of 69% against Nano Banana and 60% against gpt-image-1.5"（[§4.5](https://arxiv.org/html/2605.23527)）；但引言与摘要写 "a 60% win rate against NanoBanana"，不一致（见 §3）。对代码类基线（Matplotlib、TikZ）为 "near-perfect adjusted win rates"（>97%，[§4.5](https://arxiv.org/html/2605.23527)）。
- VLM 评分（表 1，平均分）：V2 下 LiveFigure 7.89、Nano Banana 7.87、gpt-image-1.5 7.64；V1 下 LiveFigure 7.30、Nano Banana 7.18、gpt-image-1.5 7.29。正文写 "reaching an average score of 7.89 in the V2 setting"。V2 差距仅 0.02。
- 意图传达（表 4，0–5 分）：LiveFigure 4.6；Nano Banana 4.3；gpt-image-1.5 3.9。
- 消融（表 2）：去 Experience 时 executability 为 40.0%；去 Skills 时 VLM 分为 5.47；完整系统 executability 83.5%、VLM 分 7.28。

**5）局限**

- 正文无评测局限专节。§B.9 列出两项局限：视觉过度复杂化，以及自然语言风格控制 "lacks the precision required for highly customized visual outputs"（后者与自然语言编辑相关）；其余为未来工作。
- 观察到的局限：24%（疑为无修改）与 17 步（80% 阈值）并列比较，口径可能不一致；人工成对 60% 与 69% 不一致；成对盲评的人数和对数未报；VLM 评审模型未命名；表 2 的完整系统 VLM 分（7.28）与表 1 的 V1 分（7.30）不一致；代码无许可证。

### 2.3 ResearchStudio-Reel（2607.04438）

**1）评测集**

- Paper2Poster 基准，100 篇论文。"The Paper2Poster benchmark contains 100 papers"（[§3](https://arxiv.org/html/2607.04438)）。任务为 PDF 到海报。
- 视频与博客没有质量评测，只有能力审计（"The comparison is capability-based, not score-based"，[表 2–3](https://arxiv.org/html/2607.04438)）。
- 公开性：Paper2Poster 数据集在 [HF](https://huggingface.co/datasets/Paper2Poster/Paper2Poster) 公开，HF 页面声明 MIT；代码 MIT（[GitHub API](https://github.com/Paper2Poster/Paper2Poster)）。
- 样本量：100 篇，仅海报一类。

**2）指标**

- 自动：两个 VLM 评审，claude-opus-4.8 与 gpt-5.5（"score it with two VLM judges, claude-opus-4.8 and gpt-5.5"，[§3](https://arxiv.org/html/2607.04438)）。六项 1–5 绝对分（美学三项 Elem./Engag./Layout；信息三项即表 1 的 Low/Logic/Cont.），沿用 Paper2Poster 量规。PaperQuiz 为 AI 读者回答固定问题，精确匹配。
- 渲染：每个方法按真实内容尺寸渲染后再评分（"we render every method at its true content size before scoring"）。
- 胜率：逐论文计算，"a head-to-head count computed from the per-paper scores"（同节），比较 Reel 海报与作者海报。
- 人工：未见。正文称 "the sub-criteria are scored by VLM judges that stand in for, but do not equal, human design preference"（[§4](https://arxiv.org/html/2607.04438)）。

**3）编辑与多轮编辑**

- 作者自述 "These audits document output contracts but do not measure human editing effort, fidelity after edits"（[附录 A](https://arxiv.org/html/2607.04438)）。

**4）基线与关键数字（作者报告，未复现；来自表 1，已核对各列均值）**

- 综合分（美学与信息两项均值）：Reel（Claude Code）3.69；Reel（Codex）3.47；单次生成 Claude-4.8 Opus 3.41、GPT-5.5 3.56、Gemini-3.1 Pro 3.47；流水线 Paper2Poster 3.06、P2P 3.26、PosterGen 3.18；作者海报美学 3.03、信息 3.60。
- 美学分：Reel（Claude Code）3.56 为自动系统最高，作者海报 3.03。
- 对作者海报的逐论文胜率：Claude 评审下 74/100，GPT 评审下 95/100（"wins on overall quality on 74 and 95 of the 100 papers"）。
- PaperQuiz 细节题（表 1）：Reel（Claude Code）56.79，低于 P2P 75.40、GPT-5.5 70.89、Paper2Poster 69.95、Claude-4.8 Opus 69.86、Gemini 65.36。PosterGen 为 57.45，略高于 Reel。这是 Reel 在内容保留上的弱项，正文也承认 "the strongest reading-comprehension systems score less well visually"。
- 配置对照（作者称 "does not isolate it"）：同一模型 claude-opus-4.8 单次生成美学 2.92，加上组合步骤与测量填充循环后为 3.56。

**5）局限**

- 作者自述："our evaluation is proxy-bound"（[未来工作](https://arxiv.org/html/2607.04438)）；"Their mean is used as a compact summary and should not be interpreted as eliminating evaluator bias"（[表 5 附近](https://arxiv.org/html/2607.04438)）；"calibrated on ML, CV, and NLP venues"（[附录 A](https://arxiv.org/html/2607.04438)）。
- 观察到的局限：两个评审模型与两个 coding agent 配置所用模型相同（claude-opus-4.8 与 Claude Code 配置、gpt-5.5 与 Codex 配置），正文未做自偏好分析；样本量为 100；无人工评审；无消融。

---

## 3. 既有记录与原文/代码的差异

| 编号 | 既有记录 | 核验结果 | 处理 |
|---|---|---|---|
| 1 | 既有笔记 C8：Crafter 仅记录科研图，未见 poster | 原文三类图含 poster 类（§4.1、§4.2）；但 poster 指取自会议海报的图，Crafter 不生成海报产物 | 以原文为准，C8 应改写为 "图件类型覆盖 poster，但不生成海报" |
| 2 | 01 号分稿：LiveFigure "17 次人工修改达 80%，NanoBanana 24%" | 17 为 80% 采纳阈值；24% 很可能为 x=0 无修改采纳率（图 3 说明）；口径不一致 | 需修正，并注明 24% 口径待看图确认 |
| 3 | LiveFigure 人工成对：引言 "60% win rate against NanoBanana" | §4.5 写 "69% against Nano Banana and 60% against gpt-image-1.5"，存在 "adjusted" 与原始胜率的区分（定义未能核实） | 以正文为准，两个数字需区分 |
| 4 | Crafter README 默认生图为 Nano Banana Pro | 正文默认 Nano Banana 2，Nano Banana Pro 为变体（§5、附录 D） | 复现时需确认配置 |
| 5 | Crafter README 中 CraftEditor 默认管线为 gpt-image-2 抽取加 SAM3 分割 | 正文未写具体模型，只说明 VLM 设计器与指令式图像编辑器；SAM 仅出现在基线描述中 | 实现与论文描述有出入 |
| 6 | CraftEditor 评审模型 | 附录 B.2 为 GPT-5；附录 F 为 GPT-5.4 | 同一论文内部不一致，待作者澄清 |
| 7 | LiveFigure README 中 Actor-Critic 轮数默认为 2 | 正文写 "This loop continues until the issue list is empty or convergence is reached" | 配置可调，默认值与正文描述不完全一致 |
| 8 | 既有笔记写 Reel 为 2026-07-05 | 本次核验 v2（2026-07-19）；2026-07-05 为 v1 日期 | 不矛盾，注明版本即可 |

---

## 4. 方法局限与未能核实项

- 数字与表格来自 HTML 文本抽取，未查看 PDF 原表；关键数字已用正文互证或样本数加权核对，但不排除列对齐误差（Crafter 表 2 的 AutoFigure 与 GPT-Image-2 行未采用）。
- 图（LiveFigure 图 3、图 5）未直接查看，相关判断均已标注为推断。
- 未能核实：LiveFigure 的 VLM 评审模型名与成对盲评的人数和对数；LiveFigure 数据集公开状态；"adjusted win rate" 的定义；PosterVisor 的代码仓库与对象 ID 定义。
- PaperBanana-Interact 仅核查了维度 1、2a、4，其余维度标为未核实。
- 两个 "未提及" 的判断依赖于 "已读文本与代码未见"：Crafter 2b（占位 ID 是否跨修订保持，只读了 compose.py 等六个文件）与 LiveFigure 维度 4（NL 编辑入口是否可复现，README 未描述）。
- 未运行任何系统。

## 5. 来源清单

- Crafter：[arXiv HTML](https://arxiv.org/html/2605.30611)；[GitHub](https://github.com/HaozheZhao/Crafter)；[CraftBench（HF）](https://huggingface.co/datasets/BleachNick/CraftBench)
- LiveFigure：[arXiv HTML](https://arxiv.org/html/2605.23527)；[GitHub](https://github.com/tsinghua-fib-lab/LiveFigure)
- ResearchStudio-Reel：[arXiv HTML（v2）](https://arxiv.org/html/2607.04438)；[GitHub（microsoft/ResearchStudio）](https://github.com/microsoft/ResearchStudio)；[Reel README](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Reel/README.md)
- AutoFigure-Edit：[arXiv HTML](https://arxiv.org/html/2603.06674)；[GitHub](https://github.com/ResearAI/AutoFigure-Edit)
- PosterVisor：[arXiv HTML](https://arxiv.org/html/2609.17326)（未找到代码仓库）
- PaperBanana-Interact：[arXiv HTML](https://arxiv.org/html/2608.30241)；仓库链接取自 [PaperBanana README](https://github.com/dwzhu-pku/PaperBanana)，未直接核实仓库内容
- PaperBanana（PaperBananaBench）：[arXiv HTML](https://arxiv.org/html/2601.23265)；[HF](https://huggingface.co/datasets/dwzhu/PaperBananaBench)
- Paper2Poster：[HF 数据集](https://huggingface.co/datasets/Paper2Poster/Paper2Poster)；[GitHub](https://github.com/Paper2Poster/Paper2Poster)
