# 从 Harness VLA 到可编辑科研图与海报：代码调研及选题建议

调研日期：2026-11-08。

## 结论与边界

工程上可行，且 Harness VLA 的公开实现已证明一种接入方式：使用现成 coding-agent runtime，通过 SDK/MCP 连接领域工具、状态观察与外部记忆。但“Codex/Claude Code + skills + 论文图/poster”本身不足以支撑明确的新颖性。建议主要研究问题收敛为：固定基础模型与绘图工具集合，能否从经过验证的执行经验中学习调用条件和修复策略，从而降低未见论文、布局和编辑请求的失败率及修改成本？

本笔记是代码与论文的静态调研，未安装仿真器、调用付费模型或复现 benchmark。迁移架构和实验方案是建议，不是现有实现或已验证结果。

## 直接阅读的主来源

- [Harness VLA 论文 v5](https://arxiv.org/html/2607.08448v5)
- [RPent 仓库](https://github.com/RLinf/RPent)，本地 checkout：`/home/erejin/research/RPent`
- 阅读代码固定到 `c41c0e6c3dc44e3347070ac1361bc2c288901873`。当前 main 含论文之后的工程演进，不等同于论文最初实验版本；仓库另列 `reproduce/libero`、`reproduce/robotwin` 历史分支。

### SDK 与执行闭环

- [Codex adapter](https://github.com/RLinf/RPent/blob/c41c0e6c3dc44e3347070ac1361bc2c288901873/rpent/planner/codex.py)：`solve()` 启动 `HttpMcpServer(toolkit)`；`_run_session()` 创建 `openai_codex.Codex`、thread 和 turn。这是仓库当前实现事实，不代表对所有 SDK 版本作兼容承诺。
- [Claude adapter](https://github.com/RLinf/RPent/blob/c41c0e6c3dc44e3347070ac1361bc2c288901873/rpent/planner/claude_code.py)：`ClaudeAgentOptions` 配置原生工具及 MCP server，`_build_rpent_server()` 将统一工具注册表映射为 `create_sdk_mcp_server`。当前代码 `setting_sources=[]`，明确忽略用户/项目 Claude 配置。
- [Toolkit](https://github.com/RLinf/RPent/blob/c41c0e6c3dc44e3347070ac1361bc2c288901873/rpent/tools/toolkit.py)：验证工具参数、调度执行、捕获异常；改变环境的工具执行后调用 `get_env_state()`，返回结构化结果与图像并记录步骤。`solved()` 的约定以环境判定为准，不能只信 agent 自报成功。
- [LIBERO toolkit](https://github.com/RLinf/RPent/blob/c41c0e6c3dc44e3347070ac1361bc2c288901873/robots/libero/toolkit.py)：按模式注册工具，仅探索模式注册 reset，并对 finish 等边界增加检查。论文的抽象 `vla_act` 与当前不同环境具体工具名不应混为一谈。

### 论文的机制

冻结 VLA 负责局部接触操作，确定性原语负责运输、定位、调整和释放，planner 决定组合、调用时机和失败后的重新准备。论文强调固定原语集合，经验学习体现为组合方式与工具适用条件，而非不断增加技能数量。

论文 task-specific memory 保存参数化成功轨迹，global memory 保存跨任务成功规律与失败模型。先在参考实例探索，再在未见 seed/扰动下重绑定参数并评测。记忆的本质是外部经验文件，不是更新 VLA 权重。当前代码中的记忆结构及验证局限见配套 `harness_vla_memory_notes.md`。

仓库 `.agents/skills` 中的 review-pr、add-robot 等是开发此仓库的助手技能，不能当成论文机器人操控机制。

## 到科研图方向的对应关系

| Harness VLA | 建议的科研图系统 |
|---|---|
| 环境图像、深度、机器人状态 | 渲染截图、可编辑对象树、布局测量、论文依据 |
| 冻结 VLA 局部调用 | 冻结生图模型生成局部视觉素材、必要时受限重绘 |
| 确定性运动原语 | 添加文本/节点、连接、对齐、排版、调整样式、图表渲染、导出 |
| planner 重新准备后重试 | 修改区域、尺寸、留白、参考素材和约束后局部重试 |
| 成功轨迹与失败记忆 | 条件化绘图配方、错误诊断、已验证局部修复记录 |
| 环境完成条件 | 自动几何/结构检查 + 独立语义评估 + 人类可用性评价 |

可编辑性必须先定义。建议文本、箭头、框、分组、图表和版式可独立编辑；复杂生成图像作为可替换素材管理。将整张 PNG 嵌入 SVG/PPTX 不构成对象级可编辑，也不应声称任意位图内部都可语义编辑。

## 建议架构

1. **Planner adapter**：复用现成 coding agent 的会话、工具调用、文件与上下文能力。
2. **领域 runtime/harness**：管理当前对象图、图像资产、预算、版本、诊断、编辑事务及局部重试。
3. **固定工具集合**：解析论文、读取证据、创建/修改对象、局部生成素材、布局、渲染、测量、导出。先使用一个 renderer。
4. **Skills**：讲明任务步骤和设计经验，作为行为指导；可执行检查放在 runtime，不依赖 agent 自觉遵守。
5. **Memory**：保存“适用条件→失败症状→修复操作→观测结果→适用范围”，成功和失败证据一起存；通过开发集复验后再发布给评测。
6. **共享表示**：节点、边、分组、文本、资产引用、论文依据和稳定 ID。论文方法图与 poster 使用同一份信息/资产来源，但采用独立的布局与信息压缩策略。

示例：将方法图从横向改为纵向，新增一条反馈边，并把同一方法图放入 A0 poster。系统应保留节点语义和文字、修改连线和布局，再检查新边及其他模块是否受影响。测试目标是经过连续编辑后仍保持正确、可编辑及跨产物一致。

## 与已存在工作的重叠

- [Crafter](https://arxiv.org/abs/2605.30611)：明确是多智能体科研图 harness，覆盖论文图/poster/信息图及多种输入条件，配套可编辑 SVG 转换。不能把“生图 harness”当空白。
- [LiveFigure](https://arxiv.org/abs/2605.23527)、[AutoFigure-Edit](https://arxiv.org/abs/2603.06674)：分别覆盖可编辑 PowerPoint 绘图与可编辑 SVG 科研图。可编辑本身已有先例。
- [ResearchStudio-Reel](https://arxiv.org/html/2607.04438)：明确以 Claude Code/Codex 的五个 skills 构建论文到可编辑 poster/video/blog，且共享资产和 release checks。与“已有 agent + 领域 skills + 多产物”高度重叠。
- [PosterVisor](https://arxiv.org/html/2609.17326)：论文依据、语义/几何约束、限定修复、受影响约束复查均已有实现。简单加入 validator/约束回路也不足以单独宣称新颖。

因此，建议以**经执行验证、能迁移的工具适用条件和修复记忆**为主线，以**连续编辑和图→poster 的可复用表示**作为任务载体。是否构成可发表贡献，仍需更完整的近邻检索与实验支持。

## 最小实验方案

先只做 CS 方法框架图：论文/方法描述→可编辑图→多轮自然语言修改；poster 作为共享模块的第二阶段应用。先不覆盖所有自然科学插图、所有 renderer 或完整网页编辑器。

对照组固定基础模型、同一 agent runtime、原语和预算：

1. 现成 agent + 同样工具。
2. 加静态领域 skills。
3. 加结构化状态、执行检查和局部修复，但无跨任务记忆。
4. 完整方法，加条件化并经验证的记忆。
5. 同预算重复生成/挑选、普通示例检索作为必要竞争基线。

消融：移除失败记忆、移除适用条件、移除记忆复验、将局部修复替换成整图重生成。用统一的默认停止条件并报告实际成本和重试次数，避免仅靠更多调用获得优势。

按论文划分开发/测试，进一步测试未见布局、图类型和编辑组合；由同一论文产生的多个图和 poster 不得跨集合泄漏。测试用共享记忆冻结；单次任务内部状态可以更新，测试产出不得反向污染后续主评测记忆。若研究在线适应，另设协议。

指标：实体/关系忠实度、文本正确性、渲染有效性、编辑请求完成率、无关元素保持率、几何缺陷、跨产物一致性、达到可用结果的人工编辑次数/时间、延迟、token/API成本。包含真实编辑器中的编辑任务和盲评；对象数量或 SVG 后缀不是可编辑性的充分证据。

几何检查可以确定性执行；科学语义正确性与审美没有仿真器般完美的成功信号，需要分开报告自动指标、独立 VLM 评价与人类判断，不把 agent 自我打分作为最终真值。
