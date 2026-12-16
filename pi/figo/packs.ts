// What the extension reads of a pack on disk (pack.json, or an edit pack's
// edit.json), and the session entry that remembers which pack this session's
// task works on.

import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import type { ExtensionContext } from "@earendil-works/pi-coding-agent";

/** Session entry: the pack this session's task works on, and whether the task is
 * running. Written when the task opens and when figo exits while pi still runs; a
 * pi that quits mid-task cannot write, so the last entry still says running. */
export const TASK = "figo-task";

/** Where a pack keeps its metadata: figure and poster packs in pack.json, an edit pack in edit.json. */
const META_FILES = ["pack.json", "edit.json"];

function meta(path: string): any {
	for (const name of META_FILES) {
		try {
			return JSON.parse(readFileSync(join(path, name), "utf-8"));
		} catch {}
	}
	return undefined;
}

/** The pi session a pack last ran in, as figo recorded it in pack.json. */
export function piSession(root: string): string | undefined {
	return meta(root)?.pi_session;
}

/** Which task a pack belongs to: ``poster`` and ``edit`` say so, a figure pack names none. */
export function packKind(path: string): "figure" | "poster" | "edit" | undefined {
	const data = meta(path);
	if (!data) return undefined;
	if (data.task === "edit") return "edit";
	return data.kind === "poster" ? "poster" : "figure";
}

/** The command that goes on with a pack: /figo-paper, /figo-poster, or /figo-edit. */
export function continueCommand(root: string): string {
	const kind = packKind(root);
	return kind === "edit" ? "/figo-edit" : kind === "poster" ? "/figo-poster" : "/figo-paper";
}

/** Where a pack stands, for the /figo-paper picker: delivered, in progress, or set aside. */
export function packState(path: string): "passed" | "incomplete" | "archived" | undefined {
	const data = meta(path);
	if (!data) return undefined;
	if (data.archived) return "archived";
	return data.result || data.fill?.passed ? "passed" : "incomplete";
}

/** The pack whose task this session was running when its pi closed, if any. */
export function pausedPack(ctx: ExtensionContext): string | undefined {
	const tasks = ctx.sessionManager
		.getEntries()
		.filter((entry: any) => entry.type === "custom" && entry.customType === TASK);
	const last = tasks.at(-1) as { data?: { root?: string; running?: boolean } } | undefined;
	return last?.data?.running && last.data.root && packKind(last.data.root) ? last.data.root : undefined;
}

/** Whether ``path`` lies inside a pack: a folder above it holds ``pack.json`` or ``edit.json``. */
export function inPack(path: string): boolean {
	for (let dir = dirname(path); dir !== dirname(dir); dir = dirname(dir)) {
		if (META_FILES.some((name) => existsSync(join(dir, name)))) return true;
	}
	return false;
}
