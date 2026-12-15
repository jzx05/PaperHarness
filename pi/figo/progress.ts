// The figure task's progress as one snapshot, for front ends that draw the
// run themselves (figo web, through pi's RPC mode). It is a view of figo's
// own events (`plan`, `stage`, `drawing`, `candidate`, `reference`,
// `blueprint`); the pipeline's logic stays in Python. The terminal draws
// the same events as its strip (strip.ts); the two follow the same rules:
// entering a stage closes the ones before it, and a stage name outside the
// plan is a step inside the current stage.

/** The widget a snapshot travels in, as its only line of JSON. */
export const PROGRESS_WIDGET = "figo-progress";
/** A failed attempt's error is cut to its first line, this long at most. */
const ERROR_MAX = 120;

export type StageState = "done" | "current" | "pending";
export type CandidateState = "drawing" | "retrying" | "drawn" | "failed";

export interface ProgressStage {
	name: string;
	state: StageState;
	/** How long the stage ran in this run (the current one: so far); null for one done in an earlier run. */
	elapsed_ms: number | null;
}

export interface ProgressCandidate {
	name: string;
	model?: string;
	direction?: number;
	state: CandidateState;
	/** Pack-relative, once drawn. */
	image?: string;
	attempt?: number;
	error?: string;
}

export interface ProgressSnapshot {
	v: 1;
	pack: string;
	command: string;
	stages: ProgressStage[];
	step: string;
	waiting: boolean;
	stopping: boolean;
	elapsed_ms: number;
	cost_usd: number;
	drawing: { what: string; total: number; models: string[]; candidates: ProgressCandidate[] } | null;
	references: { direction: number; image: string | null }[];
	chosen: string | null;
}

/** What only the extension knows: the status line's step, the clock, the cost. */
export interface LiveLine {
	step: string;
	waiting: boolean;
	stopping: boolean;
	elapsedMs: number;
	costUsd: number;
}

interface Stage {
	name: string;
	state: StageState;
	startedAt?: number;
	elapsedMs: number | null;
}

export class ProgressBoard {
	private pack = "";
	private command = "";
	private stages: Stage[] = [];
	private planned = false;
	private drawing: ProgressSnapshot["drawing"] = null;
	private references: ProgressSnapshot["references"] = [];
	private chosen: string | null = null;
	private readonly now: () => number;

	constructor(now: () => number = Date.now) {
		this.now = now;
	}

	/** A new run: everything from the last one is dropped. */
	start(pack: string, command: string): void {
		this.pack = pack;
		this.command = command;
		this.stages = [];
		this.planned = false;
		this.drawing = null;
		this.references = [];
		this.chosen = null;
	}

	/** The pack's folder, known once figo opens it (after the run started). */
	setPack(pack: string): void {
		this.pack = pack;
	}

	/** Take one of figo's events; true when the snapshot changed. */
	event(type: string, data: any): boolean {
		data = data && typeof data === "object" ? data : {};
		switch (type) {
			case "plan":
				return this.plan(data.stages ?? [], data.done ?? []);
			case "stage":
				return this.stage(String(data.stage ?? ""), Boolean(data.done));
			case "drawing":
				return this.startDrawing(data);
			case "candidate":
				return this.candidate(data);
			case "reference":
				return this.reference(Number(data.direction), data.image ?? null);
			case "blueprint":
				this.chosen = data.chosen ?? null;
				return true;
			default:
				return false;
		}
	}

	snapshot(live: LiveLine): ProgressSnapshot {
		return {
			v: 1,
			pack: this.pack,
			command: this.command,
			stages: this.stages.map(({ name, state, startedAt, elapsedMs }) => ({
				name,
				state,
				// The current stage's time so far; the page ticks it on between snapshots.
				elapsed_ms: state === "current" && startedAt !== undefined ? this.now() - startedAt : elapsedMs,
			})),
			step: live.step,
			waiting: live.waiting,
			stopping: live.stopping,
			elapsed_ms: live.elapsedMs,
			cost_usd: live.costUsd,
			drawing: this.drawing && { ...this.drawing, candidates: this.drawing.candidates.map((c) => ({ ...c })) },
			references: this.references.map((r) => ({ ...r })),
			chosen: this.chosen,
		};
	}

	private plan(names: string[], done: string[]): boolean {
		this.planned = true;
		this.stages = names.map((name) => ({
			name,
			state: done.includes(name) ? "done" : "pending",
			elapsedMs: null,
		}));
		return true;
	}

	private stage(name: string, left: boolean): boolean {
		let index = this.stages.findIndex((stage) => stage.name === name);
		if (index < 0) {
			if (this.planned || left) return false;
			this.stages.push({ name, state: "pending", elapsedMs: null });
			index = this.stages.length - 1;
		}
		const now = this.now();
		if (left) {
			this.finish(this.stages[index], now);
			return true;
		}
		this.stages.forEach((stage, i) => {
			if (i < index && stage.state !== "done") this.finish(stage, now);
			else if (i > index && stage.state === "current") stage.state = "pending";
		});
		const entered = this.stages[index];
		if (entered.state !== "current") entered.startedAt = now;
		entered.state = "current";
		return true;
	}

	private finish(stage: Stage, now: number): void {
		if (stage.startedAt !== undefined) stage.elapsedMs = now - stage.startedAt;
		stage.state = "done";
	}

	private startDrawing(data: any): boolean {
		const jobs: { name: string; model?: string; direction?: number }[] = Array.isArray(data.jobs) ? data.jobs : [];
		this.drawing = {
			what: String(data.what ?? "blueprint"),
			total: Number(data.total ?? jobs.length),
			models: Array.isArray(data.models) ? data.models.map(String) : [],
			candidates: jobs.map((job) => ({
				name: String(job.name),
				model: job.model,
				direction: job.direction,
				state: "drawing",
			})),
		};
		return true;
	}

	private candidate(data: any): boolean {
		if (!this.drawing || !data.name) return false;
		const name = String(data.name);
		let slot = this.drawing.candidates.find((c) => c.name === name);
		if (!slot) {
			slot = { name, state: "drawing" };
			this.drawing.candidates.push(slot);
		}
		if (data.image) {
			slot.state = "drawn";
			slot.image = String(data.image);
			delete slot.error;
		} else {
			slot.state = data.final ? "failed" : "retrying";
			slot.attempt = data.attempt;
			slot.error = String(data.error ?? "").split("\n")[0].slice(0, ERROR_MAX);
		}
		return true;
	}

	private reference(direction: number, image: string | null): boolean {
		const kept = this.references.find((r) => r.direction === direction);
		if (kept) kept.image = image;
		else this.references.push({ direction, image });
		return true;
	}
}

/** At most one send per interval; a request inside the interval schedules
 * one trailing send, so the last state always goes out. */
export class Throttle {
	private lastSent = Number.NEGATIVE_INFINITY;
	private pending = false;
	private generation = 0;
	private readonly send: () => void;
	private readonly intervalMs: number;
	private readonly now: () => number;
	private readonly schedule: (fn: () => void, ms: number) => unknown;

	constructor(
		send: () => void,
		intervalMs = 250,
		now: () => number = Date.now,
		schedule: (fn: () => void, ms: number) => unknown = (fn, ms) => setTimeout(fn, ms),
	) {
		this.send = send;
		this.intervalMs = intervalMs;
		this.now = now;
		this.schedule = schedule;
	}

	request(): void {
		const wait = this.lastSent + this.intervalMs - this.now();
		if (wait <= 0 && !this.pending) {
			this.fire();
			return;
		}
		if (this.pending) return;
		this.pending = true;
		const generation = this.generation;
		this.schedule(() => {
			if (generation === this.generation) this.fire();
		}, Math.max(0, wait));
	}

	/** Send now; a scheduled trailing send is dropped. */
	flush(): void {
		this.fire();
	}

	private fire(): void {
		this.generation += 1;
		this.pending = false;
		this.lastSent = this.now();
		this.send();
	}
}
