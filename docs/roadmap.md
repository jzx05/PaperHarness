# 路线图

v1 在 `v1` 分支上开发。每个里程碑结束时演示（M2 起在 dashboard 里），测试全部通过，经确认后提交一次；推送前也先确认。各项设计见 [design.md](design.md)。

| 里程碑 | 内容 | 结束时的演示 | 状态 |
|---|---|---|---|
| M0 打地基 | 清理旧结构，切换到 Windows 和 Edge，修好认证 | 单元测试在 Windows 上全部通过；离线演示用 Edge 渲染出图 | 完成 |
| M1 核心闭环 | 任务书 → 冻结规格 → 画 SVG（三条强制规则）→ 硬门槛 → 导出 → 素材包 | 用命令行把三篇入门论文各跑一遍 | 未开始 |
| M2 Dashboard MVP | New Task（先只支持 idea）、Live Run、Results（导出）、History | 在 dashboard 里发起任务，实时看着它跑完 | 未开始 |
| M3 输入 | arXiv 编号、LaTeX、PDF 都整理成任务书；示例图片取自论文 | 输入 arXiv 编号直接出图 | 未开始 |
| M4 风格 | 参考图和风格分析、喜好库、内置风格库和画廊、图标库、视觉评审 | 同一篇论文换两种风格出图 | 未开始 |
| M5 生图 | gpt-image-2 生成素材、透明背景、OCR 检查、出处记录、费用上限 | 生成图标和示意图，放进方法图 | 未开始 |
| M6 修订和变体 | 修订运行加保持性检查；并行变体并排比较 | 写一条意见修改一轮；3 个变体并排挑选 | 未开始 |
| M7 PPTX | 导出 PPTX，用 PowerPoint 渲染后比对验证 | 在 PowerPoint 里直接改导出的图 | 未开始 |
| M8 评测和验收 | 开发集按验收标准评测；PaperBanana-Bench 回归 | 验收报告 | 未开始 |
| M9 整图草稿 | 先生成整图草稿，再用代码重建成可编辑的 SVG | 同一篇论文，对比有草稿和没草稿两种出图 | 未开始 |

## M0 打地基（完成）

- **环境**：
  - 要求 Python 3.12 及以上（本机用 3.13），用 uv 管理环境。PyMuPDF 在 Windows 上要求 Python 3.11 以上。
  - 处理中文路径和编码：所有文件读写都显式指定 UTF-8；命令行输出也固定用 UTF-8，经过管道时中文路径不再乱码。
  - 加 `.gitattributes`，把换行符统一成 LF，避免 Windows 上的 Git 自动转成 CRLF。
  - CI 只跑 Windows，Python 3.12 和 3.13 各跑一遍。
- **删除和挪动**：
  - 删掉消融档位（`code`、`render`、`inspect`、`fill`、`ops`），以及会话期间对 agent 隐藏检查结果的机制。每次运行都提供全部工具和完整观测。
  - 删掉没有用上的记忆模块（`paperharness/memory/` 和 `run` 的 `--memory-*` 参数）；不做自动记忆，见 design §19。
  - 把 Reel 原版从 `skills/` 挪到 `reference/reel/`；poster 任务冻结。
- **浏览器**：按 Edge → Chrome → Playwright 固定版本 Chromium 的顺序找，也可以用 `PAPERHARNESS_BROWSER` 指定；每个版本和运行结果都记下浏览器名称和版本号。
- **认证**：`claude_code` 后端从 `~/.claude/settings.json` 读取连接中转站所需的变量，通过 SDK 的 `env` 参数传入；很长的 system prompt 改用文件传入。
- **修正的缺陷**：
  - 论文章节号：以前每次打开工作区都会把 `paper.md` 重新解析一遍，章节号整体错一位。现在章节只在附上论文时抽取一次，存进 `paper/sections.json`，之后直接读取；`paper.md` 只给 agent 阅读，不再回读。
  - Codex 后端：SDK 没装或推理强度写错时，会话启动前就失败了，`result.json` 却不显示错误。现在这类错误会写进运行记录。
  - 解析错误和渲染错误：以前按报错文字里有没有 "parse" 来区分，现在按源码能否解析来区分。
  - 命令行：`--task` 写错时只打印一行用法错误，不再输出整段 traceback。
  - 提示词：`render` 实际只返回各类对象的数量，提示词以前说它返回对象 ID 和位置框，现已改正，并指向 `inspect_objects`。
- **代码注释**：重要代码补上英文注释（协议、并发、坐标和单位、阈值、Windows 特有的处理）。只改注释的那一轮，用脚本核对过去掉注释后的语法树没有变化。
- **README 和开发者指南**：随代码改动保持同步。
- **演示结果**：单元测试和浏览器端到端测试在 Windows 上全部通过，工作区路径含中文和空格也能跑通。离线演示用 Edge 157 渲染：第一版有 4 个 error，第二版全部改好，verdict 通过。
- **真实模型验证**：在终端里清掉所有中转站变量后，用 `claude_code` 在示例论文上跑了一次完整会话。harness 从 `settings.json` 转交了 7 个变量（日志只记变量名），agent 渲染 2 次后结束，verdict 通过（0 error、0 warning、几何精确），用时约 2 分钟，SDK 估算花费 0.5 美元。图的主要不足是上下留白过多，画布只用了一半；现有检查发现不了，留给 M1 硬门槛的版面检查。

## M1 核心闭环

- **输入**：先只支持 idea（Markdown）。入门论文的方法节贴进去当 idea 用。
- **规格**：agent 写出 `figure_spec.json`，harness 记下哈希后冻结；用户也可以直接给出规格；提供"只生成规格"模式。
- **三条强制规则**（Claude Code hooks）：
  - 每改一次 `figure.svg` 就自动采集；
  - 门槛没过不许结束；
  - 规格和版本记录只读。
- **硬门槛**：6 类检查（design §8），替代现在的 `verdict()`；去掉"拒绝两次就放行"。
- **导出和存储**：
  - 导出 PDF（矢量、单页、尺寸等于画布）和 PNG；
  - 按 architecture.md 的布局建素材包；
  - 写最终报告 `report.md`；
  - 生图和运行时长的上限。
- **开发集**：写一个下载脚本，把论文源码下到 `~/PaperHarness/devset/`。

## M2 Dashboard MVP

- 照搬 RPent 的技术方案：FastAPI、SSE、原生 JS。运行 `paperharness dashboard` 自动用 Edge 打开。
- **New Task**：idea 输入、意图选择题、"只生成规格"开关。
- **Live Run**：
  - agent 的推理和工具调用；
  - 当前渲染图，可叠加对象 ID；
  - 门槛清单实时更新；
  - 版本时间线和逐对象对比；
  - 停止按钮。
- **Results**：最终报告、导出、复制到论文工程。
- **History**：所有素材包的列表。

## M3 输入

- **arXiv 编号**：下载源码和 PDF，按 LaTeX 处理。
- **LaTeX**：pylatexenc 解析，展开 `\input`；作者和单位按规则抽取；遇到 EPS 退回从 PDF 裁图。
- **PDF**：PyMuPDF 抽章节，识别图片区域，匹配图注，高 DPI 裁图。
- **示例图片**：取自论文本身。
- **评测和开发集运行**：对 agent 隐藏目标方法图。

## M4 风格

- **本次参考图**：dashboard 里拖入，或者填"arXiv 编号 + 图号"；agent 写 `style_analysis.md`。
- **喜好库**：Preferences 页面、一键收藏，每次运行自动带上。
- **内置风格库**：用 PaperBanana-Bench 参考集打标签、聚类，定出 8–12 种风格，附 SVG 预设和提示词片段；做成 Style Gallery 页面；每次运行检索 3–5 张参考图。
- **图标和评审**：
  - 开源矢量图标库，可按配色重新上色；
  - 视觉评审子 agent，最多 3 轮，只提意见。

## M5 生图

- 经 CommonStack 调用 gpt-image-2。key 运行时从 Codex 的配置里读，不写进日志。
- 透明背景：先用 gpt-image-2 自带的透明输出，不支持就用 rembg 抠图。
- 门槛检查：用 RapidOCR 确认生成素材里没有文字；每个素材都要有出处记录。
- 生图费用上限，到了就截停。

## M6 修订和变体

- **修订**：写修改意见，可以同时改规格，然后从最新版本接着改。意见里没提到的对象做保持性检查；可以退回任意一版。
- **变体**：并行生成 1–3 个，在 dashboard 里并排比较；选中的那张成为交付图，也可以一键加入喜好库。

## M7 PPTX

- 用 python-pptx 导出：节点转成形状，边转成连接线，文字转成文本框，图片原样嵌入。
- **验证**：
  - 先检查结构是否对应；
  - 再用 PowerPoint 把 PPTX 渲染成图片，和 SVG 的渲染图逐像素比对，差异超过阈值记 warning。

## M8 评测和验收

- **开发集**：三篇入门论文各跑 3 次，按 design §2 的标准验收。
- **回归**：从 PaperBanana-Bench 测试集抽约 30 条；裁判用 Gemini 3.1 Pro，交换左右位置、跑 3 次。
- 评测结果写到 `~/PaperHarness/evaluations/`。

## M9 整图草稿

gpt-image-2 先生成一张整图草稿，只当版式和配色参考；agent 再按冻结的规格，用代码重建成可编辑的 SVG，插画部分单独生成。

## 以后再说

- 恢复 paper2poster，直接读素材包。
- 方法图以外的素材：teaser 图、图标集。
- 根据你的历史选择自动学习偏好。
- 运行中途给 agent 发消息纠偏。
- 用 MinerU 处理版面特别难的 PDF。
- Codex 插件入口。
