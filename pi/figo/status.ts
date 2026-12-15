// The one-line status of a figure run: what it is doing, how long, what it
// cost, and how to stop it. The line is rebuilt from state on every tick, so
// an event only changes a field and a silent run still shows it is alive.

/** State behind the status line. Times are epoch milliseconds. */
export interface StatusState {
	step: string;
	startedAt: number;
	lastEventAt: number;
	cost: number;
	/** An explicit wait (a question for the user); replaces the step while set. */
	waiting?: string;
	stopping?: boolean;
}

/** A duration as `8s`, `2m13s`, or `1h02m`; hours drop the seconds. */
export function formatElapsed(ms: number): string {
	const total = Math.max(0, Math.floor(ms / 1000));
	const hours = Math.floor(total / 3600);
	if (hours > 0) {
		const minutes = Math.floor((total % 3600) / 60);
		return `${hours}h${String(minutes).padStart(2, "0")}m`;
	}
	const minutes = Math.floor(total / 60);
	const seconds = total % 60;
	return minutes > 0 ? `${minutes}m${seconds}s` : `${seconds}s`;
}

/** The status line as one clean line; control characters become spaces. */
export function formatStatus(state: StatusState, now: number): string {
	const step = (state.stopping ? "stopping" : state.step)
		.replace(/[\r\n\t]+/g, " ")
		.replace(/\s+/g, " ")
		.trim();
	const elapsed = formatElapsed(now - state.startedAt);
	return `figo · ${step} · ${elapsed} · $${state.cost.toFixed(2)} · /figo-stop`;
}

/** What a silent step is most likely waiting on. */
function waitingFor(step: string): string {
	const text = step.toLowerCase();
	if (text.includes("blueprint") || text.includes("drawing")) return "image model";
	if (text.includes("export") || text.includes("deliver")) return "export";
	return "model";
}

/** The status line's state machine; the extension gives it the setter. */
export class StatusLine {
	private state: StatusState = { step: "", startedAt: 0, lastEventAt: 0, cost: 0 };
	private active = false;
	private readonly set: (text: string | undefined) => void;
	private readonly now: () => number;

	constructor(set: (text: string | undefined) => void, now: () => number = Date.now) {
		this.set = set;
		this.now = now;
	}

	start(step: string): void {
		const now = this.now();
		this.active = true;
		this.state = { step, startedAt: now, lastEventAt: now, cost: 0 };
		this.tick();
	}

	/** A new step is news: it shows as it is, not as "waiting on" after a
	 * silence. A client reads the step off the line (``error`` when figo failed
	 * in RPC mode), so it must not be masked. */
	step(text: string): void {
		if (!this.active) return;
		this.state.step = text;
		this.state.waiting = undefined;
		this.state.lastEventAt = this.now();
		this.tick();
	}

	/** A stop was asked for; the ticker must not turn this into "waiting on model". */
	stop(): void {
		if (!this.active) return;
		this.state.stopping = true;
		this.tick();
	}

	event(): void {
		if (!this.active) return;
		this.state.lastEventAt = this.now();
		this.state.waiting = undefined;
		this.tick();
	}

	waiting(text: string | undefined): void {
		if (!this.active) return;
		this.state.waiting = text;
		this.tick();
	}

	cost(usd: number): void {
		if (!this.active) return;
		this.state.cost = usd;
		this.tick();
	}

	/** The line's fields for another surface (the footer); the ticker's waiting rule applies. */
	snapshot(): { active: boolean; step: string; elapsedMs: number } {
		if (!this.active) return { active: false, step: "", elapsedMs: 0 };
		const now = this.now();
		const waiting =
			this.state.waiting ??
			(now - this.state.lastEventAt > 5_000
				? `waiting on ${waitingFor(this.state.step)}`
				: undefined);
		return {
			active: true,
			step: this.state.stopping ? "stopping" : (waiting ?? this.state.step),
			elapsedMs: now - this.state.startedAt,
		};
	}

	tick(): void {
		if (!this.active) return;
		const now = this.now();
		const waiting =
			this.state.waiting ??
			(now - this.state.lastEventAt > 5_000
				? `waiting on ${waitingFor(this.state.step)}`
				: undefined);
		this.set(formatStatus({ ...this.state, step: waiting ?? this.state.step }, now));
	}

	clear(): void {
		this.active = false;
		this.state = { step: "", startedAt: 0, lastEventAt: 0, cost: 0 };
		this.set(undefined);
	}
}

/** One interval, started and stopped with the run. */
export class Ticker {
	private timer: ReturnType<typeof setInterval> | undefined;
	private readonly intervalMs: number;
	private readonly tick: () => void;

	constructor(intervalMs: number, tick: () => void) {
		this.intervalMs = intervalMs;
		this.tick = tick;
	}

	start(): void {
		if (this.timer !== undefined) return;
		this.timer = setInterval(this.tick, this.intervalMs);
	}

	stop(): void {
		if (this.timer === undefined) return;
		clearInterval(this.timer);
		this.timer = undefined;
	}
}
