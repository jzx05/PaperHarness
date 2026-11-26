import { test } from "node:test";
import assert from "node:assert/strict";
import { channel, clean, notify, toastScript } from "../notify.ts";

test("the channel follows the terminal", () => {
	assert.equal(channel({ WT_SESSION: "1" }), "windows");
	assert.equal(channel({ KITTY_WINDOW_ID: "7" }), "kitty");
	assert.equal(channel({ TERM_PROGRAM: "vscode" }), "bell");
	assert.equal(channel({ TERM_PROGRAM: "Apple_Terminal" }), "bell");
	assert.equal(channel({ TERM_PROGRAM: "WezTerm" }), "osc777");
	assert.equal(channel({}), "osc777");
});

test("text is one line without control characters or separators", () => {
	assert.equal(clean(" a\nb\tc\x07 d; e "), "a b c d e");
	assert.equal(clean("x".repeat(30), 10), "x".repeat(10));
});

test("the Windows toast escapes quotes", () => {
	const script = toastScript("it's", "a 'quote'");
	assert.match(script, /CreateTextNode\('it''s'\)/);
	assert.match(script, /CreateTextNode\('a ''quote'''\)/);
	assert.match(script, /CreateToastNotifier\('figo'\)/);
});

test("OSC 777 carries the title and body", () => {
	const written: string[] = [];
	const used = notify("figo · pack", "waiting for you", {}, (text) => written.push(text));
	assert.equal(used, "osc777");
	assert.deepEqual(written, ["\x1b]777;notify;figo · pack;waiting for you\x07"]);
});

test("Kitty writes its two OSC 99 parts; a bell terminal rings", () => {
	const kitty: string[] = [];
	assert.equal(
		notify("t", "b", { KITTY_WINDOW_ID: "1" }, (text) => kitty.push(text)),
		"kitty",
	);
	assert.equal(kitty.length, 2);
	assert.match(kitty[0], /^\x1b\]99;i=figo:d=0;t/);
	assert.match(kitty[1], /p=body;b/);

	const bell: string[] = [];
	assert.equal(
		notify("t", "b", { TERM_PROGRAM: "vscode" }, (text) => bell.push(text)),
		"bell",
	);
	assert.deepEqual(bell, ["\x07"]);
});
