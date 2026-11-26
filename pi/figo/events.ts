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

/** The end of a run as one compact transcript note. */
export function summaryNote(data: Summary): Note {
	const lines = [`status: ${data.status}`];
	if (data.gate) lines.push(`verdict: ${data.gate.passed ? "passed" : "failed"}`);
	if (data.elapsed_s !== undefined) {
		lines.push(`time: ${formatElapsed(data.elapsed_s * 1000)}`);
	}
	if (data.cost_usd !== undefined) lines.push(`agent cost: $${data.cost_usd.toFixed(2)}`);
	if (data.error) lines.push(`error: ${data.error}`);
	if (data.next) lines.push(`next: ${data.next}`);
	const files = data.exports?.length
		? data.exports
		: [data.figure, data.poster, data.image].filter(
				(path): path is string => Boolean(path),
			);
	if (files.length) lines.push(`files: ${files.join(", ")}`);
	if (data.report) lines.push(`report: ${data.report}`);
	for (const finding of (data.findings ?? []).slice(0, 3)) {
		lines.push(`finding: ${finding}`);
	}
	return { title: "Figure task ended", lines };
}
