# 接入 agent

Figo 把 agent 和环境之间的契约收窄成两件事，因此接入新的 agent 不需要改动环境本身：

1. **工具一律走 MCP。** 所有 harness 工具都通过 MCP 暴露（`figo/planner/mcp_server.py`，支持 stdio 和本地 streamable HTTP），工具名统一为 `mcp__figo__<tool>`。任何支持 MCP 的 agent 都能直接使用。
2. **判定一律由 toolkit 记录。** `finish`、门槛、revision、工具调用计数、打回次数都在 toolkit 一侧记录，不需要去解析各家 agent 的输出格式。

接入一个 agent，只需要回答三个问题：怎么启动它（SDK、CLI 还是 ACP）；怎么把 MCP server 告诉它；怎么把领域说明放进它的系统提示词。

一次运行有两个 agent 会话：规格会话和绘图会话（见 [architecture.md](architecture.md)），每个会话都新建一个 planner。默认后端是 `claude_code`，只有它在 M1 完整验收；`codex` 和 `dsh` 能跑，但没有验收。所有后端都不设轮数、时长、花费上限，会话只在 agent 自己结束时停（design §5）。

## 已支持的 agent

| planner | 底座 | 工具接入 | 领域说明 | 三条强制规则 |
| --- | --- | --- | --- | --- |
| `claude_code` | Claude Agent SDK | 进程内 SDK MCP server | 追加到 Claude Code 默认系统提示词 | hooks：自己的文件工具也受约束 |
| `codex` | Codex SDK | 本地 HTTP MCP（config override） | `developer_instructions` | 只在调用 harness 工具时把关；每轮结束后由门槛决定要不要再来一轮 |
| `dsh` | DeepSeek Harness SDK | 本地 HTTP MCP（Cordis patch 插入 `dsh-mcp-client`） | MCP server instructions（进入系统提示词） | 同 `codex` |
| `pi` | pi 扩展（`pi/`），figo 作为它的子进程 | stdio 上的 JSON-lines 通道，工具注册成 pi 原生工具 | 替换本阶段的系统提示词 | pi 事件：`tool_call`、`tool_result`、`agent_before_settle`（见 [pi.md](pi.md)） |
| `scripted` | 无模型，按阶段回放脚本 | 直接调用 toolkit | — | 只调用 harness 工具 |

## 三条强制规则

| 规则 | Claude Code | Codex、dsh |
| --- | --- | --- |
| 改后自动采集 | PostToolUse hook：`figure.svg` 每次被 Write、Edit 改动，都调用 `Toolkit.after_edit` 记一个版本，把没过的检查项作为 `additionalContext` 发回 | 下一次调用 harness 工具时才采集 |
| 门槛不过就打回 | Stop hook：agent 想结束这一轮时调用 `Toolkit.before_stop`，门槛没过就返回 `decision: block` 和没过的项 | 每轮结束后调用同一个 `before_stop`，没过就把没过的项作为新一轮的消息发回 |
| 规格和版本记录只读 | PreToolUse hook：Write、Edit、NotebookEdit 的路径走 `Toolkit.guard_edit`，Read、Glob、Grep 的路径走 `Toolkit.guard_read`，越界就 `deny` | 只有 harness 自己的文件工具受约束 |

- 三处共用同一个 `FileAccess`：能写的只有 `figure.svg`、`assets/`、`notes/` 和冻结之前的规格；能读的只有素材包和绘图指南。读的限制也让测评运行拿不到素材包外面没遮过的原文。
- `finish` 和 Stop hook 共用一个打回计数，一个会话最多打回三次（`MAX_GATE_REFUSALS`）。之后放行，素材包标"待你判定"。
- `--allow-bash` 给 Claude Code 开 Bash。Bash 不经过这些 hook，规则会变弱，一般不要开。
- harness 的通用文件工具（`read_text_file`、`write_text_file`、`list_dir`、`view_image`）给没有自带文件工具、或者自带工具不经过 hook 的后端用：Codex 和 DSH 自己改文件时 harness 看不到，`write_text_file` 是受约束、会记版本的写法，所以保留。Claude Code 自己的 Read、Write、Edit 已经经过上面这些 hook，两套功能重复，所以它的会话不注册这 4 个（`Planner.hooked_file_tools`，2026-11-18 起）。
- `figo mcp` 把绘图工具挂到交互式会话上，这种用法不执行三条规则。

## Claude Code（默认）

- **隔离**：工具挂在进程内的 SDK MCP server 上。设置了 `setting_sources=[]`，不加载用户的 CLAUDE.md、hooks、插件和设置；harness 自己的 hooks 照常生效。
- **技能**：Claude Code 自带的 `Skill` 工具不开，技能和其他后端一样走技能目录加 `read_skill`（[skills.md](skills.md)）。
- **领域说明**：写进运行目录下的 `append_system_prompt.md`，再用 `--append-system-prompt-file` 追加到 Claude Code 默认的系统提示词后面。走文件是为了支持较长的提示词内容。
- **认证**：`setting_sources=[]` 时，`~/.claude/settings.json` 里的 `env` 不会被加载，配在那里的中转站也就连不上。所以 harness 启动时自己读这份 `env`，只挑出连接需要的变量，通过 SDK 的 `env` 参数传入：
  - `ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_API_KEY`；
  - 模型名：`ANTHROPIC_MODEL`、`ANTHROPIC_SMALL_FAST_MODEL`、`ANTHROPIC_DEFAULT_*_MODEL`、`CLAUDE_CODE_SUBAGENT_MODEL`；
  - `CLAUDE_CODE_GIT_BASH_PATH`。

  终端里已经设了的变量以终端为准，不会被覆盖。设置了 `CLAUDE_CONFIG_DIR` 时，读那个目录下的 `settings.json`。日志里只记变量名，不记值。
- **hooks 的实现**：回调在 SDK 的事件循环上运行，渲染和判定放到工作线程里（`asyncio.to_thread`）。检查路径的 hook 限时 60 秒，采集和判定限时 600 秒。路径检查不了时拒绝；采集或判定本身出错时只记日志、放行，最终门槛仍会判定结束时的状态。
- **推理强度**默认 `medium`，用 `--effort` 改。harness 总是用 `CLAUDE_CODE_EFFORT_LEVEL` 把它交给 Claude Code，因为 Claude Code 先看这个环境变量，后看 `--effort`。
  - 2026-11-10 演示时踩过的坑：在 Claude Code 会话里启动运行，会继承那个会话的环境变量（你的 settings.json 里设了 `CLAUDE_CODE_EFFORT_LEVEL=max`），agent 于是一直按 max 跑。复杂的图写第一版 SVG 之前，它会把一次响应的输出上限（约 12.8 万 token）全花在思考上，一行都没写，然后反复空转。
  - 现在 harness 自己设定强度，并清掉父会话留下的变量（会话 ID、消息通道等），agent 也不会挂到启动它的那个会话上。
  - 提示词要求分几遍写文件（先节点和分组，再边，再细节，每遍看一次检查结果）。harness 的测量反馈本来就让一次想清所有坐标变得没必要。
- **断流重试**：中转站偶尔会掐断很长的流式响应，Claude Code 会从头重试这次响应，日志里记一条 warning。
- **日志**：思考每满 2 万 token 记一行，说明长时间没有输出是在想，不是卡住；连接断开、Claude Code 重试时记一条 warning。思考进度不写进 transcript。
- **单条消息上限**：SDK 默认只缓冲 1 MB，一条消息里同时有几张页面图时会超，整个会话因此中断；harness 把上限调到 64 MB。
- **自动记忆关掉**（`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`）：否则 Claude Code 会在 `~/.claude` 下为每个素材包读写一个记忆目录，那在素材包外面。
- **计划**：M2 把推理过程、工具调用和版本事件推给 dashboard。

## DeepSeek Harness

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)（MIT 协议）是 DeepSeek 的 agent 运行时。官方 Python SDK 通过 stdio 上的 JSON-RPC 驱动随包附带的 `dsh`。Figo 的做法是：生成一个 Cordis patch，插入一行 `@deepseek-ai/dsh-mcp-client`，指向本地 HTTP MCP server；dsh 会把 harness 工具和它自己的原生工具一起交给模型。这与 RPent 接入 DeepSeek Harness 的方式一致（[RPent PR #330](https://github.com/RLinf/RPent/pull/330)）。

```bash
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv pip install -e ".[dsh]"

figo new path/to/paper.pdf --planner dsh --model deepseek-flash
```

凭据有两种提供方式，任选其一：

- 设置 `DEEPSEEK_API_KEY` 环境变量；需要时再设置 `DEEPSEEK_BASE_URL`。
- 使用 harness home 里保存的登录凭据。默认 home 是 `~/.figo/dsh-home`，与个人的 `~/.dsh` 分开；也可以设置 `FIGO_DSH_HOME`。在该 home 下按 dsh 文档完成一次登录即可。若想直接复用个人 home，传 `--planner-option dsh_home=~/.dsh`；这样会话记录也会写进这个目录。

`--planner-option KEY=VALUE` 可用的键：

| 键 | 含义 | 默认 |
| --- | --- | --- |
| `dsh_home` | harness home（profile、凭据、会话） | `~/.figo/dsh-home` |
| `provider` | provider 路由 | `deepseek-official` |
| `profile` | dsh profile | `sdk` |
| `max_tokens` | 单次请求的输出 token 上限 | 由 provider 决定 |
| `patch` | 额外的 Cordis patch 文件，逗号分隔 | — |
| `system_prompt` | `instructions`（经 MCP server instructions）或 `message`（拼在首条消息前） | `instructions` |
| `session_id` | dsh 会话 id | `figo-<运行目录名>` |

`--model` 和 `--effort` 对应 SDK 的 `model` 和 `reasoning_effort`。不指定时沿用 SDK 的默认值（`deepseek-v4-flash`，纯文本，见下）。

注意事项：

- **图片反馈**：dsh 里只有 `deepseek-flash` 能接收图像。SDK 默认的 `deepseek-v4-flash` 会被当成纯文本模型：渲染图会被替换成一段文字占位，视觉反馈就此丢失，而且不会报错。需要视觉反馈时请显式传 `--model deepseek-flash`；如果只能用纯文本模型，检查报告仍然会以结构化文本返回。
- **审批**：SDK 默认不把审批请求转给客户端，需要审批的动作会直接失败，不会让无人值守的运行卡住。沙箱为 dsh 的默认值 `workspace-write`。
- **单次工具调用**最长等 600 秒。
- **离线验证**：`tests/e2e_tests/test_dsh_planner.py` 在真实的 dsh 运行时里加载一个脚本化的假模型插件（`tests/fixtures/dsh_scripted_model.mjs`）。它验证了以下几点：
  - 工具经 MCP 被发现并调用；
  - 领域说明进入了系统提示词；
  - 语义编辑操作经 MCP 传给了 dsh。

## 接入新的 agent

1. **先在交互模式下试用。** 对一个已经有冻结规格的素材包运行 `figo mcp <素材包>`，再用该 agent 的 `mcp add` 挂上，确认工具可用、图片结果能显示。
2. **编写 planner。** 新建 `figo/planner/<agent>.py`，实现 `Planner.solve` 和 `from_context`：
   - agent 需要 URL 连接时复用 `HttpMcpServer`，stdio 或进程内连接用 `build_server`；
   - 用 `runtime.TranscriptWriter` 记录 transcript，用 `loopback_environment()` 让本地连接绕过代理；
   - 以 `toolkit.finish_result` 作为 finish 的唯一来源；
   - 有 hook 机制的 agent 接上 `guard_edit`、`guard_read`、`after_edit`、`before_stop`；没有的，每轮结束后调用 `before_stop`，返回消息就再来一轮。
3. **注册。** 在 `figo/planner/registry.py` 的 `BUILTIN_PLANNERS` 里加一行；或者在外部包里声明 entry point：

   ```toml
   [project.entry-points."figo.planners"]
   my_agent = "my_package.planner:MyAgentPlanner"
   ```

4. **测试。** 加离线构造测试（参数和选项映射）；能离线跑完整链路时再加 e2e 测试（假模型或本地 stub）。

### 通用路线：ACP

[Agent Client Protocol](https://agentclientprotocol.com) 是驱动 coding agent 的通用协议，客户端在 `session/new` 中把 MCP server 交给 agent。RPent 就是通过 ACP 接入 Gemini CLI 的（[RPent PR #292](https://github.com/RLinf/RPent/pull/292)）。一个通用的 ACP planner 可以覆盖所有支持 ACP 的 agent。v1 不做，以后需要接入更多 agent 时再做。
