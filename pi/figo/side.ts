// /ask: a side question about the figure task, answered by its own model call
// while the agent goes on working. The answer is a transcript note; it never
// enters the agent's context.

import { readFileSync } from "node:fs";
import type { ExtensionContext } from "@earendil-works/pi-coding-agent";

/** A quick model for side answers (docs/pi.md); the selected model if the provider lacks it. */
const SIDE_MODEL = "anthropic/claude-sonnet-5-5";
/** Messages of the session the answer may draw on, the latest ones. */
const RECENT = 16;
const SYSTEM = [
	"You answer the user's side question about a figure task that another agent is working on right now.",
	"You cannot act or change anything. Answer from the material below, briefly, in the user's language.",
	"If the user wants something changed, tell them to write it in the chat, where the working agent reads it.",
].join(" ");

export async function answer(ctx: ExtensionContext, question: string, state: string, brief: string): Promise<string> {
	const model = ctx.modelRegistry.find(ctx.model?.provider ?? "", SIDE_MODEL) ?? ctx.model;
	if (!model) throw new Error("no model is selected");
	const material = [state, `# The brief\n${read(brief) || "(not written yet)"}`, `# The session's latest messages\n${recent(ctx)}`];
	const reply = await ctx.modelRegistry.complete(model, {
		systemPrompt: [SYSTEM, ...material].join("\n\n"),
		messages: [{ role: "user", content: question, timestamp: Date.now() }],
	});
	const text = reply.content.flatMap((part) => (part.type === "text" ? [part.text] : [])).join("").trim();
	return text || reply.errorMessage || "(no answer)";
}

function read(path: string): string {
	try {
		return readFileSync(path, "utf-8").trim();
	} catch {
		return "";
	}
}

/** The latest messages as short lines: what was said, which tools ran, what they returned. */
function recent(ctx: ExtensionContext): string {
	const clip = (text: string, limit: number) => (text.length > limit ? `${text.slice(0, limit)}…` : text);
	const lines = ctx.sessionManager
		.getBranch()
		.flatMap((entry: any) => (entry.type === "message" ? [entry.message] : []))
		.slice(-RECENT)
		.map((message: any) => {
			const parts = typeof message.content === "string" ? [{ type: "text", text: message.content }] : (message.content ?? []);
			const said = parts
				.map((part: any) => (part.type === "text" ? part.text : part.type === "toolCall" ? `[calls ${part.name}]` : ""))
				.join(" ");
			const who = message.role === "toolResult" ? `${message.toolName} returned` : message.role;
			return `${who}: ${clip(said.replace(/\s+/g, " ").trim(), 300)}`;
		});
	return lines.join("\n") || "(none)";
}
