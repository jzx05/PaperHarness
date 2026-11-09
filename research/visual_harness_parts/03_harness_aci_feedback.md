# 03 Agent harness / ACI 设计、现成底座扩展、渲染反馈与 VLM 评审

调研日期：2026-11-08（UTC）。本文件是研究设计的输入材料，不是实验结果。所有性能与效应数字均为论文或博客作者报告，**未复现**。

## 1. 范围与检索方法

**范围**：agent harness 与 Agent-Computer Interface（ACI）设计原则；Claude Code / Claude Agent SDK 与 Codex CLI / SDK 的扩展挂载点；MCP 规范；渲染反馈与 VLM 评审；图形状态表示；长程迭代工作模式；其他领域的 code → render → observe 工作。

**不重复调研**：Harness VLA 直接引用 [harness_vla_memory_notes.md](/home/erejin/research/harness_vla_memory_notes.md)、[figure_harness_research_proposal.md](/home/erejin/research/figure_harness_research_proposal.md)；2026 年 5–6 月配图与海报论文见 [academic_visual_generation_may_june_2026.md](/home/erejin/research/academic_visual_generation_may_june_2026.md)。

**检索与核查方法**
- arXiv 元数据：官方 API `https://export.arxiv.org/api/query`，必须使用 https；`curl -g` 关闭通配；`id_list` 查询需显式设置 `max_results`，否则默认只返回 10 条。v1 首发日期取 API 的 `published` 字段，或 abs 页的 "Submitted on"（即 v1）。2026 年窗口的日期过滤式为 `submittedDate:[202607010000+TO+202611082359]`。
- 论文全文：`https://arxiv.org/html/<id>` 下载至 `/tmp` 下新建的空目录，仅做文本抽取（Python 标准库 HTMLParser，`-I` 模式）、表格解析与 grep，未运行下载内容中的任何代码。
- 官方博客与文档：Anthropic 工程博客的规范 URL 位于 `anthropic.com/research/` 下（`/engineering/` 路径会跳转），`code.claude.com/docs` 用 curl 取原页并抽取文本核对，访问日期 2026-11-08。
- OpenAI 原文：`https://openai.com/index/harness-engineering` 对 curl 返回 HTTP 403，WebFetch 返回域名检查失败。**该原文未能核实**。
- 本地 CLI 只读核对：Claude Code `2.1.319`（`claude --help`）；codex-cli `0.163.0`（`codex --help`、`codex exec --help`）。

**局限**
- 检索未穷尽：只覆盖 arXiv、官方站点与主要 benchmark 论文，未检索期刊与未公开索引的会议。
- 表格数字经文本抽取或 HTML 表格解析获得。关键数字已与正文或摘要交叉核对；其余数字发表前应以原表复核。
- 搜索引擎结果只作线索，未作证据。
- **分工与核对**：第 2、4、6 节的初稿分别由三个子任务检索并起草。主编辑对其中的关键数字与日期做了原文核对（HTML 全文、abs 页或 arXiv API），文中以“已核实”标注。标注“子任务报告”或“未核实”的条目未经主编辑复核，不作为结论依据。
- **2026-07-01 至 11-08 检索**：子任务用 15 个 arXiv API 查询（每个查询取前 50 条），去重后 516 条，按标题与部分摘要筛选，并补充 WebSearch 线索。API 多次返回 HTTP 429，召回不完整。2026 年 1–6 月的工作只作补充，未系统检索。
- 产品功能会变化，以 2026-11-08 的查阅结果为准。

## 2. 现成底座能力对照表

**核查方法**：Claude Code 与 Agent SDK 以 code.claude.com 官方文档为准，2026-11-08 用 curl 取原页、抽取文本后逐条核对。OpenAI 官方站（developers.openai.com、openai.com）对 curl 返回 HTTP 403，WebFetch 以域名检查拒绝，因此 Codex 结论依据本地只读 CLI 输出（`codex --help`、`codex exec --help`、`codex features list`）、openai/codex 源码（`codex-rs/hooks/src`，经 GitHub 目录列表与 raw 文件核对）和官方 TypeScript SDK README。MCP 以 modelcontextprotocol.io 的规范为准，最新版本标注为 2026-07-28。本地版本：Claude Code 2.1.319，codex-cli 0.163.0。标注“未核实”的条目未能复核，不作为依据。

### 2.1 对照表

| 能力 | Claude Code / Agent SDK | Codex CLI / SDK | MCP 规范 |
|---|---|---|---|
| 自定义工具 | 进程内工具用 `tool()` 定义，经 `createSdkMcpServer`（Python 为 `create_sdk_mcp_server`）注册，服务器运行在应用进程内（[custom-tools](https://code.claude.com/docs/en/agent-sdk/custom-tools)）。SDK MCP 工具默认由 tool search 延迟加载（同页） | 未见进程内工具 API，自定义工具需经 MCP 接入（子任务据源码判断，未复核） | 定义 tools 原语（[规范](https://modelcontextprotocol.io/specification/2026-07-28)） |
| MCP 接入与限制 | stdio 与 HTTP 可用，SSE 已弃用（[MCP](https://code.claude.com/docs/en/mcp)）。MCP 工具输出默认上限 25,000 tokens，超过 10,000 tokens 时警告，可用 `MAX_MCP_OUTPUT_TOKENS` 调整（同页） | 有 `codex mcp` 子命令管理外部 MCP 服务器（`codex --help`） | 2026-07-28 版删除协议级 session 与 `Mcp-Session-Id` 头，跨调用状态须由服务器自管（[changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)） |
| Hooks | PreToolUse 可拒绝调用，或用 `updatedInput` 替换参数；PostToolUse 可用 `updatedToolOutput` 替换工具结果；`additionalContext` 超过 10,000 字符时改为写入文件，只给 2,000 字符预览（[hooks](https://code.claude.com/docs/en/hooks)） | 特性 `hooks` 为 stable（`codex features list`）。源码中 PreToolUse 输出含 `updated_input` 与 `block_reason`；PostToolUse 输出字段为 `should_block`、`feedback_message`、`additional_context`，未见替换工具结果的字段（[源码](https://github.com/openai/codex/tree/main/codex-rs/hooks/src)）。hook 需要持久化信任，`--dangerously-bypass-hook-trust` 可对单次调用跳过，仅限已审核的自动化（`codex exec --help`） | 规范目录中无对应章节 |
| 子代理 | `.claude/agents/*.md` 或 `--agents` 定义；frontmatter 可配 tools、model、hooks、skills、maxTurns、mcpServers 等。默认可嵌套 3 层（[sub-agents](https://code.claude.com/docs/en/sub-agents)） | 特性 `multi_agent` 为 stable（`codex features list`），调用方式与限制未核实 | 不涉及 |
| Agent Skills | `SKILL.md`，Claude Code 遵循 Agent Skills 开放标准；示例路径为 `~/.claude/skills` 与项目级 `.claude/skills`（[skills](https://code.claude.com/docs/en/skills)） | 源码支持 SKILL.md，路径未核实 | 未核实（子任务报告称有扩展 `io.modelcontextprotocol/skills`，未复核） |
| 图像输入 | Read 工具把 PNG、JPEG、GIF、WebP 作为视觉内容返回；大图会被缩放并重新压缩；超过 128 MB 拒绝读取（[tools-reference](https://code.claude.com/docs/en/tools-reference)）。自定义工具结果的 content 数组支持 image 块（[custom-tools](https://code.claude.com/docs/en/agent-sdk/custom-tools)） | `codex exec -i/--image <FILE>...` 把图片附在初始提示中；特性 `view_image` 为 stable（`codex exec --help`、`codex features list`）。尺寸与数量限制未核实 | 未核实（子任务报告称工具结果可含图片内容，未复核） |
| 沙箱与权限 | Bash 沙箱默认关闭，用 `/sandbox` 开启；开启后 shell 命令及其子进程在沙箱边界内运行；macOS 用 Seatbelt，Linux 与 WSL2 用 bubblewrap 加 socat（[sandboxing](https://code.claude.com/docs/en/sandboxing)） | `codex exec -s/--sandbox` 取值为 `read-only`、`workspace-write`、`danger-full-access`；`--dangerously-bypass-approvals-and-sandbox` 跳过全部确认与沙箱（`codex exec --help`）。exec 的默认沙箱未核实 | 规范不涉及沙箱（MCP Apps 的 iframe 隔离见下行） |
| 会话与 headless | `claude -p`、`--output-format json`、`--continue`、`--resume`、`--fork-session`（`claude --help`，[headless](https://code.claude.com/docs/en/headless)）。`--bare` 会跳过 hooks、CLAUDE.md 自动发现等（`claude --help`），依赖 hooks 的 harness 不能使用 `--bare` | `codex exec` 有 `--json`、`--ephemeral` 选项，并有 `exec resume`、`exec fork` 子命令（`codex exec --help`）。TypeScript SDK 包装 CLI，经 stdin/stdout 交换 JSONL，线程保存在 `~/.codex/sessions`，可用 `resumeThread()` 恢复（[SDK README](https://github.com/openai/codex/blob/main/sdk/typescript/README.md)） | 无协议级 session，见上行 |
| 结构化输出 | `--output-format json` 配合 `--json-schema`，结果位于响应的 `structured_output` 字段（[headless](https://code.claude.com/docs/en/headless)） | `codex exec --output-schema <FILE>`（`codex exec --help`）；TypeScript SDK 的 `run(..., { outputSchema })`（SDK README） | 未核实（子任务报告称 tools 支持 outputSchema 与 structuredContent，未复核） |
| 成本与回合控制 | CLI 有 `--max-budget-usd` 与 `--effort`（`claude --help`）。SDK 的 `max_turns`/`maxTurns`、`max_budget_usd`/`maxBudgetUsd` 超限时返回 `error_max_turns` 或 `error_max_budget_usd`（[agent-loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)）。`--max-turns` 未出现在本地 2.1.319 的帮助中 | `codex exec --help` 中未见回合或预算参数；`-m`、`-c` 可覆盖模型与配置 | 不涉及 |
| 记忆文件 | CLAUDE.md 建议每个文件少于 200 行。默认只在工作目录及其上级没有 CLAUDE.md 时才读取 AGENTS.md；直接读取 AGENTS.md 需 v2.1.277 或更高（[memory](https://code.claude.com/docs/en/memory)） | AGENTS.md；32 KiB 上限仅见第三方线索，未核实 | 不涉及 |
| UI 扩展（MCP Apps） | Claude Code 是否渲染 MCP Apps 未核实（子任务报告称官方 MCP 页将 `ui://` 资源描述为“供宿主渲染”，未复核） | 特性 `enable_mcp_apps` 为 under development，默认 false（`codex features list`） | 扩展规范：工具描述的 `_meta.ui.resourceUri` 指向 `ui://` 资源；宿主在沙箱 iframe 中渲染；通过 postMessage 通信，初始化方法为 `ui/initialize`（[apps](https://modelcontextprotocol.io/extensions/apps/overview)） |

### 2.2 绘图 harness 可用的挂载点（不 fork agent）

1. **进程内工具（仅 Claude Agent SDK）**：可注册渲染、对象查询、编辑函数，结果可含 image 块，模型可直接看到 PNG。限制：应用需自管会话外的图形状态；工具定义默认延迟加载；MCP 工具的 25,000 tokens 上限是否同样适用于进程内工具，未核实。
2. **MCP server（两平台）**：暴露渲染、查询、编辑等工具与资源。限制：2026-07-28 规范不再保存协议级 session，图形状态须存放在服务端或落盘；Claude Code 中 SSE 已弃用，宜用 HTTP 或 stdio；Codex 中图像结果是否进入模型未核实。
3. **PostToolUse hook 自动渲染（Claude 能力最完整）**：编辑后运行渲染与检查命令，用 `updatedToolOutput` 把渲染结果与诊断并入工具输出，或用 `additionalContext` 注入摘要。限制：`additionalContext` 超过 10,000 字符会改为文件引用，只给 2,000 字符预览；Codex 的 PostToolUse 源码中未见替换结果的字段，只能注入文本或阻断。
4. **PreToolUse hook 做编辑前校验（两平台）**：Claude 可拒绝或改写参数，Codex 源码有 `updated_input` 与 `block_reason`。可实现 poka-yoke，例如强制使用对象 ID、拒绝越界坐标、语法校验失败即阻止写入。限制：hook 必须处于受信状态，`claude --bare` 会关闭 hooks。
5. **Skills 承载绘图规范（两平台）**：`SKILL.md` 按需加载，采用渐进披露。限制：它是指导而非强制（推断），硬约束应由 hook 或工具实现。
6. **Subagent 独立视觉评审（Claude）**：独立上下文与工具集，可设 maxTurns，默认嵌套 3 层。Codex 的 `multi_agent` 为 stable，但调用方式未核实，暂不作为可依赖的挂载点。
7. **结构化输出承载 critic 结果（两平台）**：Claude 用 `--json-schema`，Codex 用 `--output-schema`。限制：只保证结构，不保证内容正确。
8. **会话延续（两平台）**：Claude 用 `--resume`、`--fork-session`；Codex 用 `exec resume/fork` 或 SDK 的 `resumeThread()`。限制：会话上下文不等于图形状态，连续编辑的状态仍需外部持久化。
9. **沙箱与权限（两平台）**：Claude 沙箱默认关闭，需 `/sandbox` 开启；Codex 提供 `-s` 三档取值。渲染器（如 TeX 或浏览器）宜在沙箱内运行（推断）。限制：Codex exec 的默认沙箱未核实。

### 2.3 平台不对等之处

- 进程内工具：Claude SDK 有；Codex 未见，需经 MCP。
- 工具结果替换：Claude 的 PostToolUse 有 `updatedToolOutput`；Codex 源码未见对应字段。
- 回合与预算上限：Claude 有 `--max-budget-usd` 与 SDK 的 `maxTurns`；Codex exec 未见同类参数。
- 默认隔离：Claude 沙箱默认关闭；Codex 默认未核实。
- 图像限制：Claude Code 的 Read 有明确的大小限制；Codex 的 `view_image` 限制未核实。
- 核实条件：Codex 官方文档无法直接访问，Codex 结论依赖本地 CLI 与源码，可能落后于官方文档。

### 2.4 本节未能核实

- Codex 官方页（hooks、mcp、skills、agents-md、security、noninteractive、subagents、app-server）均因 HTTP 403 未能抓取。
- Codex：AGENTS.md 32 KiB 上限；exec 默认沙箱；subagent 调用方式与限制；skills 用户级路径；MCP prompts 与图片结果（源码检索未见 `list_prompts`、`get_prompt`、`ImageContent`）；图片尺寸与数量；`multi_agent_v2_dynamic_tools` 的用途。
- Claude：第一方 API 的单请求图片数量与尺寸。官方 vision 页在本轮抓取中为 JavaScript 渲染，无法抽取数字，子任务报告的 600 张、8,000 px、5 MB 等数字未复核。另未核实：SDK 进程内工具是否受 25,000 tokens 上限约束；子任务报告称 CLI 参考页记载 `--max-turns`，未复核，本地 2.1.319 帮助中未列；权限模式的具体数量。
- MCP Apps：Claude Code 与 Codex 的实际渲染未核实；社区兼容矩阵的勾选标记在文本抽取中不可见。
- MCP：tools 的图片内容、outputSchema、structuredContent 的具体规范条文未逐条复核。

## 3. ACI / harness 设计原则及实证

### 3.1 原则表

| # | 原则 | 证据来源（arXiv v1 首发日期 / 博客发布日期） | 效应（作者报告，未复现） | 对绘图 harness 的含义 |
|---|---|---|---|---|
| P1 | 为 agent 设计接口（ACI），不照搬人类 shell | [SWE-agent](https://arxiv.org/abs/2405.15793)（2024-05-06）Table 1：GPT-4 Turbo 在 SWE-bench Lite 上 Shell-only 11.00%，SWE-agent 18.00%，单次运行 | +7.0 个百分点（相对约 +64%）。文本检索未见统计显著性检验 | 不应只给 shell 加原始 SVG 或 Python 文件。应暴露面向对象的查询、编辑、渲染命令，输出为 agent 可直接使用的形式 |
| P2 | 编辑后自动回显结果；编辑带护栏 | SWE-agent Table 3（同上）：编辑后自动显示更新文件；集成 linter 拦截编辑引入的错误。去掉 linter 为 15.0%（−3.0）；去掉 edit 命令、改用 shell 编辑为 10.3%（−7.7） | 单一配置，单次运行 | 每次修改后返回受影响对象的前后状态与渲染结果。SVG/TikZ 语法或几何约束失败时拒绝写入（poka-yoke） |
| P3 | 观察窗口存在最优区间，不是越多越好 | SWE-agent Table 3：查看窗口 100 行为 18.0%；30 行为 14.3%（−3.7）；整文件为 12.7%（−5.3） | 过小与过大都降低效果 | 大型 SVG 或绘图脚本应按对象或区域分页观察，不整段注入。窗口大小作为超参做消融 |
| P4 | 查询输出精简并带下一步引导 | SWE-agent Table 3：摘要式搜索 18.0% vs 逐条迭代式 12.0%（−6.0）；无搜索 15.7%（−2.3）。[Anthropic, Writing tools for agents](https://www.anthropic.com/research/writing-tools-for-agents)（2025-09-11）：DETAILED 与 CONCISE 响应示例分别为 206 与 72 tokens；Claude Code 默认将工具响应限制在 25,000 tokens，并建议分页、过滤、截断并给出引导 | SWE-agent 为作者报告。Anthropic 为设计建议，无独立消融 | 对象查询默认返回摘要（数量、ID、类型）加下一步建议，细节按需展开 |
| P5 | 可执行代码作为动作 | [CodeAct](https://arxiv.org/abs/2402.01030)（2024-02-01）：在 17 个 LLM 上，可执行代码动作较文本或 JSON 动作，成功率最高提高 20 个百分点（摘要口径），动作数最多减少 30% | 基准为 API-Bank 与作者构建的基准，非绘图任务 | 让 agent 直接写绘图代码是合理的动作空间，但要配 runtime 反馈（执行错误、渲染结果、对象查询）。代码执行需要沙箱 |
| P6 | 收窄动作空间，精简观察 | [AgentOccam](https://arxiv.org/abs/2410.13825)（2024-10-17）表 17，WebArena 190 题子集，GPT-4-Turbo：Vanilla 14.2% → 去除低效用动作 25.8% → 禁用滚动 30.0% → 精简网页观察 34.7%。主结果 overall 由 37.2% 提高到 43.1%（作者报告） | 作者自述，禁用滚动会增加观察 token | 绘图动作集只保留高效用原语（如 add、move、align、style、connect、set-text），去掉易误用的低层操作。观察去掉重复的默认样式和几何冗余 |
| P7 | 固定流水线作为必要对照 | [Agentless](https://arxiv.org/abs/2407.01489)（2024-07-01）：固定的定位、修复、验证三阶段，无 agent 自主工具循环。SWE-bench Lite 32.00%（96/300），成本 $0.70，模型为 GPT-4o（作者报告） | 作者称在其比较的开源方法中性能最高且成本低（作者论证，未复现） | 先建立“生成、渲染、检查”的固定流水线对照，再量化 agent 自主编辑的边际收益 |
| P8 | 完成判据外部化，由 runtime 检查 | [Anthropic, Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)（2025-11-26）：初始化 agent 生成 200 余条 JSON 功能清单，每条带 `passes` 字段，编码 agent 只改该字段；每次只做一个功能；以 git 提交与进度文件交接。[Claude Code 最佳实践](https://code.claude.com/docs/en/best-practices)（2026-11-08 查阅）："Claude said it was done and it wasn't quite, usually because it had no way to check its own work." | 无消融。作者称为 agent 提供浏览器测试工具“dramatically improved performance”（定性） | 绘图需求清单（尺寸、对象数、文字可读性、连线端点、导出格式）结构化存储，由 runtime 检查并更新通过状态。不只让 agent 自评完成 |
| P9 | 生成者与评审者分离 | [Anthropic, Harness design for long-running application development](https://www.anthropic.com/research/harness-design-long-running-apps)（2026-03-24）：agent 评价自己的产出时倾向于“confidently praising the work”；分离做事与评判的 agent 被作者称为“a strong lever”。评审者用 Playwright MCP 操作真实页面，依据经 few-shot 校准的评分标准打分 | 无分离前后的对照数字（定性）。同文成本对比：solo 运行 20 分钟 $9，完整 harness 6 小时 $200 | critic 使用独立上下文与独立 prompt。评分标准编码可检查的原则（对齐、留白、文字不溢出），不用“好看吗”。成本需预算 |
| P10 | harness 组件的假设随模型能力过期 | 同上（2026-03-24）：作者写道“every component in a harness encodes an assumption about what the model can't do”，模型能力提高后移除了 sprint 结构，保留 planner 与 evaluator | 单个案例，无量化消融（定性） | 每次更换底座模型都应重做 harness 消融，不把旧组件当作必要 |

### 3.2 长程与迭代工作模式（任务 e）

- **失败模式与解法（Anthropic，2025-11-26）**。作者观察到两类失败：一次做太多，导致上下文耗尽后留下半实现且无记录的状态；后期 agent 看到已有进展便宣布完成。解法是初始化 agent 加编码 agent、进度文件（`claude-progress.txt`）、git 提交、`init.sh` 启动脚本，以及按功能推进。作者同时指出 compaction 不足以支撑长任务（[原文](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)）。
- **上下文工程（Anthropic，2025-09-29）**。原文写道：“good context engineering means finding the smallest possible set of high-signal tokens that maximize the likelihood of some desired outcome”；并把清理已完成的旧工具结果列为最轻量的 compaction（[原文](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)）。
- **Agent Skills（Anthropic，2025-10-16）**。skill 是含 `SKILL.md` 的目录，文件头为 `name` 与 `description` 的 YAML 前言。加载分三层：元数据、正文、附加文件，即渐进披露（[原文](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)）。
- **planner、generator、evaluator 与 sprint contract（Anthropic，2026-03-24）**。生成者与评审者在每个 sprint 前协商“完成”的定义，并通过文件交接。作者报告 DAW 案例中各阶段耗时与成本（例如一轮构建 2 小时 7 分钟、$71.08），未复现（[原文](https://www.anthropic.com/research/harness-design-long-running-apps)）。
- **Claude Code 的完成判据**。官方最佳实践建议为 Claude 提供可执行的检查，例如测试、typecheck、Stop hook、CI，也可用 `/verify` 让其构建、运行并查看应用（[文档](https://code.claude.com/docs/en/best-practices)）。
- **OpenAI 的 harness engineering**。原文 `openai.com/index/harness-engineering` 未能核实（见第 8 节）。二手报道仅作线索：[InfoQ 报道](https://www.infoq.com/news/2026/02/openai-harness-engineering-codex)（二手，未核实）。

## 4. 渲染反馈与 VLM 评审

### 4.1 结论摘要

- **渲染反馈的正向消融存在，但全部为作者报告，且多为“去掉某组件”的对照。** MatPlotAgent 去掉视觉反馈后 GPT-4 列由 61.16 降至 53.44（表 4，已核实）；SceneCraft 去掉内层循环（LLM 写脚本、渲染、改进）后约束分下降 38.4（已核实）；WebGen-Agent 逐步加入截图反馈与 GUI 测试后，准确率由 45.9 升至 49.9（表 2 对应列，已核实）。本次检索未找到同预算、同模型的“无渲染反馈”独立对照，也未找到独立复现。
- **自评存在偏差。** 文本场景有证据（arXiv 2404.13076）；图像描述评审中存在模型偏好偏差（arXiv 2604.11589，标题即结论）。Anthropic 的 harness 文章记录 agent 评价自己的设计时“confidently praising the work”（定性，见第 3 节 P9）。
- **VLM 绝对评分与人评一致性偏弱，成对比较与二值 rubric 更稳。** MLLM-as-a-Judge 摘要称：MLLM 在成对比较中表现出与人相近的判断，在打分与批量排序中与人偏好明显偏离（已核实）。DEEPCHART 在数据科学图表的 rubric 检查上，与人工参考标签的准确率为 94.1%，Cohen κ 为 0.852（作者报告，已核实）。这是 rubric 级检查，不是细粒度缺陷检测。
- **空间关系与方向是稳定弱点。** BLINK 摘要：人类 95.70%，GPT-4V 51.26%（已核实）。What's up 摘要：微调 BLIP 为 56%，人类为 99%（已核实）。UML 类图实验中，箭头反转使关系识别在两个开源模型家族上平均下降 33.48%（已核实，作者报告）。
- **best-of-N 加视觉 verifier 缺直接证据。** 相邻证据仅有 TikZ 修改的 verifier，二分类最高 F1 为 0.815（作者报告，摘要已核实）。

### 4.2 证据表

| 工作（arXiv v1 日期） | 任务与反馈类型 | 关键结论（作者报告，未复现） | 失效模式或局限 | 对绘图 harness 的含义 |
|---|---|---|---|---|
| [Self-Refine 2303.17651](https://arxiv.org/abs/2303.17651)（2023-03-30） | 同一 LLM 生成、自评、修改；7 个任务 | 摘要称输出在人评与自动指标上优于单步生成（已核实）；子任务称平均约 20% 绝对提升，摘要截断处未能完整核对 | 反馈与修改同源，无视觉信号 | 不能只用模型自评作停止条件 |
| [Huang et al. 2310.01798](https://arxiv.org/abs/2310.01798)（2023-10-03） | 无外部反馈的内在自修正，推理任务 | 摘要称 LLM 难以仅凭自身修正，且“at times, their performance even degrades”（已核实） | 结论限于推理任务 | 无可靠外部信号时，“再看一眼”不可靠 |
| [LLM Evaluators Recognize and Favor Their Own Generations 2404.13076](https://arxiv.org/abs/2404.13076)（2024-04-15） | LLM 评自己的文本 | 子任务据摘要称自识别与自偏好相关，系数未核实 | 仅文本 | 生成与评审应分离 |
| [MLLM-as-a-Judge 2402.04788](https://arxiv.org/abs/2402.04788)（2024-02-07） | 打分、成对比较、批量排序 | 摘要：成对比较中 MLLM 与人相近；打分与批量排序与人偏好明显偏离（已核实，无数字） | 偏差与不一致 | 优先成对比较，慎用绝对分门控 |
| [MatPlotAgent 2402.11453](https://arxiv.org/abs/2402.11453)（2024-02-18） | matplotlib：执行代码、渲染、视觉反馈修正 | 表 4（GPT-4 列）：完整 61.16，去视觉反馈 53.44（已核实） | 视觉反馈评分依赖 GPT-4V；与人评的相关系数未核实 | 最接近本项目的已有闭环；视觉反馈效应可单独量化 |
| [BLINK 2404.12390](https://arxiv.org/abs/2404.12390)（日期子任务报告为 2024-04-18，未经 API 核对） | 感知与空间 VQA，无反馈 | 摘要：人类 95.70%，GPT-4V 51.26%，Gemini 45.72%（已核实） | 相对朝向、深度等感知弱 | 连线端点、左右与上下对齐需显式几何检查 |
| [What's up 2310.19785](https://arxiv.org/abs/2310.19785)（日期子任务报告为 2023-10-30，未经 API 核对） | 空间关系 VQA，无反馈 | 摘要：微调 BLIP 为 56%，人类为 99%（已核实） | 空间关系弱 | 同上 |
| [UML 箭头方向 2607.02853](https://arxiv.org/abs/2607.02853)（2026-07-03） | VLM 读取 UML 关系箭头方向；两个开源模型家族 | 摘要：箭头反转后，关系准确率在两个开源家族上平均下降 33.48%，InternVL3.5 降 40.52%，Qwen3 降 26.44%（已核实，作者报告） | 先验偏差强；闭源模型降幅较小但未消除 | 箭头与连线方向交给规则检查 |
| [VisJudge-Bench 2510.22373](https://arxiv.org/abs/2510.22373)（2025-10-25，非 2026） | MLLM 对图表质量与审美打分；3,090 条专家标注样本 | 样本规模已核实；作者报告美学维度对 MLLM 最难（已核实）。子任务报告的 MAE 与相关系数数值，本次未能在 HTML 表中对齐，未采用 | 标注者一致性未核实 | 通用 VLM 的图表审美评审需专门校准，并以专家标注检验 |
| [DEEPCHART 2608.26757](https://arxiv.org/abs/2608.26757)（2026-08-27） | VLM judge 按 rubric 检查数据科学图表生成 | 2,339 个条目级判断，与人工参考标签比较：准确率 94.1%，macro-F1 92.5，Cohen κ 0.852；图级自动分数与人评 Pearson 0.939、Spearman 0.878（已核实，作者报告） | rubric 级检查，非细粒度视觉缺陷；摘要未写明 judge 版本 | 二值 rubric 加人工参考标签的设计可借鉴；一致性不能外推到美学或布局 |
| [Judging the Judges 2505.08468](https://arxiv.org/abs/2505.08468)（2025-05-13） | 小于 10B 的开源 LVLM 作图表问答的 judge | 摘要与引言称，约 10 万条参考判断由 GPT-4o 与 LLaVA 系列模型生成，而非人工（已核实） | 参考标签本身是模型产物 | 评审基准需人工参考，否则只测模型之间的一致性 |
| [TikZ 视觉指令验证 2606.15693](https://arxiv.org/abs/2606.15693)（API published 2026-04-09，窗口外） | 迭代修改 TikZ；LLM 或工具式 verifier 判断视觉指令是否执行，并回传反馈 | verifier 二分类 F1 最高 0.815；摘要称 feedback 改善迭代修改（已核实，分模型增量未核实） | verifier 不完美（已核实），误判类型未核实 | 记录 verifier 的假阳性与假阴性，不默认其可靠 |
| [SVGFaith 2611.06048](https://arxiv.org/abs/2611.06048)（2026-11-04） | 文本生成 SVG 忠实度指标的元评测，含人评 | 作者报告：物体身份类指标较可靠，空间关系与属性绑定类较弱；空间相关指标最高约 0.67（数值已见于正文，列名未逐一核对） | 空间关系是盲区 | 空间正确性优先用结构化或几何检查 |
| [ManimCode 2611.08294](https://arxiv.org/abs/2611.08294)（2026-11-05） | 渲染、视觉批评与修订轨迹训练的动画代码生成（训练式） | 作者报告两个基准上的渲染成功率为 96.6% 与 97.0%（已核实）；正文出现基线 52.6%，对应关系未完全核实 | 训练式方法，没有推理时“有无反馈”的对照 | 渲染是必要但不充分的信号 |
| [WebGen-Agent 2509.22644](https://arxiv.org/abs/2509.22644)（2025-09-26） | 网站生成；截图 VLM 评审、GUI agent 测试、回溯与选优 | 摘要：Claude-3.5-Sonnet 准确率 26.4% 至 51.9%，外观分 3.0 至 3.9（作者报告，已核实）。逐步消融（表 2 对应列，列名与模型以原表为准）：准确率 45.9、46.6（+截图，外观 3.0 至 3.6）、49.9（+GUI 测试，外观 3.4）、51.2（+回溯，外观 3.7）（已核实）；第五行“+选优”的 52.6 未在本次抽取中完全对齐 | 截图主要抬高外观，GUI 测试主要抬高功能，两者应分开消融 | 反馈类型分开消融 |
| [RefineSVG 2607.27699](https://arxiv.org/abs/2607.27699)（2026-07-30） | 渲染、差分图、单轮修正；RL 训练 MLLM | 子任务报告 SVG-Stack-1K 上 6 项指标中 4 项最优（未核实） | 单轮修正；多轮未解决（子任务报告） | 训练式渲染闭环的证据；推理时的无反馈对照仍缺 |

### 4.3 确定性几何检查与模型批评

- **中（间接）**：SVGFaith 元评测显示，CLIP 类忠实度指标对物体身份较可靠，对空间关系与属性绑定较弱（作者报告）。该文未直接比较几何规则与 VLM 批评，因此这只是间接证据。
- **中**：UML 箭头方向实验显示 VLM 依赖先验，箭头反转后关系准确率平均下降 33.48%（作者报告）。这支持连线方向使用规则检查。
- **弱（推断）**：ReDeck（[2609.00194](https://arxiv.org/abs/2609.00194)，2026-08-31）设计上每步返回渲染观测（溢出、重叠、裁切、出界），以观测替代整体评语。子任务报告其设计论证充分，但未见已核实的对照数字。
- **未找到**：overlap 或 misalignment 上“规则检查 vs VLM 批评”的定量对照。

### 4.4 best-of-N 与 verifier

- 本次未找到在 SVG、matplotlib、HTML 或 TikZ 上报告“best-of-N 加 VLM verifier”（N、成本、收益）的已核实论文。
- 相邻证据：[2606.15693](https://arxiv.org/abs/2606.15693)（TikZ 视觉指令验证，API published 2026-04-09，窗口外）报告 verifier F1 最高 0.815，并称“imperfect verifiers”仍能支持迭代修改（作者报告）。
- CAD 的 verifier-free consensus selection（[2608.09706](https://arxiv.org/abs/2608.09706)，2026-08-10）用候选池一致性替代 VLM verifier。子任务报告其数字，未核实。

### 4.5 能够支持的结论与仍缺证据的结论

能够支持（一手来源，多为作者报告）：
1. 视觉反馈闭环在代码绘图与 3D 任务中有正向消融（MatPlotAgent、SceneCraft、WebGen-Agent）。
2. 模型自评不可靠，生成与评审应分离。
3. VLM 绝对评分与人评一致性偏弱；成对比较与二值 rubric 更稳。
4. 空间关系、方向与对齐是稳定弱点。

仍缺证据：
1. 同模型、同预算下“无渲染反馈”与“有渲染反馈”的独立对照，以及修改回归率与过度修改率。
2. overlap、overflow、alignment、遮挡、颜色对比上的 VLM precision 与 recall 基准（本次未找到有数字的专门基准）。
3. 几何规则与 VLM 批评的直接比较。
4. 视觉代码生成中 best-of-N 加 verifier 的 N-成本-收益曲线。

## 5. 状态表示：当前图形状态应以什么形式暴露给 agent

### 5.1 GUI 与 web agent 的对比证据

| 表示形式 | 证据（v1 首发日期） | 效应（作者报告，未复现） | 启示 |
|---|---|---|---|
| 仅渲染截图（screenshot-only） | [OSWorld](https://arxiv.org/abs/2404.07972)（2024-04-11）结果表的 Overall 列：GPT-4V 截图 5.26%，截图加 a11y 树 12.17%，Set-of-Mark 11.77%；GPT-4o 截图 5.03%，a11y 树 11.36%，截图加 a11y 树 11.21%，Set-of-Mark 4.59% | 作者结论：“A11y tree and SoM's effectiveness varies by models”。截图单独使用时表现较低，作者认为它是长期应采用的配置。作者还指出 VLM 难以从截图预测精确坐标（定性） | 渲染图不能单独承担精确编辑所需的状态。哪种视图最好依模型而定，必须在目标底座上消融 |
| 无障碍树或 DOM 文本 | 同上 OSWorld：GPT-4o 的 a11y 树（11.36%）高于其截图（5.03%）。[SeeAct](https://arxiv.org/abs/2401.01614)（2024-01-03）Mind2Web 表：基于 HTML 文本选择（SeeActChoice）Cross-Task Step SR 为 39.1，图像标注（SeeActAnnotation，SoM 式）为 20.3，属性定位（SeeActAttribute）为 16.1，oracle 为 61.9 | 作者结论：“SoM prompting turns out to be not effective for web agents” | 结构化文本状态对定位有效。但也有覆盖缺口：Anthropic 博客指出 Claude 通过 Puppeteer MCP 看不到浏览器原生 alert 对话框，相关功能因此更易有 bug（定性） |
| 编号标注的渲染图（Set-of-Mark） | [SoM](https://arxiv.org/abs/2310.11441)（2023-10-17）：GPT-4V 加 SoM 在 RefCOCOg 零样本上超过全量微调的 SOTA。[VisualWebArena](https://arxiv.org/abs/2401.13649)（2024-01-24）：GPT-4V + SoM 为 16.4%，GPT-4V + 图像 + caption + 无障碍树为 15.05%，人类为 88.7% | VWA 中 SoM 相对同模型的其他视觉输入仅约高 1.4 个百分点，单次运行，未报告显著性。SeeAct 与 OSWorld 中结论不一 | 适合作为人与 agent 共同指代的视图（编号对应对象 ID），不宜作为唯一状态 |
| 结构化元素列表（bbox + ID + 功能描述） | [OmniParser](https://arxiv.org/abs/2408.00203)（2024-08-01）：仅截图输入时输出结构化元素，作者报告其在 Mind2Web 各子类上优于使用 HTML 的 GPT-4，相对 GPT-4V + 文本选择在 Cross-Website、Cross-Domain 上分别 +4.1% 与 +5.2%，Cross-Task 上 −0.8%（作者报告）。ScreenSpot 上的具体数字本次未抽取 | 从像素解析出的元素列表可与 DOM 竞争 | 矢量图的对象树可直接取自源结构，无需像素解析。但“bbox + ID + 文本与样式”的列表值得作为标准视图 |
| 精简的观察（去冗余字段） | AgentOccam（同上）表 17：精简网页观察使 190 题子集从 30.0% 提高到 34.7% | 作者报告 | 对象树的默认输出只保留必要属性，去掉重复字段 |

### 5.2 候选形式的启示

| 候选形式 | 有证据支持的优点 | 有证据支持的缺点 | 建议用途 |
|---|---|---|---|
| 渲染 PNG | 全局布局、审美与可读性的最终依据；GUI 研究中是通用观察 | 单独使用时精确定位差（OSWorld）；无法直接映射到编辑对象 | 作为 critic 与人工检查视图，不作唯一状态 |
| 对象树或场景图（带稳定 ID） | 精确编辑；与 SeeAct 中 HTML 文本选择的增益一致；矢量源结构天然可得 | 代码生成的图（如 matplotlib、TikZ）需要运行时导出 ID 映射；无绘图场景的消融 | 作为编辑的主接口，编辑后保持 ID 稳定 |
| bbox 列表 | 支持几何检查（重叠、越界、对齐） | 无语义；需要与对象 ID 绑定 | 由 runtime 计算，供 agent 做定向修复 |
| 带编号标注的渲染图（SoM） | 人与 agent 共同指代；VWA 中有小幅增益 | 增益小且不稳定（VWA、SeeAct、OSWorld 结论不一） | 作为人工审阅与 critic 的辅助视图，编号映射对象 ID |

## 6. 其他领域的现成 agent 加领域 harness

### 6.1 检索与核查

- **窗口检索**：2026-07-01 至 11-08，子任务用 15 个 arXiv API 查询（每个查询取前 50 条），去重后 516 条，按标题与部分摘要筛选，入表条目取 HTML 或 PDF 全文核对。API 多次返回 HTTP 429，后台重试后完成。WebSearch 只用于找线索，线索条目均已标注。
- **日期口径**：以 API 的 published（v1）为准。部分 ID 的月份与 published 日期不一致，例如 2606.15693（published 2026-04-09）、2601.04203（published 2025-12-05）、2611.00076（published 2026-10-16）、2609.29621（published 2026-08-28）。原因未能核实；可能与审核期间的 ID 分配有关，属推断。
- **本节核查**：入表日期均经 arXiv API 核对。已在全文中核对 MatPlotAgent、SceneCraft、BlenderAlchemy、CADCodeVerify、WebGen-Agent、DIP-CAD、CRAFT 与 How Far 的消融位置及关键数字（结果见 6.4）。其余消融只标注“子任务报告”。

### 6.2 表 A：已有工作（2026-07 之前）

| 工作（v1 日期） | 领域 | 闭环与观察器 | 消融证据 | 对本项目的含义 |
|---|---|---|---|---|
| [MatPlotAgent 2402.11453](https://arxiv.org/abs/2402.11453)（2024-02-18） | matplotlib | 执行、渲染、VLM 批评、改码 | 去视觉反馈，GPT-4 列由 61.16 降至 53.44（已核实） | 视觉反馈效应可单独量化 |
| [SceneCraft 2403.01248](https://arxiv.org/abs/2403.01248)（2024-03-02） | Blender 场景 | 内层：写脚本、渲染图、改进；外层：扩展技能库 | 去掉内层循环，约束分下降 38.4（已核实，作者报告） | 3D 中渲染反馈效应明显；技能库可作为 memory 的参照 |
| [BlenderAlchemy 2404.17672](https://arxiv.org/abs/2404.17672)（2024-04-26） | Blender 编辑 | VLM 编辑生成器与状态评估器 | 去视觉反馈，第 4 步由 28.2 降至 25.7（列对齐取自文本，指标名未核实） | 视觉效应随编辑步数累积，与连续修改相关 |
| [CADCodeVerify 2410.05340](https://arxiv.org/abs/2410.05340)（2024-10-07） | CAD 脚本 | 执行、渲染、VLM 生成并回答验证问题、修正 | 表 2：去图像 0.153，完整方法 0.126（一列，子任务称为 PLC 距离，括号内为另一统计量，已核实数值；样本规模以原表为准） | 验证问答有效；图像输入的增益相对有限（作者报告） |
| [WebGen-Agent 2509.22644](https://arxiv.org/abs/2509.22644)（2025-09-26） | 网站生成 | 截图 VLM 评审、GUI 测试、回溯、选优 | 截图与 GUI 测试分别影响外观与功能（见 4.2） | 反馈类型分开消融 |
| [Design2Code 2403.03163](https://arxiv.org/abs/2403.03163)（2024-03-05）；[DesignBench 2506.06251](https://arxiv.org/abs/2506.06251)（2025-06-06） | 前端 HTML | 基准；Design2Code 含一轮截图自修正作为对照臂 | 无 harness 消融 | 评测基准设计参照 |
| [CAD-Assistant 2412.13810](https://arxiv.org/abs/2412.13810)（2024-12-18） | CAD 工具增强 VLLM | 规划器加 CAD 工具（渲染回传细节未核实） | 无组件消融（子任务报告） | 工具面设计参照 |
| [BlenderGym 2504.01786](https://arxiv.org/abs/2504.01786)（2025-04-02） | 3D 图形编辑基准 | VLM 评估渲染结果 | 无（子任务报告） | 渲染比对的评测参照 |
| [DeTikZify 2405.15306](https://arxiv.org/abs/2405.15306)（2024-05-24） | TikZ | MCTS 搜索，奖励含 LaTeX 编译 | 仅训练数据消融，无 MCTS 去除对照（子任务报告） | 搜索加编译反馈缺效应证据 |
| [Chat2SVG 2411.16602](https://arxiv.org/abs/2411.16602)（2024-11-25） | SVG | LLM 模板加扩散优化 | 子任务报告去模板后 FID 上升（数值未抄录） | 程序先验组件有证据（待核） |
| [Visual Sketchpad 2406.09403](https://arxiv.org/abs/2406.09403)（2024-06-13） | 视觉推理（画辅助线） | 工具产出视觉中间物后回看 | 正文出现 vision 任务 +8.6%（作者报告，列名未核对）；子任务报告未见组件消融 | 视觉中间物作为推理链 |
| [AI Scientist-v2 2504.08066](https://arxiv.org/abs/2504.08066)（2025-04-10） | 自动科研 | VLM 参与图审（细节未核实） | 无对图审的独立消融（子任务报告） | 图审环节需自建消融 |

2026 年 1–6 月补充（窗口外，仅作参照）：VIGA [2601.11109](https://arxiv.org/abs/2601.11109)（2026-01-16，记忆组件，子任务报告未见消融数字）；VisRefiner [2602.05998](https://arxiv.org/abs/2602.05998)（2026-02-05，训练管线消融）；Render-in-the-Loop [2604.20730](https://arxiv.org/abs/2604.20730)（2026-04-22，SVG 视觉自反馈，§3.3 消融，子任务报告）；Thinking in Blender [2606.02580](https://arxiv.org/abs/2606.02580)（2026-06-01，VLM-only 对照，子任务报告）；FronTalk [2601.04203](https://arxiv.org/abs/2601.04203)（API published 2025-12-05，子任务报告有 AceCoder 消融）。

### 6.3 表 B：2026-07-01 至 11-08 新工作

| 工作（v1 日期） | 领域 | 闭环与观察器 | 消融证据 | 对本项目的含义 |
|---|---|---|---|---|
| [Vector-Bench 2607.19056](https://arxiv.org/abs/2607.19056)（2026-07-21） | SVG 指令编辑评测（改动与保持） | 评测 | 无 harness 消融 | 无关元素保持率可直接用于连续修改一致性评测 |
| [DIP-CAD 2609.22688](https://arxiv.org/abs/2609.22688)（2026-09-19） | 参数化 CAD 编辑 harness（几何参考、草图约束） | agent harness | 六项消融（§4.5，已核实，数值未抄录） | 设计意图保持的组件消融最完整（作者报告） |
| [CRAFT 2611.00076](https://arxiv.org/abs/2611.00076)（2026-10-16） | 文本到参数化 CAD，多智能体纠错 | 多智能体纠错（渲染观察细节未核实） | V-C 逐组件消融（已核实存在，数值未抄录） | 纠错组件可逐一验证 |
| [AgenticCADedit 2609.29621](https://arxiv.org/abs/2609.29621)（2026-08-28） | CAD 多模态编辑：有状态工具会话与渲染观察 | 状态化会话加渲染 | 会话消融（Fig.6，子任务报告，数值未抄录） | 连续编辑的状态设计直接相关 |
| [TraceCAD 2608.03062](https://arxiv.org/abs/2608.03062)（2026-08-04）；[RA-CAD 2608.05714](https://arxiv.org/abs/2608.05714)（2026-08-06） | CAD 代码修复与生成 | 执行轨迹恢复；执行后批判（非渲染） | 有消融（子任务报告，数值未抄录） | 修复证据与状态表示 |
| [GVR-Coder 2607.28073](https://arxiv.org/abs/2607.28073)（2026-07-30） | SVG（文档与会议信息图） | 渲染、VLM 视觉反馈、改 SVG | 有消融表（子任务报告，数值未抄录） | 视觉反馈 SVG 的消融模板；非科研配图 |
| [RefineSVG 2607.27699](https://arxiv.org/abs/2607.27699)（2026-07-30） | 图像到 SVG | 单步视觉反馈闭环加 RL | 逐组件移除（子任务报告，数值未抄录） | 训练式与推理式反馈的对照 |
| [3DHarnessBench 2609.06535](https://arxiv.org/abs/2609.06535)（2026-09-06） | 3D 到 Blender 代码基准；VLM agent 与 Blender 工具 | 观测接口为研究变量 | 观测接口消融（子任务报告） | 观测接口可作为独立变量 |
| [OmniHarness 2609.16057](https://arxiv.org/abs/2609.16057)（2026-09-13） | 视觉生成 harness（符号策略，反馈引导执行） | 反馈引导执行 | 有消融（子任务报告） | 名称最贴近，需核对是否含配图任务 |
| [How Far Can Coding Agents Go in Visual Generation? 2610.19025](https://arxiv.org/abs/2610.19025)（2026-10-13） | 代码绘图（像素、图元、Canvas、SVG） | 绘图、看结果、迭代 | §5.1.1 “Generation without Visual Feedback”（已核实存在，数值未抄录） | 直接检验绘图 harness 层级与视觉反馈 |
| [ReDeck 2609.00194](https://arxiv.org/abs/2609.00194)（2026-08-31） | 文档到幻灯片 | 逐步渲染回馈，turn-level critic | step-level 渲染 grounding 与 critic 增益（子任务报告） | 反馈粒度与时机；与海报为近邻 |
| [RL from Intermediate Renders 2609.34587](https://arxiv.org/abs/2609.34587)（2026-09-28） | 图像到代码（含 TikZ） | 中间渲染作为训练信号 | 子任务报告 | 训练式渲染反馈；部分与配图重叠 |
| [Counterexamples as Feedback 2609.02892](https://arxiv.org/abs/2609.02892)（2026-07-01，非绘图） | 通用 agent 自纠错 | 具体反例反馈 | 子任务据 WebSearch 摘要称反例反馈远优于泛化批评（未核实） | 若属实，对批评的文字设计有启示（线索） |

其余窗口内条目，未逐篇核实，仅列出。配图或海报相关：DisciplineGen-1M 2607.02290、Diagram-MMU 2608.12262、Figures as Programs 2609.01006、EdiTikZ 2609.01409、SlideLab 2609.30294（幻灯片）、Scientific Poster Generation 2609.17326、Spatial Canvas for Poster 2610.12230、RAP 2610.23230（API published 2026-10-16）。渲染观察类基准：SceneActBench 2607.22393（2026-07-24）与 BlenderWorld 2610.23986（2026-10-14），消融未核实。WebUIProof 2610.02617（2026-10-02）与 MaLiang-Harness 2609.34309（2026-09-28）的消融存在（子任务报告），数值未抄录。

### 6.4 总结与核查结果

- **反复出现正向消融的组件**：(1) 渲染或视觉反馈回路，如 MatPlotAgent、SceneCraft、BlenderAlchemy、WebGen-Agent、RefineSVG，均为作者报告；(2) 反馈类型与粒度，如 WebGen-Agent 的截图与 GUI 测试、ReDeck 的 step-level 与 turn-level；(3) 状态、轨迹与记忆，如 SceneCraft 的技能库、CAD 工作中的状态或轨迹组件、VIGA 的记忆。
- **缺消融或仅有定性说明**：工具面设计（CAD-Assistant、BlenderGym、Visual Sketchpad）、DeTikZify 的 MCTS、AI Scientist-v2 的图审，以及 Design2Code 的自修正（仅作对照臂）。多数 2026 评测型工作不含 harness 消融。
- **连续修改一致性的直接证据仍少**：只有 BlenderAlchemy 的分步消融与 AgenticCADedit 的会话消融涉及多步编辑（后者数值未抄录）。
- **核查结果**：已核实的数字包括 MatPlotAgent 的 61.16 与 53.44、SceneCraft 的 38.4、WebGen-Agent 摘要的 26.4% 至 51.9%、其逐步准确率 45.9、46.6、49.9、51.2，以及 CADCodeVerify 表 2 的 0.153 与 0.126。BlenderAlchemy 的 28.2 与 25.7 位于表中，但列对齐未完全核实。DIP-CAD 的六项消融、CRAFT 的 V-C 消融、How Far 的 §5.1.1 均存在。所有数字均为作者报告，未复现。

## 7. 对用户 harness 设计的启示

### 7.1 有证据支持

1. ACI 对结果有可测量的影响。在 SWE-agent 的消融中，编辑与 linter、观察窗口、搜索形式的变化带来约 1.7 至 7.7 个百分点的差异（作者报告，单次运行）。绘图 harness 的工具接口应作为可消融的对象来设计，而不只是一个 shell。
2. 渲染截图单独使用的 GUI 结果较差（OSWorld），需要对象级结构。但具体最优视图依模型而变，因此需在目标底座上消融，不宜预设。
3. 编号覆盖层（SoM）的增益小且不稳定，不宜作为唯一的状态表示。
4. 生成者与评审者分离、评分标准编码为可检查项，是作者认为有效的杠杆，但没有对照数字；评审成本显著（同文称 “over 20x”，作者报告）。
5. 长程任务需要外部化的进度、完成判据与 git 检查点（Anthropic 两篇工程博客与官方文档一致），但目前缺少消融。
6. 固定流水线（Agentless）在 SWE-bench Lite 上表现很强，应作为必要对照。
7. 渲染或视觉反馈的正向消融在多项代码绘图与 3D 工作中出现，但全部为作者报告，且多为“去掉某组件”的对照。MatPlotAgent 去视觉反馈，GPT-4 列 −7.7 分；SceneCraft 去内层循环，约束分 −38.4；WebGen-Agent 逐步加入截图反馈时准确率 +0.7、外观 +0.6，加入 GUI 测试时准确率 +3.3（作者报告，表 2 对应列）。反馈类型应分开消融。
8. VLM 绝对评分与人评的一致性弱，成对比较与二值 rubric 更稳（MLLM-as-a-Judge 摘要；DEEPCHART 的 rubric 式 judge 与人工参考标签的 κ 为 0.852，作者报告）。
9. 空间关系与方向是稳定弱点：BLINK 中人类 95.70% 对 GPT-4V 51.26%；UML 箭头反转使关系准确率平均下降 33.48%（均为摘要报告）。连线端点与箭头应交给规则检查。

### 7.2 推断（需要实验验证）

1. 绘图 harness 的状态应同时包含：渲染 PNG（全局布局与审美）、带稳定 ID 的对象树（精确编辑）、由 runtime 计算的 bbox 与几何指标（检查），以及可选的编号覆盖视图（人与 agent 共同指代）。
2. 对 SVG 这类矢量图，对象树可直接取自源结构，减少解析误差。对 matplotlib 或 TikZ 这类代码生成的图，需要在渲染时导出对象 ID 映射，否则“编辑后保持 ID”无法实现。
3. 重叠、溢出、对齐、连线端点等缺陷应优先用确定性几何检查，VLM 只补充语义与审美判断。这一推断的证据强度取决于第 4 节的结果。
4. 连续修改的一致性更可能依赖稳定 ID、编辑事务与回归检查，而不是 agent 的记忆。
5. 观察和编辑工具应返回受影响对象的前后状态，并在语法或几何约束失败时拒绝写入。
6. 评审设计：用二值 rubric 加人工参考标签校准 VLM judge，成对比较代替绝对打分（推断，依据 4.2 的 MLLM-as-a-Judge 与 DEEPCHART）。重叠、连线端点、箭头方向、对齐等空间检查优先用确定性几何规则，VLM 只补充语义与审美判断（推断，依据第 4 节的空间弱点证据）。

## 8. 未能核实

- OpenAI 的 harness engineering 原文（`openai.com/index/harness-engineering`）：curl 返回 HTTP 403，WebFetch 域名检查失败。正文中仅引用二手报道，未采信其具体数字。
- OmniParser 在 ScreenSpot 上的具体数字：本次只核实了 Mind2Web 的相对差值描述，未抽取表 2 的数字。
- OSWorld、SeeAct、VisualWebArena 的数字来自文本抽取或表格解析。列头与关键数字已核对，但仍建议以原表复核。
- AgentOccam 表 17 的 190 题子集与主表 43.1% 的任务口径关系未完全核实。
- SWE-agent Table 3 中的 ↓ 数值，本文按其与默认配置 18.0 的算术差解释为相对下降，与正文措辞一致，但未在原文中找到明确的定义句。
- Anthropic 博客 “Effective harnesses” 中提到的 “just-in-time” 等表述未逐字核对。
- Claude Code 最佳实践中 “Give Claude a check to run” 的章节标题未逐字核对，仅核实了相关段落。
- 所有 arXiv 论文的效应数字均为作者报告，未复现。
- **第 4、6 节中标注“子任务报告”或“未核实”的条目**未经主编辑复核。包括：VisJudge-Bench 的 MAE 与相关系数（子任务给出的两个版本数字，未能在 HTML 表中对齐）；Self-Refine 的“约 20% 绝对提升”（摘要截断处未完整核对）；MatPlotAgent 与人评的相关系数；ManimCode 基线 52.6% 与质量分的对应关系；RefineSVG 的 6 项指标中 4 项最优；Chat2SVG 去模板后的 FID；3D-DefectBench（2607.10826）与数据科学项目评审（2611.05548，“自评高约 9 个百分点”）的数字；Paper2SysArch 是否检测重叠或连线交叉；CAD consensus selection（2608.09706）的数字；Judging the Judges 中的 75% 与 80% 等数字（子任务称仅见于 WebSearch 摘录）；Visual Sketchpad 的 math +12.7%（未在全文中找到）；Counterexamples as Feedback（2609.02892）的数字（来自 WebSearch 摘要）。
- **DEEPCHART 的样本规模**：摘要为 2,339 个条目级判断，子任务报告另称 1,482 个实例，两者口径未核实。
- **日期核对**：BLINK（2404.12390）与 What's up（2310.19785）的日期未经 arXiv API 核对，取自子任务报告。
- **ID 与日期不一致**：2606.15693、2601.04203、2611.00076、2609.29621 的 arXiv ID 月份与 API published 日期不一致；2609.00194 的 ID 为 2609，而 published 为 2026-08-31。推断与审核期间的 ID 分配有关，原因未能核实，本文统一以 published 为准。
- **2026 窗口检索的局限**：依赖 arXiv API 的关键词与标题筛选，并补充 WebSearch 线索，召回不完整。多数 2026 工作的消融位置由子任务从全文中定位，数值未逐一核对。部分代码仓库未访问，文中不以代码链接作为依据。
- **未核实的消融**：SceneActBench（2607.22393）与 BlenderWorld（2610.23986）的消融；Chat2SVG、CAD-Assistant、BlenderGym、DeTikZify 的消融细节（子任务报告为无或未抄录）。
