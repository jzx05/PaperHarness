# 接入 agent

Figo 把 agent 和环境之间的契约收窄成一件事：**判定一律由 toolkit 记录。** `finish`、门槛、revision、工具调用计数、打回次数都在 toolkit 一侧记录，不需要去解析 agent 的输出格式。

2026-11-25 起，planner 只剩 `pi`：`figo/planner/pi.py`，扩展与 figo 通过子进程的 stdin、stdout 通信。Claude Code、Codex、DeepSeek Harness 三个后端和 `scripted`（离线重放后端）都已删除；测试离线跑时用一个只存在于 `tests/` 的假 planner（`tests/unit_tests/fake_planner.py`）和一个假扩展通道，不占产品代码。原因见 [design.md](design.zh-CN.md) §19。

`/figo-paper` 有两个 agent 会话：规格会话和风格会话；可编辑 SVG 由 `/figo-edit` 的重建会话画（见 [architecture.md](architecture.zh-CN.md)）。每个会话都新建一个 planner。所有 planner 都不设轮数、时长、花费上限，会话只在 agent 自己结束时停（design §5）。

## planner

| planner | 用途 | 启动方式 | 三条强制规则 |
| --- | --- | --- | --- |
| `pi` | 真实运行，也是唯一的后端 | 在 pi 里输入 `/figo-paper`、`/figo-edit` 或 `/figo-poster`，pi 扩展（`pi/`）把 figo 作为子进程启动 | pi 事件：`tool_call`、`tool_result`、`agent_before_settle`（见 [pi.md](pi.zh-CN.md)） |

- **通道**：扩展与 figo 通过子进程的 stdin、stdout 通信，每行一个 JSON 对象；工具注册成 pi 的原生工具，领域说明替换本阶段的系统提示词。细节见 [pi.md](pi.zh-CN.md)。
- **不在 pi 里**：这几个命令都标了 `runs_in_pi`，在普通终端里（stdin 是 TTY）直接跑会被拒绝，提示去 pi 里用对应的斜杠命令。
- **提问**：由用户在 pi 的对话框里回答（`BridgeAsker`）；`--no-ask` 取推荐答案（`DefaultAsker`）。
- **看图咨询**：`PiPlanner.consultant()` 开一次性的咨询会话，扩展用 pi 当前选中的模型看图回答（修改阶段的看图检查、海报的忠实性审查）。
- **运行记录**：`result.json` 里的 `model` 来自 planner 报告的统计（`planner_stats`）。`claims` 按顺序记下 agent 每一次说自己做完了：是调用 `finish` 还是直接结束这一轮，门槛判的是哪个修订，过没过、哪些类没过，以及之后的结果（被门槛退回 `refused`、门槛过了但被评审意见退回 `critique`、停下 `stopped`）。和 `verdict` 对照，能看出 agent 说“完成”有多少次说早了。

## 三条强制规则

| 规则 | pi 的实现 |
| --- | --- |
| 改后自动采集 | `tool_result`：`write`、`edit` 成功后调用 `Toolkit.after_edit` 记一个版本，把没过的检查项附在结果后面 |
| 门槛不过就打回 | `agent_before_settle`：调用 `Toolkit.before_stop`，门槛没过就把没过的项作为消息发回并继续 |
| 规格和版本记录只读 | `tool_call`：路径走 `Toolkit.guard_edit`（写）和 `Toolkit.guard_read`（读），越界就拦下 |

- 三处共用同一个 `FileAccess`：能写的只有 `figure.svg`、`assets/`、`notes/` 和冻结之前的规格；能读的只有素材包和绘图指南。读的限制也让遮挡运行（`--mask`）拿不到素材包外面没遮过的原文。
- `finish` 和 `agent_before_settle` 共用一个打回计数，一个会话最多打回五次（`MAX_GATE_REFUSALS`）。之后放行，素材包标"待你判定"。
- `--allow-bash` 给 agent 开 Bash。Bash 不经过这些钩子，规则会变弱，一般不要开。

## 新增 planner

需要时再加，接口很小：新建 `figo/planner/<name>.py`，实现 `Planner.solve` 和 `from_context`；以 `toolkit.finish_result` 作为 finish 的唯一来源；有钩子的接上 `guard_edit`、`guard_read`、`after_edit`、`before_stop`，没有的每轮结束后调用 `before_stop`，返回消息就再来一轮；用 `runtime.TranscriptWriter` 记 transcript；改 `planner/base.py` 的 `build_planner` 让它返回新后端，并补离线测试。
