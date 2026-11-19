// The figo child process and the line-delimited JSON-RPC spoken with it.
//
// The protocol is defined in figo/planner/pi.py: one JSON object per line on
// the child's stdin and stdout, requests and notifications in both
// directions. stderr carries figo's log; the last lines are kept to explain a
// run that fails.

import { type ChildProcess, spawn } from "node:child_process";
import { createInterface } from "node:readline";

export type Handler = (params: any) => unknown | Promise<unknown>;

/** Lines of figo's log kept for an error report. */
const LOG_LINES = 40;

export class Bridge {
	private readonly child: ChildProcess;
	private nextId = 1;
	private readonly pending = new Map<number, { resolve: (v: any) => void; reject: (e: Error) => void }>();
	private readonly log: string[] = [];
	/** Resolves with the exit code once the child is gone (null when killed or never started). */
	readonly exited: Promise<number | null>;

	constructor(
		command: string,
		args: string[],
		cwd: string,
		private readonly handlers: Record<string, Handler>,
		private readonly notified: (method: string, params: any) => void,
	) {
		this.child = spawn(command, args, { cwd, stdio: ["pipe", "pipe", "pipe"] });
		createInterface({ input: this.child.stdout! }).on("line", (line) => void this.receive(line));
		createInterface({ input: this.child.stderr! }).on("line", (line) => {
			this.log.push(line);
			if (this.log.length > LOG_LINES) this.log.shift();
		});
		this.exited = new Promise((resolve) => {
			const done = (code: number | null) => {
				for (const waiting of this.pending.values()) waiting.reject(new Error("figo exited"));
				this.pending.clear();
				resolve(code);
			};
			this.child.on("exit", done);
			this.child.on("error", (error) => {
				this.log.push(String(error));
				done(null);
			});
		});
	}

	request<T = any>(method: string, params: unknown): Promise<T> {
		const id = this.nextId++;
		return new Promise<T>((resolve, reject) => {
			this.pending.set(id, { resolve, reject });
			this.send({ id, method, params });
		});
	}

	/** The end of figo's log. */
	tail(lines = 12): string[] {
		return this.log.slice(-lines);
	}

	/** Interrupt the run the way Ctrl-C would: the pack keeps what it reached. */
	stop(): void {
		this.child.kill("SIGINT");
	}

	private send(message: unknown): void {
		this.child.stdin?.write(`${JSON.stringify(message)}\n`);
	}

	private async receive(line: string): Promise<void> {
		if (!line.trim()) return;
		const message = JSON.parse(line);
		if (message.method === undefined) {
			const waiting = this.pending.get(message.id);
			this.pending.delete(message.id);
			if (message.error !== undefined) waiting?.reject(new Error(message.error));
			else waiting?.resolve(message.result);
			return;
		}
		if (message.id === undefined) {
			this.notified(message.method, message.params);
			return;
		}
		try {
			const handler = this.handlers[message.method];
			if (!handler) throw new Error(`unknown request ${message.method}`);
			this.send({ id: message.id, result: await handler(message.params) });
		} catch (error) {
			this.send({ id: message.id, error: error instanceof Error ? error.message : String(error) });
		}
	}
}
