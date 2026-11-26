import { test } from "node:test";
import assert from "node:assert/strict";
import { summaryNote } from "../events.ts";

test("the summary keeps the reason, the next step, and the files", () => {
	const note = summaryNote({
		status: "new",
		error: "the spec session ended without a frozen spec",
		next: "run /figo-paper again",
		exports: ["exports/figure.pdf", "exports/figure.png"],
		findings: [],
	});
	assert.deepEqual(note.lines, [
		"status: new",
		"error: the spec session ended without a frozen spec",
		"next: run /figo-paper again",
		"files: exports/figure.pdf, exports/figure.png",
	]);
});

test("the summary is compact and keeps the top three findings", () => {
	const note = summaryNote({
		status: "passed",
		gate: { passed: true },
		elapsed_s: 1135.6,
		cost_usd: 0.772,
		report: "packs/x/report.md",
		findings: ["a", "b", "c", "d"],
	});
	assert.equal(note.title, "Figure task ended");
	assert.deepEqual(note.lines, [
		"status: passed",
		"verdict: passed",
		"time: 18m55s",
		"agent cost: $0.77",
		"report: packs/x/report.md",
		"finding: a",
		"finding: b",
		"finding: c",
	]);
});
