// One agent phase (the spec, a reconstruction, a poster phase) inside the
// open pi session.
//
// figo's `session` request starts a phase and is answered when it ends: the
// agent has settled, and the gate (figo's before_stop) let it stop. While a
// phase runs, the extension gives the model only this phase's context, prompt
// and tools (rules.ts, task.ts).

import { isAbsolute, resolve } from "node:path";

export interface ToolSpec {
	name: string;
	description: string;
	input_schema: Record<string, unknown>;
}

/** figo's `session` request (figo/planner/pi.py). */
export interface SessionRequest {
	phase: string;
	/** The pack: relative paths in the agent's file tools resolve here. */
	cwd: string;
	system_prompt: string;
	user_message: string;
	allow_bash: boolean;
	/** Start the user's MCP search servers for this phase. */
	allow_web: boolean;
	/** The folder of the Python running figo; first on the agent's PATH for the phase. */
	python_bin?: string;
	tools: ToolSpec[];
}

/** What the session record keeps (planner_stats in result.json). */
export interface SessionStats {
	model?: string;
	turns_used: number;
	total_cost_usd: number;
	usage: Record<string, number>;
	session_file?: string;
	error?: string;
}

export class Phase {
	/** Messages older than this belong to earlier phases and are cut from the context. */
	readonly started = Date.now();
	readonly stats: SessionStats = { turns_used: 0, total_cost_usd: 0, usage: {} };
	/** Set when the gate let the agent stop; the phase ends once pi settles. */
	mayEnd = false;
	readonly ended: Promise<SessionStats>;
	private finish!: (stats: SessionStats) => void;

	constructor(readonly request: SessionRequest) {
		this.ended = new Promise((resolve) => {
			this.finish = resolve;
		});
	}

	/** An absolute path for a file tool's `path`; a missing one means the pack. */
	resolve(path: string | undefined): string {
		if (!path) return this.request.cwd;
		return isAbsolute(path) ? path : resolve(this.request.cwd, path);
	}

	/** Count one assistant response. */
	count(usage: { input?: number; output?: number; cacheRead?: number; cacheWrite?: number; cost?: { total?: number } }): void {
		this.stats.turns_used += 1;
		this.stats.total_cost_usd += usage.cost?.total ?? 0;
		for (const key of ["input", "output", "cacheRead", "cacheWrite"] as const) {
			this.stats.usage[key] = (this.stats.usage[key] ?? 0) + (usage[key] ?? 0);
		}
	}

	end(extra: Partial<SessionStats> = {}): void {
		this.finish({ ...this.stats, ...extra });
	}
}
