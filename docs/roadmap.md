# 路线图

按 [design.md](design.md) 中的设计决策排出的实施顺序。

1. **浏览器 primitive**：在现有的 Playwright 渲染器上增加两个能力。
   - `measure`：测量 DOM 几何、溢出情况、填充比和差多少像素；
   - `print_pdf`：按固定画布尺寸打印。

   SVG 改在浏览器里渲染，去掉 CairoSVG 渲染器。
2. **海报任务合并 Reel 的机制**：
   - 组合式版式、`fill` 档、海报语义操作、交付门禁；
   - 把 Reel 的 `SKILL.md` 拆成三部分：门禁行为、任务指南、初始经验条目。
3. **接入素材包**：配图和海报两条线都读 paper2assets 的产物，每篇论文只抽取一次，冻结后共用。
4. **`generate_asset`**：先把接口定下来，用桩实现跑测试；用哪个生图模型待定。
5. **真实会话打通**：
   - 把 `dsh` 的默认模型改为 `deepseek-flash`；
   - `claude_code`、`codex`、`dsh` 各跑一次配图和海报；
   - 原样跑一遍 Reel 作对照。

   `dsh` 已用假模型在真实运行时里离线验证过。
6. **汇总脚本**：`paperharness report runs/<study>`，把多个 `result.json` 汇总成"条件 × 指标"表。要兼容删除编辑模式之前的旧字段：`mode`、`rounds`、`metrics`、`session_baseline`。
7. **经验层**：分全局、任务族、单任务三层；探索时可写，评测时只读；Reel 的经验性规则作为初始条目。
8. **通用 ACP planner**：用一个 adapter 覆盖所有支持 Agent Client Protocol 的 agent（如 Gemini CLI），在 `session/new` 里传入 MCP server。
9. **以后再做**：
   - **自动渲染挂钩**：用 Claude Code 的 `PostToolUse` hook，在每次写文件后自动渲染，作为一个新的 profile 维度；
   - **VLM 评审工具**：对渲染图做成对比较或按评分表打分，结果与确定性检查分开记录，不计入 verdict；
   - **更多任务**：数据图、slides；
   - **Dashboard**：查看 revision 时间线、渲染图、叠加图和 diff。
