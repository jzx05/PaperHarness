// The figure task beside the session: figo as a child process (bridge.ts),
// what it shows (status line, title, transcript notes, notifications), the
// questions it asks, and the agent phases it runs in the open session.
//
// One task runs at a time. Its handlers answer figo's requests (`pack`,
// `session`, `ask`, `consult`) and notices (`summary`, `event`); the run rules
// on pi's events are in rules.ts, the commands in index.ts and pack-commands.ts.

import { basename, dirname, join } from "node:path";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { Bridge } from "./bridge.ts";
import { figoCommand } from "./cli.ts";
import { describeTool, summaryNote } from "./events.ts";
import { modeLabel } from "./footer.ts";
import { notify } from "./notify.ts";
import { TASK } from "./packs.ts";
import { Phase, type SessionRequest, type SessionStats, type ToolSpec } from "./phase.ts";
import { PROGRESS_WIDGET, ProgressBoard, Throttle } from "./progress.ts";
import { prependPath } from "./python-path.ts";
import { type Attached, consult } from "./side.ts";
import { formatElapsed, StatusLine, Ticker } from "./status.ts";
import { renderStrip, Trail } from "./strip.ts";
import { formatTitle } from "./title.ts";
import { ask, Drawing, type Note, note, type Progress, progressNote, type Question, type Reply } from "./ui.ts";

/** pi's own file tools a phase may use; every path passes figo's guard. */
export const READ_TOOLS = ["read", "ls", "find", "grep"];
export const WRITE_TOOLS = ["write", "edit"];
/** The message that starts a phase; rendered as one line (index.ts). */
export const KICKOFF = "figo-phase";
const MODE_STATUS = "figo-mode";

/** A consult's answer as Markdown: a JSON array of points (``severity``,
 * ``point``) becomes a list; any other answer stays as it is. */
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

/** The text a tool returned, without its image blocks. */
function resultText(result: { content?: readonly { type: string; text?: string }[] }): string {
	return (result.content ?? [])
		.flatMap((part) => (part.type === "text" && part.text ? [part.text] : []))
		.join("\n")
		.trim();
}

export class FigureTask {
	/** The running figo child; undefined when no task runs. */
	bridge: Bridge | undefined;
	/** The agent phase in progress, if any. */
	phase: Phase | undefined;
	/** The latest context, for dialogs and status from figo's requests. */
	ui: ExtensionContext | undefined;
	/** The pack's folder, and its name for the status line. */
	packRoot = "";
	pack = "";
	/** Cost of the model calls outside the current phase (earlier phases, side calls). */
	spent = 0;
	stopping = false;
	/** A resumed pack opened outside the session it ran in: show where it stands. */
	recap = false;
	/** False once this session's runtime shuts down (quit, /reload, /new): pi and every
	 * ctx it gave are stale then, and figo's late messages and exit must not touch them. */
	live = true;
	/** What figo is doing (the status line's step), and the question waiting for the user. */
	step = "";
	asking: string | undefined;
	/** Auto mode takes figo's recommendation instead of opening a dialog. */
	auto = false;
	/** A pack whose task stopped with the pi that ran it; /figo-paper, /figo-edit or /figo-poster continues it. */
	paused: string | undefined;
	/** The pack of a run that ended with a crash, shown in the title until the next run. */
	failedPack = "";
	/** Native notifications: on by default, session-scoped; each event is sent once. */
	notifyOn = true;
	notifiedFailure = false;

	readonly statusLine = new StatusLine((text) => this.ui?.ui.setStatus("figo-run", text));
	readonly ticker = new Ticker(1000, () => {
		// setStatus re-renders the footer; the title changes only when its text does.
		this.statusLine.tick();
		this.updateTitle();
		this.requestProgress();
	});
	/** The run's progress for a front end over RPC (figo web): one snapshot in
	 * the widget figo-progress, throttled; nothing is sent in the terminal. */
	private readonly progress = new ProgressBoard();
	private readonly progressSends = new Throttle(() => this.sendProgress());
	private progressOn = false;

	private runStartedAt = 0;
	private stopReason: "stopped" | "cancelled" | undefined;
	/** The run's stages, for the run strip: figo's plan, moved along by its stage events. */
	private readonly trail = new Trail();
	/** The candidates being drawn, until the user is asked to pick one. */
	private drawing: Drawing | undefined;
	/** The last tool action shown, to collapse repeats inside 400 ms. */
	private lastTool = "";
	private lastToolAt = 0;
	/** The last gate verdict, so one pass is one transcript note. */
	private lastGatePassed = false;
	private lastGate: boolean | undefined;
	/** The last three events, for `/figo-status` while a run is active. */
	private readonly recentEvents: string[] = [];
	/** Whether figo ended with its own summary (a normal end, even when it exits 1). */
	private summarized = false;
	private notifiedWaiting = "";
	private notifiedDone = false;
	/** The title last written, so a tool event that changes nothing is not a title write. */
	private shownTitle = "";

	private readonly pi: ExtensionAPI;

	constructor(pi: ExtensionAPI) {
		this.pi = pi;
	}

	/** pi's own title; the figo states replace it only while they are true. */
	baseTitle(): string {
		const cwd = basename(this.ui?.cwd ?? process.cwd());
		const session = this.pi.getSessionName();
		return session ? `π - ${session} - ${cwd}` : `π - ${cwd}`;
	}

	/** The terminal title; setTitle is terminal-only, so RPC stays untouched. */
	updateTitle(): void {
		const ui = this.ui;
		if (ui?.mode !== "tui") return;
		const snap = this.statusLine.snapshot();
		const display = this.displayStep(snap.step);
		const next = formatTitle({
			base: this.baseTitle(),
			running: snap.active
				? {
						step: display,
						elapsedMs: snap.elapsedMs,
						stopping: this.stopping || snap.step === "stopping",
						waiting: Boolean(this.asking),
						pack: this.packRoot,
					}
				: undefined,
			paused: this.paused,
			error: this.failedPack,
		});
		if (next === this.shownTitle) return;
		this.shownTitle = next;
		ui.ui.setTitle(next);
	}

	/** A silent model wait is a liveness detail for the footer; the title and
	 * the progress keep the last real step so a glance still says which phase
	 * is running. */
	private displayStep(step: string): string {
		return !this.asking && this.step && step.startsWith("waiting on ") ? this.step : step;
	}

	private requestProgress(): void {
		if (this.progressOn) this.progressSends.request();
	}

	private sendProgress(): void {
		if (!this.live || !this.progressOn || this.ui?.mode !== "rpc") return;
		const snap = this.statusLine.snapshot();
		const line = this.progress.snapshot({
			step: this.displayStep(snap.step),
			waiting: Boolean(this.asking),
			stopping: this.stopping,
			elapsedMs: snap.elapsedMs,
			costUsd: this.totalCost(),
		});
		this.ui.ui.setWidget(PROGRESS_WIDGET, [JSON.stringify(line)]);
	}

	/** The task ended: the last state goes out (a throttled send may be
	 * pending), then the front end's board goes with the task. */
	private clearProgress(): void {
		if (this.progressOn) this.progressSends.flush();
		this.progressOn = false;
		if (this.live && this.ui?.mode === "rpc") this.ui.ui.setWidget(PROGRESS_WIDGET, undefined);
	}

	/** A native notice for a run the user may not be watching. TUI only: RPC stdout is JSON. */
	alert(body: string): void {
		if (!this.notifyOn || this.ui?.mode !== "tui") return;
		notify(`figo · ${this.pack || "figure"}`, body);
	}

	/** Show a step, and keep the model's view of the task in sync. */
	status(text: string | undefined): void {
		this.step = text ?? "";
		if (text === undefined) this.statusLine.clear();
		else this.statusLine.step(text);
		this.updateTitle();
	}

	totalCost(): number {
		return this.spent + (this.phase?.stats.total_cost_usd ?? 0);
	}

	refreshCost(): void {
		this.statusLine.cost(this.totalCost());
	}

	/** Show the footer's mode indicator: gray manual, yellow auto. */
	showMode(ctx: ExtensionContext): void {
		const text = this.auto
			? ctx.ui.theme.fg("warning", modeLabel("auto"))
			: ctx.ui.theme.fg("dim", modeLabel("manual"));
		ctx.ui.setStatus(MODE_STATUS, text);
	}

	/** Switch auto/manual, update the indicator, and leave a transcript note. */
	setAuto(ctx: ExtensionContext, next: boolean): void {
		this.ui = ctx;
		this.auto = next;
		this.showMode(ctx);
		note(this.pi, {
			title: this.auto
				? "Auto mode: figo takes its recommendations; decide, archive, and stop still ask."
				: "Manual mode: figo waits for your answers.",
			tone: "quiet",
		});
	}

	/** For the model between phases: a task runs beside the chat, and this is where it stands. */
	taskState(): string {
		const lines = [
			"# Figure task in progress",
			"figo is running a figure task beside this conversation; you are not working on it now, but the user may ask about it.",
			`- Pack: ${this.packRoot || "being created"}`,
			`- Step: ${this.step || "starting"}`,
			...(this.drawing?.render().map((line) => `  ${line}`) ?? []),
		];
		if (this.asking) lines.push(`- Waiting for the user to answer: ${this.asking.split("\n")[0]}`);
		return lines.join("\n");
	}

	/** Where the run in this pi session stands, from memory (fresher than disk). */
	runningStatus(): Note {
		const snap = this.statusLine.snapshot();
		const facts: [string, string][] = [
			["status", "running"],
			["step", this.step || "starting"],
			["time", formatElapsed(snap.elapsedMs)],
			["agent cost", `$${this.totalCost().toFixed(2)}`],
		];
		if (this.lastGate !== undefined) facts.push(["gate", this.lastGate ? "passed" : "failed"]);
		if (this.asking) facts.push(["waiting", this.asking.split("\n")[0]]);
		if (this.recentEvents.length) facts.push(["recent", this.recentEvents.join(", ")]);
		facts.push(["pack", this.packRoot || "being created"]);
		if (this.packRoot) facts.push(["log", join(this.packRoot, ".figo", "figo.log")]);
		const session = this.ui?.sessionManager.getSessionFile();
		if (session) facts.push(["session", session]);
		return { title: `Status of ${this.pack || "the figure task"}`, facts };
	}

	/** The pack as `project/figure` (a figure pack's folder is `<project>/figures/<figure>`). */
	private packLabel(): string {
		if (!this.packRoot) return "";
		const parent = dirname(this.packRoot);
		return basename(parent) === "figures"
			? `${basename(dirname(parent))}/${this.pack}`
			: this.pack;
	}

	/** The run strip above the editor (strip.ts); it reads the task on every frame. */
	private showStrip(): void {
		const ui = this.ui;
		if (ui?.mode !== "tui") return;
		ui.ui.setWidget("figo", (_tui, theme) => ({
			render: (width: number) => {
				const snap = this.statusLine.snapshot();
				const paint = (style: string, text: string) =>
					style === "bold" ? theme.bold(text) : theme.fg(style as "accent", text);
				return renderStrip(
					{
						pack: this.packLabel(),
						stages: this.trail.stages,
						step: this.asking ? "waiting for you" : snap.step,
						elapsedMs: snap.elapsedMs,
						cost: this.totalCost(),
						waiting: Boolean(this.asking),
						stopping: this.stopping,
						drawing: this.drawing?.render(paint).slice(1),
					},
					width,
					paint,
				);
			},
			invalidate() {},
		}));
	}

	private hideStrip(): void {
		this.ui?.ui.setWidget("figo", undefined);
	}

	/** Run figo as the task beside this session; `command` (figo-paper, figo-edit) continues it. */
	start(argv: string[], cwd: string, command = "figo-paper", first = "preparing the paper"): void {
		this.stopping = false;
		this.stopReason = undefined;
		this.packRoot = this.pack = "";
		this.spent = 0;
		this.runStartedAt = Date.now();
		this.lastGatePassed = false;
		this.lastGate = undefined;
		this.recentEvents.length = 0;
		this.lastTool = "";
		this.summarized = false;
		this.failedPack = "";
		this.notifiedWaiting = "";
		this.notifiedDone = false;
		this.notifiedFailure = false;
		this.trail.clear();
		this.ticker.stop();
		this.statusLine.start(first);
		this.step = first;
		this.ticker.start();
		this.updateTitle();
		this.showStrip();
		this.progress.start("", command);
		this.progressOn = true;
		this.requestProgress();
		const task = new Bridge(
			figoCommand(),
			argv,
			cwd,
			{
				pack: (params) => this.opened(params),
				session: (request) => this.session(request),
				ask: (question) => this.asked(question),
				consult: (request) => this.consulted(request),
			},
			(method, params) => this.notified(method, params),
		);
		this.bridge = task;
		void task.exited.then((code) => this.exited(task, code, command));
	}

	/** Stop the figure task: ack first, then SIGINT, then SIGKILL if it lingers. */
	stop(reason: "stopped" | "cancelled"): void {
		const task = this.bridge;
		if (!task) return;
		this.stopping = true;
		this.stopReason = reason;
		this.step = "stopping";
		this.statusLine.stop();
		this.updateTitle();
		this.requestProgress();
		task.stop();
		this.phase?.end({ error: "figo exited" });
		if (this.ui && !this.ui.isIdle()) this.ui.abort();
	}

	/** The session ends with pi (quit, /reload, /new): stop the child; nothing uses this runtime afterwards. */
	shutdown(): void {
		if (this.ui?.mode === "tui") this.ui.ui.setTitle(this.baseTitle());
		this.live = false;
		this.ui = undefined;
		this.stopping = true;
		this.ticker.stop();
		this.bridge?.stop();
	}

	private exited(task: Bridge, code: number | null, command: string): void {
		this.bridge = undefined;
		const midPhase = this.phase !== undefined;
		this.phase?.end({ error: "figo exited" });
		if (!this.live) return;
		const { pi, packRoot } = this;
		this.ticker.stop();
		if (packRoot) pi.appendEntry(TASK, { root: packRoot, running: false });
		// The phase's tools are gone with figo: an agent still in its turn would
		// only call tools that no longer exist. A failing abort must not stop the
		// exit notes and the status clear below.
		try {
			if (midPhase && this.ui && !this.ui.isIdle()) this.ui.abort();
		} catch {}
		this.endDrawing();
		this.hideStrip();
		this.clearProgress();
		if (this.stopping) {
			const title =
				this.stopReason === "cancelled" ? "Cancelled" : task.forced ? "Stopped (forced)" : "Stopped";
			note(pi, {
				title,
				tone: "warning",
				lines: packRoot ? [`/${command} ${packRoot} continues from here`] : [],
			});
			this.status(undefined);
		} else if (code !== 0 && !this.summarized) {
			const cause = (task.tail(1)[0] ?? "no output").slice(0, 200);
			const log = join(packRoot || ".", ".figo", "figo.log");
			note(pi, { title: `figo failed (exit ${code})`, tone: "error", lines: [cause], facts: [["log", log]] });
			if (!this.notifiedFailure) {
				this.notifiedFailure = true;
				this.alert(`failed: ${cause}`);
			}
			this.failedPack = packRoot;
			if (this.ui?.mode === "tui") {
				// The title carries `figo error`; the footer's figo line goes back
				// to the mode, and the error card holds the cause.
				this.status(undefined);
			} else {
				// RPC/headless has no title; keep the error on the status stream.
				this.step = "error";
				this.statusLine.step("error");
			}
			this.ticker.stop();
		} else {
			this.status(undefined);
		}
	}

	/** figo's first word on a run: which pack, and where it stands. The session takes
	 * the pack's name, and figo records the session file in the pack, so a later
	 * `/figo-paper <pack>` can come back here. */
	private opened({ pack: root, progress }: { pack: string; progress: Progress }): { session_file?: string } {
		this.packRoot = root;
		this.pack = basename(root);
		this.progress.setPack(root);
		this.requestProgress();
		this.paused = undefined;
		if (this.live) {
			this.pi.appendEntry(TASK, { root, running: true });
			this.pi.setSessionName(`figo · ${this.pack}`);
			this.statusLine.event();
			this.status(progress.status);
			this.updateTitle();
			if (this.recap) note(this.pi, progressNote(progress));
		}
		return { session_file: this.ui?.sessionManager.getSessionFile() };
	}

	/** Run one agent phase in the open session: its tools, then its first message. */
	private async session(request: SessionRequest): Promise<SessionStats> {
		const { pi } = this;
		request.tools.forEach((tool) => this.register(tool));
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
			// pi's shell tool is named for the platform: PowerShell on Windows,
			// bash elsewhere (bash there needs Git Bash).
			...(request.allow_bash ? [process.platform === "win32" ? "powershell" : "bash"] : []),
			...mcpTools,
		]);
		const current = (this.phase = new Phase(request));
		// The agent's `python` is figo's for the phase (python-path.ts).
		const restorePath = prependPath(request.python_bin);
		this.statusLine.event();
		this.status(`${request.phase} phase`);
		pi.sendMessage(
			{ customType: KICKOFF, content: request.user_message, display: true, details: { phase: request.phase } },
			{ triggerTurn: true, deliverAs: "followUp" },
		);
		try {
			return await current.ended;
		} finally {
			restorePath();
			this.spent += current.stats.total_cost_usd;
			this.phase = undefined;
			this.refreshCost();
			if (this.live) pi.setActiveTools(saved);
		}
	}

	/** Register (again) one of figo's tools: a phase may describe a tool its own way. */
	private register(tool: ToolSpec): void {
		this.pi.registerTool({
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
			execute: async (_id, params) => {
				if (!this.bridge) throw new Error("no figure task is running");
				const result = await this.bridge.request("call_tool", { name: tool.name, arguments: params });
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
				text.setText(theme.fg(context.isError ? "error" : "dim", expanded ? full || line : line));
				return text;
			},
		});
	}

	private notified(method: string, params: any): void {
		if (!this.live) return;
		if (method === "summary") {
			this.summarized = true;
			if (params.error) this.failedPack = this.packRoot;
			if (!this.stopping && !this.notifiedDone) {
				this.notifiedDone = true;
				const error = params.error ? ` — ${String(params.error).split("\n")[0]}` : "";
				this.alert(`${params.status ?? "finished"}${error}`);
			}
			const elapsed = this.runStartedAt ? (Date.now() - this.runStartedAt) / 1000 : 0;
			note(this.pi, summaryNote({
				...params,
				elapsed_s: params.elapsed_s ?? elapsed,
				cost_usd: params.cost_usd ?? this.totalCost(),
			}));
		} else if (method === "event") {
			this.statusLine.event();
			const data = params.data && typeof params.data === "object" ? params.data : {};
			this.shown(params.type, { ...data, revision: params.revision });
		}
	}

	/** Keep the last three user-visible events for `/figo-status`. */
	private remember(text: string): void {
		const one = text.replace(/\s+/g, " ").trim();
		if (!one) return;
		this.recentEvents.push(one);
		if (this.recentEvents.length > 3) this.recentEvents.shift();
	}

	/** Show a tool action; the same action inside 400 ms is one update. */
	private showTool(text: string): void {
		const now = Date.now();
		if (text === this.lastTool && now - this.lastToolAt < 400) return;
		this.lastTool = text;
		this.lastToolAt = now;
		this.status(text);
	}

	/** The pipeline's events worth a line in the transcript; tool calls show themselves. */
	private shown(type: string, data: any): void {
		if (this.progress.event(type, data)) this.requestProgress();
		const { pi, packRoot } = this;
		if (type === "plan") {
			this.trail.plan(data.stages ?? [], data.done ?? []);
		} else if (type === "stage") {
			// A name outside the plan is a step inside the current stage.
			this.trail.stage(data.stage, Boolean(data.done));
			if (!data.done) {
				this.status(data.stage);
				this.remember(`stage ${data.stage}`);
			}
		} else if (type === "tool") {
			const action = describeTool(data);
			this.showTool(action);
			this.remember(action);
		} else if (type === "revision") {
			const text = `revision ${data.revision ?? "?"} ${data.passed ? "passed" : "failed"}`;
			this.status(text);
			this.remember(text);
		} else if (type === "gate") {
			const passed = Boolean(data.passed);
			const text = passed ? "gate passed" : `gate ${data.counts?.error ?? 0} errors`;
			this.status(text);
			this.remember(text);
			if (passed && !this.lastGatePassed) note(pi, { title: "Gate passed", tone: "success" });
			this.lastGatePassed = passed;
			this.lastGate = passed;
		} else if (type === "reference") {
			this.status("reference chosen");
			this.remember("reference chosen");
			if (data.image) note(pi, { title: "Reference chosen", facts: [["image", data.image]] });
		} else if (type === "drawing") {
			this.drawing = new Drawing(data.total, data.models, data.what);
			this.remember(`drawing ${data.total} ${data.what}`);
			this.showDrawing();
		} else if (type === "candidate" && this.drawing) {
			this.drawing.update(data);
			this.showDrawing();
		} else if (type === "candidates") this.endDrawing();
		else if (type === "blueprint") {
			this.remember(`blueprint ${data.chosen}`);
			note(pi, { title: `Blueprint: ${data.chosen}`, images: [join(packRoot, data.image)] });
		} else if (type === "session") {
			const gate = data.gate_passed === null ? "none" : data.gate_passed ? "passed" : "failed";
			this.remember(`${data.phase} session ended`);
			note(pi, {
				title: `${data.phase} session ended`,
				tone: data.gate_passed === false ? "warning" : "info",
				facts: [["gate", gate], ["agent", data.agent ?? "did not finish"]],
			});
		} else if (type === "result") {
			const exports: string[] = data.exports ?? [];
			const pngs = exports.filter((name) => name.endsWith(".png"));
			this.remember(`figure ${data.status}`);
			note(pi, {
				title: `Figure ${String(data.status).replace(/_/g, " ")}`,
				tone: data.status === "passed" ? "success" : "warning",
				facts: exports.map((name): [string, string] => ["file", join(packRoot, name)]),
				images: pngs.map((name) => join(packRoot, name)),
			});
		}
	}

	/** The candidates show in the run strip; the step counts them. */
	private showDrawing(): void {
		if (!this.drawing) return;
		this.status(this.drawing.progress);
	}

	/** Keep the drawing's outcome in the transcript and take the live lines away. */
	private endDrawing(): void {
		if (!this.drawing) return;
		note(this.pi, { title: "Candidates", lines: this.drawing.render().slice(1) });
		this.drawing = undefined;
	}

	private async asked(question: Question): Promise<Reply> {
		if (this.auto) {
			const answer = question.options[question.recommended] ?? question.options[0];
			note(this.pi, {
				title: `↳ auto: ${answer} (${question.question.split("\n")[0]})`,
				tone: "quiet",
			});
			return { option: question.recommended, default: true };
		}
		this.asking = question.question;
		this.statusLine.waiting("waiting for you");
		this.requestProgress();
		if (question.id !== this.notifiedWaiting) {
			this.notifiedWaiting = question.id;
			this.alert(`waiting for you: ${question.question.split("\n")[0]}`);
		}
		this.updateTitle();
		try {
			// Escape asks before it throws away a long run; Keep waiting reopens the
			// same question, without writing its body and pictures to the transcript
			// a second time.
			let first = true;
			for (;;) {
				const reply = await ask(this.pi, this.ui!, question, { notes: first });
				first = false;
				if (!("cancel" in reply)) return reply;
				const choice = await this.ui!.ui.select("Cancel the whole run?", ["Keep waiting", "Cancel run"]);
				if (choice === "Cancel run") {
					this.stop("cancelled");
					return reply;
				}
			}
		} finally {
			this.asking = undefined;
			this.statusLine.event();
			this.updateTitle();
			this.requestProgress();
		}
	}

	/** figo asks pi's selected model about some images (the edit's check, the
	 * poster's review); the answer goes back to figo and into the transcript. */
	private async consulted({ prompt, files, title }: { prompt: string; files: Attached[]; title?: string }): Promise<string> {
		if (!this.ui) throw new Error("no session to ask in");
		const before = this.step;
		this.status(title ?? "visual check");
		try {
			const reply = await consult(this.ui, prompt, files);
			this.spent += reply.cost;
			this.refreshCost();
			note(this.pi, {
				title: title ?? "Visual check",
				facts: [["model", reply.model]],
				markdown: bullets(reply.text),
			});
			return reply.text;
		} finally {
			this.status(before || undefined);
			this.statusLine.event();
		}
	}
}
