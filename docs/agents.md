# 接入 agent

Figo 把 agent 和环境之间的契约收窄成一件事：**判定一律由 toolkit 记录。** `finish`、门槛、revision、工具调用计数、打回次数都在 toolkit 一侧记录，不需要去解析 agent 的输出格式。

2026-11-20 起，planner 只有两个：`pi` 和 `scripted`（`figo/planner/registry.py` 的 `PLANNERS`）。Claude Code、Codex、DeepSeek Harness 三个后端、MCP server 和 entry-point 插件机制都已删除，原因见 [design.md](design.md) §19。

一次运行有两个 agent 会话：规格会话和绘图会话（见 [architecture.md](architecture.md)），每个会话都新建一个 planner。所有 planner 都不设轮数、时长、花费上限，会话只在 agent 自己结束时停（design §5）。

## 两个 planner

| planner | 用途 | 启动方式 | 三条强制规则 |
| --- | --- | --- | --- |
| `pi`（默认） | 真实运行 | 在 pi 里输入 `/figo-paper`，pi 扩展（`pi/`）把 figo 作为子进程启动：`figo new|resume … --planner pi` | pi 事件：`tool_call`、`tool_result`、`agent_before_settle`（见 [pi.md](pi.md)） |
| `scripted` | 离线测试和演示：无模型，按阶段回放脚本里的工具调用 | `--planner scripted` | 只调用 harness 工具 |

- **`pi`**：扩展与 figo 通过子进程的 stdin、stdout 通信，每行一个 JSON 对象；工具注册成 pi 的原生工具，领域说明替换本阶段的系统提示词。通道的细节、三条规则对应的事件、`PiPlanner`、`BridgeAsker` 见 [pi.md](pi.md)。在普通终端里（stdin 是 TTY）直接跑 `--planner pi` 会被拒绝，提示去 pi 里用 `/figo-paper`。
- **`scripted`**：脚本是每个阶段一组步骤，直接调用 toolkit；没有人可问，所以澄清问题走默认答案。
- **提问**：pi 下由用户在 pi 的对话框里回答（`BridgeAsker`）；`--no-ask` 取推荐答案（`DefaultAsker`）；scripted 运行不问任何人。
- **视觉评审**：`Planner.consultant()` 开一次性的评审会话，只有 `pi` 提供：扩展用 pi 当前选中的模型看渲染图。`scripted` 的运行没有评审。
- **运行记录**：`result.json` 里的 `model` 来自 planner 报告的统计（`planner_stats`）。

## 三条强制规则

| 规则 | pi 的实现 |
| --- | --- |
| 改后自动采集 | `tool_result`：`write`、`edit` 成功后调用 `Toolkit.after_edit` 记一个版本，把没过的检查项附在结果后面 |
| 门槛不过就打回 | `agent_before_settle`：调用 `Toolkit.before_stop`，门槛没过就把没过的项作为消息发回并继续 |
| 规格和版本记录只读 | `tool_call`：路径走 `Toolkit.guard_edit`（写）和 `Toolkit.guard_read`（读），越界就拦下 |

- 三处共用同一个 `FileAccess`：能写的只有 `figure.svg`、`assets/`、`notes/` 和冻结之前的规格；能读的只有素材包和绘图指南。读的限制也让测评运行拿不到素材包外面没遮过的原文。
- `finish` 和 `agent_before_settle` 共用一个打回计数，一个会话最多打回三次（`MAX_GATE_REFUSALS`）。之后放行，素材包标"待你判定"。
- `--allow-bash` 给 agent 开 Bash。Bash 不经过这些钩子，规则会变弱，一般不要开。

## 新增 planner

需要时再加，接口很小：新建 `figo/planner/<name>.py`，实现 `Planner.solve` 和 `from_context`；以 `toolkit.finish_result` 作为 finish 的唯一来源；有钩子的接上 `guard_edit`、`guard_read`、`after_edit`、`before_stop`，没有的每轮结束后调用 `before_stop`，返回消息就再来一轮；用 `runtime.TranscriptWriter` 记 transcript；在 `registry.py` 的 `PLANNERS` 里加一行，并补离线测试。
