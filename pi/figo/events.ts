// What figo's events say to a person: the action behind a tool call, without
// its raw arguments. The status line and transcript notes use these strings.

import { formatElapsed } from "./status.ts";
import type { Note } from "./ui.ts";

/** One `tool` event from figo's toolkit. */
export interface ToolEvent {
	tool: string;
	arguments?: unknown;
	error?: string | null;
}

const ACTIONS: Record<string, string> = {
	read_skill: "reading a skill",
	confirm_brief: "confirming the brief",
	ask_user: "asking you a question",
	write: "editing the figure",
	write_text_file: "editing the figure",
	render: "rendering the figure",
	preview_layout: "previewing the layout",
	submit_layout: "submitting the layout",
	set_attributes: "styling the figure",
	place_icon: "placing an icon",
	place_formulas: "typesetting formulas",
	generate_asset: "generating a picture",
	finish: "finishing",
};

/** A tool call as a short action; a failed call says so. */
export function describeTool(event: ToolEvent): string {
	const action = ACTIONS[event.tool] ?? event.tool.replace(/_/g, " ");
	return event.error ? `${action} (failed)` : action;
}

/** figo's `summary` notification, with the extension's clock and cost added. */
export interface Summary {
	status: string;
	gate?: { passed: boolean };
	elapsed_s?: number;
	cost_usd?: number;
	error?: string;
	next?: string;
	exports?: string[];
	figure?: string;
	poster?: string;
	image?: string;
	report?: string;
	findings?: string[];
}

/** Statuses that end a run well; any other status without an error needs a look. */
const DONE = new Set(["passed", "blueprint_ready", "spec_ready", "styled", "edited", "reconstructed"]);

/** The end of a run as one compact transcript note: the outcome is its title and color. */
export function summaryNote(data: Summary): Note {
	const status = data.status.replace(/_/g, " ");
	const passed = data.gate ? data.gate.passed : DONE.has(data.status);
	const title = data.error
		? "The figure task stopped with an error"
		: `${status.charAt(0).toUpperCase()}${status.slice(1)}`;
	// The title already says the status, unless an error took its place.
	const facts: [string, string][] = data.error ? [["status", status]] : [];
	if (data.gate) facts.push(["gate", data.gate.passed ? "passed" : "failed"]);
	if (data.elapsed_s !== undefined) facts.push(["time", formatElapsed(data.elapsed_s * 1000)]);
	if (data.cost_usd !== undefined) facts.push(["agent cost", `$${data.cost_usd.toFixed(2)}`]);
	if (data.error) facts.push(["error", data.error]);
	if (data.next) facts.push(["next", data.next]);
	const files = data.exports?.length
		? data.exports
		: [data.figure, data.poster, data.image].filter((path): path is string => Boolean(path));
	for (const file of files) facts.push(["file", file]);
	if (data.report) facts.push(["report", data.report]);
	for (const finding of (data.findings ?? []).slice(0, 3)) facts.push(["finding", finding]);
	return { title, kind: "summary", tone: data.error ? "error" : passed ? "success" : "warning", facts };
}
