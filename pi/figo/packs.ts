// What the extension reads of a pack on disk (pack.json), and the session
// entry that remembers which pack this session's task works on.

import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import type { ExtensionContext } from "@earendil-works/pi-coding-agent";

/** Session entry: the pack this session's task works on, and whether the task is
 * running. Written when the task opens and when figo exits while pi still runs; a
 * pi that quits mid-task cannot write, so the last entry still says running. */
export const TASK = "figo-task";

function meta(path: string): any {
	try {
		return JSON.parse(readFileSync(join(path, "pack.json"), "utf-8"));
	} catch {
		return undefined;
	}
}

/** The pi session a pack last ran in, as figo recorded it in pack.json. */
export function piSession(root: string): string | undefined {
	return meta(root)?.pi_session;
}

/** The ``kind`` a pack's pack.json names (``poster``; a figure pack names none). */
export function packKind(path: string): string | undefined {
	const data = meta(path);
	return data && (data.kind ?? "figure");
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
	return last?.data?.running && last.data.root && existsSync(join(last.data.root, "pack.json"))
		? last.data.root
		: undefined;
}

/** Whether ``path`` lies inside a pack: a folder above it holds ``pack.json``. */
export function inPack(path: string): boolean {
	for (let dir = dirname(path); dir !== dirname(dir); dir = dirname(dir)) {
		if (existsSync(join(dir, "pack.json"))) return true;
	}
	return false;
}
