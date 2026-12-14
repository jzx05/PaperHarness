// The run strip: two lines above the editor while a figure task runs. The
// first names the pack and keeps the clock and the cost; the second is the
// trail of stages the run has entered (figo's `stage` events), done ones
// checked and the current one marked, with what it is doing right now.
// Candidates being drawn add one line each below.

import { truncateToWidth, visibleWidth } from "@earendil-works/pi-tui";
import { formatElapsed } from "./status.ts";

export interface Stage {
	name: string;
	done: boolean;
}

export interface StripState {
	/** The pack as `project/figure`, or empty while it is being created. */
	pack: string;
	stages: Stage[];
	/** What the run does right now (the status line's step). */
	step: string;
	elapsedMs: number;
	cost: number;
	/** A question waits for the user. */
	waiting: boolean;
	stopping: boolean;
	/** The candidates being drawn, already painted. */
	drawing?: string[];
}

export type Paint = (style: "accent" | "success" | "warning" | "error" | "dim" | "bold", text: string) => string;

const plain: Paint = (_style, text) => text;

/** Record a `stage` event. Entering a stage closes the ones before it (a
 * pipeline does not always say it left one) and adds it once; leaving checks it. */
export function addStage(stages: Stage[], name: string, done: boolean): void {
	const open = stages.find((stage) => stage.name === name && !stage.done);
	if (done) {
		if (open) open.done = true;
		return;
	}
	if (open) return;
	for (const stage of stages) stage.done = true;
	stages.push({ name, done: false });
}

function clean(text: string): string {
	return text.replace(/\s+/g, " ").trim();
}

/** The strip's lines for a terminal ``width`` columns wide. */
export function renderStrip(state: StripState, width: number, paint: Paint = plain): string[] {
	const left = ` ${paint("bold", paint("accent", "figo"))}  ${paint("dim", state.pack || "new figure")}`;
	const right = paint("dim", `${formatElapsed(state.elapsedMs)} · $${state.cost.toFixed(2)} `);
	const gap = width - visibleWidth(left) - visibleWidth(right);
	const head = gap >= 2 ? left + " ".repeat(gap) + right : truncateToWidth(left, width);

	const mark = state.stopping
		? paint("error", "■")
		: state.waiting
			? paint("warning", "◆")
			: paint("accent", "●");
	const trail = state.stages.map((stage) =>
		stage.done ? `${paint("success", "✓")} ${paint("dim", stage.name)}` : `${mark} ${paint("bold", stage.name)}`,
	);
	const step = clean(state.stopping ? "stopping" : state.step);
	const last = state.stages.at(-1);
	const running = last && !last.done;
	// A step that names the stage again keeps only what it adds: "blueprint 2/4"
	// shows "2/4", and "spec phase" nothing.
	const detail = running && step.startsWith(`${last.name} `) ? step.slice(last.name.length + 1) : step;
	if (!running) {
		// After a stage closes, a step that still names it is stale.
		if (!last || !step.startsWith(last.name)) trail.push(`${mark} ${paint("bold", step || "working")}`);
	} else if (detail && detail !== last.name && detail !== "phase") {
		trail.push(paint(state.waiting ? "warning" : "dim", detail));
	}
	const line = ` ${trail.join(paint("dim", "  "))}`;

	const drawing = (state.drawing ?? []).map((text) => truncateToWidth(`   ${text}`, width));
	return [head, truncateToWidth(line, width), ...drawing];
}
