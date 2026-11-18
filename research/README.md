# research

> **2026-11-10 起项目定位已调整**：从面向论文发表的研究平台，改为个人使用的方法图生成工具，见 [docs/design.md](../docs/design.md)。这些笔记写于调整之前，围绕新颖性、消融实验和海报展开，现在只作背景参考。其中仍在用的结论，比如相关系统的做法、PaperBanana-Bench 的数据格式和评分问题，已经吸收进设计文档。

PaperHarness 的调研笔记快照，2026-11-09 从作者本地的调研目录拷贝而来，原件仍在本地维护。笔记中出现的 `/home/erejin/research/` 指原件位置，对应文件都在本目录下。

这些是当时的调研记录，不随代码更新：

- 与 [docs/design.md](../docs/design.md) 冲突时，以设计文档为准。
- 笔记中与连续编辑、消融阶梯相关的内容已作废，见设计文档 §19。
- 性能数字均为各论文作者报告，未复现。日期以各文件开头的记录为准。

| 文件 | 内容 |
|---|---|
| `scientific_visual_harness_related_work.md` | 相关工作综述与第一阶段实验建议，汇总了下面 4 份分稿 |
| `visual_harness_parts/01_code_figure_generation.md` | 分稿：用代码画科研配图 |
| `visual_harness_parts/02_poster_slides.md` | 分稿：论文转海报和幻灯片 |
| `visual_harness_parts/03_harness_aci_feedback.md` | 分稿：agent harness、agent 与工具的接口、渲染反馈 |
| `visual_harness_parts/04_representation_editing.md` | 分稿：图的表示与编辑 |
| `neighbors_capability_matrix.md` | 近邻系统核查：Crafter、LiveFigure、ResearchStudio-Reel 等的能力矩阵和评测方式 |
| `ref_layouts_2026-11.md` | PaperBanana 298 张参考图的版式与风格统计；蓝本的四种版式方向由此选出 |
| `reel_architecture.md` | ResearchStudio-Reel 的实现方式 |
| `benchmarks_protocols.md` | PaperBanana-Bench 与 Paper2Poster 的输入格式和官方评测流程 |
| `harness_vla_memory_notes.md` | Harness VLA 和 RPent 的记忆机制核查 |
| `figure_harness_research_proposal.md` | 借鉴 Harness VLA 做科研图与海报的选题建议 |
| `academic_visual_generation_may_june_2026.md` | 2026 年 5–6 月学术配图与论文转海报的检索记录 |

以下内容没有拷贝：

- 连续编辑方向的三份核查（该方向已暂停）；
- 原始检索数据（arXiv 接口返回的 JSON）。
