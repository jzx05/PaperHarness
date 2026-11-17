# PaperBanana-Bench 复查：有没有"Nano Banana Bench"、11 月以来的变化、测试集实测、M8 回归方案

- 核验日期：2026-11-17
- 用途：回答"nano banana bench"指什么；补上 [benchmarks_protocols.md](benchmarks_protocols.md)（2026-11-09 核验）没做的事：真正下载 diagram test 的 parquet 并实测，查 11 月以来的变化，给出 M8 约 30 条回归的做法。该笔记已有的字段、划分、官方评审提示词、评分问题这里不重复，只引用其节号。设计约定见 `docs/design.md` §11、§17、§20。
- 一手来源及版本：
  - PaperBanana
    - 论文：[arXiv 2601.23265 v2](https://arxiv.org/abs/2601.23265v2)（2026-03-24，备注 "Add Citations"）。arXiv API 与 `/abs/2601.23265v3` 均显示没有 v3（本次实测）。
    - 仓库：[dwzhu-pku/PaperBanana @ 9ceea03](https://github.com/dwzhu-pku/PaperBanana/tree/9ceea03)（2026-11-12 合并 PR #130）。上次核验的 [dafc2d4](https://github.com/dwzhu-pku/PaperBanana/tree/dafc2d41c10395c8bc37faad26836070fef0add8) 之后新增 9 个提交。
    - 数据集：[dwzhu/PaperBananaBench @ 2ac62aa](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)（2026-10-18，未变）。
  - 后续工作
    - PaperBanana-Interact：[arXiv 2608.30241 v1](https://arxiv.org/html/2608.30241v1)（2026-08-31）
    - Crafter：[arXiv 2605.30611 v1](https://arxiv.org/html/2605.30611v1)（2026-05-28）
    - DiagramBank：[arXiv 2604.20857 v3](https://arxiv.org/html/2604.20857v3)
  - 模型状态：Google 的文档站（ai.google.dev）本机直连超时，只能引用搜索结果摘要，见 §2.4 与 §6。
- 做法：
  - 数据集直连 `huggingface.co` 与 `datasets-server.huggingface.co` 在本机超时（本机代理丢 TLS，已 `unset` 代理变量；关闭沙箱也一样），所以全部经镜像 `hf-mirror.com` 读取：数据集元数据、提交列表、文件树、parquet。镜像返回的 `sha` 与 HF 原站卡片所引的提交 `2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09` 一致，下载文件大小 118,530,275 字节与文件树所列一致，SHA-256 为 `c69e7e6e…3439b4`。因此 datasets-server 的 rows/parquet 接口没有用过，这点未能核实。
  - 下载到 `devset/paperbanana/dl-2ac62aa/`（`git check-ignore -v` 命中 `.gitignore:21:/devset/`，不进 git）。解析脚本放在 `/tmp/pb-scripts/`，一律用 `python -I` 运行（借用 conda 环境 `franka` 的 pyarrow 与 Pillow）。从 parquet 导出的 292 张原图在 `devset/paperbanana/gt/`，元数据在 `test_meta.json`，对照用的拼图在 `sheet_*.png`，30 条回归样本在 `regression30.json`。
  - 两个仓库的代码均未运行。
- 标注约定：
  - "作者报告"指论文、数据集卡或仓库自己写的数字，未复现；
  - "本次实测"指 2026-11-17 在本机对 parquet 或网络接口的检查；
  - "目测"指我看图后的人工判断，样本小，带置信区间；
  - "推断"指据代码或表格推出、未运行验证；
  - 找不到依据的标"未能核实"。

## 0. 结论速览

1. **不存在叫"Nano Banana Bench"的独立基准。** arXiv 标题检索 `Nano Banana` 只有 5 篇，都是对 Nano Banana 模型的评测报告；摘要检索 `Nano Banana Bench`、`NanoBananaBench` 无结果；HF 数据集搜索无同名条目。你多半指的是 PaperBanana-Bench：它的名字来自系统 PaperBanana，该系统用 Nano Banana 系列生图模型当画图后端。见 §1。
2. **11 月 3 日以来，基准本身没有变化。** 数据集卡与数据仍是 2026-10-18 的 `2ac62aa`；论文仍是 v2；仓库新增的 9 个提交只加了 LiteLLM、CloudGPU 的模型调用通道，评测代码（`eval_toolkits.py`、`paperviz_processor.py`）一字未动，"评测入口不传评审模型名"的问题仍在。见 §2。
3. **官方评审仍是论文里写的 Gemini-3-Pro（已下线），但后续工作都改用 `gemini-3.1-pro-preview`**，并声明沿用官方提示词：Crafter 与 PaperBanana-Interact 皆如此，设置与官方一致（温度 1、最长输出 50,000 token）。第三方 DiagramBank 用的是另一家评审（论文写作 Qwen3.8），它给 PaperBanana 流程的分数是 4.62。见 §2.3。
4. **同一系统在不同评审下差别巨大（作者报告）**：PaperBanana（w/ Nano Banana Pro）在原论文 60.2，Crafter 报 35.96，PaperBanana-Interact 报 50.3（后两者都是 `gemini-3.1-pro-preview`）。vanilla Nano Banana Pro 在后两篇都是 22.4。差值比绝对值稳，见 §2.3、§5.4。
5. **test 集实测**：292 条；`rounded_ratio` 为 21:9 共 174、16:9 共 91、3:2 共 27；方法节词数最小 54、中位 2,729、均值 3,020.1、最大 26,392（均值与作者报告的 3,020.1 完全一致）；图注词数中位 62、均值 70.4。见 §3.1。
6. **两处数据与卡片不符**：`width`、`height` 列不是原图像素（真实 JPEG 恒为列值的 1.75 倍，中位 1902×897）；卡片写宽高比限于 [1.5, 2.5]，实有 8 条低于 1.5（最低 1.37）。见 §3.2。
7. **原图不适合"纯框图"想象。** 目测 23 张分层抽样的原图：9 张含照片、截图或医学图像（39%），另有 4 张以 3D 渲染或类 3D 位图为主（17%），7 张公式密集（30%），约 8 张文字密集；至少含上述一项的 19 张（83%，95% 区间 63%–93%），只有 4 张是干净的框图加箭头。见 §3.3。
8. **M8 做法**：按比例档分层再按类别均衡抽 30 条（固定种子 20261117，样本已落盘）；比例参数直接传 `rounded_ratio`；每条 1 次，另取 10 条各补 2 次测方差；评分分两部分：硬门槛通过率，加上与原图的盲两两对比（官方四维度提示词、交换位置、重复 3 次）。评审用 `gemini-3.1-pro-preview`，另加一个别家评审交叉验证；同时在同一评审下跑一个 vanilla 生图基线，报告"相对基线的差值"，不声称与论文数字可比。见 §5。
9. **要特别注意的输入细节**：`content` 里有 641 个悬空图片链接（233 条含），做 idea 时要删；138 条的方法节里原样含有图注开头，260 条提到图号，所以图注"泄露"不可避免，但它是官方输入，允许使用。见 §5.2。
10. **没能核实**：huggingface.co 与 Google 文档站本机不可达，所以 datasets-server 接口、Gemini 最新的模型生命周期都没有一手核对，见 §6。

## 1. 有没有"Nano Banana Bench"

### 1.1 检索结果（本次实测）

| 渠道 | 查询 | 结果 |
|---|---|---|
| arXiv API | 标题含 `"Nano Banana"` | 5 篇，全是评测或安全报告：[Banana100（2604.03400）](https://arxiv.org/abs/2604.03400)、[Nano Banana 2 与图像复原（2604.03061）](https://arxiv.org/abs/2604.03061)、[安全报告（2601.10527）](https://arxiv.org/abs/2601.10527)、[Nano Banana Pro 底层视觉（2512.15110）](https://arxiv.org/abs/2512.15110)、[胸片合成（2512.00428）](https://arxiv.org/abs/2512.00428)。无一以"Nano Banana Bench"命名 |
| arXiv API | 摘要含 `"Nano Banana Bench"`、`"NanoBananaBench"` | 0 条 |
| arXiv API | `all:PaperBanana` | 4 篇：PaperBanana 本身、Crafter、DiagramBank、PaperBanana-Interact |
| HF 数据集搜索（经镜像） | `nano banana bench`、`nano-banana-bench` | 0 条；`nanobanana` 只有生成图合集（如 `Goku-OpenLab/nano-banana-pro-prompts-datasets`），不是基准 |
| GitHub 仓库搜索 | `"nano banana" bench` | 最相关的是 [segmind/nano-banana-policy-benchmark](https://github.com/segmind/nano-banana-policy-benchmark)（0 星，"跨提供商的策略对比"），与论文图无关 |
| 网页搜索 | 同上 | 只有博客类的 Nano Banana 2.1 评测页，没有独立基准 |

### 1.2 结论

- 没有叫这个名字的独立基准。以下几个是评测 Nano Banana 模型的相关基准，但都不叫这个名字，且仅见于搜索摘要，我没有逐篇核对（未能核实内容）：TechImage-Bench（[2512.12220](https://arxiv.org/abs/2512.12220)）、AIBench（[2603.28068](https://arxiv.org/abs/2603.28068)）、自然科学插图基准（[2606.05949](https://arxiv.org/abs/2606.05949)）、Math-Vision Diagrams（[2608.08964](https://arxiv.org/abs/2608.08964)）。
- PaperBanana-Bench 与 Nano Banana 的关系：它是 PaperBanana 论文的评测集，论文里把 Nano-Banana-Pro 作 vanilla 基线与系统后端（[benchmarks_protocols.md §1.5](benchmarks_protocols.md)）；后续工作 Crafter 与 PaperBanana-Interact 的主要对比对象也是 Nano Banana 系列（见 §2.3）。你的项目配置里画蓝本的就是 `gemini-nano-banana-2.1`（本地 `config.toml` 的 `[image.models]`，本次读到）。
- Nano Banana 的版本线（搜索结果里 Google 文档站的摘要，我没能直接打开原文）：Nano Banana 2.1 的模型 ID 为 `gemini-nano-banana-2.1`，2026-10-06 正式发布；旧的 `gemini-3.1-flash-image` 被标为弃用，未公布停用日期（[Gemini Nano Banana 2.1 文档](https://ai.google.dev/gemini-api/docs/models/gemini-nano-banana-2.1)）。
- 因此对用户的建议：把需求称为"PaperBanana-Bench（NeurIPS 2025 方法图，292 条 test）"，不要再找独立的 Nano Banana Bench。

## 2. 11 月 3 日以来的变化

### 2.1 数据集

- 经镜像读取的提交历史（本次实测）：最新为 `2ac62aa`（2026-10-18 "Dataset card: remove ChartMimic citation and disclaimer"），更早是 `1dd5eaa`、`0551b7e`（同日，加卡片与 parquet 配置）、`a876264`（2026-03-22，换了修好一个字符不一致的 zip）、`8d68f5e`（2026-02-05 首次上传）。**自 benchmarks_protocols.md 所用版本以来无新提交。**
- 文件树：`data/diagram/test-00000-of-00001.parquet` 118.5 MB、`ref-…` 122.8 MB；`data/plot/test-…` 26.5 MB、`ref-…` 24.3 MB；`PaperBananaBench.zip` 265.8 MB。合计约 240 MB 的说法对应的是两个 diagram parquet（118.5 + 122.8），与旧笔记一致。
- 卡片内容与旧笔记所用版本相同。卡片说明 PaperBanana 为 ICML 2026 Spotlight；评审一节写明 "The paper uses Gemini-3-Pro as the judge" 与 "VLM-as-a-Judge scores depend on the judge model. Report the judge you used."（[卡片](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)）。卡片里没有排行榜。
- 新出现的衍生数据集（来自 HF 搜索，第三方，未经作者审核）：
  - [limhyeonseok/PaperBananaBench-Intent](https://huggingface.co/datasets/limhyeonseok/PaperBananaBench-Intent)（2026-11-13 创建）：532 条 test（292 diagram + 240 plot），每条给三种请求 `floor`（固定一句"Draw the figure this method section needs."）、`intent`（≤30 词的用户式请求，由 LLM 写）、`caption`（原图注）。卡片自述动机是"图注已经决定了画什么"。其 `intent` 句未经人工检查。
  - [xqwu/MTPaperBananaBench](https://huggingface.co/datasets/xqwu/MTPaperBananaBench)：PaperBanana-Interact 的数据（2026-09-02），在 292 条上标注 3,518 条用户要求。

### 2.2 仓库（9ceea03 对 dafc2d4）

- GitHub compare 接口（本次实测）：领先 9 个提交，改动的文件为 `README.md`、`app.py`、`demo.py`、`configs/model_config.template.yaml`、`utils/generation_utils.py`、两个新测试文件。**`utils/eval_toolkits.py` 与 `utils/paperviz_processor.py` 不在改动列表中。**
  - PR #127 增加 LiteLLM 通道（文本与生图），PR #126 增加 CloudGPU 文本通道。
  - 配置模板默认 `main_model_name: gemini-3.1-pro-preview`、`image_gen_model_name: gemini-3.1-flash-image-preview`（本次读 9ceea03 的模板）。
- 旧笔记 §1.6 第 1 条的问题仍在（本次读 HEAD 源码核对）：`evaluation_function` 调用 `get_score_for_image_referenced(data, task_name=…, work_dir=…)` 不传 `model_name`，函数默认 `model_name=""`（[paperviz_processor.py L599](https://github.com/dwzhu-pku/PaperBanana/blob/9ceea03/utils/paperviz_processor.py#L599)、[eval_toolkits.py L228–L230](https://github.com/dwzhu-pku/PaperBanana/blob/9ceea03/utils/eval_toolkits.py#L228-L230)）。仍未运行，因此"大概率得到 Error"仍是推断。
- README 的新闻栏新增 2026-09-23 的 PaperBanana-Interact 与 2026-04-30 的 ICML 2026 Spotlight。没有发布评审模型或排行榜的更新。

### 2.3 后续工作与评审、分数

| 工作 | 评审 | 与官方协议的关系 | 报告的分数（均为作者报告，未复现） |
|---|---|---|---|
| PaperBanana 论文表 1 | Gemini-3-Pro | 原协议 | PaperBanana（w/ Nano-Banana-Pro）60.2；vanilla Nano-Banana-Pro 43.2（[旧笔记 §1.5](benchmarks_protocols.md)） |
| [Crafter 表 2](https://arxiv.org/html/2605.30611v1#S5.T2) | `gemini-3.1-pro-preview` | "official per-dimension judging configuration" | PaperBanana（w/ NB Pro）35.96；vanilla NB Pro 22.43；Crafter 50.00 |
| [PaperBanana-Interact 表 1、2、附录 D、F.1](https://arxiv.org/html/2608.30241v1) | `gemini-3.1-pro-preview`，温度 1.0，最大输出 50,000 token | 附录 F.1："We use exactly the same evaluation prompt as reported by Zhu et al. (2026a) and provided in their codebase"，四维度、两层投票、100/50/0 | 单轮生成器的 Qual（即 Overall）：AutoFigure 1.9、AutoFigure-Edit 0.3、NanoBananaPro 22.4、GPT-Image-2 41.6、Crafter 35.4、PaperBanana 50.3 |
| [DiagramBank](https://arxiv.org/html/2604.20857v3) | 论文写作 "Qwen3.8"，另有"不同评审与渲染器"的附加评测 | 沿用 PaperBanana 的 100/50/0 与优先级规则 | 固定生成流程，把 PaperBanana 的参考池换成 DiagramBank，Overall 从 4.62 升到 7.88 |

要点（作者报告；比较是我做的）：

- PaperBanana-Interact 的 vanilla NanoBananaPro 22.4 与 Crafter 的 22.43 对得上，说明两篇用的是同一评审配置；但 PaperBanana 一项是 50.3 对 35.96，同一评审下相差 14 分。原因两篇都没有解释，未能核实（推断：PaperBanana 的运行设置不同，Interact 对 PaperBanana 用逐条样本给定宽高比、1K，Crafter 用 16:9、2K，见 Interact 附录 D）。
- 上表里同一系统的数字从 4.62 到 60.2，评审版本是其中一个原因（评审换了家、换了版本），运行设置与随机性是另外两个。结论同旧笔记：跨论文的 PaperBanana-Bench 分数不能直接比较。
- 下游相关：Interact 报告 GPT-Image-2（`gpt-image-2`，1536×1024，high，不透明 PNG）的 41.6 高于 NanoBananaPro 的 22.4。我们的蓝本既可能由 Nano Banana 也可能由 gpt-image 画，所以蓝本模型的选择本身就是实验变量，应在报告里写明。
- Interact 的人工核对：需求满足度的评审与人工一致性 κ=0.812（200 条）；同一指标上 `gemini-3.1-pro-preview` 与 Claude-Opus-4.8 的 κ=0.663。这是"需求满足"任务，不是方法图质量的成对比较，所以不能当作换评审后质量分数一致的证据（附录 F.2、F.3，见 [全文](https://arxiv.org/html/2608.30241v1)）。
- 当前官方评审：论文与数据集卡仍写 Gemini-3-Pro；仓库没有把评审写进任何配置，仓库默认文本模型是 `gemini-3.1-pro-preview`。**实际可复现的"官方评审"只能说是 `gemini-3.1-pro-preview`，这是后续工作事实上的做法，不是作者的新声明。**

### 2.4 评审与生图模型的存活状态（搜索摘要，未能直连核实）

- Google 弃用页的摘要显示：`gemini-3.1-pro-preview`"No shutdown date announced"；`gemini-3-pro-image-preview` 最早 2026-06-25 停用；另一页（Google Cloud 平台）称预览版生图模型已于 2026-07-17 停用，建议改用 `gemini-3-pro-image`。
- 同一批摘要提到 Gemini 4 系列 2026-11 发布，Pro 档的模型 ID 没有出现在结果里，所以"最新 Pro 是否已超过 3.1"未能核实。
- 旧笔记 §1.6 第 2 条"`gemini-3-pro-preview` 于 2026-03-09 起指向 3.1"，说明 Google 会让旧名字静默改指新模型。对策见 §5.4。

## 3. diagram test 集实测

数据：`dwzhu/PaperBananaBench` 的 `diagram` 配置、`test` 划分，292 行，`split` 列全为 `test`，`id` 无重复（ids 不连续，最大到 `test_296`）。以下统计均为本次实测。

### 3.1 分布

**数量与比例**：292 条；`rounded_ratio` 21:9 共 174（59.6%）、16:9 共 91（31.2%）、3:2 共 27（9.2%）。与卡片一致。

**类别与比例的交叉**（单元格为条数）：

| 类别 | 21:9 | 16:9 | 3:2 | 合计 |
|---|---|---|---|---|
| agent_reasoning | 50 | 33 | 9 | 92 |
| vision_perception | 44 | 26 | 3 | 73 |
| generative_learning | 50 | 15 | 8 | 73 |
| science_applications | 30 | 17 | 7 | 54 |

**方法节（`content`）词数**（按空白切分）：

| 指标 | 最小 | p25 | 中位 | 均值 | p75 | p90 | 最大 |
|---|---|---|---|---|---|---|---|
| 词数 | 54 | 1,914 | 2,729 | 3,020.1 | 3,686 | 4,581 | 26,392 |
| 字符数 | 259 | 9,820 | 13,283 | 14,491.8 | 16,796 | 21,055 | 86,990 |

- 均值 3,020.1 与卡片、论文所报一致。
- 分布有长尾：超过 8,000 词的 6 条（`test_0` 26,392、`test_255` 17,814、`test_222` 10,862、`test_103`、`test_13`、`test_167`），少于 500 词的 5 条（`test_96` 54 词、`test_189` 73、`test_274` 125、`test_51` 366、`test_17` 413）。
- 分类别的中位数 / 均值：agent_reasoning 2,450 / 2,996；generative_learning 2,822 / 2,827；science_applications 2,992 / 3,644；vision_perception 2,730 / 2,783。
- 289 条含 `$`，每条公式（`$` 对）中位 81 个。
- 无空 `content`；按 Markdown 标题切分后每条中位 5 段，只有 1 条有一段超过 20,000 字符（`read_paper` 的默认上限，见 §5.2）。

**图注（`visual_intent`）**：

| 指标 | 最小 | p25 | 中位 | 均值 | p75 | p90 | 最大 |
|---|---|---|---|---|---|---|---|
| 词数 | 5 | 36 | 62 | 70.4 | 92 | 131 | 323 |
| 字符数 | 30 | 255 | 421.5 | 447.8 | 592 | 772 | 1,523 |

- 292 条全部以 "Figure N:" 开头；93 条含面板标记（如 "(a)"、"left"），即图注自己交代了分块（目测词表匹配，宽松计数）。

### 3.2 与卡片不符的两处（本次实测，推断为卡片或导出的小问题）

1. **`width`、`height` 不是原图像素。** 卡片写 "Pixel size of the ground-truth diagram"，但把 `image.bytes` 解码后，实际尺寸恒为列值的 1.75 倍（最小 1.75、中位 1.75、最大 1.76）：如 `test_0` 列值 961×570，真实 1685×998。真实宽中位 1,902（范围 1,435–1,965），真实高中位 897（663–1,414）；文件大小中位 378 KB。宽高比不受影响（两者的比一致）。做栅格化对齐时要用真实尺寸。
2. **宽高比范围。** 卡片写 w:h 限于 [1.5, 2.5]（论文 §4.1 的筛选条件也是），但有 8 条低于 1.5，最低 1.37；这些都落在 3:2 档里。
- 档位怎么划分：实际宽高比范围为 3:2 档 1.37–1.63（均值 1.53）、16:9 档 1.66–2.00（均值 1.83）、21:9 档 2.00–2.50（均值 2.26）。按线性或对数距离取最近的标称比（1.5、1.78、2.33）复现 `rounded_ratio` 的一致数是 276 与 282 / 292，所以档位不是简单的"取最近"，而是带分段阈值。**21:9 档的真实比平均只有 2.26，而不是 2.33。**

### 3.3 原图内容：照片、3D、公式、文字密度（目测）

方法：每个（类别 × 比例）单元格抽 2 条（单元格不足 6 条的抽 1 条），种子 20261117，共 23 张；以 4 张一页的拼图看，所有页都看了：`devset/paperbanana/sheet_0.png` 至 `sheet_5.png`，抽到的 id 在 `view_ids.json`。标记是我的判断，没有第二人复核。

| id | 类别 / 比例 | 照片、截图、医学图像 | 3D 渲染或类 3D | 公式密集 | 文字密集 | 备注 |
|---|---|---|---|---|---|---|
| test_191 | agent / 16:9 | | | | | 卡通机器人图标、气泡 |
| test_114 | agent / 16:9 | 散点图位图 | | 少量（一个公式框） | | |
| test_203 | agent / 21:9 | | | | | 带下标标签、曲线，干净 |
| test_164 | agent / 21:9 | | | | 有 | 注意力掩码网格，小字多 |
| test_16 | agent / 3:2 | 有（机器人桌面照片、苹果） | | 有 | 有 | 复合图，最难的一类 |
| test_197 | agent / 3:2 | 有（6 张仿真截图） | 有 | | 有 | |
| test_188 | generative / 16:9 | | | | | 干净框图 |
| test_184 | generative / 16:9 | | | 有 | | 热力图渐变、曲线、微分方程 |
| test_185 | generative / 21:9 | | 有（龙的渲染、3D 立方体） | | | 位图插画 |
| test_211 | generative / 21:9 | 有（翠鸟照片） | | | 有 | |
| test_169 | generative / 3:2 | 有（皮划艇照片） | | | | |
| test_9 | generative / 3:2 | | 有（魔方渲染） | 少量 | | 搜索树大图 |
| test_28 | science / 16:9 | | 有（脑 MRI 体渲染） | 有 | | |
| test_26 | science / 16:9 | | | | 有（段落式文本框） | |
| test_235 | science / 21:9 | | | 有 | | |
| test_284 | science / 21:9 | | | | | 干净，少量公式 |
| test_296 | science / 3:2 | | | 有 | | 卡通图标多 |
| test_101 | science / 3:2 | | 有（RNA 分子渲染） | | | |
| test_282 | vision / 16:9 | 有（CT 医学图像） | 有（体素立方体） | 有 | | |
| test_81 | vision / 16:9 | 有（舞蹈照片、姿态骨架） | | | | |
| test_249 | vision / 21:9 | 有（书封、民宿照片） | | | 有 | |
| test_289 | vision / 21:9 | 有（照片） | | | 有 | |
| test_140 | vision / 3:2 | 有（街景、分割图） | | 有 | 有 | |

汇总（n=23，Wilson 95% 区间）：

| 特征 | 数量 | 占比 | 区间 |
|---|---|---|---|
| 含照片、截图或医学图像 | 9 | 39% | 22%–59% |
| 照片或 3D 渲染（并集，含 `test_28`、`test_185`、`test_101`、`test_9`） | 13 | 57% | 37%–74% |
| 公式密集（约 5 个以上不同的数学标签） | 7 | 30% | 16%–51% |
| 文字密集（段落式文本框或大量小字） | 约 8 | 约 35% | 目测，边界模糊 |
| 至少含以上任一项（含 `test_114` 的位图散点） | 19 | 83% | 63%–93% |
| 只有框、箭头、图标 | 4（`test_191`、`test_188`、`test_203`、`test_284`） | 17% | 7%–37% |

- 类别间的差别是定性的（每类只看了 5–6 张）：vision_perception 看的 5 张全部含照片或医学图像；agent_reasoning 与 generative_learning 有一半以上是干净框图或曲线；science_applications 以 3D 分子、脑图和公式为主。
- 辅助指标：对全部 292 张图统计量化为 4096 色后占比 ≥0.05% 的色数。目测有照片的 9 张里 5 张 ≥80 色，目测无照片的 8 张里 1 张。按该阈值全集有 67 张（23%）。这个指标漏掉小面积的照片，只能当下界，不当估计。
- 对 PaperHarness 的含义：蓝本里的插图靠从生成蓝本裁剪、由工具放置（M5）；照片与 3D 渲染没有矢量等价物，只能作为位图素材处理；公式则由门槛里的规格公式排版。所以这 30 条里约 4 成会走"裁剪位图"路径，3 成会压力测试公式排版，评测结果需要按这两个标签拆开看，见 §5.1。

## 4. 与 PaperHarness 现状的对接事实（本次读代码）

- `paperharness new <input> --aspect … --no-ask --pack DIR`：输入可为 `.md` 或 `.txt` 的 idea（`paperharness/cli/main.py` 帮助文本、`paperharness/sources/inputs.py` 的 `IDEA_SUFFIXES`）。
- idea 读入后按 ATX 标题切段，`read_paper` 每次默认最多返回 20,000 字符（`paperharness/sources/paper.py`）。
- `--aspect` 必须和 `[image] aspects` 里某档相差不到 1%（`imagegen.py` 的 `ASPECT_TOLERANCE = 0.01`、`aspect_problem`），否则报错 "not one the image models draw"。本机配置包含 `3:2`、`16:9`、`21:9`，三档都可用；因此**不能把原图的真实比（如 2.26）直接传进去**。
- 评审设计已定于 `docs/design.md` §11：`google/gemini-3.1-pro-preview` 经 CommonStack，两两对比，交换左右位置，各跑 3 次，裁判不能和生成方同一家。§20 仍记着"CommonStack 的 key 2026-11-10 试过，Gemini 也返回 403"，评审接口未定。
- 现有技能 [run-devset](../.agents/skills/run-devset/SKILL.md) 写的成本是"一条致密图约 US$4、20–40 分钟，每篇跑 3 次"（2026-11，项目内记录，本次没有重测）。

## 5. 对 M8 回归的建议

### 5.1 抽样：按比例档分层、类别均衡，固定种子

- 过滤：只在方法节词数 500–8,000 的 281 条里抽（去掉 11 条极端值：6 条超长会让 idea 过大，5 条过短几乎没有内容，`test_96` 只有 54 词）。理由：官方分数里这些条目本来也是噪声，我们的 agent 读 26,000 词的 idea 也不是想测的东西。过滤规则要在报告里写明。
- 分层：先按比例档，因为比例档决定画布与蓝本形状，再在档内按类别比例分配（最大余数法）。30 条的分配为 21:9 共 17、16:9 共 9、3:2 共 4，3:2 档比人口比例（9%，约 2.8 条）多给 1 条，免得一档只有 2 至 3 条而没有统计意义。
- 结果（`devset/paperbanana/regression30.json`，含 `seed`、数据集提交号 `2ac62aa…`、过滤区间）：类别 agent 9 / vision 8 / generative 7 / science 6；方法节词数最小 902、中位 2,964.5、均值 2,882、最大 4,987。
- 30 条的 id：`test_3, 7, 21, 70, 71, 72, 85, 102, 107, 110, 129, 140, 143, 151, 160, 164, 181, 185, 186, 192, 196, 203, 217, 218, 227, 238, 244, 250, 290, 296`。其中 5 条与 §3.3 目测过的重合：`test_140`（照片，公式密集，文字密集）、`test_164`（文字密集）、`test_185`（3D 渲染）、`test_203`（干净）、`test_296`（公式密集，图标）。
- 建议补做：抽定之后把这 30 张原图逐张标注一次（有无照片或截图、有无 3D、公式数、文字密度），然后**按标签分层报告通过率与得分**，因为 §3.3 估计其中近 4 成含照片、近 3 成公式密集。不要为了让数字好看而剔除难例。
- 只用 test 划分，不碰 ref；ref 不作为我们的示例池，除非全部条件一致并声明（旧笔记 §1.1）。

### 5.2 把方法节和图注变成 idea Markdown

输入：官方协议里的生成端输入就是方法节加图注（旧笔记 §1.1、§1.3）。图注是官方输入，允许使用；这不算泄露。可做的处理只有：

1. 删除 `content` 里悬空的图片链接：`![](images/<64 位十六进制>.jpg)`，共 641 个，233 条含（每条中位 1，最多 24）。这些文件不随数据集分发，留着只会让 agent 去找不存在的图。
2. 其余文字原样保留，包括 LaTeX 公式、小节标题、图注里的 "Figure N:" 前缀；不做改写。
3. 文件结构：开头一个 `# Figure request` 小节，写明"画下面方法节的概览图，图注如下；画布按 `--aspect` 指定"，再放原样的图注；之后接方法节原文（它自己的第一行就是 `# 3 …` 之类的标题，按 ATX 标题切段时自然成为独立小节）。图注放在前面，是因为 agent 的 intent 阶段先读大纲。
4. 文件名用 `test_<N>.md`，放在 `devset/paperbanana/ideas/`；原图只放 `devset/paperbanana/gt/`，**不要复制进 pack**，也不要写进 idea。技能说明里的"agent 的读取被限制在 pack 内，不传 `--allow-bash`"仍然适用。

关于"图注泄露答案"：

- 在官方协议里所有系统都拿到图注，所以我们也给，才与协议一致。
- 泄露确实存在，而且比"图注"本身更广（本次实测）：138 条的方法节里原样含图注开头 60 个字符，260 条提到本图的图号，93 条的图注直接写出分块（(a)(b)）。因此图注会决定一部分版式，PaperHarness 的相对优势应在"同样拿到图注的基线"之间比较（§5.4）。
- 第三方的 [PaperBananaBench-Intent](https://huggingface.co/datasets/limhyeonseok/PaperBananaBench-Intent) 提供了"只给一句话意图"和"不给任何提示"两种较弱的输入。它是第三方、2026-11-13 新出、意图句没有人工检查，所以不建议放进主评测，最多作为次要实验。
- 长度：这 30 条的方法节在 902–4,987 词，按 Markdown 标题切段后每段远小于 20,000 字符，不会触发 `read_paper` 的截断。

### 5.3 比例映射

- **直接传 `rounded_ratio` 字符串**：`--aspect 21:9`、`--aspect 16:9`、`--aspect 3:2`。它们是 Gemini 与 `[image] aspects` 都有的档位，也是官方协议生成端用的比例（论文附录 C："we align the aspect ratio of the generated images with their human-drawn counterparts"，PaperBanana-Interact 附录 D 也写"用每个样本指定的宽高比"）。
- 不能传原图的真实比：会被 1% 容差拒绝（§4）。也没有必要：官方协议本来就是用档位出图。
- 要在报告里承认的差别：21:9 档的原图平均比是 2.26，标称 2.33；3:2 档里有 8 条原图比低至 1.37。成对比较的评审同时看到两张比例不完全一样的图，这是官方协议同样存在的情况。
- 栅格化：评审只吃位图（官方以 `image/jpeg` 传入）。把我们的 SVG 或 PDF 渲染成与原图同量级的尺寸，**长边取 1,900 像素**（原图真实宽中位 1,902）；比例按交付图本身；用 JPEG 编码。记录并固定这个尺寸，因为旧笔记 §1.6 第 5 条指出分辨率是官方协议里未受控的变量。不要使用 `width`、`height` 列的数值（§3.2）。

### 5.4 每条跑几次、怎么打分

**运行次数与成本**

- 技能里"每篇跑 3 次"对 30 条意味着 90 次运行；按技能里记的 US$4 与 20–40 分钟估算，约 US$360、串行 30 至 60 小时（用该技能的数字，未重测）。
- 建议：30 条各跑 1 次，再在 10 条（取 `regression30.json` 里每个比例档至少 1 条、类别均衡的子集）上各补 2 次，共 50 次运行，约 US$200。用补跑的 10 条估计运行间方差，再决定要不要把其余 20 条补到 3 次。理由：30 条的均值标准误本来就有 7–8 分（单条得分取 0、50、100，标准差约 40–45，除以 √30），先测方差比盲目加次数更值。

**评分一：硬门槛通过率**（与评审无关）

- 汇报 k/30 加 Wilson 95% 区间（例如 27/30 为 90%，区间 74%–97%；24/30 为 80%，63%–90%）；按硬门槛类别列失败原因，按 §5.1 的标签拆分；与代理的 `finish` 状态分开写（CLAUDE.md 原则）。
- 同时记录：选了哪个蓝本候选、门槛拒绝次数、蓝本与最终图的差距、耗时与花费（技能已列）。

**评分二：与原图的盲两两对比**

- 样本：每条运行的最终图 对 原图。
- 提示词：用官方四维度提示词（Faithfulness、Conciseness、Readability、Aesthetics，旧笔记 §1.3）。官方提示词里原图被标为 "Human"、生成图标为 "Model"，且固定 Human 在前，所以有标签偏差与位置偏差。做两个版本，分开报告：
  1. **官方兼容版**：原提示词原样、Human 在前，得到与官方格式一致的 100/0/50 Overall，仅用于"格式并列"。
  2. **盲版**（主结果）：同样四维度的判据，但两张图只叫 "Diagram A/B"，不透露哪张是人画的；每对**交换左右位置各一次**；位置交换后结论不一致的，记为 50，并单独报告"不一致率"，它本身就是评审可靠性的指标。
- 重复：温度 1，所以同一对重复 3 次（设计 §11 已定"交换位置、跑 3 次"）。每条运行 4 维度 × 2 位置 × 3 次 = 24 次调用，30 条 720 次；单次输入是方法节约 4,000 词（Faithfulness 与 Conciseness 两维看方法节，另两维只看图注，旧笔记 §1.3）加两张图。成本数量级见旧笔记 §3，本次未重算。
- 汇总：按官方的两层规则（主维度 Faithfulness 与 Readability，必要时看次维度），映射 100/0/50/50，对 30 条求均值；另给胜、平、负的比例。置信区间用按条目重抽样的自助法。
- 同时报告：硬门槛通过的子集上的得分，因为官方基线本来就没有"门槛"；以及按 §5.1 标签拆分的得分。

**评审用哪个**

- **主评审：`gemini-3.1-pro-preview`**，温度 1，最大输出 50,000 token，与 Crafter、PaperBanana-Interact 一致，这是目前文献里事实上的官方设置（§2.3），也是设计 §11 已选的。
- **风险与对策**：
  1. 旧名字会静默改指新模型（2026-03-09 的先例，旧笔记 §1.3）。每次评审都把返回里的实际模型名、日期写进 `evaluations/<study>/` 的每条判决里；所有条件在同一时间窗内一次评完，不要隔几周补评。
  2. 接口未定（设计 §20：Gemini 经 CommonStack 返回 403）。M8 开始前先用一张图和一对图试通；若不通，退到别家评审，并把"评审换了"写进报告首行，所有分数作废重评，不混用。
  3. 同家偏差：蓝本由 Nano Banana 画，再用 Gemini 评审，存在自家偏好的可能（推断，未测）；设计 §11 要求评审不与生成方同家。因此加一个**别家的评审**（Claude 或 GPT 系列，通过 CommonStack）对同一批对子再评一遍，报告两者的一致率（对子级 Cohen κ 与分数差）。Interact 只验证过 Claude-Opus-4.8 与 Gemini-3.1-Pro 在"需求满足度"上 κ=0.663，不是质量分，所以这个一致率必须自己测。
- 评审不是真值：官方论文报告 Gemini-3-Pro 评审与人工共识的 Kendall τ 只有 0.41–0.57（作者报告，旧笔记 §1.3）。因此除了模型评审，还建议你本人盲看最多 10 对作最终复核，作为 sanity check，而不是替代。

**怎么放在官方数字旁边而不声称可比**

1. 报告里单列一张表，列：系统、评审（模型 ID 与日期）、样本数与抽样规则、输入、分数。官方行写"作者报告，评审为 Gemini-3-Pro / gemini-3.1-pro-preview，292 条，未复现"；我们行写"本次 30 条，评审 X"。表头旁写一行："评审、样本集与输入都不同，数字不可比，仅作量级参考。"
2. **加一个同评审的基线**：在同一 30 条、同一图注与方法节、同一比例档上，用与蓝本相同的生图模型直接出图（官方的 vanilla 基线：方法节加图注，一步出图），用同一评审、同一流程评一遍。这样我们报告的是"PaperHarness 减 vanilla 的差值"，与文献里的差值对照：PaperBanana 对 vanilla NB Pro，原论文 +17.0（60.2−43.2），Crafter 论文的评审下 +13.5（35.96−22.43），Interact 下 +27.9（50.3−22.4）。（差值由我从作者报告的数字相减得出。）差值比绝对值稳，但同样不保证可比；它也只在 30 条上，标准误约 8 分。
3. 不要报告"超过人类 X 分"的说法：官方数字里 50 表示与人工图持平，但评审、提示词标签与 SVG 栅格化都与官方不同。
4. 报告里要附：运行配置（`[image]` 表、模型、浏览器版本，去掉密钥）、抽样种子与数据集提交号、栅格化尺寸、judge 的原始输出路径。

## 6. 未能核实项

- `huggingface.co` 与 `datasets-server.huggingface.co` 本机不可达，所以 HF 的 rows、first-rows、parquet 接口没有调用过；数据集元数据、提交、文件与 parquet 都来自镜像 `hf-mirror.com`（提交号与大小一致，但镜像不是原站）。
- `ai.google.dev`、`arxiv.org/html` 偶发超时，Google 文档站无法直连：Gemini 的弃用页与更新日志没有重新核对，§1.2、§2.4 的模型状态只来自搜索结果摘要。`gemini-3.1-pro-preview` 现在是否仍可用、Gemini 4 的 Pro 档模型 ID，都未能核实。
- CommonStack 或中转站上能否调用 `google/gemini-3.1-pro-preview`：设计 §20 记着 2026-11-10 返回 403，我没有测。
- §2.3 里 PaperBanana 在 Interact 与 Crafter 之间相差 14 分的原因，两篇都没写，未能核实。
- DiagramBank 的评审"Qwen3.8"是论文原文写法，我没有核对它是什么模型。
- 论文 §4.1 的 ref 为 292 与 HF 的 298 之间的 6 条差别，原因仍未能核实（旧笔记 §1.2）。
- §3.3 是目测，n=23，没有第二位标注者；§5.1 要求的 30 条逐张标注尚未做。
- 官方评测入口"不传 `model_name`"导致 Error 的判断仍是读码推断，没有运行。
- 未做：没有按 §5.4 的流程实际调用任何评审，所以评审间一致率、位置交换不一致率、30 条上的真实得分都没有数据。

## 7. 来源清单

- [PaperBanana, arXiv 2601.23265 v2](https://arxiv.org/abs/2601.23265v2)；[旧笔记 benchmarks_protocols.md](benchmarks_protocols.md)
- [dwzhu-pku/PaperBanana @ 9ceea03](https://github.com/dwzhu-pku/PaperBanana/tree/9ceea03)，[compare dafc2d4…9ceea03](https://github.com/dwzhu-pku/PaperBanana/compare/dafc2d4...9ceea03)，[`eval_toolkits.py`](https://github.com/dwzhu-pku/PaperBanana/blob/9ceea03/utils/eval_toolkits.py)，[`paperviz_processor.py`](https://github.com/dwzhu-pku/PaperBanana/blob/9ceea03/utils/paperviz_processor.py)，[`model_config.template.yaml`](https://github.com/dwzhu-pku/PaperBanana/blob/9ceea03/configs/model_config.template.yaml)
- [dwzhu/PaperBananaBench @ 2ac62aa](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/README.md)；[diagram test parquet](https://huggingface.co/datasets/dwzhu/PaperBananaBench/blob/2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09/data/diagram/test-00000-of-00001.parquet)（实际经镜像下载）
- [PaperBanana-Interact, arXiv 2608.30241 v1](https://arxiv.org/html/2608.30241v1)；[Crafter, arXiv 2605.30611 v1](https://arxiv.org/html/2605.30611v1)；[DiagramBank, arXiv 2604.20857 v3](https://arxiv.org/html/2604.20857v3)
- [xqwu/MTPaperBananaBench](https://huggingface.co/datasets/xqwu/MTPaperBananaBench)；[limhyeonseok/PaperBananaBench-Intent](https://huggingface.co/datasets/limhyeonseok/PaperBananaBench-Intent)
- 模型状态（搜索摘要，未直连）：[Gemini deprecations](https://ai.google.dev/gemini-api/docs/deprecations)、[Gemini Nano Banana 2.1](https://ai.google.dev/gemini-api/docs/models/gemini-nano-banana-2.1)、[Gemini API changelog](https://ai.google.dev/gemini-api/docs/changelog)
- 本仓库：`docs/design.md` §11、§17、§20；`paperharness/cli/main.py`；`paperharness/imagegen.py`；`paperharness/sources/paper.py`；`.agents/skills/run-devset/SKILL.md`
