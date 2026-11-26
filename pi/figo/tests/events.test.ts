import { test } from "node:test";
import assert from "node:assert/strict";
import { describeTool } from "../events.ts";

test("tool names become short actions", () => {
	assert.equal(describeTool({ tool: "read_skill" }), "reading a skill");
	assert.equal(describeTool({ tool: "confirm_brief" }), "confirming the brief");
	assert.equal(describeTool({ tool: "set_attributes" }), "styling the figure");
	assert.equal(describeTool({ tool: "render" }), "rendering the figure");
	assert.equal(describeTool({ tool: "some_new_tool" }), "some new tool");
});

test("a failed tool says so", () => {
	assert.equal(
		describeTool({ tool: "render", error: "boom" }),
		"rendering the figure (failed)",
	);
});
