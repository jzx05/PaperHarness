import { test } from "node:test";
import assert from "node:assert/strict";
import { formatTitle } from "../title.ts";

const base = "π - figo · 20261126-paper - PaperHarness";

test("a running phase is the title, with its time", () => {
	assert.equal(
		formatTitle({ base, running: { step: "draw", elapsedMs: 133_000 } }),
		"figo · draw · 2m13s",
	);
	assert.equal(
		formatTitle({ base, running: { step: "draw", elapsedMs: 8_000, stopping: true } }),
		"figo stopping · 8s",
	);
});

test("a question says where it is waiting", () => {
	assert.equal(
		formatTitle({
			base,
			running: { step: "spec", elapsedMs: 2_000, waiting: true, pack: "/packs/20261126-paper" },
		}),
		"figo waiting · 20261126-paper",
	);
});

test("idle, paused and error fall back in that order", () => {
	assert.equal(formatTitle({ base }), base);
	assert.equal(
		formatTitle({ base, paused: "/packs/20261126-paper" }),
		"figo paused · 20261126-paper",
	);
	assert.equal(
		formatTitle({ base, paused: "/packs/a", error: "/packs/b" }),
		"figo error · b",
	);
	assert.equal(
		formatTitle({ base, running: { step: "spec", elapsedMs: 1_000 } }),
		"figo · spec · 1s",
	);
});

test("the step cannot inject newlines", () => {
	assert.equal(
		formatTitle({ base, running: { step: "a\nb\tc", elapsedMs: 0 } }),
		"figo · a b c · 0s",
	);
});
