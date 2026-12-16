import { test } from "node:test";
import assert from "node:assert/strict";
import { split, typedInput } from "../args.ts";

test("quoted arguments stay whole", () => {
	assert.deepEqual(split(`"a b.png" --svg-only`), ["a b.png", "--svg-only"]);
});

test("an input box drops a pasted command line's own command and quotes", () => {
	assert.equal(typedInput("/figo-edit /x/test_44/figure.jpg", "figo-edit"), "/x/test_44/figure.jpg");
	assert.equal(typedInput(`  /figo-edit "/x/科研 项目/a.png" `, "figo-edit"), "/x/科研 项目/a.png");
	assert.equal(typedInput(`'/x/a b.png'`, "figo-edit"), "/x/a b.png");
	assert.equal(typedInput(undefined, "figo-edit"), "");
	// Another command's name, or a path that merely starts with it, is kept.
	assert.equal(typedInput("/figo-paper 2401.00001", "figo-edit"), "/figo-paper 2401.00001");
	assert.equal(typedInput("/figo-edits/a.png", "figo-edit"), "/figo-edits/a.png");
});
