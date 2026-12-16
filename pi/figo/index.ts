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
import { split, typedInput } from "./args.ts";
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

/** Private: the user already chose Resume before a command switched sessions. */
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

	/** What a command runs on when nothing was typed: one of its unfinished packs
	 * (from `figo choices <source>`), or a new input typed in. */
	async function pickInput(
		ctx: ExtensionContext,
		source: string,
		title: string,
		type: string,
		prompt: string,
		command: string,
	): Promise<string | undefined> {
		const packs = (await catalog.choices(source)).filter((p) => p.description !== "passed");
		const labels = [type, ...packs.map((p) => `Go on with ${p.label}  ·  ${p.description}`)];
		const picked = await ctx.ui.select(title, labels);
		if (picked === undefined) return undefined;
		if (picked === type) return typedInput(await ctx.ui.input(prompt), command) || undefined;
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

	/** Going on with an existing pack, the same for every task: Resume, Start new,
	 * or Archive, then back to the pi session the pack ran in. "resume" to go on
	 * here, "new" when the user wants a fresh start (the caller asks for its
	 * input), undefined when there is nothing more to do here. */
	async function carryOn(
		ctx: ExtensionCommandContext,
		path: string,
		command: string,
		args: string,
		resumePicked: boolean,
	): Promise<"resume" | "new" | undefined> {
		if (!resumePicked) {
			const state = packState(path);
			if (state === "passed") {
				ctx.ui.notify("This pack is already delivered.", "info");
				return undefined;
			}
			const labels = state === "archived" ? ["Resume", "Start new"] : ["Resume", "Start new", "Archive"];
			const choice = await ctx.ui.select("Continue this pack?", labels);
			if (choice === undefined) return undefined;
			if (choice === "Archive") {
				await archivePack(ctx, path);
				return undefined;
			}
			if (choice === "Start new") return "new";
		}
		const previous = piSession(path);
		const current = ctx.sessionManager.getSessionFile();
		// After the switch the marker is set, so this never switches twice.
		if (!resumePicked && previous && previous !== current && existsSync(previous)) {
			if (await backToSession(ctx, previous, `${command} ${args}`)) return undefined;
		}
		task.recap = previous !== current;
		return "resume";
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
			const input =
				words[0] ??
				(await pickInput(
					ctx,
					"pack",
					"Draw a method figure",
					"A paper or idea… (arXiv ID, PDF, LaTeX project, idea.md)",
					"Paper or idea",
					"figo-paper",
				));
			const figoOptions = words.slice(1);
			if (!input) return;
			// A picked path goes on as one argument, spaces and all.
			if (!words.length) args = `"${input}"`;
			const path = resolve(ctx.cwd, input);
			const kind = packKind(path);
			if (kind === "poster") return ctx.ui.notify("This is a poster pack; /figo-poster goes on with it.", "info");
			if (kind === "edit") return ctx.ui.notify("This is an edit pack; /figo-edit goes on with it.", "info");
			if (kind === "figure") {
				const next = await carryOn(ctx, path, "/figo-paper", args, resumePicked);
				if (next === undefined) return;
				if (next === "resume") return task.start(["resume", path, ...figoOptions], ctx.cwd);
				const fresh = typedInput(await ctx.ui.input("Paper or idea"), "figo-paper");
				if (!fresh) return;
				task.recap = false;
				return task.start(["new", fresh, ...figoOptions], ctx.cwd);
			}
			task.recap = false;
			task.start(["new", input, ...figoOptions], ctx.cwd);
		},
	});

	pi.registerCommand("figo-edit", {
		description: "Edit an image with an image model, or go on with an edit pack: /figo-edit <image | edit pack>",
		handler: async (args, ctx) => {
			task.ui = ctx;
			if (task.bridge) return ctx.ui.notify(BUSY, "warning");
			const typed = split(args);
			const resumePicked = typed.includes(RESUME);
			const words = typed.filter((word) => word !== RESUME);
			const input =
				words[0] ??
				(await pickInput(
					ctx,
					"edit-pack",
					"Edit an image",
					"An image… (PNG or JPEG, or a paper project)",
					"Image to edit (PNG or JPEG)",
					"figo-edit",
				));
			if (!input) return;
			if (!words.length) args = `"${input}"`;
			const options = words.slice(1);
			const path = resolve(ctx.cwd, input);
			if (packKind(path) === "edit") {
				const next = await carryOn(ctx, path, "/figo-edit", args, resumePicked);
				if (next === undefined) return;
				if (next === "new") {
					const fresh = typedInput(await ctx.ui.input("Image to edit (PNG or JPEG)"), "figo-edit");
					if (!fresh) return;
					task.recap = false;
					return task.start(["edit", fresh, ...options], ctx.cwd, "figo-edit", "opening the image");
				}
				return task.start(["edit", path, ...options], ctx.cwd, "figo-edit", "opening the image");
			}
			task.recap = false;
			task.start(["edit", input, ...options], ctx.cwd, "figo-edit", "opening the image");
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
			const input =
				words[0] ??
				(await pickInput(
					ctx,
					"poster-pack",
					"Make a poster",
					"A paper… (PDF, arXiv ID, LaTeX project, project folder)",
					"Paper (PDF, arXiv ID, LaTeX project)",
					"figo-poster",
				));
			if (!input) return;
			if (!words.length) args = `"${input}"`;
			const options = words.slice(1);
			const path = resolve(ctx.cwd, input);
			const fresh = (paper: string) => {
				task.recap = false;
				task.start(["poster", "new", paper, ...options], ctx.cwd, "figo-poster", "preparing the paper");
			};
			if (packKind(path) !== "poster") return fresh(input);
			const next = await carryOn(ctx, path, "/figo-poster", args, resumePicked);
			if (next === undefined) return;
			if (next === "new") {
				const paper = typedInput(await ctx.ui.input("Paper (PDF, arXiv ID, LaTeX project)"), "figo-poster");
				return paper ? fresh(paper) : undefined;
			}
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
