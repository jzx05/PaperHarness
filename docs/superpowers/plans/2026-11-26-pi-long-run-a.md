# pi 长跑陪伴（A）实现计划

> **For agentic workers:** Use superpowers:executing-plans or TDD. Steps use
> `- [x]` syntax. The design is [the A spec](../specs/2026-11-26-pi-long-run.md).

**Goal:** 让 figo 的长跑可感知、可停、可查；footer 改用 `setFooter`，不再
改 node_modules。

**Architecture:** 全部在 pi 扩展（`pi/figo/`）；唯一的 Python 改动是只读的
`figo status --json <pack>`，复用 `pipeline.progress` 和 `Pack`。TUI 专属
（`setFooter`、`setTitle`、OSC/toast）用 `ctx.mode === "tui"` 守住；RPC 继续
用 `setStatus`，让现有 e2e 不改协议。

**Spec:** `docs/superpowers/specs/2026-11-26-pi-long-run.md`

## Global constraints

- 产品文字英文；注释说明 why，不叙述 what。
- 不打印/记录 key；通知内容只取 pack、phase、问题首行、错误首行。
- 所有定时器在 run 结束、`/figo-stop`、`session_shutdown` 清理。
- TUI 功能在 RPC/print 下必须是 no-op，不能污染 RPC 的 JSON stdout。
- pi 固定 1.6.0；`FooterComponent` 是导出类但构造参数是 `AgentSession`，
  用适配器提供它读的字段，并在注释里写明这个 pin。

## Tasks

### 1. footer

- [x] `pi/figo/footer.ts`：`installFooter(ctx, state, line)`，用
  `ctx.ui.setFooter`；适配 `FooterComponent`（`getGitBranch: () => null`，
  `getExtensionStatuses` 只返回一个合成行），保留 pi 的三行。
- [x] `pi/figo/tests/footer.test.ts`：纯 `figoLine(state)` / 宽度裁剪测试。
- [x] `index.ts`：session_start 安装；ticker 每秒 `requestRender`；mode/step/
  job 变化时请求重绘；RPC 不动。
- [x] 旧 `figo-mode`/`figo-run`/`figo-job` setStatus 保留给 RPC 和测试。

### 2. title

- [x] `pi/figo/title.ts`：纯 `formatTitle(state)`；运行、等待、暂停、错误、
  空闲五种。
- [x] `pi/figo/tests/title.test.ts`。
- [x] `index.ts`：TUI 下每秒 `setTitle`；start/ask/stop/end/session_start
  更新；shutdown 恢复基础标题。

### 3. notify

- [x] `pi/figo/notify.ts`：channel 选择、OSC 777/99、Windows toast 脚本、
  bell 回退；`execFile` 调 powershell，单引号转义，控制字符过滤。
- [x] `pi/figo/tests/notify.test.ts`：通道、转义、消息裁剪。
- [x] `index.ts`：等待回答（manual）、失败、完成三种事件各一次；
  `notifyOn` 状态和 `/figo-notify [on|off]`；auto 答案不发；stop 不发。

### 4. `/figo-status`

- [x] `figo/cli/groups/figure.py`：只读 `status` 解析器 + `_status`，输出
  pack/status/next/sessions/brief/blueprint/render/report/figure/exports/
  gate/findings/log/pi_session/archived。
- [x] `tests/unit_tests/figo/cli/test_status.py`：一个 pack 的 JSON 输出；
  无 renderer、无网络。
- [x] `pi/figo/index.ts`：`/figo-status [pack]`；运行中用内存状态 + 最近
  3 个事件；暂停/完成调 `figo --json status`；无参数按当前 run → 暂停
  pack → 选择器。
- [x] e2e：运行中 `/figo-status` 的 note；一个完成 pack 的 note。

### 5. Esc

- [x] `index.ts` 的 `asked()`：取消后 `select("Cancel the whole run?", ["Keep
  waiting", "Cancel run"])`；Keep waiting 重开同一问题（不重复写 body /
  images 的 note）；Cancel run 才 `stopTask("cancelled")`。
- [x] 更新 `test_escaping_a_question_cancels_the_run`，新增 Keep waiting 的
  e2e。

### 6. TUI smoke test

- [x] `tests/e2e_tests/test_pi_tui.py`：pty 启动真实 TUI（faux 模型、临时
  HOME），断言 footer 无分支、`manual mode on`、F2 后 `auto mode on`、80 列。
  没有 pty/pi 时 skip。

### 7. docs + verification

- [x] `docs/pi.md`：footer、标题、通知、`/figo-status`、Esc、`/figo-notify`。
- [x] `npm run check && npm test`；`pytest tests/unit_tests`；
  `pytest tests/e2e_tests/test_pi_extension.py tests/e2e_tests/test_pi_poster.py tests/e2e_tests/test_pi_tui.py`。
- [x] 报告真实 TUI 演示步骤，等用户确认后提交。

## Acceptance

见 spec 的“验收”。重点：RPC e2e 不变；TUI 无分支；Esc 不再误杀；通知只在
三种事件；`figo status --json` 只读。
