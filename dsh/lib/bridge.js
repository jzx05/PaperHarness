// The figo child process and the line-delimited JSON-RPC spoken with it.
//
// The protocol is defined in figo/planner/pi.py: one JSON object per line on
// the child's stdin and stdout, requests and notifications in both
// directions. stderr carries figo's log; the last lines are kept to explain a
// run that fails.

import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { spawnCommand } from "./cli.js";

/** Lines of figo's log kept for an error report. */
const LOG_LINES = 40;

export class Bridge {
  constructor(command, args, cwd, handlers, notified) {
    this.handlers = handlers;
    this.notified = notified;
    this.nextId = 1;
    this.pending = new Map();
    this.log = [];
    this.forceTimer = undefined;
    this.forcedKill = false;
    const [file, argv] = spawnCommand(command, args);
    this.child = spawn(file, argv, { cwd, stdio: ["pipe", "pipe", "pipe"] });
    createInterface({ input: this.child.stdout }).on("line", (line) => void this.receive(line));
    createInterface({ input: this.child.stderr }).on("line", (line) => {
      this.log.push(line);
      if (this.log.length > LOG_LINES) this.log.shift();
    });
    this.exited = new Promise((resolve) => {
      const done = (code) => {
        if (this.forceTimer !== undefined) {
          clearTimeout(this.forceTimer);
          this.forceTimer = undefined;
        }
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

  request(method, params) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.send({ id, method, params });
    });
  }

  /** The end of figo's log. */
  tail(lines = 12) {
    return this.log.slice(-lines);
  }

  /** Whether the child had to be SIGKILLed after it ignored SIGINT. */
  get forced() {
    return this.forcedKill;
  }

  /** Interrupt the run the way Ctrl-C would; SIGKILL it if it does not go. */
  stop(forceAfterMs = 5000) {
    this.child.kill("SIGINT");
    if (this.forceTimer !== undefined) clearTimeout(this.forceTimer);
    this.forceTimer = setTimeout(() => {
      if (this.child.exitCode === null) {
        this.forcedKill = true;
        this.child.kill("SIGKILL");
      }
    }, forceAfterMs);
  }

  send(message) {
    this.child.stdin?.write(`${JSON.stringify(message)}\n`);
  }

  async receive(line) {
    if (!line.trim()) return;
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      return;
    }
    if (message.method === undefined) {
      const waiting = this.pending.get(message.id);
      this.pending.delete(message.id);
      if (message.error !== undefined) waiting?.reject(new Error(message.error));
      else waiting?.resolve(message.result);
      return;
    }
    if (message.id === undefined) {
      try {
        this.notified(message.method, message.params);
      } catch {}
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
