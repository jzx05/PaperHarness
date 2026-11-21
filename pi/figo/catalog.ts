// figo's command catalog (figo/cli/catalog.py): what /figo-<group> offers.
//
// Python owns it: `figo commands` lists each group with its actions, their
// arguments, where a picker finds their choices, and whether an action may
// run at once or asks first. The extension only renders it, so a new action
// needs no TypeScript.

import { execFile, execFileSync } from "node:child_process";

/** One argument of an action (figo.cli.catalog.Arg). */
export interface Arg {
	/** A positional's name, or an option such as `--judge`. */
	name: string;
	prompt: string;
	/** Where the choices come from (`figo choices <source>`); "" to type it; "pi-model" is pi's own model. */
	source: string;
	options: string[];
	required: boolean;
	many: boolean;
	/** An option without a value. */
	flag: boolean;
}

/** One thing pi can run (figo.cli.catalog.Action). */
export interface Action {
	group: string;
	/** "" when the group has only this action. */
	name: string;
	argv: string[];
	help: string;
	args: Arg[];
	level: "read" | "confirm";
	effect: string;
	background: boolean;
	detached: boolean;
}

export interface Group {
	name: string;
	help: string;
	actions: Action[];
}

export interface Choice {
	value: string;
	label: string;
	description: string;
}

/** How long a choice list stays fresh: long enough for Tab after Tab, short enough to see a new pack. */
const CHOICES_TTL_MS = 15_000;

export class Catalog {
	readonly groups: Group[];
	private readonly cache = new Map<string, { at: number; choices: Promise<Choice[]> }>();

	/** Read the catalog once, when the extension loads; empty if figo cannot run. */
	constructor(
		private readonly figo: string,
		private readonly cwd: string,
	) {
		try {
			this.groups = JSON.parse(execFileSync(figo, ["commands"], { cwd, encoding: "utf-8", timeout: 60_000 }));
		} catch {
			this.groups = [];
		}
	}

	/** The action `/figo-<group> <name>` names, or undefined. */
	action(group: string, name: string): Action | undefined {
		return this.groups.find((g) => g.name === group)?.actions.find((a) => a.name === name);
	}

	/** Every action as the chat model addresses it: "group action" or "group". */
	all(): { address: string; action: Action }[] {
		return this.groups.flatMap((g) =>
			g.actions.map((action) => ({ address: action.name ? `${g.name} ${action.name}` : g.name, action })),
		);
	}

	/** The values a picker offers for `source`, from `figo choices`; `pack` for those that depend on it;
	 * `fresh` skips the cache (what runs now, not a few seconds ago). */
	choices(source: string, pack?: string, fresh = false): Promise<Choice[]> {
		const key = `${source}\u0000${pack ?? ""}`;
		const cached = this.cache.get(key);
		if (!fresh && cached && Date.now() - cached.at < CHOICES_TTL_MS) return cached.choices;
		const args = ["choices", source, ...(pack ? ["--pack", pack] : [])];
		const choices = new Promise<Choice[]>((resolve) =>
			execFile(this.figo, args, { cwd: this.cwd, encoding: "utf-8" }, (error, stdout) => {
				try {
					resolve(error ? [] : JSON.parse(stdout));
				} catch {
					resolve([]);
				}
			}),
		);
		this.cache.set(key, { at: Date.now(), choices });
		return choices;
	}
}
