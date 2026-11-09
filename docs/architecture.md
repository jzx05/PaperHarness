# 系统架构与执行流程

PaperHarness 把"决定做什么"和"环境里发生了什么"分开：planner（现成 coding agent）选择工具、修改源码；toolkit 校验并执行工具调用；canvas 环境记录状态、渲染、测量、检查。各任务通过 `TaskSpec` 和 `get_toolkit` 接入同一个 runner。

## 一次运行的过程

1. CLI 解析共享参数，按 `--task` 加载任务插件，再注册该任务的参数。已有 workspace 时，任务名从 workspace 元数据读取，创建时保存的选项（画布尺寸等）也会作为默认值。
2. `prepare_workspace` 创建或打开 workspace。提供 `--paper` 时，论文会被规范化为带节号的 `paper/paper.md`。
3. runner 构造 `RunConfig` 和 toolkit。toolkit 构造时先确定本次会话的 baseline：最新 revision 已经是当前源码时直接用它，否则（包括新 workspace 还没有任何 revision）先把当前源码记为一个 `baseline` revision。`diff_revisions` 默认以这个 baseline 为对比基准。
4. runner 渲染 system 和 user prompt（内容随任务和 profile 变化），并保存到运行目录，同时保存工具清单 `tools.json`。
5. planner 用 `list_tools` 取得工具定义，通过 `execute_tool` 调用工具。调用参数严格校验，异常转成结构化错误。改动源码的工具（`render`、`restore_revision`、各种 ops）执行完后，toolkit 调用 `capture`：解析、渲染、测量、检查，再记录 revision，并按 profile 返回观测（文字报告和图片）。
6. agent 调用 `finish` 后会话结束；轮数、费用或时间到达上限时也会结束。
7. runner 计算最终 verdict（必要时补渲染），写出 `result.json`：verdict、agent 自报、revision 统计、工具调用、planner 统计。

## 组件职责

| 组件 | 职责 |
| --- | --- |
| Planner | 驱动 agent 会话，返回 `PlannerResult`。后端经注册表（`planner/registry.py`，支持 entry point）按名字构造，各自在 `from_context` 中处理 SDK 配置；`dsh` 通过 Cordis patch 把本地 HTTP MCP 挂进 DeepSeek Harness，详见 `docs/agents.md`。`claude_code` 把工具挂在 Claude Agent SDK 的进程内 MCP server 上，领域说明追加到 Claude Code 默认 system prompt 之后，并忽略本机用户和项目配置；`codex` 通过本地 HTTP MCP server 提供工具，领域说明作为 `developer_instructions` 传入；`scripted` 回放 JSON 脚本。 |
| Toolkit | 工具注册、严格校验、读写调度（只读工具并发，改动源码的工具独占）、调用后观测、`finish` 协议、trace。 |
| CanvasToolkit | 管理 workspace 和 revision；`capture`、`verdict`、`final_verdict`；会话 baseline；通用的渲染、恢复、查看、检查、diff 工具；`print_pdf` 把一个 revision 按画布尺寸打印成 PDF。 |
| 任务 toolkit | `measure`：把源码变成 scene，渲染器能测量时给出精确几何。外加任务专属工具（figure 的 ops；poster 的 `import_figure`，以及 `fill` 档的 `measure_fill`）和检查集合。 |
| Renderer | `playwright`、`null`。Playwright 在独立线程里驱动浏览器，测量每个元素的框；HTML 还测量溢出、字号，以及每个面板和栏的填充（`canvas/fill.py`）；`print_pdf` 把 SVG 或 HTML 打印成一页画布尺寸的 PDF。`null` 不出图，只给估算几何，供离线测试使用。 |
| Checks | 确定性检查，按严重程度给出 finding。只依赖估算几何的发现降级为 warning。 |
| RevisionHistory | 位于 `.paperharness/` 下，只追加。保存源码快照和产物，跨会话持久。 |

## 关键契约

- `@tool`：根据函数签名和 Google 风格 docstring 生成参数模型和 JSON Schema；`readonly=True` 表示可以并发执行，调用后不做观测。
- `Toolkit.observe(command, result)`：改动源码的工具执行后调用。基类不做任何事，`CanvasToolkit` 在这里记录 revision。
- `Toolkit.verdict()`：环境对当前产物的判定。`finish(success)` 在 `strict_finish` 时会参考它。
- `CanvasToolkit.measure(source, rasterize, overlay) -> Measurement`：任务对"如何观察源码"的唯一实现点。
- `TaskSpec`：任务名、源码文件名、prompt、CLI 参数、选项解析、模板、guides 目录。任务包导出 `get_task_spec()` 和 `get_toolkit(workspace, config, renderer, trace_path)`。
- `Planner.solve(system_prompt, user_message, toolkit, max_turns) -> PlannerResult`：驱动 agent，直到它调用 `finish` 或预算用完；finish 一律以 `toolkit.finish_result` 为准。

## 扩展入口

| 目标 | 位置 |
| --- | --- |
| 新任务（slides、数据图……） | `tasks/<name>/`，见 `.agents/skills/add-task` |
| 新检查 | `paperharness/canvas/checks.py` 的 `register_check`，或任务自己的检查集合 |
| 新渲染器 | `paperharness/canvas/render.py` 的 `Renderer` 子类，加入 `RENDERERS` |
| 新 planner | `paperharness/planner/` 中实现 `Planner` 和 `from_context`，在注册表或 entry point 中注册，见 `docs/agents.md` |
| 新 profile | `paperharness/tools/profile.py`，同步 `prompt/common.py` 和 `docs/harness_profiles.md` |
