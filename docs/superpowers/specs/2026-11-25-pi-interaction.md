# pi 交互体验设计

日期：2026-11-25。状态：已确认，待实现（M1）。

> 2026-11-26：M1 的一行 status 和 footer 已由 A 里程碑取代，见
> [2026-11-26-pi-long-run.md](2026-11-26-pi-long-run.md)；下面的 M1 文字保留为
> 当时的决定记录。

## 目标

让 Figo 在 pi 里的长跑“看得见、停得掉、答得清楚、看起来克制”。用户不必读日志或猜进度，就能知道当前阶段、在等什么、已经花了多久和多少钱，并能安全地停下、取消或恢复。

非目标：模型与成本优化、生成图和 `report.md` 的文件版式、多用户并发。生成图本身不改。

## 范围

- 同时改 pi 扩展（`pi/figo/`）和 `figo/planner/pi.py` 的 JSON-lines 协议；CLI 和回放 planner 不受影响。
- 三个命令共用同一套交互：`/figo-paper` 是验收主场景，`/figo-edit`（reconstruct/revise）和 `/figo-poster` 也必须覆盖。
- 每个 pi 会话同时只允许一个 figo run；再启动时提示 stop/replace。

## 里程碑

- **M1（本设计计划的实现范围）**：事件消费、心跳、停止、对话框、status 行、文本 summary。
- **M2**：dashboard（3 行固定版式）、视觉层、候选图、窄终端降级、30 秒 warning 色。

## 可见性与事件

- 扩展消费所有现有事件：`stage / drawing / candidate / candidates / blueprint / session / result / summary`，以及当前被丢掉的 `tool / revision / gate / reference`。
- 工具事件做节流；显示人话摘要（“正在绘制 node-memory”“读取技能”），工具名次要，不显示原始 JSON/参数。
- 规则：预计超过 5 秒的步骤必须有 `stage`。补齐 poster、reconstruct、revise 等静默点。
- 心跳：扩展侧 1 秒 ticker；超过 5 秒无事件时显示“在等什么”（模型、图片模型、导出、用户回答）；状态行持续更新 elapsed。
- 门禁/修订的阻塞项实时提示；完整 findings 留到结束 summary。
- 验收自动检查：连续静默不超过 30 秒。

## 控制

- 停止：1 秒内 ack 显示 `stopping` → SIGINT → 5 秒未退强杀 → 显示结果和恢复命令。
- 对话框：不设超时；显示 `waiting for you`；Esc = 取消当前 run（不采用推荐答案），pack 保留在最后一个完成的状态，提示 `/figo-paper <pack>` 继续。
- 恢复：检测到未完成 pack 时弹 `Resume / Start new / Archive`；只从已有的阶段/回答继续，不做 mid-phase checkpoint。Archive 在 `pack.json` 记 `archived: true`，pack 选择器隐藏它。
- 崩溃/失败：持久 error card，一行原因 + 下一步，status 显示 `error`；不打堆栈。最后几行日志留在 pack 的 `figo.log`。
- `/figo-ask` 和 review 阶段同样有状态与心跳。

## 自动 / 手动模式

- `/figo-mode [auto|manual]`，默认 `manual`；按当前 pi 会话生效。
- `auto`：figo 的每个询问都直接取推荐答案，不打开对话框；transcript 写一条 `Auto answer: <问题> → <答案>`，方便事后检查。`figo` 仍记录 `accepted_default`。
- footer 一直显示模式：`manual` 是灰色 `⏸ manual mode on (f2 to cycle)`，`auto` 是黄色 `⏵⏵ auto mode on (f2 to cycle)`；`f2` 切换。pi 没有占用 `f2`，SSH 下也能传，macOS 上不会像 Option 组合键那样变成字符；`shift+tab` 已用于 thinking level，`Alt+M` 和 Ctrl 组合键在终端里不可靠。
- `auto` 不自动执行 `decide`、`archive`、`/figo-stop`，也不绕过 gate；这些始终是显式动作。
- `manual`：当前行为，等待用户回答；Esc 取消 run。

## 信息与视觉（M1 只做 status 行和文本 summary）

- status 一行：`figo · <step> · <elapsed> · $<cost> · /figo-stop`。同一信息只出现一次。
- 结束 summary：verdict、耗时、成本、产出文件、前 3 条关键 finding、`report.md` 路径。
- M2 的 dashboard：3 行固定高度——阶段清单；当前动作（静默时 `waiting on ...`）；blueprint 时 `candidates n/total · best`，否则 `last: ...`。elapsed/cost 只在 status，dashboard 不重复。
- M2 视觉：pi 主题 token + 一个 figo 蓝/青 accent + 成功/警告/错误语义色；无 emoji；256 色可用，不依赖真彩色；80 列优先丢候选和 cost，再丢最近事件。
- “优雅” = 克制（不重复、不闪、不刷日志）+ 层次（一眼状态、细节按需）+ 一致（间距/颜色/术语）+ 低调心跳。

## 阶段词汇

面向用户、英文、稳定；子步骤只在 `/figo-status` 展开。

- `/figo-paper`：`prepare · spec · blueprint · draw · review · gate · export`
- `/figo-edit`：`prepare · plan · draw · check · export`
- `/figo-poster`：`prepare · fill · review · gate · export`

## 验收

- `/figo-paper` 全流程（含 blueprint 长等待 + stop）；`/figo-edit` reconstruct；`/figo-poster` fill。
- 80 列终端和 SSH/无真彩色各看一遍。
- 第一状态 1 秒内可见；stop ack 1 秒内、2 秒内退出（强杀兜底 5 秒）；连续静默不超过 30 秒。
- 基线：`20261125-edit-2302-03004-3`（reconstruct 18.9 分钟）+ 一次 `/figo-paper` 全流程。
