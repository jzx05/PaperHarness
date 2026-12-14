import { test } from "node:test";
import assert from "node:assert/strict";
import { delimiter } from "node:path";
import { prependPath } from "../python-path.ts";

test("figo's Python goes first on PATH for the phase, and comes off after it", () => {
	const env: NodeJS.ProcessEnv = { PATH: ["/opt/conda/bin", "/usr/bin"].join(delimiter) };
	const restore = prependPath("/repo/.venv/bin", env);
	assert.equal(env.PATH, ["/repo/.venv/bin", "/opt/conda/bin", "/usr/bin"].join(delimiter));
	restore();
	assert.equal(env.PATH, ["/opt/conda/bin", "/usr/bin"].join(delimiter));
});

test("a folder already first, or none, changes nothing", () => {
	const env: NodeJS.ProcessEnv = { PATH: ["/repo/.venv/bin", "/usr/bin"].join(delimiter) };
	prependPath("/repo/.venv/bin", env)();
	assert.equal(env.PATH, ["/repo/.venv/bin", "/usr/bin"].join(delimiter));
	prependPath(undefined, env)();
	assert.equal(env.PATH, ["/repo/.venv/bin", "/usr/bin"].join(delimiter));
});

test("Windows' Path key is kept, and a missing PATH is removed again", () => {
	const windows: NodeJS.ProcessEnv = { Path: "C:\\Windows" };
	const restore = prependPath("C:\\figo\\Scripts", windows);
	assert.equal(windows.Path, ["C:\\figo\\Scripts", "C:\\Windows"].join(delimiter));
	assert.equal(windows.PATH, undefined);
	restore();
	assert.equal(windows.Path, "C:\\Windows");
	const none: NodeJS.ProcessEnv = {};
	prependPath("/repo/.venv/bin", none)();
	assert.deepEqual(none, {});
});

test("a PATH changed by someone else meanwhile is left as they set it", () => {
	const env: NodeJS.ProcessEnv = { PATH: "/usr/bin" };
	const restore = prependPath("/repo/.venv/bin", env);
	env.PATH = "/somewhere/else";
	restore();
	assert.equal(env.PATH, "/somewhere/else");
});
