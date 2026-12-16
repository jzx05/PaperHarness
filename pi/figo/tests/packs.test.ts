import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { continueCommand, inPack, packKind, packState, piSession } from "../packs.ts";

function folder(file: string, data: object): string {
	const root = mkdtempSync(join(tmpdir(), "figo-pack-"));
	writeFileSync(join(root, file), JSON.stringify(data));
	return root;
}

test("each task's pack names its own kind and command", () => {
	const figure = folder("pack.json", {});
	const poster = folder("pack.json", { kind: "poster" });
	const edit = folder("edit.json", { task: "edit", versions: [] });
	assert.deepEqual(
		[figure, poster, edit].map(packKind),
		["figure", "poster", "edit"],
	);
	assert.deepEqual(
		[figure, poster, edit].map(continueCommand),
		["/figo-paper", "/figo-poster", "/figo-edit"],
	);
	assert.equal(packKind(mkdtempSync(join(tmpdir(), "figo-none-"))), undefined);
});

test("an edit pack keeps its session and is never delivered", () => {
	const edit = folder("edit.json", { task: "edit", pi_session: "/s.jsonl" });
	assert.equal(piSession(edit), "/s.jsonl");
	assert.equal(packState(edit), "incomplete");
	const archived = folder("edit.json", { task: "edit", archived: true });
	assert.equal(packState(archived), "archived");
});

test("a file inside an edit pack is inside a pack", () => {
	const edit = folder("edit.json", { task: "edit" });
	mkdirSync(join(edit, "rounds"));
	assert.equal(inPack(join(edit, "rounds", "plan.json")), true);
});
