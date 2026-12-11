// figo in pi: `/figo-paper <input>` draws a method figure in this session,
// and /figo-<group> runs figo's other commands (commands.ts).
//
// figo (Python) runs the pipeline as a child process (bridge.ts); this
// extension is its front end. It answers figo's questions in dialogs, shows
// the blueprint candidates and the result, and runs each agent phase in the
// open session with that phase's prompt, context, and tools. pi's own file
// tools are held to figo's path policy (guard), each edit is recorded
// (after_edit), and the agent may settle only when figo's gate lets it
// (before_stop), each on one of pi's events.

import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { split, unquote } from "./args.ts";
import { Bridge } from "./bridge.ts";
import { Catalog } from "./catalog.ts";
import { FigoCommands } from "./commands.ts";
import { answer, type Attached, consult } from "./side.ts";
import { describeTool, summaryNote } from "./events.ts";
import { installFooter } from "./footer.ts";
import { notify } from "./notify.ts";
import { Phase, type SessionRequest, type SessionStats, type ToolSpec } from "./phase.ts";
import { formatElapsed, StatusLine, Ticker } from "./status.ts";
import { formatTitle } from "./title.ts";
import { ask, Drawing, note, type Progress, progressNote, type Question, type Reply, registerRenderers } from "./ui.ts";

/** The checkout this extension lives in (pi/figo/index.ts → the repo root). */
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
/** pi's own file tools a phase may use; every path passes figo's guard. */
const READ_TOOLS = ["read", "ls", "find", "grep"];
const WRITE_TOOLS = ["write", "edit"];
const KICKOFF = "figo-phase";
const GATE = "figo-gate";
/** Private: the user already chose Resume before `/figo-paper` switched sessions. */
const RESUME = "--figo-resume";
/** Session entry: the pack this session's task works on, and whether the task is
 * running. Written when the task opens and when figo exits while pi still runs; a
 * pi that quits mid-task cannot write, so the last entry still says running. */
const TASK = "figo-task";
/** Appended to a phase's prompt: the user may write while the agent works (Enter steers). */
const INTERJECTIONS =
	"The user can write to you while you work. When a message from the user arrives, " +
	"answer it in a sentence or two first, then go on with the task.";
const USAGE = "/figo-paper <arXiv ID | PDF | LaTeX project | idea.md | project folder> [--figure NAME] [figo new options]";

/** ``FIGO_BIN`` if set (the Docker image sets its own, since a mounted checkout
 * brings the host's .venv, whose scripts name the host's Python); else the
 * checkout's own environment, so the extension and figo come from one commit;
 * else ``figo`` on PATH. */
function figoCommand(): string {
	if (process.env.FIGO_BIN) return process.env.FIGO_BIN;
	const venv = join(ROOT, ".venv", "bin", "figo");
	return existsSync(venv) ? venv : "figo";
}

const runFigo = promisify(execFile);

/** The review's JSON array of points (figo/figure/review.py) as a Markdown list; any other answer as it is. */
function bullets(text: string): string {
	try {
		const points = JSON.parse(text);
		if (Array.isArray(points)) {
			const line = (point: unknown) =>
				typeof point === "object" && point !== null && "point" in point
					? `- **${(point as { severity?: string }).severity ?? "major"}**: ${(point as { point: string }).point}`
					: `- ${point}`;
			return points.map(line).join("\n") || "No points.";
		}
	} catch {}
	return text;
}

/** The pi session a pack last ran in, as figo recorded it in pack.json. */
function piSession(root: string): string | undefined {
	try {
		return JSON.parse(readFileSync(join(root, "pack.json"), "utf-8")).pi_session;
	} catch {
		return undefined;
	}
}

/** The ``kind`` a pack's pack.json names (``poster``; a figure pack names none). */
function packKind(path: string): string | undefined {
	try {
		const data = JSON.parse(readFileSync(join(path, "pack.json"), "utf-8"));
		return data.kind ?? "figure";
	} catch {
		return undefined;
	}
}

/** Where a pack stands, for the /figo-paper picker: delivered, in progress, or set aside. */
function packState(path: string): "passed" | "incomplete" | "archived" | undefined {
	try {
		const data = JSON.parse(readFileSync(join(path, "pack.json"), "utf-8"));
		if (data.archived) return "archived";
		return data.result || data.fill?.passed ? "passed" : "incomplete";
	} catch {
		return undefined;
	}
}

/** The pack whose task this session was running when its pi closed, if any. */
function pausedPack(ctx: ExtensionContext): string | undefined {
	const tasks = ctx.sessionManager
		.getEntries()
		.filter((entry: any) => entry.type === "custom" && entry.customType === TASK);
	const last = tasks.at(-1) as { data?: { root?: string; running?: boolean } } | undefined;
	return last?.data?.running && last.data.root && existsSync(join(last.data.root, "pack.json"))
		? last.data.root
		: undefined;
}

/** Whether ``path`` lies inside a pack: a folder above it holds ``pack.json``. */
function inPack(path: string): boolean {
	for (let dir = dirname(path); dir !== dirname(dir); dir = dirname(dir)) {
		if (existsSync(join(dir, "pack.json"))) return true;
	}
	return false;
}

export default function figo(pi: ExtensionAPI): void {
	let bridge: Bridge | undefined;
	let phase: Phase | undefined;
	/** The latest context, for dialogs and status from figo's requests. */
	let ui: ExtensionContext | undefined;
	/** The pack's folder, and its name for the status line. */
	let packRoot = "";
	let pack = "";
	let spent = 0;
	let runStartedAt = 0;
	let stopping = false;
	let stopReason: "stopped" | "cancelled" | undefined;
	/** A resumed pack opened outside the session it ran in: show where it stands. */
	let recap = false;
	/** False once this session's runtime shuts down (quit, /reload, /new): pi and every
	 * ctx it gave are stale then, and figo's late messages and exit must not touch them. */
	let live = true;
	/** The candidates being drawn, until the user is asked to pick one. */
	let drawing: Drawing | undefined;
	/** What figo is doing (the status line's step), and the question waiting for the user. */
	let step = "";
	let asking: string | undefined;
	/** Auto mode takes figo's recommendation instead of opening a dialog. */
	let auto = false;
	/** The last tool action shown, to collapse repeats inside 400 ms. */
	let lastTool = "";
	let lastToolAt = 0;
	/** The last gate verdict, so one pass is one transcript note. */
	let lastGatePassed = false;
	let lastGate: boolean | undefined;
	/** The last three events, for `/figo-status` while a run is active. */
	const recentEvents: string[] = [];
	/** Whether figo ended with its own summary (a normal end, even when it exits 1). */
	let summarized = false;
	/** A pack whose task stopped with the pi that ran it; /figo-paper continues it. */
	let paused: string | undefined;
	/** The pack of a run that ended with a crash, shown in the title until the next run. */
	let failedPack = "";
	/** Native notifications: on by default, session-scoped; each event is sent once. */
	let notifyOn = true;
	let notifiedWaiting = "";
	let notifiedDone = false;
	let notifiedFailure = false;

	const statusLine = new StatusLine((text) => ui?.ui.setStatus("figo-run", text));
	/** The title last written, so a tool event that changes nothing is not a title write. */
	let shownTitle = "";

	/** pi's own title; the figo states replace it only while they are true. */
	const baseTitle = () => {
		const cwd = basename(ui?.cwd ?? process.cwd());
		const session = pi.getSessionName();
		return session ? `π - ${session} - ${cwd}` : `π - ${cwd}`;
	};

	/** The terminal title; setTitle is terminal-only, so RPC stays untouched. */
	const updateTitle = () => {
		if (ui?.mode !== "tui") return;
		const snap = statusLine.snapshot();
		// A silent model wait is a liveness detail for the footer; the title keeps
		// the last real step so a glance still says which phase is running.
		const display =
			!asking && step && snap.step.startsWith("waiting on ") ? step : snap.step;
		const next = formatTitle({
			base: baseTitle(),
			running: snap.active
				? {
						step: display,
						elapsedMs: snap.elapsedMs,
						stopping: stopping || snap.step === "stopping",
						waiting: Boolean(asking),
						pack: packRoot,
					}
				: undefined,
			paused,
			error: failedPack,
		});
		if (next === shownTitle) return;
		shownTitle = next;
		ui.ui.setTitle(next);
	};

	/** A native notice for a run the user may not be watching. TUI only: RPC stdout is JSON. */
	const alert = (body: string) => {
		if (!notifyOn || ui?.mode !== "tui") return;
		notify(`figo · ${pack || "figure"}`, body);
	};

	const ticker = new Ticker(1000, () => {
		// setStatus re-renders the footer; the title changes only when its text does.
		statusLine.tick();
		updateTitle();
	});

	/** Show a step, and keep the model's view of the task in sync. */
	const status = (text: string | undefined) => {
		step = text ?? "";
		if (text === undefined) statusLine.clear();
		else statusLine.step(text);
		updateTitle();
	};

	const totalCost = () => spent + (phase?.stats.total_cost_usd ?? 0);
	const refreshCost = () => statusLine.cost(totalCost());
	const runElapsed = () =>
		runStartedAt ? (Date.now() - runStartedAt) / 1000 : 0;

	const MODE_STATUS = "figo-mode";
	// F2 is free in pi, survives SSH, and is not composed into text on macOS.
	// Shift+Tab belongs to pi's thinking level; Alt+M types a character on macOS
	// unless Option is configured as Meta; Ctrl combos arrive as control codes.
	const MODE_KEY = "f2";

	/** Show the footer's mode indicator: gray manual, yellow auto. */
	function showMode(ctx: ExtensionContext): void {
		const hint = `(${MODE_KEY} to cycle)`;
		const text = auto
			? ctx.ui.theme.fg("warning", `⏵⏵ auto mode on ${hint}`)
			: ctx.ui.theme.fg("dim", `⏸ manual mode on ${hint}`);
		ctx.ui.setStatus(MODE_STATUS, text);
	}

	/** Switch auto/manual, update the indicator, and leave a transcript note. */
	function setAuto(ctx: ExtensionContext, next: boolean): void {
		ui = ctx;
		auto = next;
		showMode(ctx);
		note(pi, {
			title: `figo mode: ${auto ? "auto" : "manual"}`,
			lines: auto
				? ["Recommendations are taken automatically; decide/archive/stop still ask."]
				: ["figo waits for your answers."],
		});
	}

	/** Show a tool action; the same action inside 400 ms is one update. */
	const showTool = (text: string) => {
		const now = Date.now();
		if (text === lastTool && now - lastToolAt < 400) return;
		lastTool = text;
		lastToolAt = now;
		status(text);
	};

	/** Register (again) one of figo's tools: a phase may describe a tool its own way. */
	function register(tool: ToolSpec): void {
		pi.registerTool({
			name: tool.name,
			label: tool.name,
			description: tool.description,
			parameters: tool.input_schema as any,
			// Off outside a figure phase; each phase turns on its own tools.
			defaultActive: false,
			// pi runs one response's tool calls in parallel unless one of them is
			// sequential. figo's tools read what pi's write/edit just changed
			// (write layout.json, then preview it), so a batch with them runs in order.
			executionMode: "sequential",
			async execute(_id, params) {
				if (!bridge) throw new Error("no figure task is running");
				const result = await bridge.request("call_tool", { name: tool.name, arguments: params });
				return { content: result.content, details: undefined, isError: result.is_error };
			},
			renderCall(args, theme, context) {
				const text = (context.lastComponent as Text | undefined) ?? new Text("", 0, 0);
				text.setText(
					theme.fg("toolTitle", theme.bold("figo ")) +
						theme.fg("muted", describeTool({ tool: tool.name, arguments: args })),
				);
				return text;
			},
			renderResult(result, { expanded, isPartial }, theme, context) {
				const text = (context.lastComponent as Text | undefined) ?? new Text("", 0, 0);
				if (isPartial) {
					text.setText(theme.fg("warning", "working…"));
					return text;
				}
				const full = resultText(result);
				const line = full.split("\n")[0] || (context.isError ? "failed" : "done");
				text.setText(
					theme.fg(context.isError ? "error" : "dim", expanded ? full || line : line),
				);
				return text;
			},
		});
	}

	/** The text a tool returned, without its image blocks. */
	function resultText(result: { content?: readonly { type: string; text?: string }[] }): string {
		return (result.content ?? [])
			.flatMap((part) => (part.type === "text" && part.text ? [part.text] : []))
			.join("\n")
			.trim();
	}

	async function session(request: SessionRequest): Promise<SessionStats> {
		request.tools.forEach(register);
		const saved = pi.getActiveTools();
		// The phases that research the web also get the user's MCP search servers.
		const mcpTools = request.allow_web
			? pi
					.getAllTools()
					.map((tool) => tool.name)
					.filter((name) => name.startsWith("mcp__"))
			: [];
		pi.setActiveTools([
			...request.tools.map((tool) => tool.name),
			...READ_TOOLS,
			...WRITE_TOOLS,
			...(request.allow_bash ? ["bash"] : []),
			...mcpTools,
		]);
		const current = (phase = new Phase(request));
		statusLine.event();
		status(`${request.phase} phase`);
		pi.sendMessage(
			{ customType: KICKOFF, content: request.user_message, display: true, details: { phase: request.phase } },
			{ triggerTurn: true, deliverAs: "followUp" },
		);
		try {
			return await current.ended;
		} finally {
			spent += current.stats.total_cost_usd;
			phase = undefined;
			refreshCost();
			if (live) pi.setActiveTools(saved);
		}
	}

	/** figo's first word on a run: which pack, and where it stands. The session takes
	 * the pack's name, and figo records the session file in the pack, so a later
	 * `/figo-paper <pack>` can come back here. */
	function opened({ pack: root, progress }: { pack: string; progress: Progress }): { session_file?: string } {
		packRoot = root;
		pack = basename(root);
		paused = undefined;
		if (live) {
			pi.appendEntry(TASK, { root, running: true });
			pi.setSessionName(`figo · ${pack}`);
			statusLine.event();
			status(progress.status);
			updateTitle();
			if (recap) note(pi, progressNote(progress));
		}
		return { session_file: ui?.sessionManager.getSessionFile() };
	}

	function notified(method: string, params: any): void {
		if (!live) return;
		if (method === "summary") {
			summarized = true;
			if (params.error) failedPack = packRoot;
			if (!stopping && !notifiedDone) {
				notifiedDone = true;
				const error = params.error ? ` — ${String(params.error).split("\n")[0]}` : "";
				alert(`${params.status ?? "finished"}${error}`);
			}
			note(pi, summaryNote({
				...params,
				elapsed_s: params.elapsed_s ?? runElapsed(),
				cost_usd: params.cost_usd ?? totalCost(),
			}));
		} else if (method === "event") {
			statusLine.event();
			const data = params.data && typeof params.data === "object" ? params.data : {};
			shown(params.type, { ...data, revision: params.revision });
		}
	}

	/** Keep the last three user-visible events for `/figo-status`. */
	function remember(text: string): void {
		const one = text.replace(/\s+/g, " ").trim();
		if (!one) return;
		recentEvents.push(one);
		if (recentEvents.length > 3) recentEvents.shift();
	}

	/** The pipeline's events worth a line in the transcript; tool calls show themselves. */
	function shown(type: string, data: any): void {
		if (type === "stage" && !data.done) {
			status(data.stage);
			remember(`stage ${data.stage}`);
		} else if (type === "tool") {
			const action = describeTool(data);
			showTool(action);
			remember(action);
		} else if (type === "revision") {
			const text = `revision ${data.revision ?? "?"} ${data.passed ? "passed" : "failed"}`;
			status(text);
			remember(text);
		} else if (type === "gate") {
			const passed = Boolean(data.passed);
			const text = passed ? "gate passed" : `gate ${data.counts?.error ?? 0} errors`;
			status(text);
			remember(text);
			if (passed && !lastGatePassed) note(pi, { title: "Gate passed" });
			lastGatePassed = passed;
			lastGate = passed;
		} else if (type === "reference") {
			status("reference chosen");
			remember("reference chosen");
			if (data.image) note(pi, { title: "Reference chosen", lines: [data.image] });
		} else if (type === "drawing") {
			drawing = new Drawing(data.total, data.models, data.what);
			remember(`drawing ${data.total} ${data.what}`);
			showDrawing();
		} else if (type === "candidate" && drawing) {
			drawing.update(data);
			showDrawing();
		} else if (type === "candidates") endDrawing();
		else if (type === "blueprint") {
			remember(`blueprint ${data.chosen}`);
			note(pi, { title: `Blueprint: ${data.chosen}`, images: [join(packRoot, data.image)] });
		} else if (type === "session") {
			const gate = data.gate_passed === null ? "no gate" : data.gate_passed ? "gate passed" : "gate failed";
			remember(`${data.phase} session ended`);
			note(pi, { title: `${data.phase} session ended`, lines: [`${gate}, agent: ${data.agent ?? "did not finish"}`] });
		} else if (type === "result") {
			const pngs = (data.exports ?? []).filter((name: string) => name.endsWith(".png"));
			remember(`figure ${data.status}`);
			note(pi, { title: `Figure ${data.status}`, lines: (data.exports ?? []).map((name: string) => join(packRoot, name)), images: pngs.map((name: string) => join(packRoot, name)) });
		}
	}

	/** For the model in a session whose task stopped with its pi. */
	function pausedState(root: string): string {
		return [
			"# Figure task paused",
			`This session ran a figure task on ${root}; it stopped when the pi running it closed.`,
			"figo is not running: its tools (preview_layout, render, submit_layout, ...) are unavailable and the pack is read-only.",
			`Do not continue the task yourself. If the user wants it continued, tell them to type: /figo-paper ${root}`,
		].join("\n");
	}

	/** For the model between phases: a task runs beside the chat, and this is where it stands. */
	function taskState(): string {
		const lines = [
			"# Figure task in progress",
			"figo is running a figure task beside this conversation; you are not working on it now, but the user may ask about it.",
			`- Pack: ${packRoot || "being created"}`,
			`- Step: ${step || "starting"}`,
			...(drawing?.render().map((line) => `  ${line}`) ?? []),
		];
		if (asking) lines.push(`- Waiting for the user to answer: ${asking.split("\n")[0]}`);
		return lines.join("\n");
	}

	function showDrawing(): void {
		if (!drawing) return;
		ui?.ui.setWidget("figo", drawing.render());
		status(drawing.progress);
	}

	/** Keep the drawing's outcome in the transcript and take the live lines away. */
	function endDrawing(): void {
		if (!drawing) return;
		note(pi, { title: "Candidates", lines: drawing.render().slice(1) });
		drawing = undefined;
		ui?.ui.setWidget("figo", undefined);
	}

	async function asked(question: Question): Promise<Reply> {
		if (auto) {
			const answer = question.options[question.recommended] ?? question.options[0];
			note(pi, {
				title: "Auto answer",
				lines: [`${question.question.split("\n")[0]} → ${answer}`],
			});
			return { option: question.recommended, default: true };
		}
		asking = question.question;
		statusLine.waiting("waiting for you");
		if (question.id !== notifiedWaiting) {
			notifiedWaiting = question.id;
			alert(`waiting for you: ${question.question.split("\n")[0]}`);
		}
		updateTitle();
		try {
			// Escape asks before it throws away a long run; Keep waiting reopens the
			// same question, without writing its body and pictures to the transcript
			// a second time.
			let first = true;
			for (;;) {
				const reply = await ask(pi, ui!, question, { notes: first });
				first = false;
				if (!("cancel" in reply)) return reply;
				const choice = await ui!.ui.select("Cancel the whole run?", ["Keep waiting", "Cancel run"]);
				if (choice === "Cancel run") {
					stopTask("cancelled");
					return reply;
				}
			}
		} finally {
			asking = undefined;
			statusLine.event();
			updateTitle();
		}
	}

	/** figo's visual review, with pi's selected model; the points go back to figo. */
	async function reviewed({ prompt, files, title }: { prompt: string; files: Attached[]; title?: string }): Promise<string> {
		if (!ui) throw new Error("no session to ask in");
		const before = step;
		status(title ?? "visual review");
		try {
			const reply = await consult(ui, prompt, files);
			spent += reply.cost;
			refreshCost();
			note(pi, {
				title: title ?? "Visual review",
				lines: [`model: ${reply.model}`],
				markdown: bullets(reply.text),
			});
			return reply.text;
		} finally {
			if (before) status(before);
			else status(undefined);
			statusLine.event();
		}
	}

	/** Hide a pack from the picker; its files stay where they are. */
	async function archivePack(ctx: ExtensionContext, path: string): Promise<void> {
		try {
			await runFigo(figoCommand(), ["archive", path]);
			note(pi, { title: "Pack archived", lines: [path] });
		} catch (error) {
			ctx.ui.notify(
				`Could not archive ${path}: ${error instanceof Error ? error.message : String(error)}`,
				"error",
			);
		}
	}

	/** Stop the figure task: ack first, then SIGINT, then SIGKILL if it lingers. */
	function stopTask(reason: "stopped" | "cancelled"): void {
		const task = bridge;
		if (!task) return;
		stopping = true;
		stopReason = reason;
		step = "stopping";
		statusLine.stop();
		updateTitle();
		task.stop();
		phase?.end({ error: "figo exited" });
		if (ui && !ui.isIdle()) ui.abort();
	}

	/** Run figo as the task beside this session; `command` (figo-paper, figo-edit) continues it. */
	function start(argv: string[], cwd: string, command = "figo-paper", first = "preparing the paper"): void {
		stopping = false;
		stopReason = undefined;
		packRoot = pack = "";
		spent = 0;
		runStartedAt = Date.now();
		lastGatePassed = false;
		lastGate = undefined;
		recentEvents.length = 0;
		lastTool = "";
		summarized = false;
		failedPack = "";
		notifiedWaiting = "";
		notifiedDone = false;
		notifiedFailure = false;
		ticker.stop();
		statusLine.start(first);
		step = first;
		ticker.start();
		updateTitle();
		const task = new Bridge(figoCommand(), argv, cwd, { pack: opened, session, ask: asked, consult: reviewed }, notified);
		bridge = task;
		void task.exited.then((code) => {
			bridge = undefined;
			const midPhase = phase !== undefined;
			phase?.end({ error: "figo exited" });
			if (!live) return;
			ticker.stop();
			if (packRoot) pi.appendEntry(TASK, { root: packRoot, running: false });
			// The phase's tools are gone with figo: an agent still in its turn would
			// only call tools that no longer exist. A failing abort must not stop the
			// exit notes and the status clear below.
			try {
				if (midPhase && ui && !ui.isIdle()) ui.abort();
			} catch {}
			endDrawing();
			if (stopping) {
				const title = stopReason === "cancelled" ? "Cancelled" : task.forced ? "Stopped (forced)" : "Stopped";
				note(pi, { title, lines: packRoot ? [`/${command} ${packRoot} continues from here`] : [] });
				status(undefined);
			} else if (code !== 0 && !summarized) {
				const cause = (task.tail(1)[0] ?? "no output").slice(0, 200);
				const log = join(packRoot || ".", ".figo", "figo.log");
				note(pi, { title: `figo failed (exit ${code})`, lines: [cause, `log: ${log}`] });
				if (!stopping && !notifiedFailure) {
					notifiedFailure = true;
					alert(`failed: ${cause}`);
				}
				failedPack = packRoot;
				if (ui?.mode === "tui") {
					// The title carries `figo error`; the footer's figo line goes back
					// to the mode, and the error card holds the cause.
					status(undefined);
				} else {
					// RPC/headless has no title; keep the error on the status stream.
					step = "error";
					statusLine.step("error");
				}
				ticker.stop();
			} else {
				status(undefined);
			}
		});
	}

	registerRenderers(pi);
	pi.registerMessageRenderer(KICKOFF, (message, { expanded }, theme) => {
		const title = theme.fg("accent", `▶ figo: ${(message.details as any)?.phase ?? ""} phase`);
		return new Text(expanded ? `${title}\n${message.content}` : title, 1, 0);
	});

	const catalog = new Catalog(figoCommand(), ROOT);
	const commands = new FigoCommands(pi, catalog, figoCommand(), ROOT);
	commands.register();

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

	pi.registerCommand("figo-paper", {
		description: `Draw a method figure, or go on with a pack: ${USAGE}`,
		handler: async (args, ctx) => {
			ui = ctx;
			if (bridge) return ctx.ui.notify("A figure task is running; /figo-stop ends it, then run this again.", "warning");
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
				if (choice === "Archive") {
					await archivePack(ctx, path);
					return;
				}
				if (choice === "Start new") {
					const fresh = unquote((await ctx.ui.input("Paper or idea"))?.trim() ?? "").trim();
					if (!fresh) return;
					recap = false;
					start(["new", fresh, ...figoOptions], ctx.cwd);
					return;
				}
				carryOn = true;
			}
			const previous = resuming ? piSession(path) : undefined;
			const current = ctx.sessionManager.getSessionFile();
			if (carryOn && previous && previous !== current && existsSync(previous)) {
				// Go back to the session the pack ran in and run /figo-paper there, in
				// the new runtime: this one is stale once the session switches.
				const switched = await ctx.switchSession(previous, {
					withSession: (next) => next.sendUserMessage(`/figo-paper ${args} ${RESUME}`, { expandPromptTemplates: true }),
				});
				if (!switched.cancelled) return;
			}
			recap = carryOn && previous !== current;
			start([...(carryOn ? ["resume", path] : ["new", input]), ...figoOptions], ctx.cwd);
		},
	});

	pi.registerCommand("figo-edit", {
		description: "Edit an image with gpt-image, or go on with an edit pack: /figo-edit <image | edit pack>",
		handler: async (args, ctx) => {
			ui = ctx;
			if (bridge) return ctx.ui.notify("A figure task is running; /figo-stop ends it, then run this again.", "warning");
			const typed = split(args);
			const input = typed[0] ?? unquote((await ctx.ui.input("Image to edit (PNG or JPEG), or an edit pack"))?.trim() ?? "").trim();
			if (!input) return;
			start(["edit", input, ...typed.slice(1)], ctx.cwd, "figo-edit", "opening the image");
		},
	});

	pi.registerCommand("figo-poster", {
		description: "Make a poster of a paper, or go on with a poster pack: /figo-poster <PDF | arXiv ID | LaTeX project | project folder | poster pack> [--no-ask]",
		handler: async (args, ctx) => {
			ui = ctx;
			if (bridge) return ctx.ui.notify("A figure task is running; /figo-stop ends it, then run this again.", "warning");
			const typed = split(args);
			const resumePicked = typed.includes(RESUME);
			const words = typed.filter((word) => word !== RESUME);
			const input = words[0] ?? unquote((await ctx.ui.input("Paper (PDF, arXiv ID, LaTeX project) or poster pack"))?.trim() ?? "").trim();
			if (!input) return;
			if (!words.length) args = `"${input}"`;
			const options = words.slice(1);
			const path = resolve(ctx.cwd, input);
			if (packKind(path) !== "poster") {
				start(["poster", "new", input, ...options], ctx.cwd, "figo-poster", "preparing the paper");
				return;
			}
			if (packState(path) === "passed" && !resumePicked) return ctx.ui.notify("This poster is already delivered.", "info");
			const previous = piSession(path);
			const current = ctx.sessionManager.getSessionFile();
			if (!resumePicked && previous && previous !== current && existsSync(previous)) {
				// Go back to the session the poster ran in; this runtime is stale once it switches.
				const switched = await ctx.switchSession(previous, {
					withSession: (next) => next.sendUserMessage(`/figo-poster ${args} ${RESUME}`, { expandPromptTemplates: true }),
				});
				if (!switched.cancelled) return;
			}
			recap = previous !== undefined && previous !== current;
			start(["poster", "resume", path, ...options], ctx.cwd, "figo-poster", "opening the poster");
		},
	});

	pi.registerCommand("figo-mode", {
		description: "Answer figo's questions automatically (auto) or wait for you (manual)",
		handler: async (args, ctx) => {
			const word = args.trim().toLowerCase();
			if (!word) return setAuto(ctx, !auto);
			if (word === "auto" || word === "manual") {
				return setAuto(ctx, word === "auto");
			}
			ctx.ui.notify("Usage: /figo-mode [auto|manual]", "info");
		},
	});
	pi.registerShortcut(MODE_KEY, {
		description: "Toggle figo auto mode",
		handler: (ctx) => setAuto(ctx, !auto),
	});

	pi.registerCommand("figo-notify", {
		description: "Turn figo's desktop notifications on or off",
		handler: async (args, ctx) => {
			const word = args.trim().toLowerCase();
			if (word && word !== "on" && word !== "off") {
				return ctx.ui.notify("Usage: /figo-notify [on|off]", "info");
			}
			notifyOn = word ? word === "on" : !notifyOn;
			ctx.ui.notify(`figo notifications ${notifyOn ? "on" : "off"}`, "info");
		},
	});

	/** Read a paused or completed pack through the read-only CLI; no renderer, no model. */
	async function loadPackStatus(path: string): Promise<any> {
		return (await figoShown(["status", path])).data ?? {};
	}

	/** Where the run in this pi session stands, from memory (fresher than disk). */
	function runningStatus() {
		const snap = statusLine.snapshot();
		const lines = [
			"status: running",
			`phase: ${step || "starting"}`,
			`time: ${formatElapsed(snap.elapsedMs)}`,
			`agent cost: $${totalCost().toFixed(2)}`,
			"next: the run is still going",
		];
		if (lastGate !== undefined) lines.push(`gate: ${lastGate ? "passed" : "failed"}`);
		if (asking) lines.push(`waiting: ${asking.split("\n")[0]}`);
		if (recentEvents.length) lines.push(`recent: ${recentEvents.join(" · ")}`);
		lines.push(`pack: ${packRoot || "being created"}`);
		if (packRoot) lines.push(`log: ${join(packRoot, ".figo", "figo.log")}`);
		const session = ui?.sessionManager.getSessionFile();
		if (session) lines.push(`session: ${session}`);
		return { title: `Figure status: ${pack || "running"}`, lines };
	}

	/** A paused or completed pack, formatted from `figo status --json`. */
	function idleStatus(info: any) {
		const sessions = info.sessions ?? [];
		const elapsed = sessions.reduce((sum: number, s: any) => sum + (s.elapsed_s ?? 0), 0);
		const cost = sessions.reduce((sum: number, s: any) => sum + (s.cost_usd ?? 0), 0);
		const lines = [`status: ${info.status}`, `next: ${info.next}`];
		if (elapsed) lines.push(`time: ${formatElapsed(elapsed * 1000)}`);
		if (cost) lines.push(`agent cost: $${cost.toFixed(2)}`);
		for (const s of sessions) {
			const gate = s.gate_passed == null ? "" : s.gate_passed ? ", gate passed" : ", gate failed";
			const spent = s.cost_usd ? `, $${s.cost_usd.toFixed(2)}` : "";
			lines.push(`${s.phase}: ${Math.round(s.elapsed_s ?? 0)}s${gate}${spent}`);
		}
		if (info.gate !== null && info.gate !== undefined) {
			lines.push(`gate: ${info.gate ? "passed" : "failed"}`);
		}
		for (const finding of info.findings ?? []) lines.push(`finding: ${finding}`);
		if (info.archived) lines.push("archived: yes");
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
			if (value) lines.push(`${label}: ${value}`);
		}
		for (const path of info.exports ?? []) lines.push(`export: ${path}`);
		const image = info.render ?? info.blueprint;
		return {
			title: `Figure status: ${basename(info.pack || packRoot)}`,
			lines,
			images: image ? [image] : undefined,
		};
	}

	/** The pack a command works on: its argument, the running/paused one, or a picker. */
	async function choosePack(ctx: ExtensionContext, args = ""): Promise<string | undefined> {
		let input = unquote(args.trim());
		if (!input) {
			if (bridge && packRoot) input = packRoot;
			else if (paused) input = paused;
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
		if (
			!existsSync(join(path, "pack.json")) &&
			!existsSync(join(path, "project.json"))
		) {
			ctx.ui.notify(`No pack or project at ${path}`, "warning");
			return undefined;
		}
		return path;
	}

	/** Run a read-only `figo --json` command and return its `shown` object. */
	async function figoShown(argv: string[]): Promise<any> {
		const { stdout } = await runFigo(figoCommand(), ["--json", ...argv], {
			cwd: ui?.cwd ?? process.cwd(),
			encoding: "utf-8",
		});
		const line = String(stdout).trim().split("\n").at(-1) ?? "{}";
		return JSON.parse(line);
	}

	pi.registerCommand("figo-status", {
		description: "Show where a figure task stands: /figo-status [pack]",
		handler: async (args, ctx) => {
			ui = ctx;
			const path = await choosePack(ctx, args);
			if (!path) return;
			if (bridge && packRoot && resolve(packRoot) === path) {
				note(pi, runningStatus());
				return;
			}
			try {
				note(pi, idleStatus(await loadPackStatus(path)));
			} catch (error) {
				ctx.ui.notify(
					`/figo-status failed: ${error instanceof Error ? error.message : String(error)}`,
					"error",
				);
			}
		},
	});

	pi.registerCommand("figo-view", {
		description: "Render the current figure.svg and show it: /figo-view [pack]",
		handler: async (args, ctx) => {
			ui = ctx;
			const path = await choosePack(ctx, args);
			if (!path) return;
			try {
				const shown = await figoShown(["view", path]);
				const view = shown.data?.view ?? shown.images?.[0];
				if (!view) throw new Error("figo did not return a view");
				note(pi, { title: `Current figure: ${basename(path)}`, lines: [view], images: [view] });
			} catch (error) {
				ctx.ui.notify(
					`/figo-view failed: ${error instanceof Error ? error.message : String(error)}`,
					"error",
				);
			}
		},
	});

	pi.registerCommand("figo-export", {
		description: "Write the delivered figure's PDF, PNG, and draw.io again: /figo-export [pack]",
		handler: async (args, ctx) => {
			ui = ctx;
			const path = await choosePack(ctx, args);
			if (!path) return;
			try {
				const shown = await figoShown(["export", path]);
				const data = shown.data ?? {};
				const lines = (data.exports ?? []).map((item: string) => {
					const file = item.startsWith("/") ? item : join(path, item);
					return `export: ${file}`;
				});
				for (const warning of data.drawio_warnings ?? []) lines.push(`draw.io: ${warning}`);
				note(pi, { title: `Exported ${basename(path)}`, lines: lines.length ? lines : ["nothing was written"] });
			} catch (error) {
				ctx.ui.notify(
					`/figo-export failed: ${error instanceof Error ? error.message : String(error)}`,
					"error",
				);
			}
		},
	});

	pi.registerCommand("figo-revise", {
		description: "Edit a pack's figure_spec.json and resume from it: /figo-revise [pack]",
		handler: async (args, ctx) => {
			ui = ctx;
			if (bridge) {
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
			// the blueprint and drawing, so the old text is worth one file.
			const backup = join(path, ".figo", "figure_spec.before-revise.json");
			mkdirSync(dirname(backup), { recursive: true });
			writeFileSync(backup, before, "utf-8");
			writeFileSync(spec, edited, "utf-8");
			const run = await ctx.ui.confirm(
				"Run the revised spec?",
				"figo will validate it, discard the old blueprint and drawing, and start the run again.",
			);
			if (!run) {
				note(pi, {
					title: "Spec saved",
					lines: [spec, `previous: ${backup}`, `Run /figo-paper "${path}" when ready.`],
				});
				return;
			}
			recap = false;
			start(["resume", path], ctx.cwd, "figo-paper", "adopting the revised spec");
		},
	});

	pi.registerCommand("figo-history", {
		description: "List figure packs and where they stand",
		handler: async (_args, ctx) => {
			ui = ctx;
			const packs = await catalog.choices("pack");
			if (!packs.length) return ctx.ui.notify("No figure packs yet.", "info");
			note(pi, {
				title: "Figure packs",
				lines: packs.map((item) => `${item.label}: ${item.description || "no status"} — ${item.value}`),
			});
		},
	});

	pi.registerCommand("figo-ask", {
		description: "Ask about the figure task; a quick model answers without interrupting the agent",
		handler: async (args, ctx) => {
			const question = args.trim();
			if (!question) return ctx.ui.notify("Usage: /figo-ask <question>", "info");
			const state = bridge ? taskState() : "No figure task is running.";
			const standalone = !bridge;
			const before = step;
			if (standalone) {
				statusLine.start("answering your question");
				ticker.start();
				updateTitle();
			} else {
				status("answering your question");
			}
			try {
				const reply = await answer(ctx, question, state, packRoot && join(packRoot, "notes", "brief.md"));
				spent += reply.cost;
				refreshCost();
				note(pi, {
					title: `/figo-ask ${question}`,
					lines: [
						`model: ${reply.model}${reply.fallback ? " (fallback; check FIGO_SIDE_MODEL)" : ""}`,
					],
					markdown: reply.text,
				});
			} catch (error) {
				ctx.ui.notify(`/figo-ask failed: ${error instanceof Error ? error.message : String(error)}`, "error");
			} finally {
				if (standalone) {
					ticker.stop();
					status(undefined);
					updateTitle();
				} else {
					if (before) status(before);
					else status(undefined);
					statusLine.event();
					updateTitle();
				}
			}
		},
	});

	pi.registerCommand("figo-stop", {
		description: "Stop the figure task, a background command, or a bench study; each goes on when run again",
		handler: async (_args, ctx) => {
			const task = bridge;
			const running = [
				...(task
					? [{ label: `the figure task${pack ? ` on ${pack}` : ""}`, stop: () => stopTask("stopped") }]
					: []),
				...(await commands.stoppables(ctx)),
			];
			if (!running.length) return ctx.ui.notify("Nothing of figo's is running.", "info");
			const labels = running.map((r) => r.label);
			const picked = running.length === 1 ? labels[0] : await ctx.ui.select("Stop which?", labels);
			if (picked !== undefined) await running[labels.indexOf(picked)].stop();
		},
	});

	pi.on("session_start", (_event, ctx) => {
		ui = ctx;
		// Manual is the default; its gray indicator also makes the mode visible
		// before the first run. It is a text setStatus, never an empty clear.
		showMode(ctx);
		installFooter(ctx, () => ({
			mode: auto ? "auto" : "manual",
			...statusLine.snapshot(),
		}));
		paused = pausedPack(ctx);
		failedPack = "";
		updateTitle();
		if (paused) {
			note(pi, {
				title: "Figure task paused",
				lines: [`It stopped when the pi running it closed. /figo-paper ${paused} continues it.`],
			});
		}
	});
	// A running task ends with the session: the child is stopped (the pack keeps
	// what it reached), and nothing afterwards uses this runtime.
	pi.on("session_shutdown", () => {
		if (ui?.mode === "tui") ui.ui.setTitle(baseTitle());
		live = false;
		ui = undefined;
		stopping = true;
		ticker.stop();
		bridge?.stop();
	});

	// A phase sees its own prompt and only the messages since it began; between
	// phases the chat is plain pi, told where the running task stands.
	pi.on("before_agent_start", (event, ctx) => {
		ui = ctx;
		if (!phase) {
			if (bridge) return { systemPrompt: `${event.systemPrompt}\n\n${taskState()}` };
			if (paused) return { systemPrompt: `${event.systemPrompt}\n\n${pausedState(paused)}` };
			return undefined;
		}
		phase.mayEnd = false;
		return { systemPrompt: `${phase.request.system_prompt}\n\n${INTERJECTIONS}` };
	});
	pi.on("context", (event) => {
		if (!phase) return;
		const since = phase.started;
		return { messages: event.messages.filter((message: any) => (message.timestamp ?? since) >= since) };
	});

	// figo's guard for pi's own file tools; relative paths mean the pack.
	pi.on("tool_call", async (event, ctx) => {
		const write = WRITE_TOOLS.includes(event.toolName);
		// Outside a phase nothing guards a pack, and a frozen spec must stay frozen:
		// only a running task writes into a pack.
		if (!phase && write) {
			const path = resolve(ctx.cwd, (event.input as { path?: string }).path ?? "");
			if (inPack(path)) {
				const resume = paused ? ` /figo-paper ${paused} continues the task.` : "";
				return { block: true, reason: `No figure task is running, so its pack is read-only.${resume}` };
			}
			return;
		}
		if (!phase || !bridge || !(write || READ_TOOLS.includes(event.toolName))) return;
		const input = event.input as { path?: string };
		input.path = phase.resolve(input.path);
		const { reason } = await bridge.request("guard", { path: input.path, write });
		if (reason) return { block: true, reason };
	});
	pi.on("tool_result", async (event) => {
		if (!phase || !bridge || event.isError || !WRITE_TOOLS.includes(event.toolName)) return;
		const { text } = await bridge.request("after_edit", { path: (event.input as { path: string }).path });
		if (text) return { content: [...event.content, { type: "text" as const, text }] };
	});

	pi.on("message_end", (event) => {
		const message = event.message as any;
		if (!phase || message.role !== "assistant" || !message.usage) return;
		phase.count(message.usage);
		refreshCost();
		statusLine.event();
		status(`${phase.request.phase} phase`);
	});

	// The gate decides when a phase may end; Escape (an aborted run) never ends it.
	pi.on("agent_before_settle", async (event) => {
		if (!phase || !bridge) return;
		// A run that ended on a failed model request (after pi's own retries) is not
		// the agent asking to stop: it costs no gate refusal, and pi would not run the
		// continuation anyway (an error is a hard exit). The phase stays open; any
		// message from the user resumes it.
		if (event.outcome === "error") {
			note(pi, {
				title: "Model request failed",
				lines: ["pi's retries ran out; the phase is still open. Send `continue` to resume it."],
			});
			if (!stopping && !notifiedFailure) {
				notifiedFailure = true;
				alert("the model request failed; send `continue` to resume");
			}
			return;
		}
		const { reason } = await bridge.request("before_stop", {});
		if (!reason) {
			phase.mayEnd = true;
			return;
		}
		return {
			entries: [...event.entries, { type: "custom_message" as const, customType: GATE, content: reason, display: true }],
			continue: true,
		};
	});
	pi.on("agent_settled", (event, ctx) => {
		if (!phase?.mayEnd || event.aborted) return;
		const model = ctx.model ? `${ctx.model.provider}/${ctx.model.id}` : undefined;
		phase.end({ model, session_file: ctx.sessionManager.getSessionFile() });
	});
}
