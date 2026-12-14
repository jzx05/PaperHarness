// The run strip: a few lines above the editor while a figure task runs. The
// first names the pack and keeps the clock and the cost; below it the run's
// stages are drawn as a chain (figo's `plan` event, then its `stage` events):
// done stages filled, the current one marked, the rest hollow, with what the
// run is doing right now under the current stage. Candidates being drawn add
// one line each below.

import { truncateToWidth, visibleWidth } from "@earendil-works/pi-tui";
import { formatElapsed } from "./status.ts";

export interface Stage {
	name: string;
	state: "done" | "current" | "pending";
}

/** The run's stages: the plan figo announces, moved along by its stage events. */
export class Trail {
	stages: Stage[] = [];
	/** Whether figo announced its plan; without one, stages join as they start. */
	private planned = false;

	plan(names: string[], done: string[]): void {
		this.planned = true;
		this.stages = names.map((name) => ({ name, state: done.includes(name) ? "done" : "pending" }));
	}

	/** A `stage` event; false when the name is not a stage of the chain (a step
	 * inside the current one, like the edit's rounds). Entering a stage closes
	 * the ones before it: a pipeline does not always say it left one, and one it
	 * skipped is behind the run all the same. */
	stage(name: string, left: boolean): boolean {
		let index = this.stages.findIndex((stage) => stage.name === name);
		if (index < 0) {
			if (this.planned) return false;
			if (left) return true;
			this.stages.push({ name, state: "pending" });
			index = this.stages.length - 1;
		}
		if (left) {
			this.stages[index].state = "done";
			return true;
		}
		this.stages.forEach((stage, i) => {
			if (i < index) stage.state = "done";
			else if (i > index && stage.state === "current") stage.state = "pending";
		});
		this.stages[index].state = "current";
		return true;
	}

	clear(): void {
		this.stages = [];
		this.planned = false;
	}
}

export interface StripState {
	/** The pack as `project/figure`, or empty while it is being created. */
	pack: string;
	stages: readonly Stage[];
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
/** The narrowest column a stage gets in the chain. */
const MIN_CELL = 8;

function clean(text: string): string {
	return text.replace(/\s+/g, " ").trim();
}

/** What the step adds to the stage it is in: "blueprint 2/4" adds "2/4",
 * "spec phase" nothing; after a stage closed, a step naming it is stale. */
function detail(stages: readonly Stage[], step: string): string {
	const current = stages.find((stage) => stage.state === "current");
	const named = current ?? [...stages].reverse().find((stage) => stage.state === "done");
	if (!named || !step.startsWith(named.name)) return step;
	if (!current) return "";
	const rest = step.slice(named.name.length).trim();
	return rest === "phase" ? "" : rest;
}

/** The strip's lines for a terminal ``width`` columns wide. */
export function renderStrip(state: StripState, width: number, paint: Paint = plain): string[] {
	const left = ` ${paint("bold", paint("accent", "figo"))}  ${paint("dim", state.pack || "new figure")}`;
	const right = paint("dim", `${formatElapsed(state.elapsedMs)} · $${state.cost.toFixed(2)} `);
	const gap = width - visibleWidth(left) - visibleWidth(right);
	const head = gap >= 2 ? left + " ".repeat(gap) + right : truncateToWidth(left, width);

	const mark = state.stopping ? paint("error", "■") : state.waiting ? paint("warning", "◆") : paint("accent", "◉");
	const step = clean(state.stopping ? "stopping" : state.step);
	const more = detail(state.stages, step);
	const tone = state.waiting ? "warning" : "dim";
	const drawing = (state.drawing ?? []).map((text) => truncateToWidth(`   ${text}`, width));
	const chain = renderChain(state.stages, mark, more, tone, width, paint);
	if (chain) return [head, ...chain, ...drawing];

	// The one-line trail: before any stage, or where the chain does not fit.
	const trail = state.stages.map((stage) =>
		stage.state === "done"
			? `${paint("success", "✓")} ${paint("dim", stage.name)}`
			: stage.state === "current"
				? `${mark} ${paint("bold", stage.name)}`
				: `${paint("dim", "○")} ${paint("dim", stage.name)}`,
	);
	const running = state.stages.some((stage) => stage.state === "current");
	if (!running && more) trail.push(`${mark} ${paint("bold", more)}`);
	else if (!running && !state.stages.length) trail.push(`${mark} ${paint("bold", step || "working")}`);
	else if (more) trail.push(paint(tone, more));
	return [head, truncateToWidth(` ${trail.join("  ")}`, width), ...drawing];
}

/** The stages as nodes on a line with their names under them, and the step
 * under the current one; undefined when there are none or they do not fit. */
function renderChain(
	stages: readonly Stage[],
	mark: string,
	more: string,
	tone: "warning" | "dim",
	width: number,
	paint: Paint,
): string[] | undefined {
	if (!stages.length) return undefined;
	const cell = Math.max(MIN_CELL, ...stages.map((stage) => visibleWidth(stage.name) + 2));
	if (1 + cell * (stages.length - 1) + visibleWidth(stages.at(-1)!.name) > width) return undefined;
	let nodes = " ";
	let names = " ";
	stages.forEach((stage, index) => {
		nodes +=
			stage.state === "done" ? paint("success", "●") : stage.state === "current" ? mark : paint("dim", "○");
		if (index < stages.length - 1) {
			// The line into a stage the run has reached is solid.
			const reached = stages[index + 1].state !== "pending";
			nodes += reached ? paint("success", "━".repeat(cell - 1)) : paint("dim", "─".repeat(cell - 1));
		}
		const label = stage.state === "current" ? paint("bold", stage.name) : paint("dim", stage.name);
		names += index < stages.length - 1 ? label + " ".repeat(cell - visibleWidth(stage.name)) : label;
	});
	const lines = [nodes, names];
	if (more) {
		const at = stages.findIndex((stage) => stage.state === "current");
		const text = at < 0 ? `${mark} ${paint("bold", more)}` : paint(tone, more);
		// Under the current stage, moved left as far as it must to fit.
		const column = Math.max(0, Math.min(at < 0 ? 0 : at * cell, width - 2 - visibleWidth(text)));
		lines.push(truncateToWidth(` ${" ".repeat(column)}${text}`, width));
	}
	return lines;
}
