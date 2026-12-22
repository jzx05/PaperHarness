// What the user reads of a figure task: notes (a run's summary, a gate verdict,
// a blueprint, a side answer). In pi these are transcript entries the model
// never sees; here a note is either the text a command returns, or a pair of
// log-only `command/run` + `command/done` events appended to the session so
// the chat shows it as a command card without touching model history.

import { randomUUID } from "node:crypto";

/** A note as plain text (DSH command cards show text, not Markdown): its
 * title, facts, lines, body, then picture paths. */
export function formatNote(note) {
  const parts = [];
  if (note.title) parts.push(note.title);
  if (note.facts?.length) parts.push(note.facts.map(([label, value]) => `${label}: ${value}`).join("\n"));
  for (const line of note.lines ?? []) parts.push(line);
  if (note.markdown) parts.push(note.markdown);
  for (const path of note.images ?? []) parts.push(`image: ${path}`);
  return parts.join("\n\n");
}

export class Notes {
  constructor(ctx) {
    this.ctx = ctx;
    /** Buffers of the command handlers running right now, keyed by agent id. */
    this.buffers = new Map();
  }

  /** Collect notes for `agent` into the command's returned text until `end`. */
  begin(agent) {
    const buffer = [];
    this.buffers.set(agent.id, buffer);
    return {
      text: () => buffer.join("\n\n"),
      end: () => {
        if (this.buffers.get(agent.id) === buffer) this.buffers.delete(agent.id);
      },
    };
  }

  /** Show a note to the user. */
  note(agent, note) {
    const text = formatNote(note);
    if (!text) return;
    const buffer = this.buffers.get(agent.id);
    if (buffer) {
      buffer.push(text);
      return;
    }
    this.append(agent, note.title ?? "figo", text);
  }

  /** Append a log-only command pair to the session; the chat renders it as a card. */
  append(agent, name, text) {
    try {
      const commandId = `cmd-figo-${randomUUID().slice(0, 8)}`;
      agent.session.append("command/run", { commandId, name, source: { kind: "user" } });
      agent.session.append("command/done", { commandId, kind: "success", text });
    } catch (error) {
      this.ctx.logger?.info?.(text);
    }
  }
}
