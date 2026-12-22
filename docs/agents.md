# Connecting an agent

Figo narrows the contract between the agent and the environment down to one thing: **the toolkit records every judgement.** `finish`, the gate, revisions, tool-call counts and refusal counts are all recorded on the toolkit's side, with no need to parse the agent's output format.

Setting up each agent on Linux and Windows is in [getting-started.md](getting-started.md); this page is how they connect.

The default planner is `pi`: `figo/planner/pi.py`, with the extension and figo talking over the child process's stdin and stdout. External agent CLIs — Codex, DSH (DeepSeek Harness), and WorkBuddy (CodeBuddy) — run through `figo/planner/cli_agent.py`, which gives the CLI figo's toolkit as an MCP server (`figo/planner/mcp.py`). Offline tests use a fake planner that exists only under `tests/` (`tests/unit_tests/fake_planner.py`) and a fake extension channel, so no product code is taken up. The reasoning is in [design.md](design.md) §14.

`/figo-paper` has two agent sessions, the spec session and the style session; the editable SVG is drawn by `/figo-edit`'s reconstruction session (see [architecture.md](architecture.md)). Each session builds a new planner. No planner sets a limit on turns, time or cost, and a session stops only when the agent ends it itself (design §5).

## Planners

| Planner | Use | How it starts | The three enforced rules |
| --- | --- | --- | --- |
| `pi` | The default backend | Type `/figo-paper`, `/figo-edit` or `/figo-poster` in pi, and the pi extension (`pi/`) starts figo as a child process | pi events: `tool_call`, `tool_result`, `agent_before_settle` (see [pi.md](pi.md)) |
| `codex` | `codex exec --json` as a subprocess | `--agent codex`, `FIGO_AGENT=codex`, or `[agent] backend = "codex"` | the toolkit's own file tools; `before_stop` after each turn, resumed with `codex exec resume` |
| `dsh` | `dsh --profile headless` as a subprocess | as above, `--agent dsh` | the same; a refused turn starts a fresh headless session |
| `workbuddy` | `codebuddy -p` as a subprocess | as above, `--agent workbuddy` | the same; `before_stop` after each turn, resumed with `--resume` |

- **Channel**: the extension and figo talk over the child process's stdin and stdout, one JSON object per line; tools are registered as pi's native tools, and the domain prompt replaces this phase's system prompt. Details in [pi.md](pi.md).
- **Not in pi**: all these commands are marked `runs_in_pi`, and run directly in an ordinary terminal (stdin is a TTY) they are refused with a pointer to the matching slash command in pi.
- **Questions**: answered by the user in a pi dialog (`BridgeAsker`); `--no-ask` takes the recommended answers (`DefaultAsker`).
- **Vision consultations**: `PiPlanner.consultant()` opens a one-off consultation session, and the extension answers with pi's current model looking at the image (the revise stage's vision check, the poster's faithfulness review).
- **External CLIs**: the planner (`CliAgentPlanner`) starts the CLI with figo's toolkit exposed as a stdio MCP server (`figo mcp serve`, started by the CLI from `McpBridge.command()`); the tools are the same `Tool.input_schema` declarations, and tool results keep their text and PNG content blocks. There are no host hooks: figo's own `FILE_TOOLS` enforce the path policy, and when a turn ends without an accepted `finish` the planner calls `Toolkit.before_stop()` and resumes the session with its message. Codex runs with a read-only sandbox (`workspace-write` with `--allow-bash`); DSH gets an overlay patch (`--patch`) mounting `@deepseek-ai/dsh-mcp-client`; WorkBuddy gets a `--mcp-config` file. Model, login, and settings stay with the user's own CLI. With an external backend there are no pi dialogs: `--no-ask` takes the defaults, and a command typed at a terminal needs `--no-ask` (`--svg-only` for `figo edit`).
- **Run record**: `model` in `result.json` comes from the statistics the planner reports (`planner_stats`). `claims` lists each time the agent said it was done, in order: by a `finish` call or by ending its turn, the revision the gate judged, whether it passed and which classes failed, and what followed (`refused` by the gate, sent back by the `critique`, or `stopped`). Set against `verdict`, it shows how often the agent's claim was premature.

## The three enforced rules

| Rule | How pi implements it |
| --- | --- |
| Collect automatically after an edit | `tool_result`: after a successful `write` or `edit`, calls `Toolkit.after_edit` to record a version and appends the failing checks to the result |
| Send back when the gate fails | `agent_before_settle`: calls `Toolkit.before_stop`, and when the gate fails sends the failing findings back as a message and continues |
| The spec and the version record are read-only | `tool_call`: paths go through `Toolkit.guard_edit` (writes) and `Toolkit.guard_read` (reads), and anything out of bounds is blocked |

- All three share one `FileAccess`: the only writable paths are `figure.svg`, `assets/`, `notes/` and the spec before it is frozen; the only readable ones are the pack and the drawing guides. The read restriction also keeps a masking run (`--mask`) from reaching the original text outside the pack that was not masked.
- `finish` and `agent_before_settle` share one refusal count, and a session is refused at most five times (`MAX_GATE_REFUSALS`). After that it is let through and the pack is marked as awaiting your verdict.
- `--allow-bash` gives the agent Bash. Bash does not go through these hooks, so the rules get weaker; normally leave it off.

## Adding a planner

Add one when the need arises; the interface is small: create `figo/planner/<name>.py` with a subclass of `Planner` that implements `solve`; take `toolkit.finish_result` as the only source of a finish; where there are hooks, wire up `guard_edit`, `guard_read`, `after_edit` and `before_stop`, and where there are none, call `before_stop` after each turn and run another turn when it returns a message; record the transcript with `TranscriptWriter` (`figo/planner/transcript.py`); change `build_planner` in `planner/base.py` to return the new backend, and add offline tests.
