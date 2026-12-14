// Commands about one pack: where it stands (/figo-status), its figure
// (/figo-view), its exports (/figo-export), editing its spec (/figo-revise),
// and the list of packs (/figo-history). They read packs through figo's
// read-only CLI; only /figo-revise starts the task again.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { unquote } from "./args.ts";
import type { Catalog } from "./catalog.ts";
import { figoShown } from "./cli.ts";
import { packState } from "./packs.ts";
import { formatElapsed } from "./status.ts";
import type { FigureTask } from "./task.ts";
import { type Note, note } from "./ui.ts";

/** A paused or completed pack, formatted from `figo status --json`. */
function idleStatus(info: any, fallback: string): Note {
	const sessions = info.sessions ?? [];
	const elapsed = sessions.reduce((sum: number, s: any) => sum + (s.elapsed_s ?? 0), 0);
	const cost = sessions.reduce((sum: number, s: any) => sum + (s.cost_usd ?? 0), 0);
	const facts: [string, string][] = [["status", String(info.status).replace(/_/g, " ")], ["next", info.next]];
	if (elapsed) facts.push(["time", formatElapsed(elapsed * 1000)]);
	if (cost) facts.push(["agent cost", `$${cost.toFixed(2)}`]);
	for (const s of sessions) {
		const gate = s.gate_passed == null ? "" : s.gate_passed ? ", gate passed" : ", gate failed";
		const spent = s.cost_usd ? `, $${s.cost_usd.toFixed(2)}` : "";
		facts.push([s.phase, `${Math.round(s.elapsed_s ?? 0)}s${gate}${spent}`]);
	}
	if (info.gate !== null && info.gate !== undefined) facts.push(["gate", info.gate ? "passed" : "failed"]);
	for (const finding of info.findings ?? []) facts.push(["finding", finding]);
	if (info.archived) facts.push(["archived", "yes"]);
	for (const [label, value] of [
		["brief", info.brief],
		["blueprint", info.blueprint],
		["render", info.render],
		["spec", info.spec],
		["report", info.report],
		["figure", info.figure],
		["log", info.log],
		["session", info.pi_session],
	]) {
		if (value) facts.push([label, value]);
	}
	for (const path of info.exports ?? []) facts.push(["export", path]);
	const image = info.render ?? info.blueprint;
	return {
		title: `Status of ${basename(info.pack || fallback)}`,
		tone: info.gate === false ? "warning" : "info",
		facts,
		images: image ? [image] : undefined,
	};
}

function failed(ctx: ExtensionContext, command: string, error: unknown): void {
	ctx.ui.notify(`/${command} failed: ${error instanceof Error ? error.message : String(error)}`, "error");
}

export function registerPackCommands(pi: ExtensionAPI, task: FigureTask, catalog: Catalog): void {
	/** The pack a command works on: its argument, the running/paused one, or a picker. */
	async function choosePack(ctx: ExtensionContext, args = ""): Promise<string | undefined> {
		let input = unquote(args.trim());
		if (!input) {
			if (task.bridge && task.packRoot) input = task.packRoot;
			else if (task.paused) input = task.paused;
			else {
				const packs = await catalog.choices("pack");
				if (!packs.length) {
					ctx.ui.notify("No figure packs yet.", "info");
					return undefined;
				}
				const labels = packs.map((p) => `${p.label}  ·  ${p.description}`);
				const picked = await ctx.ui.select("Which pack?", labels);
				if (picked === undefined) return undefined;
				input = packs[labels.indexOf(picked)].value;
			}
		}
		const path = resolve(ctx.cwd, input);
		if (!existsSync(join(path, "pack.json")) && !existsSync(join(path, "project.json"))) {
			ctx.ui.notify(`No pack or project at ${path}`, "warning");
			return undefined;
		}
		return path;
	}

	pi.registerCommand("figo-status", {
		description: "Show where a figure task stands: /figo-status [pack]",
		handler: async (args, ctx) => {
			task.ui = ctx;
			const path = await choosePack(ctx, args);
			if (!path) return;
			if (task.bridge && task.packRoot && resolve(task.packRoot) === path) {
				note(pi, task.runningStatus());
				return;
			}
			try {
				const shown = await figoShown(["status", path], ctx.cwd);
				note(pi, idleStatus(shown.data ?? {}, task.packRoot));
			} catch (error) {
				failed(ctx, "figo-status", error);
			}
		},
	});

	pi.registerCommand("figo-view", {
		description: "Render the current figure.svg and show it: /figo-view [pack]",
		handler: async (args, ctx) => {
			task.ui = ctx;
			const path = await choosePack(ctx, args);
			if (!path) return;
			try {
				const shown = await figoShown(["view", path], ctx.cwd);
				const view = shown.data?.view ?? shown.images?.[0];
				if (!view) throw new Error("figo did not return a view");
				note(pi, { title: `Current figure: ${basename(path)}`, images: [view] });
			} catch (error) {
				failed(ctx, "figo-view", error);
			}
		},
	});

	pi.registerCommand("figo-export", {
		description: "Write the delivered figure's PDF, PNG, and draw.io again: /figo-export [pack]",
		handler: async (args, ctx) => {
			task.ui = ctx;
			const path = await choosePack(ctx, args);
			if (!path) return;
			try {
				const data = (await figoShown(["export", path], ctx.cwd)).data ?? {};
				const facts: [string, string][] = (data.exports ?? []).map((item: string): [string, string] => [
					"export",
					item.startsWith("/") ? item : join(path, item),
				]);
				for (const warning of data.drawio_warnings ?? []) facts.push(["draw.io", warning]);
				note(pi, facts.length
					? { title: `Exported ${basename(path)}`, tone: "success", facts }
					: { title: `Nothing was written for ${basename(path)}`, tone: "warning" });
			} catch (error) {
				failed(ctx, "figo-export", error);
			}
		},
	});

	pi.registerCommand("figo-revise", {
		description: "Edit a pack's figure_spec.json and resume from it: /figo-revise [pack]",
		handler: async (args, ctx) => {
			task.ui = ctx;
			if (task.bridge) {
				return ctx.ui.notify("A figure task is running; /figo-stop ends it, then revise.", "warning");
			}
			const path = await choosePack(ctx, args);
			if (!path) return;
			if (packState(path) === "passed") {
				return ctx.ui.notify("This pack is already delivered; start a new pack to change the figure.", "info");
			}
			const spec = join(path, "figure_spec.json");
			if (!existsSync(spec)) {
				return ctx.ui.notify("This pack has no frozen spec yet; run /figo-paper first.", "info");
			}
			const before = readFileSync(spec, "utf-8");
			const edited = await ctx.ui.editor("Edit figure_spec.json", before);
			if (edited === undefined || edited === before) return;
			// Keep the previous frozen spec beside the pack; a revision discards
			// the blueprint, so the old text is worth one file.
			const backup = join(path, ".figo", "figure_spec.before-revise.json");
			mkdirSync(dirname(backup), { recursive: true });
			writeFileSync(backup, before, "utf-8");
			writeFileSync(spec, edited, "utf-8");
			const run = await ctx.ui.confirm(
				"Run the revised spec?",
				"figo will validate it, discard the old blueprint, and start the run again.",
			);
			if (!run) {
				note(pi, {
					title: "Spec saved",
					facts: [["spec", spec], ["previous", backup], ["next", `/figo-paper "${path}" runs it`]],
				});
				return;
			}
			task.recap = false;
			task.start(["resume", path], ctx.cwd, "figo-paper", "adopting the revised spec");
		},
	});

	pi.registerCommand("figo-history", {
		description: "List figure packs and where they stand",
		handler: async (_args, ctx) => {
			task.ui = ctx;
			const packs = await catalog.choices("pack");
			if (!packs.length) return ctx.ui.notify("No figure packs yet.", "info");
			note(pi, {
				title: "Figure packs",
				facts: packs.map((item): [string, string] => [item.label, `${item.description || "no status"}, ${item.value}`]),
			});
		},
	});
}
