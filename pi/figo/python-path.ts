// figo's Python first on the agent's PATH while a phase runs.
//
// The agent's bash finds `python` on pi's PATH, which is the user's (a
// miniconda, a system Python) and lacks figo's libraries: a script reading a
// saved page or a figure then fails on its imports. pi's bash tool reads
// `process.env` again for every command (getShellEnv), so putting the folder
// of the Python running figo first on PATH for the phase, and taking it off
// when the phase ends, gives the agent figo's environment without replacing
// pi's bash tool or the user's shell settings. figo itself started before the
// phase and is not affected.

import { delimiter } from "node:path";

/** The environment key that holds the search path (`Path` on Windows). */
function pathKey(env: NodeJS.ProcessEnv): string {
	return Object.keys(env).find((key) => key.toLowerCase() === "path") ?? "PATH";
}

/** Put ``folder`` first on ``env``'s search path; returns the function that
 * undoes it. The undo takes the folder out again only if it is still first,
 * so a PATH someone else changed meanwhile is left alone. */
export function prependPath(folder: string | undefined, env: NodeJS.ProcessEnv = process.env): () => void {
	if (!folder) return () => {};
	const key = pathKey(env);
	const before = env[key];
	const entries = (before ?? "").split(delimiter).filter(Boolean);
	if (entries[0] === folder) return () => {};
	const changed = [folder, ...entries].join(delimiter);
	env[key] = changed;
	return () => {
		if (env[key] !== changed) return;
		if (before === undefined) delete env[key];
		else env[key] = before;
	};
}
