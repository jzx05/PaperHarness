// One agent phase (the spec, a reconstruction, a poster phase) inside the
// open DSH session.
//
// figo's `session` request starts a phase and is answered when it ends: the
// agent has settled, and the gate (figo's before_stop) let it stop. While a
// phase runs, the plugin gives the model only this phase's prompt and tools
// (task.js).

import { isAbsolute, resolve } from "node:path";

export class Phase {
  constructor(request) {
    this.request = request;
    /** Messages older than this belong to earlier phases. */
    this.started = Date.now();
    this.stats = { turns_used: 0, total_cost_usd: 0, usage: {} };
    /** Set when the gate let the agent stop; the phase ends once the agent is idle. */
    this.mayEnd = false;
    this.finished = false;
    this.ended = new Promise((finish) => {
      this.finish = finish;
    });
  }

  /** An absolute path for a file tool's `path`; a missing one means the pack. */
  resolve(path) {
    if (!path) return this.request.cwd;
    return isAbsolute(path) ? path : resolve(this.request.cwd, path);
  }

  /** Count one assistant response. DSH reports tokens, not a cost. */
  count(usage) {
    this.stats.turns_used += 1;
    this.stats.total_cost_usd += usage.cost?.total ?? 0;
    for (const key of ["input", "output", "cacheRead", "cacheWrite"]) {
      this.stats.usage[key] = (this.stats.usage[key] ?? 0) + (usage[key] ?? 0);
    }
  }

  end(extra = {}) {
    if (this.finished) return;
    this.finished = true;
    this.finish({ ...this.stats, ...extra });
  }
}
