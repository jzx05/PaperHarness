// The terminal title: what a glance at the tab says when the footer is below
// the fold or the terminal is not focused.

import { basename } from "node:path";
import { formatElapsed } from "./status.ts";

export interface TitleState {
	/** pi's own title, restored when nothing of figo's is happening. */
	base: string;
	running?: {
		step: string;
		elapsedMs: number;
		stopping?: boolean;
		/** A question for the user, not a silent model wait. */
		waiting?: boolean;
		pack?: string;
	};
	paused?: string;
	error?: string;
}

function clean(text: string): string {
	return text
		.replace(/[\r\n\t]+/g, " ")
		.replace(/\s+/g, " ")
		.trim();
}

function packName(path: string | undefined): string {
	const name = path ? basename(path) : "";
	return clean(name) || "figure";
}

/** The title for the current state; running wins, then error, then paused, then pi's. */
export function formatTitle(state: TitleState): string {
	const running = state.running;
	if (running) {
		if (running.stopping) return `figo stopping · ${formatElapsed(running.elapsedMs)}`;
		if (running.waiting) return `figo waiting · ${packName(running.pack)}`;
		return `figo · ${clean(running.step) || "working"} · ${formatElapsed(running.elapsedMs)}`;
	}
	if (state.error) return `figo error · ${packName(state.error)}`;
	if (state.paused) return `figo paused · ${packName(state.paused)}`;
	return state.base;
}
