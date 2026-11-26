# pi 长跑陪伴（A）

日期：2026-11-26。状态：已实现，自动测试通过，用户确认提交。后续 B/C/D 见
[2026-11-26-pi-bcd.md](2026-11-26-pi-bcd.md)。上一份交互设计见
[2026-11-25-pi-interaction.md](2026-11-25-pi-interaction.md)；这份是它的 A
里程碑，后面依次做 B（选图原生 UI）、C（pi 原生整合）、D（交付闭环）。

## 目标

让 figo 的长跑在离开终端时也能感知、能停、能查状态；同时把 footer 从
node_modules 补丁改成 pi 的 `setFooter`，避免升级时丢失。

## 已定

- **顺序**：A → B → C → D。
- **终端标题**：运行中 `figo · <phase> · <elapsed>`，每秒更新，无 spinner；
  等你回答 `figo waiting · <pack>`；暂停 `figo paused · <pack>`；错误
  `figo error · <pack>`；空闲恢复 pi 原标题。
- **通知**：只在等你回答、失败、完成（含 `needs_decision`）时发；auto
  自动答掉的问题不发，用户主动 stop 不发。通道自动选：WSL / Windows
  Terminal 用 Windows toast；Kitty 用 OSC 99；其他用 OSC 777；不支持时退回
  bell。默认开，提供会话级 mute。
- **`/figo-status [pack]`**：运行中显示阶段、elapsed、agent cost、gate、
  最近 3 个事件、等待的问题、下一步、report/log/session 路径；暂停或完成
  的 pack 从 `pack.json` / progress 读；无参数按当前 run → 当前会话暂停的
  pack → pack 选择器。用 transcript note 展示，不显示原始 JSON/参数。
- **footer**：用 `ctx.ui.setFooter` 替换内置 footer，保留 pwd/session、
  token/context、model/thinking 三行，去掉 git 分支；figo 行是
  `⏸ manual mode on (f2 to cycle) · figo · <phase> · <elapsed>`，auto 为
  黄色；有后台 job 时在行尾附 job 最后一行，宽度不够先丢 job；不显示
  agent cost 和 `/figo-stop`，它们在 `/figo-status`。
- **Esc**：对话中按 Esc 弹 `Cancel the whole run?`；`Keep waiting` 回到同一
  问题，`Cancel run` 才停 run；Esc 永远不等于推荐答案。
- **Auto**：保持两级 `manual` / `auto`；auto 对所有问题（含蓝本候选）取推荐。
- **花费**：不加生图前确认；status/summary 的 cost 标成 agent/planner cost；
  图片模型成本未计入。

## 不做（本轮）

- 生图前确认或预算上限（Q4.C）。
- 三级 auto、auto 只答文字。
- `/figo-view`、`/figo-export`、`/figo-revise`、运行历史（D）。
- 侧模型配置、tool renderer、图片模型成本（C）。

## 验收

- 真实 TUI：footer 没有 `(<branch>)`；F2 能切 auto/manual；80 列不截断
  figo 行；`/figo-status` 能看到运行中和暂停的 pack。
- 等待回答、失败、完成各发一次通知；auto 自动答的问题不发；`/figo-notify
  off` 后不发。
- Esc 弹确认；`Keep waiting` 回到问题并继续；`Cancel run` 停 run。
- RPC e2e 仍通过；fixture 不需要网络或 key。
- `figo status --json <pack>` 只读，不启动 renderer、不调模型。
