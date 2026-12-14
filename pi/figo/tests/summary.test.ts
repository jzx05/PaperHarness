import { test } from "node:test";
import assert from "node:assert/strict";
import { summaryNote } from "../events.ts";

test("an error becomes the title and keeps the reason, the next step, and the files", () => {
	const note = summaryNote({
		status: "new",
		error: "the spec session ended without a frozen spec",
		next: "run /figo-paper again",
		exports: ["exports/figure.pdf", "exports/figure.png"],
		findings: [],
	});
	assert.equal(note.title, "The figure task stopped with an error");
	assert.equal(note.tone, "error");
	assert.deepEqual(note.facts, [
		["status", "new"],
		["error", "the spec session ended without a frozen spec"],
		["next", "run /figo-paper again"],
		["file", "exports/figure.pdf"],
		["file", "exports/figure.png"],
	]);
});

test("the outcome is the title, and the summary keeps the top three findings", () => {
	const note = summaryNote({
		status: "passed",
		gate: { passed: true },
		elapsed_s: 1135.6,
		cost_usd: 0.772,
		report: "packs/x/report.md",
		findings: ["a", "b", "c", "d"],
	});
	assert.equal(note.title, "Passed");
	assert.equal(note.tone, "success");
	assert.deepEqual(note.facts, [
		["gate", "passed"],
		["time", "18m55s"],
		["agent cost", "$0.77"],
		["report", "packs/x/report.md"],
		["finding", "a"],
		["finding", "b"],
		["finding", "c"],
	]);
});

test("a figure that needs a decision is a warning", () => {
	const note = summaryNote({ status: "needs_decision", gate: { passed: false } });
	assert.equal(note.title, "Needs decision");
	assert.equal(note.tone, "warning");
	assert.equal(summaryNote({ status: "blueprint_ready" }).tone, "success");
});
