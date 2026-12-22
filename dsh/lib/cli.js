// Running figo's command line from the plugin: which figo, and its read-only
// `--json` commands.

import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

/** The checkout this plugin lives in (dsh/lib/cli.js -> the repo root). */
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");

/** ``config.figoBin``, else ``FIGO_BIN``, else the checkout's own `.venv`
 * (so a clone needs no configuration), else ``figo`` on PATH. */
export function figoCommand(config = {}) {
  const configured = config.figoBin?.trim() || process.env.FIGO_BIN?.trim();
  if (configured) return configured;
  const venv = process.platform === "win32" ? join(ROOT, ".venv", "Scripts", "figo.exe") : join(ROOT, ".venv", "bin", "figo");
  return existsSync(venv) ? venv : "figo";
}

/** How to run ``command`` with ``args``: on Windows a ``.cmd``/``.bat``
 * launcher cannot be spawned directly by Node, so it goes through cmd.exe.
 * Plain ``.exe`` files and commands on PATH need no wrapper. */
export function spawnCommand(command, args, platform = process.platform) {
  if (platform !== "win32" || !/\.(cmd|bat)$/i.test(command)) return [command, args];
  const quote = (part) => (/[\s"&|<>^()]/.test(part) ? `"${part.replace(/"/g, '\\"')}"` : part);
  const line = [command, ...args].map(quote).join(" ");
  return [process.env.ComSpec || "cmd.exe", ["/d", "/s", "/c", line]];
}

export const runFigo = promisify(execFile);

/** Run a read-only `figo --json` command in ``cwd`` and return its `shown` object. */
export async function figoShown(figo, argv, cwd) {
  const [command, args] = spawnCommand(figo, ["--json", ...argv]);
  const { stdout } = await runFigo(command, args, { cwd, encoding: "utf-8" });
  const line = String(stdout).trim().split("\n").at(-1) ?? "{}";
  return JSON.parse(line);
}
