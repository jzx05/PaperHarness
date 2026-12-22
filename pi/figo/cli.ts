// Running figo's command line from the extension: which figo, and its
// read-only `--json` commands.

import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

/** The checkout this extension lives in (pi/figo/cli.ts → the repo root). */
export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");

/** ``FIGO_BIN`` if set (the Docker image and the Windows bundle set their own,
 * since a mounted checkout brings the host's .venv, whose scripts name the
 * host's Python); else the checkout's own environment, so the extension and
 * figo come from one commit; else ``figo`` on PATH. */
export function figoCommand(): string {
	if (process.env.FIGO_BIN) return process.env.FIGO_BIN;
	const venv =
		process.platform === "win32"
			? join(ROOT, ".venv", "Scripts", "figo.exe")
			: join(ROOT, ".venv", "bin", "figo");
	return existsSync(venv) ? venv : "figo";
}

export const runFigo = promisify(execFile);

/** Run a read-only `figo --json` command in ``cwd`` and return its `shown` object. */
export async function figoShown(argv: string[], cwd: string): Promise<any> {
	const { stdout } = await runFigo(figoCommand(), ["--json", ...argv], { cwd, encoding: "utf-8" });
	const line = String(stdout).trim().split("\n").at(-1) ?? "{}";
	return JSON.parse(line);
}
