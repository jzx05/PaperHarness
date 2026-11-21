// One figo command run for pi, in front of the chat, behind it, or apart from pi.
//
// The command runs as `figo --json ...`: stdout holds one JSON object (what
// figo/cli/output.py `show` writes), stderr figo's log, whose last line is the
// job's progress. A detached command (a bench study, for hours) is started in
// its own process group and left: quitting pi does not stop it, and figo keeps
// its own record (the study's run.pid) to find and stop it later.

import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";

/** What a command showed (figo/cli/output.py). */
export interface Shown {
	markdown: string;
	data: unknown;
	images: string[];
}

export interface Outcome {
	code: number | null;
	shown?: Shown;
	/** figo's own error line, or the end of its log when there is none. */
	error?: string;
}

/** Lines of the log kept to explain a failure. */
const LOG_LINES = 12;

export class Job {
	private readonly child: ChildProcess;
	private readonly log: string[] = [];
	/** The latest log line, without its time and level: what the command is doing. */
	progress = "";
	readonly done: Promise<Outcome>;

	constructor(
		/** How pi names it: "/figo-memory verify". */
		readonly title: string,
		figo: string,
		argv: string[],
		cwd: string,
		onProgress: (line: string) => void = () => {},
	) {
		this.child = spawn(figo, ["--json", ...argv], { cwd, stdio: ["ignore", "pipe", "pipe"] });
		let stdout = "";
		this.child.stdout!.setEncoding("utf-8").on("data", (chunk: string) => (stdout += chunk));
		createInterface({ input: this.child.stderr! }).on("line", (line) => {
			this.log.push(line);
			if (this.log.length > LOG_LINES) this.log.shift();
			// "19:05:56 INFO [figo.icons] reading the mdi icons" -> "reading the mdi icons"
			this.progress = line.replace(/^\S+ \w+ \[[^\]]+\] /, "");
			onProgress(this.progress);
		});
		this.done = new Promise((resolve) => {
			this.child.on("error", (error) => resolve({ code: null, error: String(error) }));
			this.child.on("close", (code) => {
				let shown: Shown | undefined;
				try {
					shown = JSON.parse(stdout.trim().split("\n").at(-1) ?? "");
				} catch {}
				const error = this.log.find((line) => line.startsWith("figo: error:")) ?? this.log.join("\n");
				resolve({ code, shown, error: code === 0 ? undefined : error || `exit ${code}` });
			});
		});
	}

	/** Interrupt it as Ctrl-C would. */
	stop(): void {
		this.child.kill("SIGINT");
	}
}

/** Start `figo argv` apart from pi: its own process group, no pipes, not waited for. */
export function detach(figo: string, argv: string[], cwd: string): void {
	const child = spawn(figo, argv, { cwd, detached: true, stdio: "ignore" });
	child.unref();
}
