# 主评测基准的输入与官方评测流程：PaperBanana-Bench 与 Paper2Poster

- 核验日期：2026-11-09
- 用途：为 PaperHarness 设计"同一套 harness 组件在多个 coding agent 上各带来多少增益"的实验，确定两个主评测的协议。背景见 `neighbors_capability_matrix.md` §2 和 `reel_architecture.md`。
- 一手来源及版本：
  - PaperBanana
    - 论文：[arXiv 2601.23265 v2](https://arxiv.org/html/2601.23265v2)（2026-03-24）
    - 仓库：[dwzhu-pku/PaperBanana @ dafc2d4](https://github.com/dwzhu-pku/PaperBanana/tree/dafc2d41c10395c8bc37faad26836070fef0add8)（2026-11-03）
    - 上游原版：[google-research/papervizagent @ e088a8f](https://github.com/google-research/papervizagent/tree/e088a8fff74cc363b6897c0843631fff76484908)（2026-02-27）
    - 数据集卡：[dwzhu/PaperBananaBench @ 2ac62aa](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)（2026-10-18）
  - Paper2Poster
    - 论文：[arXiv 2505.21497 v2](https://arxiv.org/html/2505.21497v2)（2025-10-30）
    - 仓库：[Paper2Poster/Paper2Poster @ 746e204](https://github.com/Paper2Poster/Paper2Poster/tree/746e2045612d82b4e4b850c97b169534dadbfd5d)（2026-10-23）
    - 数据集：[Paper2Poster/Paper2Poster @ 1dd57d4](https://huggingface.co/datasets/Paper2Poster/Paper2Poster/tree/1dd57d40186caa38b71b766ad9ac08f3e801e4cb)（2025-05-29）
  - ResearchStudio-Reel
    - 论文：[arXiv 2607.04438 v2](https://arxiv.org/html/2607.04438v2)（2026-07-19）
    - 仓库：[microsoft/ResearchStudio @ 063f100](https://github.com/microsoft/ResearchStudio/tree/063f10088af49909e1a4a7ea8d29efe19633f34e/ResearchStudio-Reel)
  - 旁证
    - Crafter：[arXiv 2605.30611 v1](https://arxiv.org/html/2605.30611v1)
    - 模型下线信息：[Gemini API changelog](https://ai.google.dev/gemini-api/docs/changelog)
- 做法：
  - 下载内容逐个放在 `/tmp/bench-dl/` 下新建的空目录里，只读；解析脚本另放在 `/tmp/bench-scripts/`，一律用 `python3 -I` 运行。读 parquet 时借用已有 conda 环境 `sg-hbench` 的解释器，同样加 `-I`。两个仓库的代码均未运行。
  - Paper2Poster 的 parquet（1.27 MB）已下载并逐行检查。PaperBananaBench 的 parquet（约 240 MB）没有下载，其字段与行数以数据集卡和 HF [size 接口](https://datasets-server.huggingface.co/size?dataset=dwzhu/PaperBananaBench)为准。
- 标注约定：
  - 论文中的数字一律注"作者报告，未复现"；
  - "本次实测"指 2026-11-09 在本机做的检查；
  - "推断"指据代码或表格推出、未运行验证的结论；
  - 找不到依据的标"未能核实"。

## 0. 结论速览

| | PaperBanana-Bench（方法图） | Paper2Poster（海报） |
|---|---|---|
| 生成端输入 | 方法节文字（`content`）、图注（`visual_intent`）、目标宽高比（`rounded_ratio`）。不含全文或 PDF | 论文 PDF。数据集只给 URL，需自行下载 |
| 参照物 | 人工原图随附（`image` 列），评审时与生成图成对比较 | 作者海报随附 URL（会议网站 PNG），只用于 CLIP 视觉相似度、"GT Poster"行和 PaperQuiz 长度基准。VLM 评审不看它 |
| 规模 | diagram：test 292、ref 298；plot：test 240、ref 240 | 100 篇论文 |
| 许可证 | Apache-2.0；图与文字版权归原作者 | MIT；数据集只含 URL 与 QA |
| 官方评审 | Gemini-3-Pro。4 个维度与人工图成对比较，映射为 100/0/50 后分层汇总。每样本 4 次调用 | GPT-4o（代码写死 `gpt-4o`）。6 项 1–5 绝对分。另有 PaperQuiz：o3 出题，多个 VLM 读者看图答题 |
| Reel 表 1 | — | claude-opus-4.8 与 gpt-5.5 两个评审。沿用 Paper2Poster 六子项，PaperQuiz 报原始准确率（读者为评审模型本身，系推断） |
| 最大的坑 | 原评审模型已关停，已发表数字无法在原评审下复现；仓库评测入口不传评审模型名 | PDF 不随数据集分发；Reel 的评分代码未公开，且评审经代理调用 |

可比性要点：

- PaperBanana-Bench 的分数强烈依赖评审版本，且无法在原评审下重跑，见 §1.5、§1.6。
- 对标 Reel 表 1 时，只能做到协议一致。必须用同一套配置复评作者海报作为锚点，见 §2.6。
- 我们的主问题是"同一评审下 harness 开与关的差值"。只要所有条件使用同一评审配置，上面两点不影响这个差值的有效性。

---

## 1. PaperBanana-Bench

### 1.1 每条测试样本的输入

| 字段 | 内容 | 谁用 | 依据 |
|---|---|---|---|
| `content` | 方法节文字。MinerU 抽取后经人工校正，为 Markdown，可含 LaTeX。测试集平均 3,020.1 词（作者报告） | 生成端；评审的 Faithfulness、Conciseness 两维也会看到 | [数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)；[论文 §4.1、图 3](https://arxiv.org/html/2601.23265v2#S4.SS1) |
| `visual_intent` | 原图注，作为"传达意图"。平均 70.4 词（作者报告） | 生成端；4 个评审维度都会看到 | 同上；[论文 §2](https://arxiv.org/html/2601.23265v2#S2) |
| `rounded_ratio` | 目标宽高比档位：21:9、16:9 或 3:2 | 生成端（输出宽高比） | [数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)；[论文附录 C](https://arxiv.org/html/2601.23265v2#A3)："we align the aspect ratio of the generated images with their human-drawn counterparts" |
| `image` | 人工原图（JPEG，即论文原图） | 只给评审作参照；生成端不应看到 test 集的原图 | [数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)；[eval_toolkits.py L250–L260](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L250-L260) |
| 其他 | `id`、`split`、`category`、`path_to_gt_image`、`source_pdf`（仅文件名）、`diagram_page_num`、`method_section_title`、`width`、`height` | 元数据 | [数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)；size 接口显示 diagram 配置有 13 列，与卡片一致 |

- **全文与 PDF 都不在样本里。** 论文 PDF 在另一个数据集 [dwzhu/PaperBananaDiagramPDFs](https://huggingface.co/datasets/dwzhu/PaperBananaDiagramPDFs)，是单个 5.26 GB 的 zip。HF API 显示该数据集未声明许可证。
- **官方 vanilla 基线的输入就是"Method Section + Diagram Caption"。** 见 [vanilla_agent.py 系统提示](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/agents/vanilla_agent.py)和[论文 §5.1](https://arxiv.org/html/2601.23265v2#S5.SS1)。
- **ref 划分**：298 条同结构的三元组（文字、图注、原图），作检索与少样本示例池。卡片要求 "Do not use test samples as references"。
  - PaperBanana 的检索器从 ref 中选 10 个示例（[表 2 注](https://arxiv.org/html/2601.23265v2#S5.T2)："randomly selects 10 examples instead of performing semantic retrieval"；代码字段名为 `top10_references`）。few-shot 基线也用 10 个（[论文 §5.1](https://arxiv.org/html/2601.23265v2#S5.SS1)）。
  - 如果我们的 harness 也用 ref 示例，应在报告中注明，并对所有条件保持一致。

### 1.2 规模、划分与许可证

- **划分**：diagram 为 test 292、ref 298；plot 为 test 240、ref 240。依据是 [HF size 接口](https://datasets-server.huggingface.co/size?dataset=dwzhu/PaperBananaBench)和[数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)。
  - 论文 §4.1 写的是 584 条均分为 292 和 292（"a reference set (N=292)"，[§4.1](https://arxiv.org/html/2601.23265v2#S4.SS1)），与 HF 上 ref 的 298 条相差 6 条，原因未能核实。
- **构建流程**：从 NeurIPS 2025 的 5,275 篇论文中随机抽 2,000 篇 → 有方法图的 1,359 篇 → 宽高比限定在 [1.5, 2.5] 后剩 610 → 人工筛选后剩 584（[论文 §4.1](https://arxiv.org/html/2601.23265v2#S4.SS1)）。
- **test 分布**（[数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)）：
  - 类别：Agent & Reasoning 92、Vision & Perception 73、Generative & Learning 73、Science & Applications 54；
  - 宽高比：21:9 共 174、16:9 共 91、3:2 共 27。
- **plot 子任务**：输入是 JSON 表格数据加一句视觉描述，由 ChartMimic 改造而来（[§5.5](https://arxiv.org/html/2601.23265v2#S5.SS5)、[附录 D](https://arxiv.org/html/2601.23265v2#A4)）。PaperHarness 只做方法图，可不用。
- **许可证**：数据集卡与代码均为 Apache-2.0（[卡片 License 节](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)；GitHub API）。卡片同时声明，图与文字摘录的版权仍归原论文作者。
- **卡片自述的数据问题**：
  - zip 里 9 个图片文件名编码错误，parquet 已修复；
  - `ref_260`、`ref_305` 两条的 `content` 为空。
  - 官方 [`scripts/prepare_bench.py`](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/scripts/prepare_bench.py) 从 parquet 重建 `test.json`、`ref.json` 和 `images/`，可以绕开 zip 的问题。

### 1.3 官方评测协议

**评审模型**

- 论文用 Gemini-3-Pro："we employ Gemini-3-Pro as our VLM-based Judge"（[§5.2](https://arxiv.org/html/2601.23265v2#S5.SS2)）。
- 论文没写具体模型 ID。上游配置模板给的示例是 `gemini-3-pro-preview`（[上游 model_config.template.yaml](https://github.com/google-research/papervizagent/blob/e088a8fff74cc363b6897c0843631fff76484908/configs/model_config.template.yaml)）。
- Google 官方 changelog 的记录：
  - 2026-02-26 公告 `gemini-3-pro-preview` "will be shut down March 9, 2026"；
  - 2026-03-09 起 "The `gemini-3-pro-preview` now points to `gemini-3.1-pro-preview`"（[Gemini API changelog](https://ai.google.dev/gemini-api/docs/changelog)）。
- 因此，原评审已经无法调用。

**比较方式：参照式成对比较，不是绝对分**

- 每个维度上，评审在"人工原图（Human）"和"生成图（Model）"之间给出四选一裁决：Model、Human、Both are good、Both are bad。
- 四种裁决分别映射为 100、0、50、50（[§4.2](https://arxiv.org/html/2601.23265v2#S4.SS2)、[附录 B](https://arxiv.org/html/2601.23265v2#A2)："mapped to numerical scores (100, 0, 50, 50)"）。
- 评审明确知道哪张是人工图，因为两张图都带标签。

**四个维度**（提示词见[论文附录 H](https://arxiv.org/html/2601.23265v2#A8) 与 [diagram_eval_prompts.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/prompts/diagram_eval_prompts.py)）：

| 维度 | 评审看到的输入 | 核心定义 | 否决项（任一触发即判该图失败） |
|---|---|---|---|
| Faithfulness（主维） | 方法节 + 图注 + 两图 | 与方法节、图注技术一致，保留核心逻辑流与模块交互 | 虚构模块；逻辑矛盾或缺少必要连接；超出图注范围；乱码或伪公式 |
| Conciseness（次维） | 方法节 + 图注 + 两图 | 视觉信噪比，即高层抽象 | 框内整句或超过 15 词（展示数据样例除外）；照抄正文；公式堆砌 |
| Readability（主维） | 仅图注 + 两图 | 易提取、易导航 | 图内渲染图题或整段图注；重叠遮挡；连线混乱；字过小；低对比；非矩形布局浪费空间；黑底。提示词规定默认判 "Both are good" |
| Aesthetics（次维） | 仅图注 + 两图 | 达到顶会出版水准 | 网格背景、像素化；刺眼的霓虹配色；卡通或博客插画风；字体混乱；黑底 |

两种输入组合见代码 [eval_toolkits.py L139–L143](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L139-L143)。

**汇总（Overall）**

- 主维度为 Faithfulness 与 Readability。若主维度有明确胜者（两项都赢，或一赢一平），即由它决定 Overall；否则在次维度 Conciseness 与 Aesthetics 上按同一规则裁决。
  - 依据：[§4.2](https://arxiv.org/html/2601.23265v2#S4.SS2)；代码 [`_determine_tier_outcome`](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L96-L117) 与 [L299–L309](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L299-L309)。
- 基准分是各样本映射分的均值，50 表示与人工图持平（[数据集卡 Evaluation protocol](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)）。
  - PaperBanana 正文没有逐字写"取均值"。Crafter 附录 B.1 写明是 "the average of the per-sample {100,50,0} verdict mapping"（[Crafter 附录 B.1](https://arxiv.org/html/2605.30611v1#A2.SS1)）。

**每条样本的调用次数：4 次**

- 每个维度一次调用，用 `asyncio.gather` 并行（[eval_toolkits.py L275–L292](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L275-L292)）。
- 每次都带两张图：先人工图（标 "Human-Drawn Diagram (Human)"），后生成图（标 "Model-Generated Diagram (Model)"），都以 `image/jpeg` 传入（[L145–L165](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L145-L165)）。
- 两图的顺序固定，不做位置交换。评测函数的文档串写明 "GT shown first"（[paperviz_processor.py L593–L602](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/paperviz_processor.py#L593-L602)）。

**采样参数**

- Gemini 路径为 `temperature=1`、`max_output_tokens=50000`（[L170–L180](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L170-L180)）。
- 论文附录 C："For all experiments, we set the generation temperature to 1"（[附录 C](https://arxiv.org/html/2601.23265v2#A3)）。
- 论文没有报告评审方差、重复次数或种子；全文检索 variance、seed、std 均无结果。

**失败处理**

- 没有生成图的样本，所有维度直接判 Human 胜（[L262–L271](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L262-L271)）。
- 评审输出解析失败时记为 "Error"。论文和代码都没有规定 Error 如何计分，汇总脚本也不存在，见 §1.4。

**评审可靠性（作者报告，未复现）**

- 在 50 例上计算 Kendall τ，依次为 Faithfulness、Conciseness、Readability、Aesthetics、Overall（[§5.2](https://arxiv.org/html/2601.23265v2#S5.SS2)）：
  - 与 Gemini-3-Flash：0.51、0.60、0.45、0.56、0.55；
  - 与 GPT-5：0.43、0.47、0.44、0.42、0.45；
  - 与两名人工标注的共识：0.43、0.57、0.45、0.41、0.45。
- 另有人工盲测：50 例，PaperBanana 对 vanilla Nano-Banana-Pro，3 名评审的平均胜、平、负为 72.7%、20.7%、6.6%（[§5.3](https://arxiv.org/html/2601.23265v2#S5.SS3)）。

### 1.4 评测脚本怎么跑

1. 准备数据：`python scripts/prepare_bench.py --tasks diagram`，生成 `data/PaperBananaBench/diagram/{test,ref}.json` 和 `images/`（[README Step4](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/README.md)；[prepare_bench.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/scripts/prepare_bench.py)）。
2. 官方入口是"生成加评测一体"，例如 `python main.py --exp_mode dev_full --split_name test --task_name diagram --retrieval_setting auto --max_critic_rounds 3`（[scripts/run_main.sh](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/scripts/run_main.sh)）。
   - `demo_*` 模式不做评测（[paperviz_processor.py L452、L478](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/paperviz_processor.py#L452)）。
   - 结果写入 `results/PaperBananaBench_diagram/<时间戳>_autoret_dev_full_test.json`，每条带 `{dim}_outcome` 与 `{dim}_reasoning`（[config.py L80–L84](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/config.py#L80-L84)、[main.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/main.py)）。
   - 并发数固定为 10（[main.py L132](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/main.py#L132)）。
3. 汇总：仓库里没有计算 100/0/50 均值的脚本。
   - 进度条与 `streamlit run visualize/show_referenced_eval.py` 只显示胜、平、负比例（[paperviz_processor.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/paperviz_processor.py)；[show_referenced_eval.py L279–L296](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/visualize/show_referenced_eval.py#L279-L296)）。
   - 需要自行按"Model 计 100、Human 计 0、Tie/Both 计 50"求均值，并单列 Error 的处理方式。
4. 评测外部系统（我们的 SVG）：仓库没有独立的命令行入口，需要写一个包装。步骤如下：
   1. 对每条 test 样本，把我们的输出栅格化为 JPEG，base64 写入某个字段；
   2. 令 `eval_image_field` 指向该字段；
   3. 调用 [`get_score_for_image_referenced(sample, task_name="diagram", model_name=<评审 ID>, work_dir=<仓库根>)`](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L228-L314)。
   - 必须显式传入 `model_name`，原因见 §1.6 第 1 条。
   - 评审走的是 google-genai 客户端（`call_gemini_with_retry_async`），需要 Google API key。能否经 OpenRouter 转发未能核实。

### 1.5 已发表分数（均为作者报告，未复现）

**PaperBanana 论文表 1**：评审 Gemini-3-Pro，test 292 条，人工图记为 50（[论文表 1](https://arxiv.org/html/2601.23265v2#S4.T1)）。

| 方法 | Faithfulness | Conciseness | Readability | Aesthetics | Overall |
|---|---|---|---|---|---|
| GPT-Image-1.5（vanilla） | 4.5 | 37.5 | 30.0 | 37.0 | 11.5 |
| Nano-Banana-Pro（vanilla） | 43.0 | 43.5 | 38.5 | 65.5 | 43.2 |
| Few-shot Nano-Banana-Pro | 41.6 | 49.6 | 37.6 | 60.5 | 41.8 |
| Paper2Any（w/ Nano-Banana-Pro） | 6.5 | 44.0 | 20.5 | 40.0 | 8.5 |
| PaperBanana（w/ GPT-Image-1.5） | 16.0 | 65.0 | 33.0 | 56.0 | 19.0 |
| PaperBanana（w/ Nano-Banana-Pro） | 45.8 | 80.7 | 51.4 | 72.1 | 60.2 |
| Human | 50.0 | 50.0 | 50.0 | 50.0 | 50.0 |

- 所有 agentic 行的 VLM 主干都是 Gemini-3-Pro（[§5.1](https://arxiv.org/html/2601.23265v2#S5.SS1)）。
- 分类别的 Overall：Agent & Reasoning 69.9、Science & Applications 58.8、Generative & Learning 57.0、Vision & Perception 52.1（[§5.3](https://arxiv.org/html/2601.23265v2#S5.SS3)）。

**消融（论文表 2）**：五列依次为 Faithfulness、Conciseness、Readability、Aesthetics、Overall（[论文表 2](https://arxiv.org/html/2601.23265v2#S5.T2)）。

| 配置 | 五项分数 |
|---|---|
| 完整，Critic 3 轮 | 45.8 / 80.7 / 51.4 / 72.1 / 60.2 |
| Critic 1 轮 | 38.3 / 75.2 / 50.6 / 68.9 / 51.8 |
| 无 Critic | 30.7 / 79.2 / 47.0 / 72.1 / 45.6 |
| 再去 Stylist | 39.2 / 61.7 / 47.9 / 67.4 / 49.2 |
| 随机检索 | 37.3 / 62.7 / 51.1 / 65.6 / 48.3 |
| 无检索 | 41.9 / 58.6 / 43.1 / 62.9 / 44.2 |

- plot 子任务只在正文给出增量：相对 vanilla Gemini-3-Pro，四维分别 +1.4、+5.0、+3.1、+4.0，Overall +4.1（[§5.5](https://arxiv.org/html/2601.23265v2#S5.SS5)）。各项绝对值只在图 4 中，未读出。

**旁证：同一基准在新评审下的数字（Crafter 表 2，作者报告，未复现）**

- 设置：评审为 `gemini-3.1-pro-preview`，按 PaperBanana "official per-dimension judging configuration" 打分。所有 agentic 方法共用 `gemini-3.1-pro-preview` 作 VLM 主干（[Crafter 附录 B.1](https://arxiv.org/html/2605.30611v1#A2.SS1)、[表 2](https://arxiv.org/html/2605.30611v1#S5.T2)）。
- 五列依次为 Faithfulness、Conciseness、Readability、Aesthetics、Overall：

| 方法 | 五项分数 |
|---|---|
| Nano Banana 2 | 15.07 / 11.99 / 26.88 / 47.95 / 11.13 |
| Nano Banana Pro | 25.43 / 36.13 / 37.16 / 50.52 / 22.43 |
| PaperBanana（w/ Nano Banana 2） | 28.10 / 52.41 / 42.64 / 61.68 / 33.73 |
| PaperBanana（w/ Nano Banana Pro） | 31.34 / 52.74 / 45.03 / 61.30 / 35.96 |
| Crafter（w/ Nano Banana 2） | 38.18 / 53.42 / 47.77 / 64.21 / 50.34 |
| Crafter（w/ Nano Banana Pro） | 37.72 / 55.31 / 48.46 / 65.29 / 50.00 |

- 同为"PaperBanana w/ Nano-Banana-Pro"，原论文报 60.2，Crafter 报 35.96；vanilla Nano-Banana-Pro 分别为 43.2 和 22.43。
- 两次运行的评审版本、PaperBanana 的 VLM 主干版本和运行随机性都不同，无法拆分差异来源。结论：跨论文的 PaperBanana-Bench 数字不能直接比较。

### 1.6 坑

1. **评测入口不传评审模型名（推断，未运行）。**
   - 分叉仓库的 `evaluation_function` 调用 `get_score_for_image_referenced(data, task_name=..., work_dir=...)` 时没有传 `model_name`（[paperviz_processor.py L593–L602](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/paperviz_processor.py#L593-L602)）。上游原版也一样（[papervizagent L242–L251](https://github.com/google-research/papervizagent/blob/e088a8fff74cc363b6897c0843631fff76484908/utils/paperviz_processor.py#L242-L251)）。
   - 于是 `model_name` 取默认的空串，不匹配 gemini、gpt、o1、o3 中任何一个分支，落入 Claude 分支，并以空模型名调用 API（[eval_toolkits.py L169–L206](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py#L169-L206)）。
   - Claude 调用函数失败 5 次后返回 "Error"（[generation_utils.py L452–L534](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/generation_utils.py#L452-L534)）。
   - 照 README 直接跑 `main.py`，大概率每个维度都得到 Error。需要改代码，或绕开入口直接调用并传入评审 ID。
   - 论文表 1 用的是哪条代码路径，未能核实。
2. **原评审与原生成器均已下线或公告下线。**
   - `gemini-3-pro-preview` 已于 2026-03-09 关停，名字改指 3.1。
   - Nano-Banana-Pro（`gemini-3-pro-image-preview`）和分叉仓库默认的生图模型 `gemini-3.1-flash-image-preview`，均于 2026-05-28 公告将在 2026-06-25 关停。changelog 中未见关停确认条目（[Gemini API changelog](https://ai.google.dev/gemini-api/docs/changelog)）。
   - 论文表 1 既不能在原评审下重评，也不能原样重新生成。
3. **分叉仓库的批量检索会把第 0 条样本的检索结果复制给全部样本。**
   - `process_queries_batch` 只对 `data_list[0]` 跑一次检索，再把 `top10_references` 和 `retrieved_examples` 复制给其余样本（[L512–L541](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/paperviz_processor.py#L512-L541)）；单样本处理时见到已有结果就跳过检索（[L379–L380](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/paperviz_processor.py#L379-L380)）。
   - 用分叉仓库 HEAD 的 `main.py` 重跑 PaperBanana 基线时，292 条样本共用同一组参考例。上游原版是逐样本检索。
   - 这只影响基线复现，不影响评审。
4. **评审噪声和偏差没有受控。**
   - 温度为 1，只跑一次，论文不报方差；
   - 人工图固定在前且带标签，位置偏差和标签偏差都没有处理（见 §1.3）。
   - Readability 的提示词规定默认判 "Both are good"。按分层规则，"一方胜、一方中性"即判胜，所以主维度往往由 Faithfulness 一项决定（推断）。
5. **SVG 需要栅格化，分辨率是未受控变量。**
   - 评审只接受 JPEG（`image/jpeg`），SVG 必须先栅格化。
   - 宽高比应取 `rounded_ratio`。
   - 论文没有给基准运行的分辨率，附录 E 只说其图 2 用 2K（[附录 E](https://arxiv.org/html/2601.23265v2#A5)）。我们需要固定并报告栅格尺寸。
6. **否决项直接约束 SVG 设计。**
   - 不要把图题或图注渲染进图，不要用黑底；
   - 避免非矩形、留大片空角的布局；
   - 框内不要写超过 15 词的整句。
   - 依据是 Readability、Conciseness 和 Aesthetics 的提示词（[diagram_eval_prompts.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/prompts/diagram_eval_prompts.py)）。
7. **可视化工具的重评按钮不可用。** 它导入不存在的 `prompts.plots_eval_prompts`，仓库里只有 `plot_eval_prompts.py`（[show_referenced_eval.py L158–L166](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/visualize/show_referenced_eval.py#L158-L166)）。
8. **数据细节。** ref 为 298 条，与论文的 292 不一致；2 条 ref 的 content 为空；zip 中有文件名编码问题。见 §1.2。
9. **版权。** 原图与方法节文字的版权归原作者，评测产物里的原图不要再分发（[数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)）。

---

## 2. Paper2Poster 基准

### 2.1 每条样本的输入

数据集共 6 列，下表依据 [HF 数据集卡](https://huggingface.co/datasets/Paper2Poster/Paper2Poster/blob/1dd57d40186caa38b71b766ad9ac08f3e801e4cb/README.md)，并经本次实测逐行检查 [parquet](https://huggingface.co/datasets/Paper2Poster/Paper2Poster/blob/1dd57d40186caa38b71b766ad9ac08f3e801e4cb/data/train-00000-of-00001.parquet)。

| 字段 | 实际内容 |
|---|---|
| `title`、`conference`、`year` | 元数据 |
| `paper_url` | 论文 PDF 的 URL。卡片把它写成 "URL of author created poster"，与实际数据不符 |
| `image_url` | 作者海报图片的 URL |
| `qa` | PaperQuiz 题目 JSON：`detail` 50 题（13 类 aspect）与 `understanding` 50 题（10 类 aspect），各含 `questions`（四选一）、`answers`（"字母. 选项文本"）和 `aspects` |

`paper_url` 的分布（本次实测）：

- arxiv.org 70 条，形如 `/pdf/<id>`，全部不带版本号；
- proceedings.mlr.press 9；openreview.net 5；proceedings.neurips.cc 4；ml4physicalsciences.github.io 3；biorxiv 2；papers.nips.cc 2；
- jmlr、ml4astro、table-representation-learning、zenodo 和一个个人主页各 1。

`image_url` 的分布（本次实测）：

- 来源：icml.cc 37、neurips.cc 35、iclr.cc 28；
- 格式：99 个为 PNG，1 个虽是 `.png` 后缀但内容为 JPEG；
- 尺寸：长边 1352–5120 px，中位 3456 px；81 张横版，18 张竖版。

- **生成端的输入是论文 PDF。**
  - 任务定义是 PDF 到单页海报（[论文 §3.1](https://arxiv.org/html/2505.21497v2#S3.SS1)）。
  - 官方脚本 `python -m PosterAgent.create_dataset` 用 wget 把 PDF 下载到 `Paper2Poster-data/<title>/paper.pdf`，作者海报存为 `poster.png`，题目存为 `o3_qa.json`（[create_dataset.py L41–L69](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/PosterAgent/create_dataset.py#L41-L69)）。
  - 数据集本身不含 PDF。
- **作者原海报随附（以 URL 形式）。** 它的用途有三：
  - Visual Similarity 的参照；
  - 结果表中的 "GT Poster" 行；
  - PaperQuiz 长度惩罚中的 W（作者海报文本长度的中位数）。
  - VLM-as-Judge 是对单张海报的绝对打分，不看参照（[论文 §3.3](https://arxiv.org/html/2505.21497v2#S3.SS3)、[§5.1](https://arxiv.org/html/2505.21497v2#S5.SS1)）。

### 2.2 规模与许可证

- **规模**：100 对论文与海报。
  - 会议：ICML 37、NeurIPS 35、ICLR 28；年份：2022 年 33、2023 年 33、2024 年 34（[论文 §3.2](https://arxiv.org/html/2505.21497v2#S3.SS2)；本次实测一致）。
  - 来源是 PosterSum 的 test 划分。PDF 长度为 15–50 页（含附录），作者称手动取了最新版本（[§3.2](https://arxiv.org/html/2505.21497v2#S3.SS2)）。
- **统计（作者报告）**：论文平均 22.6 页、12,155.7 词、22.59 张图；作者海报平均 774.1 词、8.7 张图（[§3.2](https://arxiv.org/html/2505.21497v2#S3.SS2)）。
- **许可证**：HF 卡为 MIT，代码为 MIT（GitHub API）。数据集只含 URL 与 QA。论文 PDF 和海报图片的再分发许可，卡片没有说明，未能核实。

### 2.3 官方指标逐项

**(i) 视觉质量**

1. **Visual Similarity**
   - 定义：生成海报与作者海报的 CLIP 图像嵌入余弦相似度，模型为 AltCLIP（[§3.3](https://arxiv.org/html/2505.21497v2#S3.SS3)、[附录 F.1](https://arxiv.org/html/2505.21497v2#A6)）。
   - 代码用 `BAAI/AltCLIP`，对"参照目录内全部图片 × 生成目录内全部图片"做两两余弦再取平均（[poster_eval_utils.py L366–L411](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L366-L411)；调用处在 [eval_poster_pipeline.py L199](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/eval_poster_pipeline.py#L199)）。
2. **Figure Relevance**
   - 论文定义：海报中每张图与"原论文中对应章节文字"的 CLIP 相似度取平均；海报没有图时记 0（[附录 F.1](https://arxiv.org/html/2505.21497v2#A6)）。
   - 代码的实际做法不同（[L1020–L1043](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L1020-L1043)、[L1045–L1181](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L1045-L1181)）：
     1. 先把生成的 `poster.png` 转为 PDF；
     2. 用 docling 解析出图片和 `##` 章节；
     3. 用海报自身的章节文字与图片配对。
   - 也就是说，配对文字来自海报，而不是原论文，与论文描述不一致。

**(ii) 文本流畅度：PPL**

- 定义：海报全文在 `meta-llama/Llama-2-7b-hf` 下的困惑度，越低越好（[§3.3](https://arxiv.org/html/2505.21497v2#S3.SS3)、[附录 F.2](https://arxiv.org/html/2505.21497v2#A6)）。
- 代码用滑窗，stride 为 512（[L552–L617](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L552-L617)）。
- 海报文字由 docling 从"PNG 转成的 PDF"中抽取；少于 500 字符时改用 marker（[L465–L476](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L465-L476)）。
- `stats` 还会计算 mixtual、visual、interleaved、poster_image 四种 PPL，依赖本地 vLLM（`localhost:7000`）上的 Qwen2.5-VL-7B（[L94–L150](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L94-L150)）。论文表 1 只有一列 PPL，按附录 F.2 应是纯文本 PPL（推断）。

**(iii) VLM-as-Judge：六个子项**

- **评审模型**
  - 论文只写 "we prompt a VLM (e.g., GPT-4o)"（[§3.3](https://arxiv.org/html/2505.21497v2#S3.SS3)）。
  - 代码写死 `get_agent_config('4o')`（[eval_poster_pipeline.py L405–L406](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/eval_poster_pipeline.py#L405-L406)），即 CAMEL 的 `GPT_4O = "gpt-4o"`。这是浮动别名（[enums.py L37](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/camel/types/enums.py#L37)）。
  - 温度取 `ChatGPTConfig` 默认的 0.2（[openai_config.py L100](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/camel/configs/openai_config.py#L100)）。
- **调用方式**
  - 每个子项单独一次调用：系统提示加模板，输入只有海报图像（不给论文），输出为 `{"reason": ..., "score": 1–5}`（[L1216–L1272](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L1216-L1272)；[附录 F.3](https://arxiv.org/html/2505.21497v2#A6.SS3)）。
  - 量规普遍从严，例如 "5 Points: Rarely awarded"。

| 代码中的子项 | 论文名称 | Reel 表 1 列名 | 评什么 | 提示词 |
|---|---|---|---|---|
| `aesthetic_element` | Element Quality | Elem. | 图、表、图标的清晰度、分辨率与风格一致性；不评文字内容 | [yaml](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates/aesthetic_element_judge.yaml) |
| `aesthetic_layout` | Layout Balance | Layout | 排布、对齐、留白与阅读路径 | [yaml](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates/aesthetic_layout_judge.yaml) |
| `aesthetic_engagement` | Engagement | Engag. | 配色、字体、构图的吸引力 | [yaml](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates/aesthetic_engagement_judge.yaml) |
| `information_low_level` | Clarity | Low | 句子层面的语法、措辞与清晰度 | [yaml](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates/information_low_level_judge.yaml) |
| `information_content` | Content Completeness | Cont. | 关键章节是否齐全、细节是否充分 | [yaml](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates/information_content_judge.yaml) |
| `information_logic` | Logical Flow | Logic | 章节之间的叙事连贯性 | [yaml](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates/information_logic_judge.yaml) |

- **汇总**：Aesthetic Score 是前三项的均值，Information Score 是后三项的均值，Overall 是六项均值（[附录 F.3](https://arxiv.org/html/2505.21497v2#A6.SS3)；代码 [L430–L433](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/eval_poster_pipeline.py#L430-L433)）。
- **稳定性（作者报告，未复现）**：对 PosterAgent-4o 全集评审 5 次，各项标准差小于 0.024，Overall 的标准差为 0.005（[附录 E.6](https://arxiv.org/html/2505.21497v2#A5.SS6)）。

**(iv) PaperQuiz**

- **出题**
  - 用 docling 把论文 PDF 转成 Markdown，再由 o3 出 100 道四选一题：50 道 verbatim（13 个方面）、50 道 interpretive（10 个维度）（[§3.3](https://arxiv.org/html/2505.21497v2#S3.SS3)、[附录 F.4](https://arxiv.org/html/2505.21497v2#A6.SS4)；[create_paper_questions.py](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/create_paper_questions.py) 默认 `--model_name o3`）。
  - 选项会被打乱（[L1183–L1214](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L1183-L1214)）。
  - 基准题目已固定在数据集的 `qa` 字段里，无需重新出题。
- **答题**
  - 读者模型只看海报图像。50 题一次性给出，每个读者共 2 次调用（detail 与 understanding 各一次）。
  - 每题要求回答 A–D 或 NA，并给出海报中的出处（[answer_question_from_image.yaml](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates/answer_question_from_image.yaml)）。
  - 输入图会先压到 10 MB 以内的 JPEG（[L783–L805](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L783-L805)）。
- **判分**
  - 取答案首字母，与标准答案的字母做精确匹配。答案或出处为 NA 的一律算错；分母固定为 50，漏答也算错（[L870–L933](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L870-L933)）。
- **读者模型：论文与代码不一致**
  - 论文用 6 个读者（[附录 F.4](https://arxiv.org/html/2505.21497v2#A6.SS4)）：
    - 开源：LLaVA-OneVision-Qwen2-7B-ov、Phi-4-multimodal-instruct、Llama-4-Scout-17B-16E-Instruct；
    - 闭源：o3、GPT-4o mini、Gemini 2.0 Flash。
  - 代码默认只用 `['4o', 'o3', '4o-mini']` 3 个（[eval_poster_pipeline.py L312–L316](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/eval_poster_pipeline.py#L312-L316)），其中 4o 不在论文的 6 个之列。其余读者要用 `--fix <模型>` 逐个补跑。
  - 在 `get_agent_config` 中（[wei_utils.py](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/wei_utils.py)）：Gemini 与 Phi-4 走 DeepInfra，Llama-4-Scout 走阿里云，LLaVA 走本地 vLLM。
- **密度加权分**
  - 公式为 $s_A = s_R(1 + 1/\max(1, L/W))$，其中 L 是海报文本长度，W 是作者海报文本长度的中位数，上限为 2 倍（[§3.3](https://arxiv.org/html/2505.21497v2#S3.SS3)、[附录 F.4](https://arxiv.org/html/2505.21497v2#A6.SS4)）。
  - 仓库的评测代码里没有实现这个分数：检索 `Paper2Poster-eval/` 和 `utils/poster_eval_utils.py`，未见 median、penalty、density 等字样。
  - 论文没有给出 W 的数值，未能核实。
  - L 可能用 `--metric token_count` 计算，即 Tesseract OCR 加 tiktoken 的 gpt-4o 编码（[L619–L679](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L619-L679)）。这是推断。

### 2.4 脚本怎么跑

- **准备数据**：`python -m PosterAgent.create_dataset`，结果放在 `Paper2Poster-data/<title>/` 下（[README Evaluation 节](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/README.md)）。
- **生成海报的存放位置**：`<poster_method>/Paper2Poster-data/<title>/poster.png`，文件名只能是 `poster.png`（[eval_poster_pipeline.py L137–L148](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/eval_poster_pipeline.py#L137-L148)）。
- **评测命令**：`python -m Paper2Poster-eval.eval_poster_pipeline --paper_name=<title> --poster_method=<目录名> --metric=<qa|judge|stats>`（[README](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/README.md)）。
  - 结果写入 `eval_results/<title>/<poster_method>/`：`judge_result.json`、`overall_qa_result.json`、`stats_result.json`。
  - 每次只评一篇论文；100 篇需要自己循环。仓库里的 [eval_qa_fix.py](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/eval_qa_fix.py) 是给单个读者补跑的多线程包装。
- **各指标的依赖**：

| 指标 | 依赖 |
|---|---|
| `judge` | `OPENAI_API_KEY`（gpt-4o） |
| `qa` | OpenAI（4o、o3、4o-mini）；要复现论文的 6 个读者，还需 DeepInfra、阿里云或本地 vLLM |
| `stats` | GPU（代码写死 `cuda`）；AltCLIP；Llama-2-7b-hf（HF 上需人工审批，`gated=manual`，见 [HF API](https://huggingface.co/api/models/meta-llama/Llama-2-7b-hf)）；docling、marker；本地 vLLM 上的 Qwen2.5-VL-7B；为海报中每张图调一次 gpt-4o 生成图注（[L1059–L1075](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L1059-L1075)） |

### 2.5 Paper2Poster 论文的分数（作者报告，未复现；VLM 评审为 GPT-4o）

**表 1（节选）**（[论文表 1](https://arxiv.org/html/2505.21497v2#S5.T1)）

注意：此表六子项的列序是 Element、Layout、Engage、Clarity、Content、Logic，与 Reel 表 1 的列序不同。

| 系统 | Vis.Sim | PPL | Fig.Rel | Element | Layout | Engage | 美学均值 | Clarity | Content | Logic | 信息均值 | Overall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Paper（原文） | 0.53 | 4.60 | 0.22 | 4.05 | 3.89 | 2.80 | 3.58 | 4.00 | 4.68 | 3.98 | 4.22 | 3.90 |
| GT Poster | 1.00 | 11.26 | 0.21 | 4.07 | 3.90 | 2.70 | 3.56 | 4.09 | 3.96 | 3.89 | 3.98 | 3.77 |
| 4o-HTML | 0.52 | 9.86 | – | 3.53 | 3.82 | 2.72 | 3.36 | 3.94 | 3.64 | 3.47 | 3.68 | 3.52 |
| 4o-Image | 0.76 | 77.13 | 0.21 | 2.93 | 3.02 | 2.75 | 2.90 | 1.05 | 2.04 | 2.22 | 1.77 | 2.33 |
| OWL-4o | 0.54 | 11.46 | – | 2.76 | 3.62 | 2.56 | 2.98 | 3.92 | 2.89 | 3.36 | 3.39 | 3.19 |
| PPTAgent-4o | 0.50 | 6.20 | 0.16 | 2.49 | 3.05 | 2.45 | 2.66 | 2.05 | 1.26 | 1.38 | 1.56 | 2.11 |
| PosterAgent-4o | 0.75 | 8.31 | 0.24 | 3.95 | 3.86 | 2.93 | 3.58 | 4.03 | 3.96 | 3.60 | 3.86 | 3.72 |
| PosterAgent-Qwen | 0.75 | 8.81 | 0.24 | 3.93 | 3.67 | 2.89 | 3.50 | 3.95 | 3.85 | 3.68 | 3.83 | 3.66 |

**表 2 PaperQuiz（节选）**（[论文表 2](https://arxiv.org/html/2505.21497v2#S5.T2)）

- 6 个读者取平均。原始准确率总分等于 V-Avg 与 I-Avg 的均值。
- 下表每格依次为 V-Avg、I-Avg、总分。

| 系统 | 原始准确率 | 密度加权分 |
|---|---|---|
| Paper | 67.20 / 65.05 / 66.12 | 72.69 / 70.34 / 71.52 |
| GT Poster | 54.93 / 63.37 / 59.15 | 103.56 / 120.00 / 111.78 |
| 4o-HTML | 50.23 / 62.96 / 56.59 | 95.72 / 120.55 / 108.13 |
| 4o-Image | 39.93 / 60.43 / 50.18 | 79.86 / 120.86 / 100.36 |
| OWL-4o | 39.92 / 62.16 / 51.04 | 78.69 / 122.91 / 100.80 |
| PPTAgent-4o | 25.81 / 36.68 / 31.25 | 51.62 / 73.37 / 62.49 |
| PosterAgent-4o | 51.06 / 65.35 / 58.21 | 101.87 / 130.39 / 116.13 |
| PosterAgent-Qwen | 50.30 / 64.62 / 57.46 | 100.35 / 128.94 / 114.65 |

### 2.6 Reel 表 1：评审模型、子项与可比配置

**Reel 的做法**（[论文 §3](https://arxiv.org/html/2607.04438v2#S3)、[附录 C](https://arxiv.org/html/2607.04438v2#A3)、[附录 D](https://arxiv.org/html/2607.04438v2#A4)）

- **评审模型**：两个 VLM，"claude-opus-4.8 and gpt-5.5"。表 1 每格是两个评审的均值，分评审结果见表 5。
  - 本次逐格核对：表 1 各格等于表 5 两组数的均值，最大偏差 0.005；只有 P2P 和 PosterGen 两行的 Detail 列差 0.03。
- **量规**：沿用 Paper2Poster 的六子项量规和 PaperQuiz，"verbatim"。题目集是基准固定的 100 篇论文的题。
- **列结构**
  - 美学：Elem.、Engag.、Layout，外加三项均值 Overall†；
  - 信息：Low、Logic、Cont.，外加 Overall†；
  - Quiz：Detail§、Underst.§，为原始准确率（%），"graded by exact match"，不做密度加权；
  - 另有 HTML、PPTX、Video、Blog 四列能力勾选。
- **总分**：定义为六子项均值，等于两个 Overall† 的均值。PaperQuiz 不计入总分。
- **图像处理**
  - 所有海报下采样到长边不超过 2560 px 再打分，作者海报和复现的基线也走同一流程。
  - 每个方法都按"真实内容尺寸"渲染后再打分，以避免 HTML 声明的 `@page` 小于内容导致裁切。原文举例："a 48-inch @page over a 60-inch layout"。
- **评审只看图**："the judges and the PaperQuiz reader see only the rendered poster image and never the source paper"。
- **PaperQuiz 读者**：正文只写 "an AI reader"。表 5 在两个评审块下各列一组 Quiz 分数，表 1 的 Quiz 等于两组之均值。由此推断读者就是对应的评审模型，但正文没有明说。
- **胜率**：固定一个评审，逐篇比较"我们的六子项均值"与"作者海报的六子项均值"，严格更高才记胜。
- **调用渠道**："routed those credentials through a shared Copilot API proxy rather than the vendors' first-party endpoints"（[附录 C](https://arxiv.org/html/2607.04438v2#A3)）。
- **基线**：表注写 "Baselines are reproduced with best efforts and scored by us under Claude Code with claude-opus-4.8"。这句话是指评分在 Claude Code 内完成，还是指基线用该模型复现，表述含糊，未能核实。
- **单次生成基线的输入**：三个 single-shot 基线不读原始 PDF，而是读 Paper2Assets 产出的 `paper_spec.md`、元数据和图片清单，用同一份提示一次生成 A0 横版 HTML（[附录 G](https://arxiv.org/html/2607.04438v2#A7)）。
- **评分代码未公开**：在仓库目录树和 Reel README 中检索 bench、eval、judge、quiz、score，均未找到基准评分代码（[ResearchStudio-Reel 目录](https://github.com/microsoft/ResearchStudio/tree/063f10088af49909e1a4a7ea8d29efe19633f34e/ResearchStudio-Reel)）。

**Reel 表 1（两评审均值；作者报告，未复现）**（[表 1](https://arxiv.org/html/2607.04438v2#S3.T1)）

"六项均值"一列是本文按表 1 计算的。

| 系统 | Elem. | Engag. | Layout | 美学 Ov. | Low | Logic | Cont. | 信息 Ov. | Detail | Underst. | 六项均值 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude-4.8 Opus（单次生成） | 3.10 | 2.68 | 2.97 | 2.92 | 3.92 | 4.01 | 3.80 | 3.91 | 69.86 | 93.67 | 3.41 |
| GPT-5.5（单次生成） | 3.12 | 2.94 | 3.40 | 3.15 | 3.99 | 4.00 | 3.91 | 3.97 | 70.89 | 94.25 | 3.56 |
| Gemini-3.1 Pro（单次生成） | 3.07 | 2.89 | 3.27 | 3.08 | 3.95 | 4.00 | 3.65 | 3.87 | 65.36 | 93.59 | 3.47 |
| Paper2Poster 工具* | 2.86 | 2.30 | 3.00 | 2.72 | 3.46 | 3.41 | 3.34 | 3.40 | 69.95 | 95.02 | 3.06 |
| P2P* | 2.68 | 2.34 | 3.15 | 2.72 | 3.92 | 3.78 | 3.70 | 3.80 | 75.40 | 95.60 | 3.26 |
| PosterGen* | 2.93 | 2.23 | 2.98 | 2.71 | 3.80 | 3.76 | 3.37 | 3.64 | 57.45 | 91.85 | 3.18 |
| Reel（Codex） | 3.16 | 3.03 | 3.62 | 3.27 | 3.95 | 3.97 | 3.09 | 3.67 | 55.55 | 92.01 | 3.47 |
| Reel（Claude Code） | 3.53 | 3.17 | 3.99 | 3.56 | 3.99 | 4.03 | 3.41 | 3.81 | 56.79 | 92.16 | 3.69 |
| 作者海报 | 3.13 | 2.60 | 3.35 | 3.03 | 3.45 | 3.85 | 3.50 | 3.60 | 54.73 | 91.40 | 3.31 |

**分评审结果（Reel 表 5；作者报告，未复现）**（[表 5](https://arxiv.org/html/2607.04438v2#A4.T5)）

每格依次为美学 Ov.、信息 Ov.、Detail、Underst.。

| 系统 | Claude 评审（claude-opus-4.8） | GPT 评审（gpt-5.5） |
|---|---|---|
| Claude-4.8 Opus | 2.94 / 3.98 / 73.20 / 97.58 | 2.89 / 3.84 / 66.52 / 89.76 |
| GPT-5.5 | 3.21 / 3.99 / 73.24 / 98.04 | 3.10 / 3.94 / 68.54 / 90.46 |
| Gemini-3.1 Pro | 3.06 / 3.97 / 67.98 / 97.42 | 3.09 / 3.76 / 62.74 / 89.76 |
| Paper2Poster 工具* | 2.80 / 3.60 / 72.71 / 98.04 | 2.65 / 3.21 / 67.18 / 92.00 |
| P2P* | 2.81 / 3.83 / 77.73 / 97.93 | 2.63 / 3.77 / 73.13 / 93.27 |
| PosterGen* | 2.72 / 3.81 / 62.15 / 97.11 | 2.71 / 3.47 / 52.81 / 86.59 |
| Reel（Claude Code） | 3.61 / 3.87 / 60.82 / 96.90 | 3.51 / 3.74 / 52.76 / 87.42 |
| Reel（Codex） | 3.29 / 3.72 / 60.30 / 97.20 | 3.25 / 3.62 / 50.80 / 86.82 |
| 作者海报 | 3.12 / 3.78 / 55.82 / 96.98 | 2.93 / 3.43 / 53.64 / 85.82 |

- 作者海报的六子项（作锚点用，依次为 Elem、Engag、Layout、Low、Logic、Cont）：
  - Claude 评审：3.26、2.63、3.47、3.70、3.90、3.73；
  - GPT 评审：2.99、2.57、3.22、3.21、3.80、3.27。
- 对作者海报的逐篇胜率：Reel（Claude Code）在 Claude 评审下 74/100，在 GPT 评审下 95/100（[§3 Results](https://arxiv.org/html/2607.04438v2#S3)）。

**要与 Reel 表 1 直接可比，需要的配置**

以下各项根据上文出处整理，属于我们的配置建议，并非 Reel 公布的完整协议。

1. **样本**：HF `Paper2Poster/Paper2Poster` 的 100 篇。从 PDF 端到端生成。不要用 Paper2Assets 的 `paper_spec.md` 代替 PDF，除非是在对标 Reel 的单次生成基线。
2. **渲染**
   - HTML 海报按实际内容尺寸渲染成 PNG，不能被 `@page` 裁切；
   - 渲染后把长边下采样到 2560 px 以内。对作者海报做同样处理，本次实测有 86/99 张长边超过 2560 px。
3. **评审**
   - claude-opus-4.8 与 gpt-5.5 各跑一遍；
   - 提示词逐字使用 Paper2Poster 的六个 yaml，每个子项单独调用，只输入海报图；
   - 分评审报告六子项，再报两评审的均值；
   - 总分取六子项均值。
4. **PaperQuiz**
   - 用数据集 `qa` 字段里的题目，提示词用 `answer_question_from_image.yaml`；
   - 读者为上述两个评审模型（据表 5 推断）；
   - 判分为字母精确匹配，NA 算错；
   - 分别报 Detail 和 Understanding 的原始准确率（%），不做密度加权。
5. **胜率**：每个评审下逐篇与作者海报比较六项均值，严格更高记胜。
6. **锚点校准（必须做）**
   - Reel 有几项无法复刻：评审的温度和推理强度、经 Copilot 代理调用的细节、读者提示词的细节，而且评分代码没有公开。
   - 因此要在我们的配置下复评作者海报，最好再复评一个单次生成基线（用附录 G 的提示）。
   - 把结果与上面"作者海报"一行逐格比较。偏差明显时，只比较相对作者海报的差值与胜率，不直接比较绝对分。

### 2.7 坑

1. **PDF 不随数据集分发。**
   - 70 个 arXiv 链接都没有锁版本，今天下载到的可能比出题时（o3 生成 `qa`）所用的更新。
   - 本次实测 100 个 `paper_url`，89 个可达；失败的 11 个是整站性的：openreview.net 5 个返回 403，proceedings.neurips.cc 4 个和 papers.nips.cc 2 个出现 SSL 中断。这更像访问限制或本机网络问题，不能据此判定链接失效。
   - 应当一次性下载并存档 PDF 和 sha256，记录每篇的版本。
2. **官方评审模型和读者模型会漂移或下线。**
   - `gpt-4o` 是浮动别名，见 §2.3。它在 OpenAI API 中还能用多久，未能核实：官方弃用页 platform.openai.com/docs/deprecations 本机抓取返回 403；二手报道称 2027-01-14 下线，同样未核实。
   - Gemini 2.0 Flash 已于 2026-06-01 在 Gemini API 关停（[changelog](https://ai.google.dev/gemini-api/docs/changelog)）。代码经 DeepInfra 调用该模型，DeepInfra 是否仍提供，未能核实。
3. **代码与论文不一致。**
   - 读者数量：代码 3 个，论文 6 个；
   - 代码没有实现密度加权分，W 也未公布；
   - Figure Relevance 在代码里用的是海报自身的文字，而不是原论文。
   - 因此论文表 2 无法精确重算，我们的 PaperQuiz 只能报原始准确率，并写明所用读者。
4. **`stats` 指标的环境重。**
   - 依赖 GPU、需审批的 Llama-2、docling 与 marker、本地 vLLM，还要为每张图调用一次 gpt-4o。
   - `compute_interleaved_ppl` 在异常时不断截掉输入后重试（`while True`，[L139–L150](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py#L139-L150)）。vLLM 服务没启动时可能陷入死循环（推断）。
   - CLIP 相似度会把生成目录中的所有图片一起平均，所以目录里只能放 `poster.png`。
   - Reel 表 1 不含这些指标。若只对标 Reel，可以不跑 `stats`。
5. **分辨率与字号。** A0 海报下采样到 2560 px 后，小字可能难以辨认，读者和评审都会受影响（推断）。所有系统都受同样约束，但字号小、内容密的设计会吃亏。
6. **PaperQuiz 与美学互相拉扯。**
   - Reel 自己分析：PaperQuiz 偏爱高文字密度，排名与美学几乎相反。作者海报在 Quiz 上垫底，P2P 靠大段原文领先（[§3 Analysis](https://arxiv.org/html/2607.04438v2#S3)）。
   - Reel 还称 Paper2Poster 工具的内容取自基准自己的 QA 抽取，因此"answerable almost by construction"。这是 Reel 的说法，未核实。
   - 报告 harness 增益时，Quiz 和美学应分开解读。
7. **评审与生成模型同族。** Reel 的两个评审与它两个 coding agent 配置所用的模型相同，没有做自偏好分析（见 `neighbors_capability_matrix.md` §2.3）。我们若也让 Claude Code 和 Codex 作被试，同样面临这个问题。可以考虑加一个第三方评审作敏感性分析。
8. **跨论文不可比。** 同是作者海报，美学均值在 Paper2Poster 论文中为 3.56（GPT-4o 评审），在 Reel 中为 3.03（两评审均值）。见 §2.5、§2.6。
9. **基线复现。** Paper2Poster README 的示例海报来自改进版（LaTeX + Beamer），与论文主表所用版本不同（[issue #45](https://github.com/Paper2Poster/Paper2Poster/issues/45)）。只有在需要重跑 PosterAgent 时才相关。

---

## 3. 评审成本量级（按代码与论文推算，未实测）

### PaperBanana-Bench

- 每条样本 4 次调用，每次带 2 张图。
- 每条样本的文本输入：
  - 方法节两次，均值 3,020 词；
  - 图注四次，均值 70 词；
  - 四段系统提示，合计约 2,055 词（本次按提示词文本统计）；
  - 合计约 8.4k 词。
- 一个系统跑完 test 集：1,168 次调用，文本约 245 万词，按 1.3 token/词粗估约 320 万 token；另有 2,336 次图像输入。
- 输出 token 无法估计：`max_output_tokens=50000`，3.x Pro 模型的思考 token 未知。
- 若每个条件重复 3 次以压噪声，成本乘以 3。

### Paper2Poster（Reel 配置）

- 每张海报、每个评审：6 次评审调用加 2 次 PaperQuiz 调用，共 8 次。
  - 六个评审提示合计约 2,394 词；
  - 答题提示约 380 词，加题目 JSON（detail 平均约 11.3k 字符，understanding 约 14.7k 字符）；
  - 每次调用带 1 张海报图（长边不超过 2560 px）。
- 两个评审时每张海报 16 次调用；一个系统 100 篇共 1,600 次。复评作者海报再加 1,600 次。
- 原版 Paper2Poster 配置：每张海报 6 次评审调用；PaperQuiz 用 6 个读者时 12 次，按代码默认的 3 个读者时 6 次；`stats` 另需本地 GPU，并为每张图调用一次 gpt-4o。

### 生成端参考（Reel 表 4，作者报告，未复现）

- 条件：claude-opus-4-8，5 篇论文的均值（[表 4](https://arxiv.org/html/2607.04438v2#S3.T4)）。
- Paper2Assets 抽取：8.6 分钟，461K 输入、12,068K 缓存读、33K 输出 token。
- Paper2Poster：23.3 分钟，523K 输入、39,616K 缓存读、67K 输出 token。
- 只做海报，每篇约 32 分钟。

---

## 4. 未能核实项

- **PaperBanana**
  - ref 为 298 条而论文为 292 条的原因；
  - 论文所用评审的具体模型 ID，以及表 1 是否经由代码中不传模型名的那条路径产生；
  - 基准运行的出图分辨率；
  - plot 任务图 4 的绝对值；
  - 评审能否经 OpenRouter 调用；
  - Nano-Banana-Pro 是否已按计划于 2026-06-25 关停（changelog 未见确认条目）。
- **Paper2Poster**
  - W 的数值，以及密度加权分的汇总脚本；
  - 表 1 中 PPL 对应哪一种 PPL（按附录 F.2 推断为纯文本）；
  - gpt-4o 与经 DeepInfra 的 Gemini 2.0 Flash 当前是否可用；
  - 论文 PDF 与海报图片的再分发许可；
  - 本机抓取失败的 11 个链接在浏览器中能否打开。
- **Reel**
  - 评审的温度和推理强度；
  - PaperQuiz 读者的具体模型与提示（读者即评审模型是推断）；
  - 送评图像的格式；
  - 表注 "scored by us under Claude Code" 的确切含义；
  - 评分代码未公开。

## 5. 来源清单

- **PaperBanana**
  - [论文 v2](https://arxiv.org/html/2601.23265v2)；[arXiv 版本记录](https://arxiv.org/abs/2601.23265)
  - [GitHub @ dafc2d4](https://github.com/dwzhu-pku/PaperBanana/tree/dafc2d41c10395c8bc37faad26836070fef0add8)，重点文件：
    - [eval_toolkits.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/eval_toolkits.py)
    - [diagram_eval_prompts.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/prompts/diagram_eval_prompts.py)
    - [paperviz_processor.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/paperviz_processor.py)
    - [config.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/utils/config.py)
    - [main.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/main.py)
    - [prepare_bench.py](https://github.com/dwzhu-pku/PaperBanana/blob/dafc2d41c10395c8bc37faad26836070fef0add8/scripts/prepare_bench.py)
  - [上游 papervizagent @ e088a8f](https://github.com/google-research/papervizagent/tree/e088a8fff74cc363b6897c0843631fff76484908)
  - [HF 数据集卡](https://huggingface.co/datasets/dwzhu/PaperBananaBench)；[HF size 接口](https://datasets-server.huggingface.co/size?dataset=dwzhu/PaperBananaBench)；[PDF 数据集](https://huggingface.co/datasets/dwzhu/PaperBananaDiagramPDFs)
- **Paper2Poster**
  - [论文 v2](https://arxiv.org/html/2505.21497v2)；[arXiv 版本记录](https://arxiv.org/abs/2505.21497)
  - [GitHub @ 746e204](https://github.com/Paper2Poster/Paper2Poster/tree/746e2045612d82b4e4b850c97b169534dadbfd5d)，重点文件：
    - [eval_poster_pipeline.py](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/Paper2Poster-eval/eval_poster_pipeline.py)
    - [poster_eval_utils.py](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/poster_eval_utils.py)
    - [prompt_templates/](https://github.com/Paper2Poster/Paper2Poster/tree/746e2045612d82b4e4b850c97b169534dadbfd5d/utils/prompt_templates)
    - [create_dataset.py](https://github.com/Paper2Poster/Paper2Poster/blob/746e2045612d82b4e4b850c97b169534dadbfd5d/PosterAgent/create_dataset.py)
  - [HF 数据集](https://huggingface.co/datasets/Paper2Poster/Paper2Poster)；[issue #45](https://github.com/Paper2Poster/Paper2Poster/issues/45)
- **ResearchStudio-Reel**
  - [论文 v2](https://arxiv.org/html/2607.04438v2)：§3、表 1、附录 A、C、D（表 5）、G
  - [GitHub @ 063f100](https://github.com/microsoft/ResearchStudio/tree/063f10088af49909e1a4a7ea8d29efe19633f34e/ResearchStudio-Reel)
- **旁证**
  - [Crafter 论文 v1](https://arxiv.org/html/2605.30611v1)：表 2、附录 B.1
  - [Gemini API changelog](https://ai.google.dev/gemini-api/docs/changelog)：2026-02-18、02-26、03-09、05-28、06-01 各条
  - [Llama-2-7b-hf 的 HF API 元数据](https://huggingface.co/api/models/meta-llama/Llama-2-7b-hf)
