import { test } from "node:test";
import assert from "node:assert/strict";
import { addStage, renderStrip, type Stage, type StripState } from "../strip.ts";

const base: StripState = {
	pack: "tinyloop/fig-method",
	stages: [],
	step: "",
	elapsedMs: 133_000,
	cost: 0.42,
	waiting: false,
	stopping: false,
};

test("entering a stage closes the ones before it; leaving checks it", () => {
	const stages: Stage[] = [];
	addStage(stages, "prepare", false); // a pipeline need not say it left
	addStage(stages, "spec", false);
	addStage(stages, "spec", false); // entered once
	assert.deepEqual(stages, [
		{ name: "prepare", done: true },
		{ name: "spec", done: false },
	]);
	addStage(stages, "spec", true);
	assert.deepEqual(stages.at(-1), { name: "spec", done: true });
});

test("the strip names the pack, keeps the clock right, and marks the current stage", () => {
	const stages = [
		{ name: "prepare", done: true },
		{ name: "spec", done: false },
	];
	const [head, trail] = renderStrip({ ...base, stages, step: "reading a skill" }, 60);
	assert.equal(head.length, 60);
	assert.match(head, /^ figo {2}tinyloop\/fig-method +2m13s · \$0\.42 $/);
	assert.equal(trail, " ✓ prepare  ● spec  reading a skill");
});

test("a step that repeats the stage keeps only what it adds", () => {
	const stages = [{ name: "blueprint", done: false }];
	const [, trail] = renderStrip({ ...base, stages, step: "blueprint 2/4" }, 80);
	assert.equal(trail, " ● blueprint  2/4");
	assert.equal(renderStrip({ ...base, stages: [{ name: "spec", done: false }], step: "spec phase" }, 80)[1], " ● spec");
});

test("after a stage closes, a step that still names it is dropped", () => {
	const stages = [{ name: "spec", done: true }];
	assert.equal(renderStrip({ ...base, stages, step: "spec phase" }, 80)[1], " ✓ spec");
	assert.equal(renderStrip({ ...base, stages, step: "exporting" }, 80)[1], " ✓ spec  ● exporting");
});

test("waiting and stopping change the mark; drawing adds a line per candidate", () => {
	const stages = [{ name: "spec", done: false }];
	assert.equal(renderStrip({ ...base, stages, step: "waiting for you", waiting: true }, 80)[1], " ◆ spec  waiting for you");
	assert.equal(renderStrip({ ...base, stages, stopping: true }, 80)[1], " ■ spec  stopping");
	const lines = renderStrip({ ...base, stages, drawing: ["✓ c1 drawn", "✗ c2 failed"] }, 80);
	assert.deepEqual(lines.slice(2), ["   ✓ c1 drawn", "   ✗ c2 failed"]);
});

test("before any stage, the strip shows the step", () => {
	assert.equal(renderStrip({ ...base, pack: "", step: "preparing the paper" }, 80)[1], " ● preparing the paper");
	assert.match(renderStrip({ ...base, pack: "" }, 80)[0], /^ figo {2}new figure/);
});
