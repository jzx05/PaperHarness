// figo's command catalog (figo/cli/catalog.py): what /figo-<group> offers.
//
// Python owns it: `figo commands` lists each group with its actions, their
// arguments, where a picker finds their choices, and whether an action may
// run at once or asks first. The plugin only renders it, so a new action
// needs no change here.

import { execFile, execFileSync } from "node:child_process";

/** How long a choice list stays fresh: long enough for Tab after Tab, short enough to see a new pack. */
const CHOICES_TTL_MS = 15_000;

export class Catalog {
  /** Read the catalog once, when the plugin loads; empty if figo cannot run. */
  constructor(figo, cwd) {
    this.figo = figo;
    this.cwd = cwd;
    this.cache = new Map();
    try {
      this.groups = JSON.parse(execFileSync(figo, ["commands"], { cwd, encoding: "utf-8", timeout: 60_000 }));
    } catch {
      this.groups = [];
    }
  }

  /** The action `/figo-<group> <name>` names, or undefined. */
  action(group, name) {
    return this.groups.find((g) => g.name === group)?.actions.find((a) => a.name === name);
  }

  /** Every action as the chat model addresses it: "group action" or "group". */
  all() {
    return this.groups.flatMap((g) =>
      g.actions.map((action) => ({ address: action.name ? `${g.name} ${action.name}` : g.name, action })),
    );
  }

  /** The values a picker offers for `source`, from `figo choices`; `pack` for those that depend on it;
   * `fresh` skips the cache (what runs now, not a few seconds ago). */
  choices(source, pack, fresh = false) {
    const key = `${source}\u0000${pack ?? ""}`;
    const cached = this.cache.get(key);
    if (!fresh && cached && Date.now() - cached.at < CHOICES_TTL_MS) return cached.choices;
    const args = ["choices", source, ...(pack ? ["--pack", pack] : [])];
    const choices = new Promise((resolve) =>
      execFile(this.figo, args, { cwd: this.cwd, encoding: "utf-8" }, (error, stdout) => {
        try {
          resolve(error ? [] : JSON.parse(stdout));
        } catch {
          resolve([]);
        }
      }),
    );
    this.cache.set(key, { at: Date.now(), choices });
    return choices;
  }
}
