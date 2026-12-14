import { test } from "node:test";
import assert from "node:assert/strict";
import { renderStrip, type Stage, type StripState, Trail } from "../strip.ts";

const base: StripState = {
	pack: "tinyloop/fig-method",
	stages: [],
	step: "",
	elapsedMs: 133_000,
	cost: 0.42,
	waiting: false,
	stopping: false,
};

const states = (trail: Trail) => trail.stages.map((stage) => `${stage.name}:${stage.state}`);

test("a plan lays out the stages; stage events move the run along it", () => {
	const trail = new Trail();
	trail.plan(["prepare", "spec", "style", "blueprint"], ["spec"]);
	assert.deepEqual(states(trail), ["prepare:pending", "spec:done", "style:pending", "blueprint:pending"]);
	trail.stage("prepare", false);
	assert.deepEqual(states(trail).slice(0, 2), ["prepare:current", "spec:done"]);
	// prepare never says it left; entering style closes it.
	trail.stage("style", false);
	assert.deepEqual(states(trail), ["prepare:done", "spec:done", "style:current", "blueprint:pending"]);
	// A name outside the plan is a step inside the current stage.
	assert.equal(trail.stage("planning the edit", false), false);
	trail.stage("style", true);
	assert.deepEqual(states(trail).slice(2), ["style:done", "blueprint:pending"]);
});

test("without a plan, stages join as they start", () => {
	const trail = new Trail();
	trail.stage("prepare", false);
	trail.stage("spec", false);
	trail.stage("spec", false);
	assert.deepEqual(states(trail), ["prepare:done", "spec:current"]);
});

const chain: Stage[] = [
	{ name: "prepare", state: "done" },
	{ name: "spec", state: "done" },
	{ name: "style", state: "current" },
	{ name: "blueprint", state: "pending" },
	{ name: "deliver", state: "pending" },
];

test("the strip names the pack, keeps the clock right, and draws the chain", () => {
	const lines = renderStrip({ ...base, stages: chain, step: "reading a skill" }, 80);
	assert.equal(lines[0].length, 80);
	assert.match(lines[0], /^ figo {2}tinyloop\/fig-method +2m13s · \$0\.42 $/);
	assert.deepEqual(lines.slice(1), [
		" ●━━━━━━━━━━●━━━━━━━━━━◉──────────○──────────○",
		" prepare    spec       style      blueprint  deliver",
		"                       reading a skill",
	]);
});

test("the step keeps only what it adds to the stage, and waiting or stopping change the mark", () => {
	const stages: Stage[] = [{ name: "spec", state: "done" }, { name: "blueprint", state: "current" }];
	const lines = renderStrip({ ...base, stages, step: "blueprint 2/4" }, 80);
	assert.deepEqual(lines.slice(1), [" ●━━━━━━━━━━◉", " spec       blueprint", "            2/4"]);
	const spec: Stage[] = [{ name: "spec", state: "current" }];
	assert.deepEqual(renderStrip({ ...base, stages: spec, step: "spec phase" }, 80).slice(1), [" ◉", " spec"]);
	assert.equal(renderStrip({ ...base, stages: spec, step: "waiting for you", waiting: true }, 80)[1], " ◆");
	assert.equal(renderStrip({ ...base, stages: spec, stopping: true }, 80)[1], " ■");
});

test("after a stage closes, a step that still names it is dropped; another shows at the start", () => {
	const stages: Stage[] = [{ name: "spec", state: "done" }, { name: "style", state: "pending" }];
	assert.equal(renderStrip({ ...base, stages, step: "spec phase" }, 80).length, 3);
	assert.equal(renderStrip({ ...base, stages, step: "choosing references" }, 80)[3], " ◉ choosing references");
});

test("a chain too wide for the terminal falls back to one line; drawing adds a line per candidate", () => {
	const lines = renderStrip({ ...base, stages: chain, step: "reading a skill" }, 50);
	assert.ok(lines[1].startsWith(" ✓ prepare  ✓ spec  ◉ style  ○ blueprint"), lines[1]);
	const drawn = renderStrip({ ...base, stages: chain, drawing: ["✓ c1 drawn", "✗ c2 failed"] }, 80);
	assert.deepEqual(drawn.slice(-2), ["   ✓ c1 drawn", "   ✗ c2 failed"]);
});

test("before any stage, the strip shows the step", () => {
	assert.equal(renderStrip({ ...base, pack: "", step: "preparing the paper" }, 80)[1], " ◉ preparing the paper");
	assert.match(renderStrip({ ...base, pack: "" }, 80)[0], /^ figo {2}new figure/);
});
