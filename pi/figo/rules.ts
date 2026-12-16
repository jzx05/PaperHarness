// The run rules on pi's events (docs/design.md §5, docs/pi.md): a phase sees
// only its own prompt and messages; pi's file tools pass figo's guard, each
// edit is recorded (after_edit), and the agent settles only when the gate lets
// it (before_stop). Between phases the chat is plain pi, told where the task
// stands, and a pack is read-only.

import { resolve } from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { installFooter } from "./footer.ts";
import { continueCommand, inPack, pausedPack } from "./packs.ts";
import { type FigureTask, READ_TOOLS, WRITE_TOOLS } from "./task.ts";
import { PROGRESS_WIDGET } from "./progress.ts";
import { note } from "./ui.ts";

/** The message the gate sends back when the agent may not stop yet (rendered in index.ts). */
export const GATE = "figo-gate";
/** Appended to a phase's prompt: the user may write while the agent works (Enter steers). */
const INTERJECTIONS =
	"The user can write to you while you work. When a message from the user arrives, " +
	"answer it in a sentence or two first, then go on with the task.";

/** For the model in a session whose task stopped with its pi. */
function pausedState(root: string): string {
	return [
		"# Figure task paused",
		`This session ran a figure task on ${root}; it stopped when the pi running it closed.`,
		"figo is not running: its tools (preview_layout, render, submit_layout, ...) are unavailable and the pack is read-only.",
		`Do not continue the task yourself. If the user wants it continued, tell them to type: ${continueCommand(root)} ${root}`,
	].join("\n");
}

export function installRules(pi: ExtensionAPI, task: FigureTask): void {
	pi.on("session_start", (_event, ctx) => {
		task.ui = ctx;
		// Manual is the default; its gray indicator also makes the mode visible
		// before the first run. It is a text setStatus, never an empty clear.
		task.showMode(ctx);
		installFooter(ctx, () => ({ mode: task.auto ? "auto" : "manual" }));
		task.paused = pausedPack(ctx);
		task.failedPack = "";
		task.updateTitle();
		// After /reload or /new the stopped task's last progress board would
		// stay on a front end (figo web), clocks still counting: the old
		// runtime may no longer touch its stale ctx, and pi keeps widgets
		// across sessions. The fresh session clears it. (Not the figo-run
		// status: its clear means "figo exited" to RPC clients and the tests.)
		if (ctx.mode === "rpc" && !task.bridge) ctx.ui.setWidget(PROGRESS_WIDGET, undefined);
		if (task.paused) {
			note(pi, {
				title: "Figure task paused",
				tone: "warning",
				lines: [`It stopped when the pi running it closed. ${continueCommand(task.paused)} ${task.paused} continues it.`],
			});
		}
	});
	// A running task ends with the session: the child is stopped (the pack keeps
	// what it reached), and nothing afterwards uses this runtime.
	pi.on("session_shutdown", () => task.shutdown());

	// A phase sees its own prompt and only the messages since it began; between
	// phases the chat is plain pi, told where the running task stands.
	pi.on("before_agent_start", (event, ctx) => {
		task.ui = ctx;
		const { phase } = task;
		if (!phase) {
			if (task.bridge) return { systemPrompt: `${event.systemPrompt}\n\n${task.taskState()}` };
			if (task.paused) return { systemPrompt: `${event.systemPrompt}\n\n${pausedState(task.paused)}` };
			return undefined;
		}
		phase.mayEnd = false;
		return { systemPrompt: `${phase.request.system_prompt}\n\n${INTERJECTIONS}` };
	});
	pi.on("context", (event) => {
		if (!task.phase) return;
		const since = task.phase.started;
		return { messages: event.messages.filter((message: any) => (message.timestamp ?? since) >= since) };
	});

	// figo's guard for pi's own file tools; relative paths mean the pack.
	pi.on("tool_call", async (event, ctx) => {
		const { phase, bridge } = task;
		const write = WRITE_TOOLS.includes(event.toolName);
		// Outside a phase nothing guards a pack, and a frozen spec must stay frozen:
		// only a running task writes into a pack.
		if (!phase && write) {
			const path = resolve(ctx.cwd, (event.input as { path?: string }).path ?? "");
			if (inPack(path)) {
				const resume = task.paused ? ` ${continueCommand(task.paused)} ${task.paused} continues the task.` : "";
				return { block: true, reason: `No figure task is running, so its pack is read-only.${resume}` };
			}
			return;
		}
		if (!phase || !bridge || !(write || READ_TOOLS.includes(event.toolName))) return;
		const input = event.input as { path?: string };
		input.path = phase.resolve(input.path);
		const { reason } = await bridge.request("guard", { path: input.path, write });
		if (reason) return { block: true, reason };
	});
	pi.on("tool_result", async (event) => {
		const { phase, bridge } = task;
		if (!phase || !bridge || event.isError || !WRITE_TOOLS.includes(event.toolName)) return;
		const { text } = await bridge.request("after_edit", { path: (event.input as { path: string }).path });
		if (text) return { content: [...event.content, { type: "text" as const, text }] };
	});

	pi.on("message_end", (event) => {
		const message = event.message as any;
		const { phase } = task;
		if (!phase || message.role !== "assistant" || !message.usage) return;
		phase.count(message.usage);
		task.refreshCost();
		task.statusLine.event();
		task.status(`${phase.request.phase} phase`);
	});

	// The gate decides when a phase may end; Escape (an aborted run) never ends it.
	pi.on("agent_before_settle", async (event) => {
		const { phase, bridge } = task;
		if (!phase || !bridge) return;
		// A run that ended on a failed model request (after pi's own retries) is not
		// the agent asking to stop: it costs no gate refusal, and pi would not run the
		// continuation anyway (an error is a hard exit). The phase stays open; any
		// message from the user resumes it.
		if (event.outcome === "error") {
			note(pi, {
				title: "Model request failed",
				tone: "error",
				lines: ["pi's retries ran out; the phase is still open. Send `continue` to resume it."],
			});
			if (!task.stopping && !task.notifiedFailure) {
				task.notifiedFailure = true;
				task.alert("the model request failed; send `continue` to resume");
			}
			return;
		}
		const { reason } = await bridge.request("before_stop", {});
		if (!reason) {
			phase.mayEnd = true;
			return;
		}
		return {
			entries: [...event.entries, { type: "custom_message" as const, customType: GATE, content: reason, display: true }],
			continue: true,
		};
	});
	pi.on("agent_settled", (event, ctx) => {
		const { phase } = task;
		if (!phase?.mayEnd || event.aborted) return;
		const model = ctx.model ? `${ctx.model.provider}/${ctx.model.id}` : undefined;
		phase.end({ model, session_file: ctx.sessionManager.getSessionFile() });
	});
}
