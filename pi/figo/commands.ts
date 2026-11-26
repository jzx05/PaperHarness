// figo's commands in pi: /figo-<group> [action] [args], and the figo_command tool.
//
// Each group of figo's catalog (catalog.ts) becomes one pi command. Typed
// arguments go to `figo` as they would on a terminal; a required one left out
// is asked for, with a picker when figo can list the choices. An action whose
// level is "confirm" asks first, naming its effect and the command it runs.
// Read actions run at once; background ones run behind the chat, one at a
// time, their progress on the status line; a detached one (a bench study)
// runs apart from pi. The chat model reaches the same actions through
// `figo_command`, held to the same confirmations.

import { readFileSync } from "node:fs";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Text, type AutocompleteItem } from "@earendil-works/pi-tui";
import type { Action, Arg, Catalog, Choice, Group } from "./catalog.ts";
import { split, unquote } from "./args.ts";
import { detach, Job, type Outcome } from "./jobs.ts";
import { note } from "./ui.ts";

const STATUS = "figo-job";
const TOOL = "figo_command";
const DONE = "✓ Done";
const TYPE = "Type them…";
/** Completions shown at once: a pack or item list is long. */
const MAX_COMPLETIONS = 40;

/** What was typed after an action, read the way figo's argparse reads it. */
interface Typed {
	positionals: string[];
	options: Map<string, string | true>;
	/** Options figo takes but the catalog does not describe, passed on as typed. */
	rest: string[];
}

/** A thing /figo-stop can stop. */
export interface Stoppable {
	label: string;
	stop(): Promise<void> | void;
}

function isOption(arg: Arg): boolean {
	return arg.name.startsWith("--");
}

function title(action: Action): string {
	return `/figo-${action.group}${action.name ? ` ${action.name}` : ""}`;
}

function read(action: Action, tokens: string[]): Typed {
	const known = new Map(action.args.filter(isOption).map((arg) => [arg.name, arg]));
	const typed: Typed = { positionals: [], options: new Map(), rest: [] };
	for (let i = 0; i < tokens.length; i++) {
		const token = tokens[i];
		if (!token.startsWith("--")) {
			typed.positionals.push(token);
			continue;
		}
		const arg = known.get(token);
		if (arg?.flag) {
			typed.options.set(token, true);
			continue;
		}
		const value = i + 1 < tokens.length && !tokens[i + 1].startsWith("--") ? tokens[++i] : undefined;
		if (arg) typed.options.set(token, value ?? true);
		else typed.rest.push(token, ...(value === undefined ? [] : [value]));
	}
	return typed;
}

export class FigoCommands {
	/** The background job running, if any: heavy work runs one at a time. */
	private job: Job | undefined;

	constructor(
		private readonly pi: ExtensionAPI,
		private readonly catalog: Catalog,
		private readonly figo: string,
		private readonly cwd: string,
	) {}

	register(): void {
		for (const group of this.catalog.groups) {
			this.pi.registerCommand(`figo-${group.name}`, {
				description: group.help,
				getArgumentCompletions: (prefix: string) => this.complete(group, prefix),
				handler: (args, ctx) => this.handle(group, args, ctx),
			});
		}
		if (this.catalog.groups.length) this.registerTool();
	}

	/** What /figo-stop may stop besides the figure task: the background job and running studies. */
	async stoppables(ctx: ExtensionContext): Promise<Stoppable[]> {
		const found: Stoppable[] = [];
		const job = this.job;
		if (job) found.push({ label: `${job.title} (${job.progress || "running"})`, stop: () => job.stop() });
		const stop = this.catalog.action("batch", "stop");
		for (const study of await this.catalog.choices("running-study", undefined, true)) {
			if (!stop) break;
			found.push({
				label: `/figo-batch run ${study.label} (apart from pi)`,
				stop: async () => this.show(stop, await new Job(title(stop), this.figo, [...stop.argv, study.value], this.cwd).done),
			});
		}
		return found;
	}

	private async handle(group: Group, args: string, ctx: ExtensionContext): Promise<void> {
		const tokens = split(args);
		const action = await this.pickAction(group, tokens, ctx);
		if (!action) return;
		try {
			const argv = await this.argv(action, read(action, tokens), ctx, true);
			const outcome = argv && (await this.run(action, argv, ctx, false));
			if (outcome) this.show(action, outcome);
		} catch (error) {
			ctx.ui.notify(`${title(action)}: ${error instanceof Error ? error.message : String(error)}`, "error");
		}
	}

	/** The action named by the first word (taken off `tokens`), or picked; a group with one action has it. */
	private async pickAction(group: Group, tokens: string[], ctx: ExtensionContext): Promise<Action | undefined> {
		if (group.actions.length === 1) return group.actions[0];
		const named = group.actions.find((action) => action.name === tokens[0]);
		if (named) {
			tokens.shift();
			return named;
		}
		const labels = group.actions.map((action) => `${action.name}  ·  ${action.help}`);
		const picked = await ctx.ui.select(group.help, labels);
		return picked === undefined ? undefined : group.actions[labels.indexOf(picked)];
	}

	/** The command line for `action`: what was typed, plus what is asked for (`ask`) or else missing. */
	private async argv(action: Action, typed: Typed, ctx: ExtensionContext, ask: boolean): Promise<string[] | undefined> {
		const argv = [...action.argv];
		const given: Record<string, string[]> = {};
		let next = 0;
		for (const arg of action.args.filter((a) => !isOption(a))) {
			let values = typed.positionals.slice(next, arg.many ? undefined : next + 1);
			next += values.length;
			if (!values.length && arg.required) {
				if (!ask) throw new Error(`${arg.name} is required (${arg.prompt})`);
				const asked = await this.ask(arg, ctx, given.pack?.[0]);
				if (!asked) return undefined;
				values = asked;
			}
			given[arg.name] = values;
			argv.push(...values);
		}
		argv.push(...typed.positionals.slice(next));
		for (const arg of action.args.filter(isOption)) {
			const value = typed.options.get(arg.name);
			if (arg.flag) {
				if (value || arg.required) argv.push(arg.name);
				continue;
			}
			let text = typeof value === "string" ? value : undefined;
			if (text === undefined && arg.source === "pi-model" && ctx.model) text = `${ctx.model.provider}/${ctx.model.id}`;
			if (text === undefined && arg.required) {
				if (!ask) throw new Error(`${arg.name} is required (${arg.prompt})`);
				const asked = await this.ask(arg, ctx);
				if (!asked) return undefined;
				text = asked[0];
			}
			if (text !== undefined) argv.push(arg.name, text);
		}
		return [...argv, ...typed.rest];
	}

	/** Ask the user for an argument: from its options or choices, else typed. Undefined if they cancel. */
	private async ask(arg: Arg, ctx: ExtensionContext, pack?: string): Promise<string[] | undefined> {
		const choices: Choice[] = arg.options.length
			? arg.options.map((value) => ({ value, label: value, description: "" }))
			: arg.source && arg.source !== "pi-model"
				? await this.catalog.choices(arg.source, pack)
				: [];
		if (!choices.length) {
			const text = (await ctx.ui.input(arg.prompt))?.trim();
			return text ? (arg.many ? split(text) : [unquote(text)]) : undefined;
		}
		const label = (c: Choice) => (c.description ? `${c.label}  ·  ${c.description}` : c.label);
		if (!arg.many) {
			const picked = await ctx.ui.select(arg.prompt, choices.map(label));
			return picked === undefined ? undefined : [choices[choices.map(label).indexOf(picked)].value];
		}
		// Several values: pick one at a time, then done; or type them all.
		const picked: string[] = [];
		for (;;) {
			const left = choices.filter((c) => !picked.includes(c.value));
			const options = [`${DONE} (${picked.length} chosen)`, TYPE, ...left.map(label)];
			const answer = await ctx.ui.select(arg.prompt, options);
			if (answer === undefined) return undefined;
			if (answer === options[0]) return picked.length ? picked : undefined;
			if (answer === TYPE) {
				const text = (await ctx.ui.input(arg.prompt))?.trim();
				return text ? [...picked, ...split(text)] : picked.length ? picked : undefined;
			}
			picked.push(left[options.indexOf(answer) - 2].value);
		}
	}

	/** Run `figo argv` as the action says: asked first if it must be, then at once, behind the chat, or apart.
	 * `wait` waits for a background job (the tool does); otherwise a started job shows its own outcome
	 * when it ends, and this returns undefined. */
	private async run(action: Action, argv: string[], ctx: ExtensionContext, wait: boolean): Promise<Outcome | undefined> {
		if (action.level === "confirm") {
			const yes = await ctx.ui.confirm(title(action), `${action.effect}\n\nfigo ${argv.join(" ")}`);
			if (!yes) return { code: null, error: "The user declined." };
		}
		if (action.detached) {
			detach(this.figo, argv, this.cwd);
			const markdown = `Started apart from pi: \`figo ${argv.join(" ")}\`. It keeps running if pi quits; /figo-stop stops it.`;
			return { code: 0, shown: { markdown, data: null, images: [] } };
		}
		if (!action.background) return new Job(title(action), this.figo, argv, this.cwd).done;
		if (this.job) {
			return { code: null, error: `${this.job.title} is running; one heavy command at a time (/figo-stop stops it).` };
		}
		const status = (text?: string) => {
			try {
				ctx.ui.setStatus(STATUS, text && `${title(action)} · ${text}`);
			} catch {}
		};
		const job = new Job(title(action), this.figo, argv, this.cwd, status);
		this.job = job;
		status("starting");
		const done = job.done.finally(() => {
			this.job = undefined;
			status(undefined);
		});
		if (wait) return done;
		void done.then((outcome) => this.show(action, outcome));
		return undefined;
	}

	/** An outcome as a note in the session: Markdown and pictures, or the error. */
	private show(action: Action, outcome: Outcome): void {
		const { shown, error } = outcome;
		note(this.pi, {
			title: error && outcome.code !== 0 ? `${title(action)} failed` : title(action),
			markdown: shown?.markdown || undefined,
			lines: error ? [error] : undefined,
			images: shown?.images,
		});
	}

	/** Tab: the action names, then each argument's choices; the typed text before the last word stays. */
	private async complete(group: Group, prefix: string): Promise<AutocompleteItem[] | null> {
		const tokens = prefix.split(/\s+/);
		const last = tokens.pop() ?? "";
		const before = tokens.join(" ");
		const item = (value: string, label: string, description?: string): AutocompleteItem => ({
			value: before ? `${before} ${value}` : value,
			label,
			description,
		});
		if (group.actions.length > 1 && !tokens.length) {
			const named = group.actions.filter((a) => a.name.startsWith(last));
			return named.length ? named.map((a) => item(a.name, a.name, a.help)) : null;
		}
		const action = group.actions.length === 1 ? group.actions[0] : group.actions.find((a) => a.name === tokens[0]);
		if (!action) return null;
		const typed = read(action, group.actions.length === 1 ? tokens : tokens.slice(1));
		if (last.startsWith("-")) {
			const options = action.args.filter((a) => isOption(a) && a.name.startsWith(last));
			return options.length ? options.map((a) => item(a.name, a.name, a.prompt)) : null;
		}
		const positionals = action.args.filter((a) => !isOption(a));
		const arg = positionals[typed.positionals.length] ?? positionals.findLast((a) => a.many);
		if (!arg) return null;
		const pack = positionals[0]?.name === "pack" ? typed.positionals[0] : undefined;
		const choices: Choice[] = arg.options.length
			? arg.options.map((value) => ({ value, label: value, description: "" }))
			: arg.source && arg.source !== "pi-model"
				? await this.catalog.choices(arg.source, pack)
				: [];
		const matching = choices.filter((c) => c.label.startsWith(last) || c.value.startsWith(last));
		return matching.length ? matching.slice(0, MAX_COMPLETIONS).map((c) => item(c.value, c.label, c.description)) : null;
	}

	/** The chat model's way to the same actions, outside figure phases (which open their own tools only). */
	private registerTool(): void {
		const usage = this.catalog.all().map(({ address, action }) => {
			const args = action.args.map((a) => (a.required && !a.flag ? `<${a.name}>` : `[${a.name}]`)).join(" ");
			const asks = action.level === "confirm" ? " (asks the user first)" : "";
			return `- ${address}${args ? ` ${args}` : ""}: ${action.help}${asks}`;
		});
		this.pi.registerTool({
			name: TOOL,
			label: "figo",
			description: [
				"Run one of figo's commands and get its result: check packs, icons, repair memories, bench studies, the exemplar library, the environment.",
				"Commands that cost money or change data ask the user first; a declined one returns so.",
				"Commands:",
				...usage,
			].join("\n"),
			parameters: {
				type: "object",
				properties: {
					command: { type: "string", description: "A command from the list, e.g. 'batch report' or 'doctor'." },
					args: { type: "array", items: { type: "string" }, description: "Its arguments, as on the command line." },
				},
				required: ["command"],
			} as any,
			execute: async (_id, params: { command: string; args?: string[] }, _signal, _update, ctx) => {
				const found = this.catalog.all().find(({ address }) => address === params.command.trim());
				if (!found) throw new Error(`no figo command ${JSON.stringify(params.command)}; see the list in the tool's description`);
				const argv = await this.argv(found.action, read(found.action, params.args ?? []), ctx, false);
				const outcome = (await this.run(found.action, argv!, ctx, true))!;
				const text = outcome.shown?.markdown || outcome.error || "done";
				const images = (outcome.shown?.images ?? []).map((path) => ({
					type: "image" as const,
					data: readFileSync(path).toString("base64"),
					mimeType: "image/png",
				}));
				return { content: [{ type: "text" as const, text }, ...images], details: undefined, isError: outcome.code !== 0 && outcome.code !== null };
			},
			renderCall(args: any, theme, context) {
				const text = (context.lastComponent as Text | undefined) ?? new Text("", 0, 0);
				const rest = Array.isArray(args.args) ? args.args.join(" ") : "";
				text.setText(
					theme.fg("toolTitle", theme.bold("figo ")) +
						theme.fg("muted", `${args.command ?? ""}${rest ? ` ${rest}` : ""}`),
				);
				return text;
			},
			renderResult(result, { expanded, isPartial }, theme, context) {
				const text = (context.lastComponent as Text | undefined) ?? new Text("", 0, 0);
				if (isPartial) {
					text.setText(theme.fg("warning", "working…"));
					return text;
				}
				const full = (result.content ?? [])
					.flatMap((part: any) => (part.type === "text" && part.text ? [part.text] : []))
					.join("\n")
					.trim();
				const line = full.split("\n")[0] || (context.isError ? "failed" : "done");
				text.setText(
					theme.fg(context.isError ? "error" : "dim", expanded ? full || line : line),
				);
				return text;
			},
		});
	}
}
