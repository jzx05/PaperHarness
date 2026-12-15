import { test } from "node:test";
import assert from "node:assert/strict";
import { ProgressBoard, Throttle, PROGRESS_WIDGET } from "../progress.ts";

const LIVE = { step: "searching the web", waiting: false, stopping: false, elapsedMs: 372_000, costUsd: 0.42 };

function board(clock: { t: number }): ProgressBoard {
	const b = new ProgressBoard(() => clock.t);
	b.start("/p/packs/paper/proj/figures/fig-method", "figo-paper");
	return b;
}

test("the widget has one fixed name", () => {
	assert.equal(PROGRESS_WIDGET, "figo-progress");
});

test("stages carry their state and elapsed time", () => {
	const clock = { t: 0 };
	const b = board(clock);
	assert.equal(b.event("plan", { stages: ["prepare", "spec", "style", "blueprint", "deliver"], done: ["spec"] }), true);
	let stages = b.snapshot(LIVE).stages;
	assert.deepEqual(stages[1], { name: "spec", state: "done", elapsed_ms: null });
	b.event("stage", { stage: "prepare" });
	clock.t = 5_000;
	b.event("stage", { stage: "style" });
	stages = b.snapshot(LIVE).stages;
	assert.deepEqual(stages[0], { name: "prepare", state: "done", elapsed_ms: 5_000 });
	assert.equal(stages[2].state, "current");
	// The current stage carries its time so far, so a page can tick it.
	clock.t = 6_500;
	assert.deepEqual(b.snapshot(LIVE).stages[2], { name: "style", state: "current", elapsed_ms: 1_500 });
	clock.t = 8_000;
	b.event("stage", { stage: "style", done: true });
	assert.deepEqual(b.snapshot(LIVE).stages[2], { name: "style", state: "done", elapsed_ms: 3_000 });
	// A name outside the plan is a step inside the current stage, not a stage.
	assert.equal(b.event("stage", { stage: "round 2" }), false);
	assert.equal(b.snapshot(LIVE).stages.length, 5);
});

test("jobs name every slot before anything is drawn", () => {
	const b = board({ t: 0 });
	const jobs = [0, 1, 2].map((d) => ({ name: `c${d + 1}`, model: "m", direction: d }));
	b.event("drawing", { total: 3, models: ["m"], jobs, what: "blueprint" });
	const drawing = b.snapshot(LIVE).drawing;
	assert.equal(drawing?.total, 3);
	assert.deepEqual(
		drawing?.candidates.map((c) => [c.name, c.model, c.direction, c.state]),
		[["c1", "m", 0, "drawing"], ["c2", "m", 1, "drawing"], ["c3", "m", 2, "drawing"]],
	);
});

test("a failed attempt retries until a final failure", () => {
	const b = board({ t: 0 });
	b.event("drawing", { total: 2, models: ["m"] });
	b.event("candidate", { name: "c2", attempt: 1, error: "HTTP 429 too many\nmore" });
	let c2 = b.snapshot(LIVE).drawing?.candidates.find((c) => c.name === "c2");
	assert.deepEqual([c2?.state, c2?.attempt, c2?.error], ["retrying", 1, "HTTP 429 too many"]);
	b.event("candidate", { name: "c2", image: "blueprint/candidates/c2.png" });
	c2 = b.snapshot(LIVE).drawing?.candidates.find((c) => c.name === "c2");
	assert.deepEqual([c2?.state, c2?.image, c2?.error], ["drawn", "blueprint/candidates/c2.png", undefined]);
	b.event("candidate", { name: "c3", attempt: 4, error: "x".repeat(300), final: true });
	const c3 = b.snapshot(LIVE).drawing?.candidates.find((c) => c.name === "c3");
	assert.equal(c3?.state, "failed");
	assert.equal(c3?.error?.length, 120);
});

test("references and the chosen blueprint are kept", () => {
	const b = board({ t: 0 });
	b.event("reference", { direction: 1, image: "set-1-2.png" });
	b.event("reference", { direction: 1, image: "set-1-3.png" });
	b.event("reference", { direction: 2, image: null });
	b.event("blueprint", { chosen: "c2", image: "blueprint/blueprint.png" });
	const snap = b.snapshot(LIVE);
	assert.deepEqual(snap.references, [{ direction: 1, image: "set-1-3.png" }, { direction: 2, image: null }]);
	assert.equal(snap.chosen, "c2");
	assert.equal(b.event("tool", { tool: "read_skill" }), false);
});

test("the snapshot carries the live line, clock and cost", () => {
	const snap = board({ t: 0 }).snapshot(LIVE);
	assert.equal(snap.v, 1);
	assert.equal(snap.pack, "/p/packs/paper/proj/figures/fig-method");
	assert.equal(snap.command, "figo-paper");
	assert.equal(snap.step, "searching the web");
	assert.equal(snap.elapsed_ms, 372_000);
	assert.equal(snap.cost_usd, 0.42);
	assert.equal(snap.drawing, null);
	// It travels as one JSON line.
	assert.deepEqual(JSON.parse(JSON.stringify(snap)), snap);
});

test("sends are throttled with a trailing send", () => {
	const clock = { t: 0 };
	const pending: { fn: () => void; at: number }[] = [];
	let sent = 0;
	const throttle = new Throttle(
		() => sent++,
		250,
		() => clock.t,
		(fn, ms) => pending.push({ fn, at: clock.t + ms }),
	);
	throttle.request();
	clock.t = 40;
	throttle.request();
	clock.t = 90;
	throttle.request();
	assert.equal(sent, 1); // the first goes at once
	assert.equal(pending.length, 1); // one trailing send, not one per request
	clock.t = pending[0].at;
	pending[0].fn();
	assert.equal(sent, 2);
	// flush sends now and the pending trailing send does nothing.
	throttle.request();
	throttle.flush();
	assert.equal(sent, 3);
	for (const p of pending.splice(1)) p.fn();
	assert.equal(sent, 3);
});

test("the pack is named once figo opens it, without losing the run so far", () => {
	const b = new ProgressBoard(() => 0);
	b.start("", "figo-paper");
	b.event("plan", { stages: ["prepare", "spec"], done: [] });
	b.setPack("/p/packs/paper/proj/figures/fig-method");
	const snap = b.snapshot(LIVE);
	assert.equal(snap.pack, "/p/packs/paper/proj/figures/fig-method");
	assert.equal(snap.stages.length, 2);
});
