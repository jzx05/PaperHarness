import { test } from "node:test";
import assert from "node:assert/strict";
import { ask, type Question } from "../ui.ts";

const question: Question = {
	id: "q-blueprint-1",
	question: "Which candidate becomes the blueprint?",
	why: "The SVG follows it.",
	options: ["first", "second"],
	recommended: 0,
	images: ["/tmp/c1.png"],
	reply: "any",
};

function fake(result: any, input = "typed") {
	const entries: unknown[] = [];
	let customCalls = 0;
	const pi = { appendEntry: (_type: string, data: unknown) => entries.push(data) } as any;
	const ctx = {
		mode: "tui",
		ui: {
			custom: async (_factory: unknown) => {
				customCalls += 1;
				return result;
			},
			input: async () => input,
			editor: async () => input,
			select: async () => undefined,
		},
	} as any;
	return { pi, ctx, entries, calls: () => customCalls };
}

test("an image question uses the picker and maps its result", async () => {
	const picked = fake({ kind: "option", index: 1 });
	assert.deepEqual(await ask(picked.pi, picked.ctx, question), { option: 1 });
	assert.equal(picked.calls(), 1);
	// The picker shows the image itself; the transcript keeps only the answer.
	assert.deepEqual(picked.entries, [{ title: "↳ second", tone: "quiet" }]);

	const typed = fake({ kind: "type" });
	assert.deepEqual(await ask(typed.pi, typed.ctx, question), { text: "typed" });
	assert.deepEqual(typed.entries, [{ title: "↳ typed", tone: "quiet" }]);
	const done = fake({ kind: "done" });
	assert.deepEqual(await ask(done.pi, done.ctx, question), { text: "done" });
	const cancel = fake({ kind: "cancel" });
	assert.deepEqual(await ask(cancel.pi, cancel.ctx, question), { cancel: true });
	assert.deepEqual(cancel.entries, [], "a cancelled question records no answer");
});

test("a text-only question keeps the select flow and writes the body note", async () => {
	const entries: unknown[] = [];
	const pi = { appendEntry: (_type: string, data: unknown) => entries.push(data) } as any;
	const ctx = {
		mode: "rpc",
		ui: {
			select: async () => "second",
			input: async () => "typed",
			editor: async () => "typed",
		},
	} as any;
	assert.deepEqual(await ask(pi, ctx, { ...question, images: [] }), {
		option: 1,
	});
	assert.deepEqual(entries, [{ title: "↳ second", tone: "quiet" }]);
	entries.length = 0;
	assert.deepEqual(
		await ask(pi, ctx, { ...question, images: [], question: "Head\n\nBody" }),
		{ option: 1 },
	);
	assert.equal((entries[0] as any).title, "Head");
});

test("an edit's recap lists each round's request and outcome", async () => {
	const { progressNote } = await import("../ui.ts");
	const shown = progressNote({
		status: "version 1",
		next: "the next edit request",
		sessions: [
			{ phase: "round 1", request: "make the Encoder box light blue", gate_passed: true },
			{ phase: "round 2", request: "bigger title", gate_passed: false },
		],
	});
	assert.deepEqual(shown.facts, [
		["status", "version 1"],
		["round 1", "make the Encoder box light blue (kept)"],
		["round 2", "bigger title (not kept)"],
		["next", "the next edit request"],
	]);
});

test("an edit's recap names what the user chose to do", async () => {
	const { progressNote } = await import("../ui.ts");
	const shown = progressNote({ status: "version 0", next: "the next edit request", mode: "both", sessions: [] });
	assert.deepEqual(shown.facts, [
		["status", "version 0"],
		["mode", "edit, then reconstruct as SVG"],
		["next", "the next edit request"],
	]);
});
