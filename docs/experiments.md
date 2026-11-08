# 第一阶段实验协议

目标：先验证"直接代码绘图"的效果与局限，再确定 harness 真正需要承担哪些职责，以及哪些设计能带来可测量的改善。基准数据集、对比基线和文献依据，以项目外的文献综述为准。本文只描述如何用 PaperHarness 组织实验，以及 harness 记录了什么。

## 研究问题与条件

| 问题 | 自变量 | 固定 |
| --- | --- | --- |
| 视觉反馈有多大作用 | `code` → `render` | 模型、effort、预算、轮数、任务 |
| 结构化观测和检查是否带来额外改善 | `render` → `inspect` | 同上 |
| 增加语义操作有什么影响 | `inspect` → `ops`（编辑任务） | 同上 |
| 结构化操作能否替代自由改代码 | `ops` ↔ `ops_only`（编辑任务） | 同上 |
| 底座差异 | `claude_code` ↔ `codex` | profile、任务、预算 |
| 同预算重复采样能否替代 harness | `code` 跑 N 次，按 verdict 选最好的 ↔ `inspect` 跑 1 次 | 总 token 或总费用 |

任务：
- 配图生成：论文 → 方法图；
- 配图编辑：已有图 + 指令，用 `--edit-target` 标注预期改动的对象；
- 多轮编辑：交互模式或多次 `run`；
- 论文转海报：可以复用配图 workspace。

## harness 自动记录的指标

| 指标 | 位置 |
| --- | --- |
| verdict 是否通过；error 和 warning 数；各检查的 finding | `result.json: verdict` |
| agent 自报的结果（只用于对照） | `result.json: agent_finish` |
| 每轮的 verdict 和编辑 diff | `result.json: rounds` |
| 编辑的改动对象、计划外改动、无关元素保持率 | `result.json: metrics.session_edit`、`rounds[].edit` |
| revision 数、各工具调用次数 | `result.json: revisions`、`tool_calls`、`trace.jsonl` |
| token、费用、轮数、用时 | `result.json: planner_stats`、`elapsed_s` |

## 需要另外收集的

- 内容忠实度：图中实体和关系与论文是否一致，有无编造。
- 视觉质量：用成对比较比绝对打分更稳。评审对象是 revision 里的 `render.png`。
- 可编辑性：在真实编辑器里完成指定修改所需的操作次数和时间。

这些结果放在运行目录之外（例如 `evaluations/<study>/`），引用 `run_tag` 和 revision 编号。

## 操作要点

- 显式使用 `--renderer playwright`。没有浏览器时 `auto` 会退回近似几何，不同机器的 verdict 就不可比；`result.json` 的 `verdict.geometry` 记录了实际的几何来源。
- 每个条件、每次重复都用全新的 workspace，从相同的模板和论文创建。
- 用 `--run-dir` 统一命名，例如 `runs/<study>/<task>/<paper>/<planner>-<profile>-<seed>`。
- 交互和多轮实验保存每轮指令，便于复现。
- 汇总脚本尚未提供（见路线图）；`result.json` 是稳定的汇总入口。
