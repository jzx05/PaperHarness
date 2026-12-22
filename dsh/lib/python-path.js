// figo's Python first on the agent's PATH while a phase runs.
//
// The agent's bash finds `python` on the user's PATH (a miniconda, a system
// Python) and lacks figo's libraries. figo itself started before the phase and
// is not affected.

import { delimiter } from "node:path";

/** The environment key that holds the search path (`Path` on Windows). */
function pathKey(env) {
  return Object.keys(env).find((key) => key.toLowerCase() === "path") ?? "PATH";
}

/** Put ``folder`` first on ``env``'s search path; returns the function that undoes it. */
export function prependPath(folder, env = process.env) {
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
