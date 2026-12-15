import { test } from "node:test";
import assert from "node:assert/strict";
import { StatusLine, Ticker, formatElapsed, formatStatus } from "../status.ts";

test("elapsed is short and exact", () => {
	assert.equal(formatElapsed(8_000), "8s");
	assert.equal(formatElapsed(133_000), "2m13s");
	assert.equal(formatElapsed(3_723_000), "1h02m");
});

test("status is one clean line", () => {
	const text = formatStatus(
		{ step: "draw\n\tfigure", startedAt: 0, lastEventAt: 0, cost: 0.42 },
		133_000,
	);
	assert.equal(text, "figo · draw figure · 2m13s · $0.42 · /figo-stop");
});

test("a silent run turns into waiting, and an event clears it", () => {
	let now = 0;
	const seen: (string | undefined)[] = [];
	const line = new StatusLine((text) => seen.push(text), () => now);
	line.start("spec");
	now = 1_000;
	line.tick();
	now = 6_000;
	line.tick();
	assert.match(seen.at(-1)!, /waiting on model/);
	now = 31_000;
	line.tick();
	assert.match(seen.at(-1)!, /31s/);
	line.event();
	line.tick();
	assert.match(seen.at(-1)!, /spec/);
});

test("a step after a silence shows as itself, as an error must", () => {
	let now = 0;
	const seen: (string | undefined)[] = [];
	const line = new StatusLine((text) => seen.push(text), () => now);
	line.start("blueprint");
	now = 40_000;
	line.tick();
	assert.match(seen.at(-1)!, /waiting on image model/);
	// figo failed in RPC mode: the client reads "error" off the line.
	line.step("error");
	assert.equal(seen.at(-1), "figo · error · 40s · $0.00 · /figo-stop");
});

test("the snapshot carries the same waiting step as the line", () => {
	let now = 0;
	const line = new StatusLine(() => {}, () => now);
	assert.deepEqual(line.snapshot(), { active: false, step: "", elapsedMs: 0 });
	line.start("spec");
	now = 6_000;
	line.tick();
	assert.deepEqual(line.snapshot(), {
		active: true,
		step: "waiting on model",
		elapsedMs: 6_000,
	});
	line.stop();
	assert.equal(line.snapshot().step, "stopping");
});

test("an inactive line ignores steps and events", () => {
	let now = 0;
	const seen: (string | undefined)[] = [];
	const line = new StatusLine((text) => seen.push(text), () => now);
	line.step("x");
	line.event();
	line.tick();
	assert.deepEqual(seen, []);

	line.start("ask");
	line.clear();
	line.event();
	assert.deepEqual(seen, ["figo · ask · 0s · $0.00 · /figo-stop", undefined]);
});

test("stopping the ticker stops the clock", (t) => {
	t.mock.timers.enable({ apis: ["setInterval"] });
	let ticks = 0;
	const ticker = new Ticker(1000, () => ticks++);
	ticker.start();
	t.mock.timers.tick(3000);
	ticker.stop();
	t.mock.timers.tick(3000);
	assert.equal(ticks, 3);
});
