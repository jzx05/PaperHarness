import { test } from "node:test";
import assert from "node:assert/strict";
import { parseModel } from "../side.ts";

test("a side model is provider/id or a bare id", () => {
	assert.deepEqual(parseModel("rayinai/gpt-6.1-sol"), {
		provider: "rayinai",
		id: "gpt-6.1-sol",
	});
	assert.deepEqual(parseModel("deepseek-flash"), { id: "deepseek-flash" });
	assert.deepEqual(parseModel("openrouter/meta/llama"), {
		provider: "openrouter",
		id: "meta/llama",
	});
});
