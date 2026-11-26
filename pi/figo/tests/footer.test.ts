import { test } from "node:test";
import assert from "node:assert/strict";
import { figoLine } from "../footer.ts";

test("the figo line shows the mode, phase and time", () => {
	assert.equal(
		figoLine({ mode: "manual", active: true, step: "spec", elapsedMs: 133_000 }),
		"⏸ manual mode on (f2 to cycle) · figo · spec · 2m13s",
	);
	assert.equal(
		figoLine({ mode: "auto", active: true, step: "draw", elapsedMs: 8_000 }),
		"⏵⏵ auto mode on (f2 to cycle) · figo · draw · 8s",
	);
});

test("an idle line keeps the mode", () => {
	assert.equal(
		figoLine({ mode: "manual", active: false, step: "", elapsedMs: 0 }),
		"⏸ manual mode on (f2 to cycle)",
	);
});

test("the job tail and other statuses come after figo, and a narrow line drops them first", () => {
	const state = {
		mode: "manual" as const,
		active: true,
		step: "spec",
		elapsedMs: 1_000,
	};
	const wide = figoLine(state, {
		job: "icons build · reading the set",
		others: ["voice listening"],
		width: 200,
	});
	assert.match(wide, /figo · spec · 1s · icons build · reading the set voice listening$/);
	const narrow = figoLine(state, {
		job: "icons build · reading the set",
		others: ["voice listening"],
		width: 60,
	});
	assert.equal(narrow, "⏸ manual mode on (f2 to cycle) · figo · spec · 1s");
});

test("control characters cannot break the line", () => {
	assert.equal(
		figoLine({ mode: "manual", active: true, step: "a\nb\tc", elapsedMs: 0 }),
		"⏸ manual mode on (f2 to cycle) · figo · a b c · 0s",
	);
});
