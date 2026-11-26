import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { PicturePicker, pickerAction, pickerExtras, type PickerResult } from "../picker.ts";

const any = { row: 0, options: 3, reply: "any" as const };

test("the extra rows follow the reply kind", () => {
	assert.deepEqual(pickerExtras("any"), ["type", "done"]);
	assert.deepEqual(pickerExtras("options_or_text"), ["type"]);
	assert.deepEqual(pickerExtras("options"), []);
});

test("arrows wrap and enter chooses the current row", () => {
	assert.deepEqual(pickerAction("\x1b[A", any), { kind: "move", row: 4 });
	assert.deepEqual(pickerAction("\x1b[B", { ...any, row: 4 }), {
		kind: "move",
		row: 0,
	});
	assert.deepEqual(pickerAction("\r", { ...any, row: 2 }), {
		kind: "choose",
		row: 2,
	});
	assert.deepEqual(pickerAction("\x1b", any), { kind: "cancel" });
});

test("a digit chooses an option directly", () => {
	assert.deepEqual(pickerAction("2", any), { kind: "choose", row: 1 });
	assert.equal(pickerAction("9", any), undefined);
});

test("t and d choose the type and done rows when present", () => {
	assert.deepEqual(pickerAction("t", any), { kind: "choose", row: 3 });
	assert.deepEqual(pickerAction("d", any), { kind: "choose", row: 4 });
	assert.deepEqual(pickerAction("t", { ...any, reply: "options" }), undefined);
	assert.deepEqual(pickerAction("d", { ...any, reply: "options_or_text" }), undefined);
});

test("the component draws the options and returns the chosen result", () => {
	const root = mkdtempSync(join(tmpdir(), "figo-picker-"));
	const image = join(root, "c1.png");
	writeFileSync(
		image,
		Buffer.from(
			"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
			"base64",
		),
	);
	let result: PickerResult | undefined;
	const theme = {
		fg: (_color: string, text: string) => text,
		bold: (text: string) => text,
	} as any;
	const q = {
		question: "Which candidate becomes the blueprint?",
		why: "The SVG follows it.",
		options: ["first", "second"],
		recommended: 0,
		images: [image],
		reply: "any" as const,
	};
	const picker = new PicturePicker(q, theme, (picked) => (result = picked), 30);
	const lines = picker.render(80).join("\n");
	assert.match(lines, /1\. first  \(recommended\)/);
	assert.match(lines, /2\. second/);
	assert.match(lines, /t\. Type an answer/);
	assert.match(lines, /d\. Done/);
	assert.match(lines, /Esc cancel/);
	picker.handleInput("2");
	assert.deepEqual(result, { kind: "option", index: 1 });
});
