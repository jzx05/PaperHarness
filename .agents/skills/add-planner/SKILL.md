---
name: add-planner
description: Connect a new coding agent (SDK, CLI, or ACP based) to PaperHarness as a planner backend, reusing the MCP tool bridge, transcript helpers, and registry.
---

# Add a planner backend

Read [docs/agents.md](../../../docs/agents.md), then the closest existing
backend: [claude_code.py](../../../paperharness/planner/claude_code.py) (in-process
SDK MCP), [codex.py](../../../paperharness/planner/codex.py) (HTTP MCP via config),
or [deepseek_harness.py](../../../paperharness/planner/deepseek_harness.py)
(HTTP MCP via a runtime patch, worker-thread timeout).

## Wire the backend

1. Confirm the agent can use the harness interactively first:
   `paperharness mcp --workspace <ws>` plus the agent's own MCP registration.
2. Implement `Planner.solve` and `from_context(context)` in
   `paperharness/planner/<agent>.py`. Validate backend options with
   `context.take_options({...})`. Import the agent SDK inside the methods.
3. Expose tools through `HttpMcpServer` (URL-based agents) or `build_server`
   (stdio/in-process). Pass the system prompt through the agent's native
   instruction channel; MCP server `instructions` work for clients that read them.
4. Treat `toolkit.finish_result` as the only finish signal. Record with
   `runtime.TranscriptWriter`; sum usage from one event type to avoid double
   counting.
5. Enforce the three run rules (docs/design.md §5) as far as the agent allows:
   capture after every edit, no stop before the gate passes, spec and history
   read-only. Claude Code does this with hooks; other agents can only be
   checked when they call harness tools, so document that gap.
6. Pass credentials explicitly (SDK options or environment), never through
   logs or transcripts. From M2 on, also emit transcript and revision events
   for the dashboard.
7. Register in `BUILTIN_PLANNERS` (or an external `paperharness.planners` entry point).

## Validate

Add offline construction tests under `tests/unit_tests/paperharness/planner/`.
If the agent can run without credentials against a local fake model or stub,
add an end-to-end test under `tests/e2e_tests/` as the dsh backend does.
Document options and caveats in `docs/agents.md`, then follow
[verify-change](../verify-change/SKILL.md).
