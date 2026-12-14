# pi 交互体验 M1 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 `/figo-paper`、`/figo-edit`、`/figo-poster` 在 pi 里始终可见、可停、可取消、可恢复，并在结束时给出一张紧凑的文本 summary。

**Architecture:** figo 继续通过 JSON-lines 与 pi 扩展通信；Python 侧补齐 `stage` 事件和 summary 字段，TypeScript 侧消费全部事件、维护一行 status 和 1 秒心跳、实现停止/取消/恢复。M1 不新增 dashboard；视觉层在 M2。

**Tech Stack:** TypeScript（pi 扩展，无构建）、Python 3.12（figo 管道/CLI）、`node --test`（纯 TS 格式化与状态机）、pytest + pi RPC + scripted faux model（集成，离线）。语言按职责选：扩展的显示/控制逻辑用 TypeScript，管道事件和 CLI 用 Python。

**Spec:** `docs/superpowers/specs/2026-11-25-pi-interaction.md`

**Status:** M1 executed on branch `pi-interaction-m1` (implementation `141eee9` → `e04a31d`, review fixes `2164da8`). `pytest tests/unit_tests tests/e2e_tests` → 585 passed; `ruff check .`, `tsc --noEmit`, and `npm test` pass. The checkboxes below are the original plan; execution followed them with the rulings recorded in the session ledger (the notable ones are summarized in the final handoff). This milestone still needs the real pi demo before it is merged to `main`.

## Global Constraints

- Linux 优先；文本显式 UTF-8；路径用 `pathlib`；支持非 ASCII 路径。
- 产品文本用英文：status、note、对话框标题和选项。
- 测试离线：不联网、不调模型；pi 用 `tests/fixtures/pi_scripted_model.ts`，浏览器用 Playwright/Chrome。
- 不记录、不打印任何 key 或 token；`models.json` 只在 `~/.pi/agent/`。
- 同一信息只出现一次；status 必须是一行，过滤 CR/LF/TAB，不显示原始 JSON/参数。
- 所有定时器在 figo 退出、`/figo-stop`、`session_shutdown` 时清理。
- 不弱化或删除失败测试；每个改动先写失败测试。
- 提交信息用 Conventional Commits：`feat(pi): ...`、`feat(session): ...`、`fix(pi): ...`。

## Review Focus

1. **Esc 不能等于同意**：对话框返回 `undefined` 时必须取消整个 run，不得返回推荐答案。
2. **停止不能挂住**：1 秒内 ack、SIGINT、5 秒强杀；子进程退出后清理定时器，不留孤儿。
3. **静默不能无心跳**：1 秒 ticker 在没有事件时仍更新 elapsed；退出/切换 session 后停止。
4. **status 不能破坏 footer**：单行、去控制字符、无原始工具参数；未测量为空的字段不显示。
5. **恢复不能误接**：未完成 pack 必须显式选择；`passed`/`archived` pack 不出现在选择器；取消后 pack 保留。

---

### Task 1: 补齐 stage 事件

**Files:**
- Create: `figo/session/events.py`
- Modify: `figo/figure/pipeline.py:309-316,350-379`
- Modify: `figo/poster/session.py:13-33`
- Modify: `figo/edit/pipeline.py:56-92`
- Test: `tests/unit_tests/figo/session/test_events.py`（新建）
- Test: `tests/unit_tests/figo/edit/test_pipeline.py`（新建）
- Test: `tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi`
- Test: `tests/e2e_tests/test_pi_poster.py::test_poster_fills_a_card_in_pi`

**Interfaces:**
- Produces: `figo.session.events.Emit = Callable[[str, Any], None]`
- Produces: `enter(events: Emit | None, stage: str) -> None`
- Produces: `leave(events: Emit | None, stage: str) -> None`
- Emits: `("stage", {"stage": <name>})` and `("stage", {"stage": <name>, "done": True})`.
- Stage names used here: `spec`, `fill`, `edit`, `reconstruct`.

- [ ] **Step 1: Write the failing helper test**

`test_stage_events_carry_the_name_and_done` asserts `enter` emits `("stage", {"stage": "spec"})` and `leave` emits `("stage", {"stage": "spec", "done": True})`; `test_no_events_means_no_calls` calls both with `None`.

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/pytest tests/unit_tests/figo/session/test_events.py -v`
Expected: FAIL — `ModuleNotFoundError: figo.session.events`.

- [ ] **Step 3: Implement the helper**

Create `figo/session/events.py` with `Emit`, `enter`, `leave` exactly as above; no other behavior.

- [ ] **Step 4: Use it in the figure pipeline**

In `figo/figure/pipeline.py`:
- Replace the private `_enter`/`_end` with imports of `enter`/`leave`.
- Add `enter(events, "spec")` immediately before `write_spec(...)`.
- On the `not pack.spec_frozen` early return, call `leave(events, "spec")` before returning.
- Keep the existing `blueprint` and `deliver` stages; replace `_enter("blueprint")`/`_end("blueprint")` with `enter(events, "blueprint")`/`leave(...)`.
- `_enter("run")` becomes `enter(events, "prepare")`; leave the outer stage open (the run ends with the process).

- [ ] **Step 5: Use it in poster and edit**

In `figo/poster/session.py::fill_session`, before `agent.solve(...)` call `enter(events, "fill")`, after it `leave(events, "fill")` (use `try/finally` so a failure still closes it).

In `figo/edit/pipeline.py::run`, wrap the branch:
- `mode in (EDIT, BOTH)`: `enter(events, "edit")`, run `_revise`, `leave(events, "edit")`.
- `mode in (SVG, BOTH)`: `enter(events, "reconstruct")`, run `_reconstruct`, `leave(events, "reconstruct")`.
Use `try/finally` for both.

- [ ] **Step 6: Test the edit stages without a renderer**

Create `tests/unit_tests/figo/edit/test_pipeline.py` with two tests, using `SimpleNamespace(root=tmp_path)` as the pack and monkeypatching `_reconstruct`/`_revise` to call `enter`/`leave` and return `{}`:
- `test_reconstruct_announces_its_stage`: `run(..., svg_only=True, ...)` emits `("stage", {"stage": "reconstruct"})` and the `done` event.
- `test_revise_announces_its_stage`: `run(..., asker=None, svg_only=False, ...)` emits `("stage", {"stage": "edit"})`.
`asker=None` makes `ask_mode` return `EDIT` without asking.

- [ ] **Step 7: Extend the e2e assertions**

In `test_paper_runs_the_spec_phase_in_pi`, collect `setStatus` events while running; assert at least one status text contains `spec` (it will be `spec phase` or `spec`).
In `test_poster_fills_a_card_in_pi`, collect `setStatus` events; assert at least one text contains `fill`.

- [ ] **Step 8: Run the focused tests**

Run: `.venv/bin/pytest tests/unit_tests/figo/session/test_events.py tests/unit_tests/figo/edit/test_pipeline.py tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi tests/e2e_tests/test_pi_poster.py -v`
Expected: PASS.

- [ ] **Step 9: Commit**

```bash
git add figo/session/events.py figo/figure/pipeline.py figo/poster/session.py figo/edit/pipeline.py tests/unit_tests/figo/session/test_events.py tests/unit_tests/figo/edit/test_pipeline.py tests/e2e_tests/test_pi_extension.py tests/e2e_tests/test_pi_poster.py
git commit -m "feat(session): announce every long step"
```

---

### Task 2: status 行与 1 秒心跳

**Files:**
- Create: `pi/figo/status.ts`
- Create: `pi/figo/tests/status.test.ts`
- Modify: `pi/package.json`（test script 加入 `figo/tests/*.test.ts`）
- Modify: `pi/figo/index.ts:95-122,252-293,406-423`
- Modify: `tests/fixtures/pi_scripted_model.ts:13-36`
- Test: `tests/e2e_tests/test_pi_extension.py`（心跳与 waiting 的集成测试）

**Interfaces:**
- Produces: `formatElapsed(ms: number): string` → `8s`, `2m13s`, `1h02m`.
- Produces: `formatStatus(state: StatusState, now: number): string` → `figo · <step> · <elapsed> · $<cost> · /figo-stop`; one line, control chars collapsed.
- Produces: `class StatusLine` with `start(step)`, `step(text)`, `event()`, `waiting(text | undefined)`, `cost(usd)`, `tick()`, `clear()`; constructor takes `(set, now = Date.now)` so tests drive a fake clock.
- Produces: `class Ticker` with `start()`/`stop()`; interval 1000 ms.
- `StatusLine.tick()`: if `now - lastEventAt > 5000` and no explicit waiting and not stopping, render `waiting on <target>`; `waitingFor(step)` maps `blueprint|drawing` → `image model`, `export|deliver` → `export`, `spec|draw|fill|review` → `model`, else `model`.

- [ ] **Step 1: Write the failing TypeScript unit test**

Create `pi/figo/tests/status.test.ts`:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { StatusLine, Ticker, formatElapsed, formatStatus } from "../status.ts";

test("elapsed is short and exact", () => {
  assert.equal(formatElapsed(8_000), "8s");
  assert.equal(formatElapsed(133_000), "2m13s");
  assert.equal(formatElapsed(3_723_000), "1h02m");
});

test("status is one clean line", () => {
  const text = formatStatus(
    { step: "draw\n\tfigure", startedAt: 0, lastEventAt: 0, cost: 0.42 },
    133_000,
  );
  assert.equal(text, "figo · draw figure · 2m13s · $0.42 · /figo-stop");
});

test("a silent run turns into waiting, and an event clears it", () => {
  let now = 0;
  const seen: (string | undefined)[] = [];
  const line = new StatusLine((text) => seen.push(text), () => now);
  line.start("spec");
  now = 1_000;
  line.tick();
  now = 6_000;
  line.tick();
  assert.match(seen.at(-1)!, /waiting on model/);
  now = 31_000;
  line.tick();
  assert.match(seen.at(-1)!, /31s/);
  line.event();
  line.tick();
  assert.match(seen.at(-1)!, /spec/);
});

test("stopping the ticker stops the clock", (t) => {
  t.mock.timers.enable({ apis: ["setInterval"] });
  let ticks = 0;
  const ticker = new Ticker(1000, () => ticks++);
  ticker.start();
  t.mock.timers.tick(3000);
  ticker.stop();
  t.mock.timers.tick(3000);
  assert.equal(ticks, 3);
});
```

- [ ] **Step 2: Run it to verify it fails**

Run: `cd pi && npm test`
Expected: FAIL — `Cannot find module '../status.ts'`.

- [ ] **Step 3: Implement `status.ts` and enable the test**

Create `pi/figo/status.ts` with the interfaces above. Update `pi/package.json`:

```json
"test": "node --test figo/tests/*.test.ts voice/tests/*.test.ts"
```

`formatStatus` builds `figo · ${step} · ${formatElapsed(now - startedAt)} · $${cost.toFixed(2)} · /figo-stop`; if `stopping`, step is `stopping`. Sanitize `step` with `.replace(/[\r\n\t]+/g, " ").replace(/\s+/g, " ").trim()`.

- [ ] **Step 4: Run the TypeScript test**

Run: `cd pi && npm test`
Expected: PASS.

- [ ] **Step 5: Wire it into `index.ts`**

- Replace the local `status(text)` helper with a `StatusLine` whose setter is `ui?.ui.setStatus("figo", text)`.
- On `start(...)`: `statusLine.clear(); statusLine.start(first); ticker.start()`.
- On `task.exited`: `statusLine.clear(); ticker.stop()`.
- On `session_shutdown`: `ticker.stop()`.
- On every `event` notification: `statusLine.event()` before/after `shown(...)`.
- On `message_end`: `statusLine.cost(spent + (phase?.stats.total_cost_usd ?? 0))`.
- On `asked`: `statusLine.waiting("waiting for you")`; in `finally`, `statusLine.event()`.
- On `reviewed`: `statusLine.step(title ?? "visual review")` before `consult`, `statusLine.event()` after.
- On `/figo-ask`: `statusLine.step("answering your question")` before `answer(ctx, ...)`, then `statusLine.cost(...)` and `statusLine.event()` in `finally`.
- On `session` request: `statusLine.step(`${request.phase} phase`)`.
- On `shown("stage")`: `statusLine.event(); statusLine.step(data.stage)` (done events do not clear the step).

- [ ] **Step 6: Add the e2e heartbeat test**

In `tests/fixtures/pi_scripted_model.ts`, add a first-response delay:

```ts
const delayMs = Number(process.env.FIGO_FAUX_DELAY_MS ?? 0);
const streamSimple = faux.streamSimple;
let first = true;
faux.streamSimple = async (...args: any[]) => {
  if (first && delayMs) {
    first = false;
    await new Promise((resolve) => setTimeout(resolve, delayMs));
  }
  return streamSimple(...args);
};
```

(Place it before `pi.registerProvider`.)

In `tests/e2e_tests/test_pi_extension.py`, add:

```python
def test_the_status_line_ticks_while_the_model_waits(tmp_path, home):
    running = Pi(tmp_path, env={"FIGO_FAUX_DELAY_MS": "6000"})
    try:
        running.send(
            {
                "id": "1",
                "type": "prompt",
                "message": f"/figo-paper {IDEA} --no-ask --stop-after-spec",
            }
        )
        statuses = []
        for event in running.events():
            if event.get("method") == "setStatus" and event.get("statusText"):
                statuses.append((time.monotonic(), event["statusText"]))
            if (
                any("waiting on model" in text for _, text in statuses)
                and len(statuses) >= 4
            ):
                break
    finally:
        running.close()
    waits = [t for t, text in statuses if "waiting on model" in text]
    assert len(waits) >= 2
    gaps = [b - a for a, b in zip(waits, waits[1:])]
    assert max(gaps) < 2.0
```

- [ ] **Step 7: Add the `waiting for you` assertion**

Extend `test_a_long_question_keeps_its_dialog_short`: after the first `select` event, keep reading until a `setStatus` text contains `waiting for you`; assert it appears before the answer. (Send the answer only after seeing it.)

- [ ] **Step 8: Run the focused tests**

Run: `cd pi && npm test` and `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py -k "status_line or long_question" -v`
Expected: PASS. (The 30-second silence rule is covered by the fake-clock TS test; no 31-second e2e test.)

- [ ] **Step 9: Commit**

```bash
git add pi/figo/status.ts pi/figo/tests/status.test.ts pi/package.json pi/figo/index.ts tests/fixtures/pi_scripted_model.ts tests/e2e_tests/test_pi_extension.py
git commit -m "feat(pi): tick a live status line"
```

---

### Task 3: 消费 tool / revision / gate / reference 事件

**Files:**
- Create: `pi/figo/events.ts`
- Create: `pi/figo/tests/events.test.ts`
- Modify: `pi/figo/index.ts:195-213`
- Test: `tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi`
- Test: `tests/e2e_tests/test_pi_poster.py::test_poster_fills_a_card_in_pi`

**Interfaces:**
- Produces: `describeTool(event: {tool: string; arguments?: unknown; error?: string | null}): string`
- `shown("tool", data)`: `statusLine.step(describeTool(data))`, throttled to one update per 400 ms; the trailing call shows the last tool.
- `shown("revision", data)`: `statusLine.step("revision " + data.revision + (data.passed ? " passed" : " failed"))`.
- `shown("gate", data)`: `statusLine.step(data.passed ? "gate passed" : `gate ${data.counts?.error ?? 0} errors`)`; when passed, `note(pi, {title: "Gate passed"})`.
- `shown("reference", data)`: `note(pi, {title: "Reference chosen", lines: [data.image]})`; `statusLine.step("reference chosen")`.

- [ ] **Step 1: Write the failing TypeScript unit test**

Create `pi/figo/tests/events.test.ts`:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { describeTool } from "../events.ts";

test("tool names become short actions", () => {
  assert.equal(describeTool({ tool: "read_skill" }), "reading a skill");
  assert.equal(describeTool({ tool: "confirm_brief" }), "confirming the brief");
  assert.equal(describeTool({ tool: "set_attributes" }), "styling the figure");
  assert.equal(describeTool({ tool: "render" }), "rendering the figure");
  assert.equal(describeTool({ tool: "some_new_tool" }), "some new tool");
});

test("a failed tool says so", () => {
  assert.equal(describeTool({ tool: "render", error: "boom" }), "rendering the figure (failed)");
});
```

- [ ] **Step 2: Run it to verify it fails**

Run: `cd pi && npm test`
Expected: FAIL — `Cannot find module '../events.ts'`.

- [ ] **Step 3: Implement `describeTool`**

Map the figo tool names to short English phrases:
`read_skill` → `reading a skill`; `confirm_brief` → `confirming the brief`; `ask_user` → `asking you a question`; `write_text_file`/`write` → `editing the figure`; `render` → `rendering the figure`; `preview_layout` → `previewing the layout`; `submit_layout` → `submitting the layout`; `set_attributes` → `styling the figure`; `place_icon` → `placing an icon`; `place_formulas` → `typesetting formulas`; `generate_asset` → `generating a picture`; `finish` → `finishing`; default: tool name with `_` → space.
If `event.error`, append ` (failed)`.

- [ ] **Step 4: Run the TypeScript test**

Run: `cd pi && npm test`
Expected: PASS.

- [ ] **Step 5: Write the failing e2e assertions**

In `test_paper_runs_the_spec_phase_in_pi`, collect `setStatus` texts; assert one contains `reading a skill` and one contains `confirming the brief` (the scripted model calls `read_skill` and `confirm_brief`, both figo tools).
In `test_poster_fills_a_card_in_pi`, collect statuses; assert one contains `gate passed`.

- [ ] **Step 6: Run them to verify they fail**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi tests/e2e_tests/test_pi_poster.py -v`
Expected: FAIL — those statuses never appear.

- [ ] **Step 7: Wire the event branches**

Add the branches to `shown(...)` in `index.ts`; use a small `lastToolAt`/`setTimeout` throttle (clear the trailing timer on exit).

- [ ] **Step 8: Run the focused tests**

Run: `cd pi && npm test` and `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi tests/e2e_tests/test_pi_poster.py -v`
Expected: PASS.

- [ ] **Step 9: Commit**

```bash
git add pi/figo/events.ts pi/figo/tests/events.test.ts pi/figo/index.ts tests/e2e_tests/test_pi_extension.py tests/e2e_tests/test_pi_poster.py
git commit -m "feat(pi): show the events figo already sends"
```

---

### Task 4: 停止：ack、SIGINT、5 秒强杀

**Files:**
- Modify: `pi/figo/bridge.ts:51-67`
- Modify: `pi/figo/index.ts:103-104,271-293,385-404`
- Test: `tests/e2e_tests/test_pi_extension.py`（两个新测试）

**Interfaces:**
- Produces: `Bridge.stop(forceAfterMs = 5000): void`
- Produces: `Bridge.forced: boolean` (true when SIGKILL was needed).
- Produces: `stopTask(reason: "stopped" | "cancelled"): void` in `index.ts`.
- `stopTask` sets `stopping`/`stopReason`, calls `statusLine.step("stopping")`, `bridge.stop()`, `phase?.end({error: "figo exited"})`, and aborts the agent when not idle.
- On `exited` with `stopping`, show note `Stopped` or `Cancelled`; lines `/[command] [packRoot] continues from here`; `Bridge.forced` appends `(forced)`.

- [ ] **Step 1: Write the failing graceful-stop test**

`test_stopping_acks_then_ends_the_run`: start `_paper`, wait for the first `tool_execution_end`, send `/figo-stop`, then assert (a) a `setStatus` text contains `stopping`, (b) a `figo-note` titled `Stopped`, (c) `_figo_exited` arrives in under 2 seconds.

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py::test_stopping_acks_then_ends_the_run -v`
Expected: FAIL — no `stopping` status appears before the exit.

- [ ] **Step 3: Implement `Bridge.stop`**

```ts
stop(forceAfterMs = 5000): void {
  this.child.kill("SIGINT");
  this.forceTimer = setTimeout(() => {
    if (this.child.exitCode === null) {
      this.forcedKill = true;
      this.child.kill("SIGKILL");
    }
  }, forceAfterMs);
}
```

Clear `forceTimer` in the exit handler. Add `get forced(): boolean`.

- [ ] **Step 4: Implement `stopTask` and wire `/figo-stop`**

`/figo-stop` calls `stopTask("stopped")`; the exit handler uses `stopping` to choose the note. Keep the existing selection between the figure task and background jobs.

- [ ] **Step 5: Write the failing force-kill test**

Create a shell script in `tmp_path`:
```sh
#!/bin/sh
trap '' INT
sleep 30
```
`chmod 0o755`. Start `Pi(tmp_path, env={"FIGO_BIN": str(script)})`, send `/figo-paper <idea>`, wait for a status containing `preparing the paper`, send `/figo-stop`, and assert a note titled `Stopped (forced)` within 8 seconds and the child is gone.

- [ ] **Step 6: Run both stop tests**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py -k "stopping or forced" -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add pi/figo/bridge.ts pi/figo/index.ts tests/e2e_tests/test_pi_extension.py
git commit -m "feat(pi): stop with an ack and a force-kill fallback"
```

---

### Task 5: Esc 取消，不采用推荐

**Files:**
- Modify: `pi/figo/ui.ts:22-23,103-126`
- Modify: `pi/figo/index.ts:252-259`
- Test: `tests/e2e_tests/test_pi_extension.py`（新测试）

**Interfaces:**
- Changes: `Reply = { option: number; default?: boolean } | { text: string } | { cancel: true }`.
- `ask(...)`: every `undefined` from `select`/`input`/`editor` returns `{ cancel: true }`, never `taken`.
- `asked(...)`: if `"cancel" in reply`, call `stopTask("cancelled")`.

- [ ] **Step 1: Write the failing cancel test**

`test_escaping_a_question_cancels_the_run`: start `Pi(tmp_path)` with `/figo-paper <idea>` (no `--no-ask`, so `confirm_brief` opens a select), send `cancelled: true` on the first `select`, then assert a `setStatus` text contains `waiting for you`, a `figo-note` titled `Cancelled`, and the single pack has no `figure_spec.json`.

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py::test_escaping_a_question_cancels_the_run -v`
Expected: FAIL — the question takes the recommendation, the run continues.

- [ ] **Step 3: Implement the cancel reply**

Change the three `return taken` paths in `ui.ts` to `return { cancel: true }`. Keep `taken` only for the `text`-reply empty answer? The spec says Esc cancels; an empty text answer via Enter should also cancel, not take the recommendation. Return cancel for all empty/undefined answers. Remove the now-unused `taken` constant.

- [ ] **Step 4: Wire `asked`**

```ts
const reply = await ask(pi, ui!, question);
if ("cancel" in reply) stopTask("cancelled");
return reply;
```

- [ ] **Step 5: Run the cancel and question tests**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py -k "escaping or long_question" -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add pi/figo/ui.ts pi/figo/index.ts tests/e2e_tests/test_pi_extension.py
git commit -m "feat(pi): Esc cancels the run, never takes the recommendation"
```

---

### Task 6: Archive 动作

**Files:**
- Modify: `figo/cli/catalog.py:65-73`
- Modify: `figo/cli/groups/pack.py:20-35,38-75`
- Modify: `pi/figo/index.ts`（新增 `archivePack`）
- Test: `tests/unit_tests/figo/cli/test_catalog.py`（新测试）
- Test: `tests/e2e_tests/test_pi_extension.py`（新测试，在 Task 7 用）

**Interfaces:**
- Produces: `figo archive <pack>` CLI; `Action("pack", "archive", ("archive",), ...)`.
- `Pack.update(archived=True)`; `_packs()` skips `data.get("archived")`.
- Produces: `archivePack(path: string): Promise<void>` in `pi/figo/index.ts`, running `figo archive <path>` with `execFile` and showing a note.

- [ ] **Step 1: Write the failing CLI test**

```python
def test_archiving_a_pack_hides_it_from_the_picker(isolated_home, make_pack, capsys):
    pack = make_pack()
    assert main(["--json", "archive", str(pack.root)]) == 0
    assert (
        json.loads((pack.root / "pack.json").read_text(encoding="utf-8"))["archived"]
        is True
    )
    capsys.readouterr()
    assert main(["--json", "choices", "pack"]) == 0
    choices = json.loads(capsys.readouterr().out)
    assert str(pack.root) not in [choice["value"] for choice in choices]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/pytest tests/unit_tests/figo/cli/test_catalog.py -k archive -v`
Expected: FAIL — no `archive` command.

- [ ] **Step 3: Implement the CLI action**

Add the action and parser; `_archive` calls `Pack.open(args.pack).update(archived=True)` and prints `{pack, archived: true}`. Update `_packs()` to skip archived packs.

- [ ] **Step 4: Implement `archivePack` in the extension**

Use `execFile` (promisify) with `figoCommand()` and `["archive", path]`; on failure `ctx.ui.notify(..., "error")`; on success `note(pi, {title: "Pack archived", lines: [path]})`.

- [ ] **Step 5: Run the CLI test**

Run: `.venv/bin/pytest tests/unit_tests/figo/cli/test_catalog.py -k archive -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add figo/cli/catalog.py figo/cli/groups/pack.py pi/figo/index.ts tests/unit_tests/figo/cli/test_catalog.py
git commit -m "feat(pack): archive a pack out of the picker"
```

---

### Task 7: 恢复选择器、错误卡、单 run

**Files:**
- Modify: `pi/figo/index.ts:305-342,271-293`
- Test: `tests/e2e_tests/test_pi_extension.py`（更新 resume 测试 + 新测试）

**Interfaces:**
- Produces: `packState(path: string): "passed" | "incomplete" | "archived"` reading `pack.json`.
- `/figo-paper` with an incomplete pack shows `ctx.ui.select("Continue this pack?", ["Resume", "Start new", "Archive"])`.
  - `Resume`: run `figo resume <path>`.
  - `Start new`: prompt for a new input (`ctx.ui.input("Paper or idea")`) and run `figo new`.
  - `Archive`: `await archivePack(path)` and return.
- `Start new` leaves the old pack untouched.
- On figo exit with code != 0 and not stopping: note title `figo failed (exit N)`, one line: last non-empty `task.tail(1)` truncated to 200 chars, then `log: <packRoot>/.figo/figo.log`; status `error`.
- Second `/figo-paper` while `bridge` is set: `notify("A figure task is running; /figo-stop ends it, then run this again.", "warning")`.

- [ ] **Step 1: Update the existing resume test**

`test_resuming_a_pack_goes_back_to_its_session` now hits the picker. After sending the resume prompt, read events until a `select` with title `Continue this pack?`, then send `{"type":"extension_ui_response","id":...,"value":"Resume"}`. Assert the session switches as before.

- [ ] **Step 2: Write the failing picker tests**

Add:
- `test_starting_new_leaves_the_old_pack`: make one pack with `_paper`, record its `pack.json` bytes; start `/figo-paper <old> --no-ask --stop-after-spec`, answer the picker with `Start new` and the input with `IDEA`; assert the old `pack.json` is unchanged and there are now two packs.

- `test_archiving_from_the_picker_hides_the_pack`: pick `Archive`, assert `pack.json["archived"] is True` and no figo status starts.
- `test_a_failed_figo_shows_one_line`: set `FIGO_BIN` to a script `echo "boom" >&2; exit 1`; run; assert a note titled `figo failed (exit 1)` with lines `["boom", "log: .../figo.log"]`.
- `test_one_run_at_a_time`: start a run, send `/figo-paper <idea>` again, assert a `notify` message contains `A figure task is running`.

- [ ] **Step 3: Run them to verify they fail**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py -k "picker or starting_new or archiving or failed_figo or one_run" -v`
Expected: FAIL — no picker, no error card, no guard change.

- [ ] **Step 4: Implement `packState` and the picker**

Read `pack.json`; `archived` → archived; `result` → passed; else incomplete. In the `/figo-paper` handler, after resolving `path` and before `start`, if `packState(path) !== "passed"` and the input is a pack, show the picker. For `Resume`, keep the existing `recap`/session-switch logic. For `Start new`, ask for an input and call `start(["new", input, ...options], ...)`. For `Archive`, call `archivePack(path)` and return.

- [ ] **Step 5: Implement the error card and guard**

In `task.exited`, replace the `figo failed (exit N)` note body:
```ts
const cause = (task.tail(1)[0] ?? "no output").slice(0, 200);
note(pi, { title: `figo failed (exit ${code})`, lines: [cause, `log: ${join(packRoot, ".figo", "figo.log")}`] });
statusLine.step("error");
ticker.stop();  // keep the error on the status line until the next start
```
Change the second-run message as above. `start(...)` calls `statusLine.clear()` before starting, so the next run replaces `error`.

- [ ] **Step 6: Run the focused tests**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py -k "picker or starting_new or archiving or failed_figo or one_run or resuming" -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add pi/figo/index.ts tests/e2e_tests/test_pi_extension.py
git commit -m "feat(pi): resume explicitly, fail in one line, one run at a time"
```

---

### Task 8: 结束 summary

**Files:**
- Modify: `figo/cli/groups/figure.py:247-274`
- Modify: `figo/cli/groups/poster.py:43-56`（summary 加 `gate`；`elapsed_s`/`cost_usd` 可选）
- Modify: `pi/figo/events.ts`（新增 `summaryNote`）
- Create: `pi/figo/tests/summary.test.ts`
- Modify: `pi/figo/index.ts:185-193`
- Test: `tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi`
- Test: `tests/e2e_tests/test_pi_poster.py::test_poster_fills_a_card_in_pi`

**Interfaces:**
- Python `_summary` adds:
  - `elapsed_s`: sum of `pack.sessions[*]["elapsed_s"]` (rounded to 1 decimal).
  - `cost_usd`: sum of `pack.sessions[*]["cost_usd"]` (rounded to 4 decimals).
  - `findings`: first 3 `message` strings from `verdict["findings"]`.
- TS `summaryNote(data: Summary): Note`:
  - Title `Figure task ended`.
  - Lines: `status: <status>`, `verdict: passed|failed` when `gate` exists, `time: <formatElapsed(elapsed_s*1000)>`, `cost: $<cost_usd>`, `report: <report>` when present, up to 3 `finding: ...`.
- Produces: `runElapsed(): number`（秒，`start()` 起）和 `totalCost(): number`（`spent + phase.stats.total_cost_usd`）。
- `notified("summary")` calls `note(pi, summaryNote({...params, elapsed_s: params.elapsed_s ?? runElapsed(), cost_usd: params.cost_usd ?? totalCost()}))`; the extension's own clock/cost cover poster and edit, whose summaries do not carry them.

- [ ] **Step 1: Write the failing TypeScript unit test**

Create `pi/figo/tests/summary.test.ts`:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { summaryNote } from "../events.ts";

test("the summary is compact and keeps the top three findings", () => {
  const note = summaryNote({
    status: "passed",
    gate: { passed: true },
    elapsed_s: 1135.6,
    cost_usd: 0.772,
    report: "packs/x/report.md",
    findings: ["a", "b", "c", "d"],
  });
  assert.equal(note.title, "Figure task ended");
  assert.deepEqual(note.lines, [
    "status: passed",
    "verdict: passed",
    "time: 18m55s",
    "cost: $0.77",
    "report: packs/x/report.md",
    "finding: a",
    "finding: b",
    "finding: c",
  ]);
});
```

- [ ] **Step 2: Run it to verify it fails**

Run: `cd pi && npm test`
Expected: FAIL — `summaryNote` is not exported.

- [ ] **Step 3: Implement `summaryNote`**

Add the `Summary` interface and formatter to `pi/figo/events.ts`:
Title `Figure task ended`; lines exactly as the test; `verdict` only when `gate` exists; `report` and `findings` only when present; `cost` formatted with two decimals.

- [ ] **Step 4: Run the TypeScript test**

Run: `cd pi && npm test`
Expected: PASS.

- [ ] **Step 5: Write the failing e2e assertion**

In `test_paper_runs_the_spec_phase_in_pi`, collect `figo-note` entries; assert one title `Figure task ended` with lines containing `status: spec_ready` and `time:`.
In `test_poster_fills_a_card_in_pi`, assert the summary note has `verdict: passed` and `cost:`.

- [ ] **Step 6: Run them to verify they fail**

Run: `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi tests/e2e_tests/test_pi_poster.py -v`
Expected: FAIL — the current summary note has only `status`, `error`, `next`, `report`.

- [ ] **Step 7: Add the Python fields and wire the note**

In `_summary`, sum sessions and add the top findings; keep existing keys unchanged. In `figo/cli/groups/poster.py::_fill`, add `gate: {"passed": outcome["passed"]}` to the summary (so the note can show `verdict:`); `elapsed_s`/`cost_usd` can come from `outcome`. In `index.ts`, replace the inline summary note with `note(pi, summaryNote(params))`.

- [ ] **Step 8: Run the focused tests**

Run: `cd pi && npm test` and `.venv/bin/pytest tests/e2e_tests/test_pi_extension.py::test_paper_runs_the_spec_phase_in_pi tests/e2e_tests/test_pi_poster.py -v`
Expected: PASS.

- [ ] **Step 9: Run the full suite**

Run: `.venv/bin/ruff check . && .venv/bin/pytest tests/unit_tests tests/e2e_tests -q && (cd pi && npm run check && npm test)`
Expected: ruff passes for changed files; full suite passes; `tsc --noEmit` passes. (The repo-wide `ruff format --check .` may still report pre-existing files — report them, do not reformat unrelated files.)

- [ ] **Step 10: Commit**

```bash
git add figo/cli/groups/figure.py figo/cli/groups/poster.py pi/figo/events.ts pi/figo/tests/summary.test.ts pi/figo/index.ts tests/e2e_tests/test_pi_extension.py tests/e2e_tests/test_pi_poster.py
git commit -m "feat(pi): end with one compact summary"
```
