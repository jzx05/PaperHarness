import { test } from "node:test";
import assert from "node:assert/strict";
import { figoLine } from "../footer.ts";

test("the figo line shows the mode and what f2 does", () => {
	assert.equal(figoLine({ mode: "manual" }), "⏸ manual mode · f2 to switch");
	assert.equal(figoLine({ mode: "auto" }), "⏵⏵ auto mode · f2 to switch");
});

test("the job tail and other statuses come after the mode, and a narrow line drops them first", () => {
	const wide = figoLine(
		{ mode: "manual" },
		{ job: "icons build · reading the set", others: ["voice listening"], width: 200 },
	);
	assert.match(wide, /f2 to switch {3}icons build · reading the set {3}voice listening$/);
	const narrow = figoLine(
		{ mode: "manual" },
		{ job: "icons build · reading the set", others: ["voice listening"], width: 40 },
	);
	assert.equal(narrow, "⏸ manual mode · f2 to switch");
});

test("control characters cannot break the line", () => {
	assert.equal(
		figoLine({ mode: "manual" }, { job: "a\nb\tc", width: 200 }),
		"⏸ manual mode · f2 to switch   a b c",
	);
});
