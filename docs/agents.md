# 接入 agent

PaperHarness 把 agent 和环境之间的契约收窄成两件事，因此接入新的 agent 不需要改动环境本身：

1. **工具一律走 MCP。** 所有 harness 工具都通过 MCP 暴露（`paperharness/planner/mcp_server.py`，支持 stdio 和本地 streamable HTTP），工具名统一为 `mcp__paperharness__<tool>`。任何支持 MCP 的 agent 都能直接使用。
2. **判定一律由 toolkit 记录。** `finish`、verdict、revision、工具调用计数都在 toolkit 一侧记录，不需要去解析各家 agent 的输出格式。

接入一个 agent，只需要回答三个问题：怎么启动它（SDK、CLI 还是 ACP）；怎么把 MCP server 告诉它；怎么把领域说明放进它的系统提示词。

在 v1 里，agent 由 dashboard 或命令行通过下面的后端启动，默认是 `claude_code`。设计里的三条强制规则（改后自动采集、门槛不过不许停、规格和版本记录只读，见 [design.md](design.md) §5）在 Claude Code 里由 hooks 执行；其他后端没有同样的 hook，只能在调用 harness 工具时把关。

## 已支持的 agent

| planner | 底座 | 工具接入 | 领域说明 | 预算 |
| --- | --- | --- | --- | --- |
| `claude_code` | Claude Agent SDK | 进程内 SDK MCP server | 追加到 Claude Code 默认系统提示词 | `--max-turns`、`--budget-usd` |
| `codex` | Codex SDK | 本地 HTTP MCP（config override） | `developer_instructions` | `--max-turns` |
| `dsh` | DeepSeek Harness SDK | 本地 HTTP MCP（Cordis patch 插入 `dsh-mcp-client`） | MCP server instructions（进入系统提示词） | `--timeout-s` |
| `scripted` | 无模型，回放脚本 | 直接调用 toolkit | — | 脚本长度 |

所有 planner 都受 `--max-tool-calls` 约束。这个上限由 harness 统一执行，用完后只能调用 `finish`。它以前用于跨 agent 的公平比较，v1 里只用来防止失控。

## Claude Code（默认）

- **现状**：工具挂在进程内的 SDK MCP server 上。为了隔离，设置了 `setting_sources=[]`，不加载用户的 CLAUDE.md、hooks、插件和设置。
- **领域说明**：写进运行目录下的 `append_system_prompt.md`，再用 `--append-system-prompt-file` 追加到 Claude Code 默认的系统提示词后面。走文件是为了避开 Windows 命令行的长度上限。
- **认证**：`setting_sources=[]` 时，`~/.claude/settings.json` 里的 `env` 不会被加载，配在那里的中转站也就连不上。所以 harness 启动时自己读这份 `env`，只挑出连接需要的变量，通过 SDK 的 `env` 参数传入：
  - `ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_API_KEY`；
  - 模型名：`ANTHROPIC_MODEL`、`ANTHROPIC_SMALL_FAST_MODEL`、`ANTHROPIC_DEFAULT_*_MODEL`、`CLAUDE_CODE_SUBAGENT_MODEL`；
  - `CLAUDE_CODE_GIT_BASH_PATH`。

  终端里已经设了的变量以终端为准，不会被覆盖。设置了 `CLAUDE_CONFIG_DIR` 时，读那个目录下的 `settings.json`。日志里只记变量名，不记值。
- **计划**：

| 里程碑 | 变更 |
| --- | --- |
| M1 | 用 hooks 执行三条强制规则：PreToolUse（规格和版本记录只读）、PostToolUse（改后自动采集）、Stop（门槛） |
| M2 | 把推理过程、工具调用和版本事件推给 dashboard |

## DeepSeek Harness

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)（MIT 协议）是 DeepSeek 的 agent 运行时。官方 Python SDK 通过 stdio 上的 JSON-RPC 驱动随包附带的 `dsh`。PaperHarness 的做法是：生成一个 Cordis patch，插入一行 `@deepseek-ai/dsh-mcp-client`，指向本地 HTTP MCP server；dsh 会把 harness 工具和它自己的原生工具一起交给模型。这与 RPent 接入 DeepSeek Harness 的方式一致（[RPent PR #330](https://github.com/RLinf/RPent/pull/330)）。

```bash
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple uv pip install -e ".[dsh]"

paperharness run --task figure --workspace workspaces/myfig --paper path/to/paper.md \
  --planner dsh --model deepseek-flash --renderer playwright \
  --max-tool-calls 150
```

凭据有两种提供方式，任选其一：

- 设置 `DEEPSEEK_API_KEY` 环境变量；需要时再设置 `DEEPSEEK_BASE_URL`。
- 使用 harness home 里保存的登录凭据。默认 home 是 `~/.paperharness/dsh-home`，与个人的 `~/.dsh` 分开；也可以设置 `PAPERHARNESS_DSH_HOME`。在该 home 下按 dsh 文档完成一次登录即可。若想直接复用个人 home，传 `--planner-option dsh_home=~/.dsh`；这样会话记录也会写进这个目录。

`--planner-option KEY=VALUE` 可用的键：

| 键 | 含义 | 默认 |
| --- | --- | --- |
| `dsh_home` | harness home（profile、凭据、会话） | `~/.paperharness/dsh-home` |
| `provider` | provider 路由 | `deepseek-official` |
| `profile` | dsh profile | `sdk` |
| `max_tokens` | 单次请求的输出 token 上限 | 由 provider 决定 |
| `patch` | 额外的 Cordis patch 文件，逗号分隔 | — |
| `system_prompt` | `instructions`（经 MCP server instructions）或 `message`（拼在首条消息前） | `instructions` |
| `session_id` | dsh 会话 id | `paperharness-<run tag>` |

`--model` 和 `--effort` 对应 SDK 的 `model` 和 `reasoning_effort`。不指定时沿用 SDK 的默认值（`deepseek-v4-flash`，纯文本，见下）。

注意事项：

- **图片反馈**：dsh 里只有 `deepseek-flash` 能接收图像。SDK 默认的 `deepseek-v4-flash` 会被当成纯文本模型：渲染图会被替换成一段文字占位，视觉反馈就此丢失，而且不会报错。需要视觉反馈时请显式传 `--model deepseek-flash`；如果只能用纯文本模型，检查报告仍然会以结构化文本返回。
- **审批**：SDK 默认不把审批请求转给客户端，需要审批的动作会直接失败，不会让无人值守的运行卡住。沙箱为 dsh 的默认值 `workspace-write`。
- **轮数**：dsh 没有通过 SDK 暴露每会话的步数上限，所以 `--max-turns` 对它不起作用。请用 `--max-tool-calls` 和 `--timeout-s` 控制预算。
- **离线验证**：`tests/e2e_tests/test_dsh_planner.py` 在真实的 dsh 运行时里加载一个脚本化的假模型插件（`tests/fixtures/dsh_scripted_model.mjs`）。它验证了以下几点：
  - 工具经 MCP 被发现并调用；
  - 领域说明进入了系统提示词；
  - 语义编辑操作经 MCP 传给了 dsh。

## 接入新的 agent

1. **先在交互模式下试用。** 运行 `paperharness mcp --workspace <ws>`，再用该 agent 的 `mcp add` 挂上，确认工具可用、图片结果能显示。
2. **编写 planner。** 新建 `paperharness/planner/<agent>.py`，实现 `Planner.solve` 和 `from_context`：
   - agent 需要 URL 连接时复用 `HttpMcpServer`，stdio 或进程内连接用 `build_server`；
   - 用 `runtime.TranscriptWriter` 记录 transcript，用 `loopback_environment()` 让本地连接绕过代理；
   - 以 `toolkit.finish_result` 作为 finish 的唯一来源。
3. **注册。** 在 `paperharness/planner/registry.py` 的 `BUILTIN_PLANNERS` 里加一行；或者在外部包里声明 entry point：

   ```toml
   [project.entry-points."paperharness.planners"]
   my_agent = "my_package.planner:MyAgentPlanner"
   ```

4. **测试。** 加离线构造测试（参数和选项映射）；能离线跑完整链路时再加 e2e 测试（假模型或本地 stub）。

### 通用路线：ACP

[Agent Client Protocol](https://agentclientprotocol.com) 是驱动 coding agent 的通用协议，客户端在 `session/new` 中把 MCP server 交给 agent。RPent 就是通过 ACP 接入 Gemini CLI 的（[RPent PR #292](https://github.com/RLinf/RPent/pull/292)）。一个通用的 ACP planner 可以覆盖所有支持 ACP 的 agent。v1 不做，以后需要接入更多 agent 时再做。
