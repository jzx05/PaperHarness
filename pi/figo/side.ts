// Model calls beside the agent, with pi's own models: /figo-ask (a side question
// about the task) and consult (figo's visual review). Neither enters the
// agent's context; each answer is shown as a transcript note.

import { readFileSync } from "node:fs";
import { extname } from "node:path";
import type { ExtensionContext } from "@earendil-works/pi-coding-agent";
import type { ImageContent, TextContent } from "@earendil-works/pi-ai";

/** A quick model for side answers (docs/pi.md); the selected model if the provider lacks it. */
const SIDE_MODEL = "anthropic/claude-sonnet-5-5";
/** Messages of the session a side answer may draw on, the latest ones. */
const RECENT = 16;
const ASK_SYSTEM = [
	"You answer the user's side question about a figure task that another agent is working on right now.",
	"You cannot act or change anything. Answer from the material below, briefly, in the user's language.",
	"If the user wants something changed, tell them to write it in the chat, where the working agent reads it.",
].join(" ");
const IMAGES: Record<string, string> = { ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp" };

/** A model's answer and what it cost. */
export interface Reply {
	text: string;
	cost: number;
}

/** A file figo attaches to a consult, base64-encoded (figo/planner/pi.py). */
export interface Attached {
	name: string;
	data: string;
}

/** One request to a model; `model` is a model id of the selected provider, else the selected model. */
async function complete(
	ctx: ExtensionContext,
	content: (TextContent | ImageContent)[],
	options: { system?: string; model?: string } = {},
): Promise<Reply> {
	const preferred = options.model && ctx.modelRegistry.find(ctx.model?.provider ?? "", options.model);
	const model = preferred || ctx.model;
	if (!model) throw new Error("no model is selected");
	const reply = await ctx.modelRegistry.complete(model, {
		systemPrompt: options.system,
		messages: [{ role: "user", content, timestamp: Date.now() }],
	});
	const text = reply.content.flatMap((part) => (part.type === "text" ? [part.text] : [])).join("").trim();
	if (!text && reply.errorMessage) throw new Error(reply.errorMessage);
	return { text, cost: reply.usage?.cost?.total ?? 0 };
}

/** The visual review: figo's prompt, then each file under its name (pictures as images). */
export function consult(ctx: ExtensionContext, prompt: string, files: Attached[]): Promise<Reply> {
	return complete(ctx, [{ type: "text", text: prompt }, ...files.flatMap(attach)]);
}

function attach(file: Attached): (TextContent | ImageContent)[] {
	const mime = IMAGES[extname(file.name).toLowerCase()];
	if (mime) return [{ type: "text", text: `${file.name}:` }, { type: "image", data: file.data, mimeType: mime }];
	return [{ type: "text", text: `${file.name}:\n\n${Buffer.from(file.data, "base64").toString("utf-8")}` }];
}

/** /figo-ask: a quick model answers from the task state, the brief, and the latest messages. */
export function answer(ctx: ExtensionContext, question: string, state: string, brief: string): Promise<Reply> {
	const material = [state, `# The brief\n${read(brief) || "(not written yet)"}`, `# The session's latest messages\n${recent(ctx)}`];
	return complete(ctx, [{ type: "text", text: question }], {
		system: [ASK_SYSTEM, ...material].join("\n\n"),
		model: SIDE_MODEL,
	});
}

function read(path: string): string {
	try {
		return path ? readFileSync(path, "utf-8").trim() : "";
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
