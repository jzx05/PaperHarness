---
name: pi-extension
description: "Change figo's pi extension (`pi/figo/*.ts`) or its Python side (`figo/planner/pi.py`): commands like /figo-paper and /figo-ask, the JSON-lines protocol, phases, dialogs, and the hooks that enforce figo's run rules on pi's events. Use for any change under `pi/` or to how figo runs inside pi."
---

# Change the pi extension

Read [docs/pi.md](../../../docs/pi.md) first: it holds the requirements, the
architecture diagram, and the rule-to-event table. pi's own API is documented
in `pi/node_modules/@earendil-works/pi-coding-agent/docs/` (`extensions.md`,
`rpc.md`, `skills.md`); run `npm install` in `pi/` if it is missing.

## Where things live

| Concern | File |
| --- | --- |
| Commands that start, steer, and stop the task (`/figo-paper`, `/figo-edit`, `/figo-poster`, `/figo-ask`, `/figo-stop`, `/figo-mode`, `/figo-notify`) | `pi/figo/index.ts` |
| The task beside the session: the child's requests and notices, tool registration, status line, title, notifications | `pi/figo/task.ts` (`FigureTask`) |
| The run rules on pi's events (guard, after_edit, before_stop, a phase's prompt and context) | `pi/figo/rules.ts` |
| `/figo-status`, `/figo-view`, `/figo-export`, `/figo-revise`, `/figo-history` | `pi/figo/pack-commands.ts` |
| Which figo runs, read-only `figo --json` calls; what a pack's `pack.json` says | `pi/figo/cli.ts`, `pi/figo/packs.ts` |
| The figo child process and its JSON-RPC | `pi/figo/bridge.ts` ↔ `figo/planner/pi.py` (`Bridge`, `connect`) |
| One agent phase (the spec, a reconstruction, a poster phase) in the open session | `pi/figo/phase.ts` ↔ `PiPlanner.solve` |
| Side model calls (`/figo-ask`, `consult`: the edit's check, the poster's review) | `pi/figo/side.ts` ↔ `PiPlanner.consultant` |
| Questions, pictures, notes the user sees | `pi/figo/ui.ts` ↔ `BridgeAsker` |
| `/figo-<group>` commands, pickers, confirmations, the `figo_command` tool | `pi/figo/commands.ts` ↔ `figo/cli/catalog.py`, `figo/cli/groups/` |
| The catalog read from `figo commands`, choices from `figo choices` | `pi/figo/catalog.ts` |
| Running one figo command (front, background, detached) | `pi/figo/jobs.ts` ↔ `figo/cli/output.py` (`--json`) |
| pi-voice dictation (`alt+w`, `/dictate`), unrelated to figo; `audio`/`recorder`/`text` are copies of cc-voice's, keep them in step | `pi/voice/` |

## Rules that must hold

- **A new figo command is Python only.** Declare it in its group under
  `figo/cli/groups/` (parser, handler reporting through `output.show`, and
  an `Action` with its level, effect, and argument sources); pi lists it as
  `/figo-<group>` without TypeScript. Anything that costs money or changes
  data is `level="confirm"` with its `effect` named.
- **Python stays the pipeline's owner.** pi is a front end: never move
  pipeline, gate, or resume logic into TypeScript. A new feature that both
  sides see is a new protocol method; define it in the `pi.py` docstring
  first, then implement both ends in the same change.
- **The protocol owns stdout.** One JSON object per line. Nothing in figo may
  write to the real stdout except `Bridge`; `connect()` points fd 1 at
  stderr, so leave that in place and log instead of printing.
- **The three run rules** (docs/design.md §5): `tool_call` asks `guard` before
  pi's `read`/`write`/`edit` touch a path; `tool_result` calls `after_edit`
  after a successful write or edit; `agent_before_settle` calls `before_stop`
  and sends its message back. A phase ends only on `agent_settled` after the
  gate let it stop, never on an Esc interrupt. Don't add a path around them.
- **A phase sees only its own world.** `before_agent_start` replaces the system
  prompt, `context` keeps only messages since the phase began, and
  `setActiveTools` opens only the phase's tools plus pi's file tools. The
  user's AGENTS.md and skills must not leak into a phase.
- **Survive `/reload`, `/new`, and quit.** pi unloads the extension then: every
  `ctx` it gave is stale (`live` in `task.ts`). Late messages and figo's exit
  must not touch them, and `/figo-paper packs/<pack>` must resume the run.
- **One task, one pi session**, named `figo · <pack>`; `pack.json`'s
  `pi_session` points back to it.
- Product text in the UI is English; keep dialogs short and put long text in
  the transcript. Exception: pi-voice speaks Chinese when its `language` is
  `auto` or `zh`, as cc-voice does.

## Validate

1. `cd pi && npm run check` (tsc, no build; pi loads the `.ts` directly), and
   `npm test` for pi-voice's unit tests.
2. `pytest tests/unit_tests/figo/planner/test_pi.py` (a thread plays the
   extension over a pipe pair).
3. `pytest tests/e2e_tests/test_pi_extension.py`: real pi in RPC mode, the
   real extension, figo as the child, and the scripted fake model
   `tests/fixtures/pi_scripted_model.ts`. It skips when pi is not installed,
   so say so if it skipped. Extend the fake model's script for new behavior.
4. Ask the user to check it in a live pi: `/reload`, then `/figo-paper` on a
   small idea (or a resumed pack) to see dialogs, pictures, and the status
   line. Tested with pi 1.10.0;
   `figo doctor` reports the installed version.
5. Update `docs/pi.md` (Chinese) when commands, keys, or the protocol change,
   then follow [verify-change](../verify-change/SKILL.md).
