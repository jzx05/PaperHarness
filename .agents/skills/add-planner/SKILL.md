---
name: add-planner
description: Connect a new coding agent (SDK, CLI, or ACP based) to PaperHarness as a planner backend, reusing the MCP tool bridge, transcript helpers, and registry.
---

# Add a planner backend

Read [docs/agents.md](../../../docs/agents.md), then the closest existing
backend: [claude_code.py](../../../paperharness/planner/claude_code.py) (in-process
SDK MCP and hooks), [codex.py](../../../paperharness/planner/codex.py) (HTTP MCP
via config), or [deepseek_harness.py](../../../paperharness/planner/deepseek_harness.py)
(HTTP MCP via a runtime patch).

## Wire the backend

1. Confirm the agent can use the harness interactively first:
   `paperharness mcp <pack>` (a pack with a frozen spec) plus the agent's own
   MCP registration.
2. Implement `Planner.solve` and `from_context(context)` in
   `paperharness/planner/<agent>.py`. Validate backend options with
   `context.take_options({...})`. Import the agent SDK inside the methods.
3. Expose tools through `HttpMcpServer` (URL-based agents) or `build_server`
   (stdio/in-process). Pass the system prompt through the agent's native
   instruction channel; MCP server `instructions` work for clients that read them.
4. Treat `toolkit.finish_result` as the only finish signal. Record with
   `runtime.TranscriptWriter`; sum usage from one event type to avoid double
   counting.
5. Enforce the three run rules (docs/design.md §5) as far as the agent allows.
   With hooks, route the agent's own file tools through `toolkit.guard_edit`,
   `guard_read`, and `after_edit`, and its stop through `before_stop`. Without
   them, call `toolkit.before_stop()` after each turn and start another turn
   with the returned message until it returns `None`; edits are then checked
   only when the agent calls harness tools, so document that gap. Set no
   turn, time, or cost limits.
6. Pass credentials explicitly (SDK options or environment), never through
   logs or transcripts. From M2 on, also emit transcript and revision events
   for the dashboard.
7. Skills need nothing from the backend: the system prompt lists them and
   the agent reads them with the `read_skill` harness tool
   (`docs/skills.md`). Keep the agent's own skill loading off, so every
   backend sees the same skills.
8. Dropped streams: drive the session through `runtime.converse`, with a
   `turn` that sends one message and returns whether its response was lost
   to a dropped stream, so the session goes on instead of ending the run.
9. Visual review: if the agent can run a fresh, tool-less session that reads
   a few files and answers once, implement the `consultant(model)` classmethod
   (see `claude_code.consult`); the draw session's reviewer then uses it.
10. Register in `BUILTIN_PLANNERS` (or an external `paperharness.planners` entry point).

## Validate

Add offline construction tests under `tests/unit_tests/paperharness/planner/`.
If the agent can run without credentials against a local fake model or stub,
add an end-to-end test under `tests/e2e_tests/` as the dsh backend does.
Document options and caveats in `docs/agents.md`, then follow
[verify-change](../verify-change/SKILL.md).
