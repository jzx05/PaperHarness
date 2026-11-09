# 路线图

按 [design.md](design.md) 中的设计决策排出的实施顺序。真实的 agent 会话暂时不跑，各项先用 scripted planner 和离线测试验证。

1. **海报任务合并 Reel 的机制**（`fill` 档和填充测量已经完成）：
   - 组合式版式、海报语义操作、交付门禁；
   - 把 Reel 的 `SKILL.md` 拆成三部分：门禁行为、任务指南、初始经验条目。
2. **接入素材包**：配图和海报两条线都读 paper2assets 的产物，每篇论文只抽取一次，冻结后共用。方法图还要能直接接收"方法那一节 + 图注 + 宽高比"，这是 PaperBanana-Bench 给的输入。
3. **`generate_asset`**：先把接口定下来，用桩实现跑测试；用哪个生图模型待定。
4. **dsh 默认模型**：没有指定模型时改用 `deepseek-flash`。
5. **汇总脚本**：`paperharness report runs/<study>`，把多个 `result.json` 汇总成"条件 × 指标"表。要兼容删除编辑模式之前的旧字段：`mode`、`rounds`、`metrics`、`session_baseline`。
6. **经验层**：在现有的读写权限框架上补三层经验（全局、任务族、单任务）和发布流程；探索时可写，评测时只读；Reel 的经验性规则作为初始条目。
7. **通用 ACP planner**：用一个 adapter 覆盖所有支持 Agent Client Protocol 的 agent（如 Gemini CLI），在 `session/new` 里传入 MCP server。
8. **以后再做**：
   - **真实会话**：`claude_code`、`codex`、`dsh` 各跑一次配图和海报，并原样跑一遍 Reel 作对照。目前暂缓；`dsh` 已用假模型在真实运行时里离线验证过；
   - **自动渲染挂钩**：用 Claude Code 的 `PostToolUse` hook，在每次写文件后自动渲染，作为一个新的 profile 维度；
   - **VLM 评审工具**：对渲染图做成对比较或按评分表打分，结果与确定性检查分开记录，不计入 verdict；
   - **更多任务**：数据图、slides；
   - **Dashboard**：查看 revision 时间线、渲染图、叠加图和 diff。
