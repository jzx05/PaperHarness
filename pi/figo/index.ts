// figo in pi: `/figo-paper <input>` draws a method figure in this session,
// and /figo-<group> runs figo's other commands (commands.ts).
//
// figo (Python) runs the pipeline as a child process; this extension is its
// front end (task.ts). It answers figo's questions in dialogs, shows the
// blueprint candidates and the result, and runs each agent phase in the open
// session with that phase's prompt, context, and tools. pi's own file tools
// are held to figo's path policy (guard), each edit is recorded (after_edit),
// and the agent may settle only when figo's gate lets it (before_stop), each
// on one of pi's events (rules.ts).
//
// This file registers the commands that start, steer, and stop the task.

import { existsSync } from "node:fs";
import { join, resolve } from "node:path";
import type { ExtensionAPI, ExtensionCommandContext, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { split, unquote } from "./args.ts";
import { Catalog } from "./catalog.ts";
import { figoCommand, ROOT, runFigo } from "./cli.ts";
import { FigoCommands } from "./commands.ts";
import { MODE_KEY } from "./footer.ts";
import { registerPackCommands } from "./pack-commands.ts";
import { packKind, packState, piSession } from "./packs.ts";
import { GATE, installRules } from "./rules.ts";
import { answer } from "./side.ts";
import { FigureTask, KICKOFF } from "./task.ts";
import { note, NoteView, registerRenderers } from "./ui.ts";

/** Private: the user already chose Resume before `/figo-paper` switched sessions. */
const RESUME = "--figo-resume";
const USAGE = "/figo-paper <arXiv ID | PDF | LaTeX project | idea.md | project folder> [--figure NAME] [figo new options]";
const BUSY = "A figure task is running; /figo-stop ends it, then run this again.";

export default function figo(pi: ExtensionAPI): void {
	const task = new FigureTask(pi);
	installRules(pi, task);

	registerRenderers(pi);
	pi.registerMessageRenderer(KICKOFF, (message, { expanded }, theme) => {
		const phase = (message.details as any)?.phase ?? "next";
		const title = theme.fg("accent", `▶ ${theme.bold(`${phase} phase`)}`);
		return new Text(expanded ? `${title}\n${message.content}` : title, 1, 0);
	});
	// The gate's refusal is written for the model; the user sees how many
	// refusals are left and the findings, the first few unless expanded.
	pi.registerMessageRenderer(GATE, (message, { expanded }, theme) => {
		const text = typeof message.content === "string" ? message.content : "";
		const refusal = /refusal (\d+ of \d+)/.exec(text)?.[1];
		const findings = text.split("\n").filter((line) => line.startsWith("- "));
		const shown = expanded ? findings : findings.slice(0, 3);
		const more = findings.length - shown.length;
		return new NoteView(
			{
				title: `The gate sent the agent back${refusal ? ` (refusal ${refusal})` : ""}`,
				tone: "warning",
				lines: [...shown.map((line) => theme.fg("dim", line)), ...(more > 0 ? [theme.fg("dim", `…and ${more} more`)] : [])],
			},
			theme,
		);
	});

	const catalog = new Catalog(figoCommand(), ROOT);
	const commands = new FigoCommands(pi, catalog, figoCommand(), ROOT);
	commands.register();
	registerPackCommands(pi, task, catalog);

	/** What /figo-paper runs on when nothing was typed: a pack to go on with, or a paper or idea. */
	async function pickInput(ctx: ExtensionContext): Promise<string | undefined> {
		const packs = (await catalog.choices("pack")).filter((p) => p.description !== "passed");
		const TYPE = "A paper or idea… (arXiv ID, PDF, LaTeX project, idea.md)";
		const labels = [TYPE, ...packs.map((p) => `Go on with ${p.label}  ·  ${p.description}`)];
		const picked = await ctx.ui.select("Draw a method figure", labels);
		if (picked === undefined) return undefined;
		if (picked === TYPE) return unquote((await ctx.ui.input("Paper or idea"))?.trim() ?? "").trim() || undefined;
		return packs[labels.indexOf(picked) - 1].value;
	}

	/** Hide a pack from the picker; its files stay where they are. */
	async function archivePack(ctx: ExtensionContext, path: string): Promise<void> {
		try {
			await runFigo(figoCommand(), ["archive", path]);
			note(pi, { title: `Archived ${path}`, tone: "quiet" });
		} catch (error) {
			ctx.ui.notify(
				`Could not archive ${path}: ${error instanceof Error ? error.message : String(error)}`,
				"error",
			);
		}
	}

	/** Go back to the session a pack ran in and run ``command`` there, in the new
	 * runtime: this one is stale once the session switches. True when it switched. */
	async function backToSession(ctx: ExtensionCommandContext, previous: string, command: string): Promise<boolean> {
		const switched = await ctx.switchSession(previous, {
			withSession: (next) => next.sendUserMessage(`${command} ${RESUME}`, { expandPromptTemplates: true }),
		});
		return !switched.cancelled;
	}

	pi.registerCommand("figo-paper", {
		description: `Draw a method figure, or go on with a pack: ${USAGE}`,
		handler: async (args, ctx) => {
			task.ui = ctx;
			if (task.bridge) return ctx.ui.notify(BUSY, "warning");
			const typed = split(args);
			// A session switch reloads this extension: the marker carries the choice.
			const resumePicked = typed.includes(RESUME);
			const words = typed.filter((word) => word !== RESUME);
			const input = words[0] ?? (await pickInput(ctx));
			const figoOptions = words.slice(1);
			if (!input) return;
			// A picked path goes on as one argument, spaces and all.
			if (!words.length) args = `"${input}"`;
			const path = resolve(ctx.cwd, input);
			if (packKind(path) === "poster") return ctx.ui.notify("This is a poster pack; /figo-poster goes on with it.", "info");
			const resuming = existsSync(join(path, "pack.json"));
			let carryOn = false;
			if (resuming && resumePicked) {
				carryOn = true;
			} else if (resuming) {
				const state = packState(path);
				if (state === "passed") return ctx.ui.notify("This pack is already delivered.", "info");
				const labels = state === "archived" ? ["Resume", "Start new"] : ["Resume", "Start new", "Archive"];
				const choice = await ctx.ui.select("Continue this pack?", labels);
				if (choice === undefined) return;
				if (choice === "Archive") return archivePack(ctx, path);
				if (choice === "Start new") {
					const fresh = unquote((await ctx.ui.input("Paper or idea"))?.trim() ?? "").trim();
					if (!fresh) return;
					task.recap = false;
					task.start(["new", fresh, ...figoOptions], ctx.cwd);
					return;
				}
				carryOn = true;
			}
			const previous = resuming ? piSession(path) : undefined;
			const current = ctx.sessionManager.getSessionFile();
			if (carryOn && previous && previous !== current && existsSync(previous)) {
				if (await backToSession(ctx, previous, `/figo-paper ${args}`)) return;
			}
			task.recap = carryOn && previous !== current;
			task.start([...(carryOn ? ["resume", path] : ["new", input]), ...figoOptions], ctx.cwd);
		},
	});

	pi.registerCommand("figo-edit", {
		description: "Edit an image with gpt-image, or go on with an edit pack: /figo-edit <image | edit pack>",
		handler: async (args, ctx) => {
			task.ui = ctx;
			if (task.bridge) return ctx.ui.notify(BUSY, "warning");
			const typed = split(args);
			const input = typed[0] ?? unquote((await ctx.ui.input("Image to edit (PNG or JPEG), or an edit pack"))?.trim() ?? "").trim();
			if (!input) return;
			task.start(["edit", input, ...typed.slice(1)], ctx.cwd, "figo-edit", "opening the image");
		},
	});

	pi.registerCommand("figo-poster", {
		description: "Make a poster of a paper, or go on with a poster pack: /figo-poster <PDF | arXiv ID | LaTeX project | project folder | poster pack> [--no-ask]",
		handler: async (args, ctx) => {
			task.ui = ctx;
			if (task.bridge) return ctx.ui.notify(BUSY, "warning");
			const typed = split(args);
			const resumePicked = typed.includes(RESUME);
			const words = typed.filter((word) => word !== RESUME);
			const input = words[0] ?? unquote((await ctx.ui.input("Paper (PDF, arXiv ID, LaTeX project) or poster pack"))?.trim() ?? "").trim();
			if (!input) return;
			if (!words.length) args = `"${input}"`;
			const options = words.slice(1);
			const path = resolve(ctx.cwd, input);
			if (packKind(path) !== "poster") {
				task.start(["poster", "new", input, ...options], ctx.cwd, "figo-poster", "preparing the paper");
				return;
			}
			if (packState(path) === "passed" && !resumePicked) return ctx.ui.notify("This poster is already delivered.", "info");
			const previous = piSession(path);
			const current = ctx.sessionManager.getSessionFile();
			if (!resumePicked && previous && previous !== current && existsSync(previous)) {
				if (await backToSession(ctx, previous, `/figo-poster ${args}`)) return;
			}
			task.recap = previous !== undefined && previous !== current;
			task.start(["poster", "resume", path, ...options], ctx.cwd, "figo-poster", "opening the poster");
		},
	});

	pi.registerCommand("figo-mode", {
		description: "Answer figo's questions automatically (auto) or wait for you (manual)",
		handler: async (args, ctx) => {
			const word = args.trim().toLowerCase();
			if (!word) return task.setAuto(ctx, !task.auto);
			if (word === "auto" || word === "manual") return task.setAuto(ctx, word === "auto");
			ctx.ui.notify("Usage: /figo-mode [auto|manual]", "info");
		},
	});
	pi.registerShortcut(MODE_KEY, {
		description: "Toggle figo auto mode",
		handler: (ctx) => task.setAuto(ctx, !task.auto),
	});

	pi.registerCommand("figo-notify", {
		description: "Turn figo's desktop notifications on or off",
		handler: async (args, ctx) => {
			const word = args.trim().toLowerCase();
			if (word && word !== "on" && word !== "off") {
				return ctx.ui.notify("Usage: /figo-notify [on|off]", "info");
			}
			task.notifyOn = word ? word === "on" : !task.notifyOn;
			ctx.ui.notify(`figo notifications ${task.notifyOn ? "on" : "off"}`, "info");
		},
	});

	pi.registerCommand("figo-ask", {
		description: "Ask about the figure task; a quick model answers without interrupting the agent",
		handler: async (args, ctx) => {
			const question = args.trim();
			if (!question) return ctx.ui.notify("Usage: /figo-ask <question>", "info");
			const state = task.bridge ? task.taskState() : "No figure task is running.";
			const standalone = !task.bridge;
			const before = task.step;
			if (standalone) {
				task.statusLine.start("answering your question");
				task.ticker.start();
				task.updateTitle();
			} else {
				task.status("answering your question");
			}
			try {
				const brief = task.packRoot && join(task.packRoot, "notes", "brief.md");
				const reply = await answer(ctx, question, state, brief);
				task.spent += reply.cost;
				task.refreshCost();
				note(pi, {
					title: `/figo-ask ${question}`,
					facts: [["model", `${reply.model}${reply.fallback ? " (fallback; check FIGO_SIDE_MODEL)" : ""}`]],
					markdown: reply.text,
				});
			} catch (error) {
				ctx.ui.notify(`/figo-ask failed: ${error instanceof Error ? error.message : String(error)}`, "error");
			} finally {
				if (standalone) {
					task.ticker.stop();
					task.status(undefined);
				} else {
					task.status(before || undefined);
					task.statusLine.event();
					task.updateTitle();
				}
			}
		},
	});

	pi.registerCommand("figo-stop", {
		description: "Stop the figure task or a background command; each goes on when run again",
		handler: async (_args, ctx) => {
			const running = [
				...(task.bridge
					? [{ label: `the figure task${task.pack ? ` on ${task.pack}` : ""}`, stop: () => task.stop("stopped") }]
					: []),
				...(await commands.stoppables(ctx)),
			];
			if (!running.length) return ctx.ui.notify("Nothing of figo's is running.", "info");
			const labels = running.map((r) => r.label);
			const picked = running.length === 1 ? labels[0] : await ctx.ui.select("Stop which?", labels);
			if (picked !== undefined) await running[labels.indexOf(picked)].stop();
		},
	});
}
