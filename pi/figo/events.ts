// What figo's events say to a person: the action behind a tool call, without
// its raw arguments. The status line and transcript notes use these strings.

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
