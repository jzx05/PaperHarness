// One figo command run in front of the chat or behind it.
//
// The command runs as `figo --json ...`: stdout holds one JSON object (what
// figo/cli/output.py `show` writes), stderr figo's log, whose last line is the
// job's progress.

import { spawn } from "node:child_process";
import { createInterface } from "node:readline";

/** Lines of the log kept to explain a failure. */
const LOG_LINES = 12;

export class Job {
  constructor(title, figo, argv, cwd, onProgress = () => {}) {
    this.title = title;
    this.log = [];
    /** The latest log line, without its time and level: what the command is doing. */
    this.progress = "";
    this.child = spawn(figo, ["--json", ...argv], { cwd, stdio: ["ignore", "pipe", "pipe"] });
    let stdout = "";
    this.child.stdout.setEncoding("utf-8").on("data", (chunk) => (stdout += chunk));
    createInterface({ input: this.child.stderr }).on("line", (line) => {
      this.log.push(line);
      if (this.log.length > LOG_LINES) this.log.shift();
      this.progress = line.replace(/^\S+ \w+ \[[^\]]+\] /, "");
      onProgress(this.progress);
    });
    this.done = new Promise((resolve) => {
      this.child.on("error", (error) => resolve({ code: null, error: String(error) }));
      this.child.on("close", (code) => {
        let shown;
        try {
          shown = JSON.parse(stdout.trim().split("\n").at(-1) ?? "");
        } catch {}
        const error = this.log.find((line) => line.startsWith("figo: error:")) ?? this.log.join("\n");
        resolve({ code, shown, error: code === 0 ? undefined : error || `exit ${code}` });
      });
    });
  }

  /** Interrupt it as Ctrl-C would. */
  stop() {
    this.child.kill("SIGINT");
  }
}
