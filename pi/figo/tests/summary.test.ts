import { test } from "node:test";
import assert from "node:assert/strict";
import { summaryNote } from "../events.ts";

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
		"cost: $0.77",
		"report: packs/x/report.md",
		"finding: a",
		"finding: b",
		"finding: c",
	]);
});
