# 路线图

按对第一阶段实验的价值排序。

1. **真实会话打通**：先用 `claude_code`、`codex`、`dsh` 各跑一次完整的生成会话和编辑会话，确认 MCP 图片结果、轮次统计、费用记录等在真实 SDK 下行为正确。`dsh` 已用假模型在真实运行时里离线验证过。
2. **通用 ACP planner**：一个 adapter 覆盖所有支持 Agent Client Protocol 的 agent（如 Gemini CLI），在 `session/new` 里传入 MCP server。
3. **汇总脚本**：`paperharness report runs/<study>`，把多个 `result.json` 汇总成条件 × 指标表。
4. **论文原图抽取**：从 PDF 中抽取图和表格，放进 `assets/`，供海报复用。可选工具有 PyMuPDF、MinerU、Docling，需要先评估。
5. **自动渲染挂钩**：Claude Code 的 `PostToolUse` hook 可以在每次 `Write`/`Edit` 后自动渲染并附加反馈。这可以作为新的 profile 维度，与"agent 主动调用 render"对比。
6. **VLM 批评工具**：作为可选工具，对 revision 渲染图做成对比较或二值 rubric 评审。始终与确定性检查分开记录，不进入 verdict。
7. **更多任务**：数据图（Python 绘图脚本输出 SVG）、slides（HTML 或 PPTX）。
8. **海报的共享语义层**：从配图 scene 中抽取实体和关系，用于海报的一致性检查，例如术语一致、图文对应。
9. **memory 实验**：记录"失败症状 → 修复操作 → 结果"，经复验后发布，作为独立的实验条件。
10. **Dashboard**：查看 revision 时间线、渲染图和叠加图、diff，以及发送编辑指令。
