// What the plugin reads of a pack on disk (pack.json, or an edit pack's
// edit.json).

import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";

/** Where a pack keeps its metadata: figure and poster packs in pack.json, an edit pack in edit.json. */
const META_FILES = ["pack.json", "edit.json"];

function meta(path) {
  for (const name of META_FILES) {
    try {
      return JSON.parse(readFileSync(join(path, name), "utf-8"));
    } catch {}
  }
  return undefined;
}

/** The DSH session a pack last ran in, as figo recorded it in pack.json. */
export function piSession(root) {
  return meta(root)?.pi_session;
}

/** Which task a pack belongs to: ``poster`` and ``edit`` say so, a figure pack names none. */
export function packKind(path) {
  const data = meta(path);
  if (!data) return undefined;
  if (data.task === "edit") return "edit";
  return data.kind === "poster" ? "poster" : "figure";
}

/** The command that goes on with a pack: /figo-paper, /figo-poster, or /figo-edit. */
export function continueCommand(root) {
  const kind = packKind(root);
  return kind === "edit" ? "/figo-edit" : kind === "poster" ? "/figo-poster" : "/figo-paper";
}

/** Where a pack stands, for the pickers: delivered, in progress, or set aside. */
export function packState(path) {
  const data = meta(path);
  if (!data) return undefined;
  if (data.archived) return "archived";
  return data.result || data.fill?.passed ? "passed" : "incomplete";
}

/** Whether ``path`` lies inside a pack: a folder above it holds ``pack.json`` or ``edit.json``. */
export function inPack(path) {
  for (let dir = dirname(path); dir !== dirname(dir); dir = dirname(dir)) {
    if (META_FILES.some((name) => existsSync(join(dir, name)))) return true;
  }
  return false;
}
