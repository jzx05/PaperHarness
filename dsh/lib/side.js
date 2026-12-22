// Model calls beside the agent: /figo-ask (a side question about the task) and
// consult (figo's questions about images: the edit's check, the poster's
// review). Neither enters the agent's context; each answer is shown as a note.

import { readFileSync } from "node:fs";
import { extname } from "node:path";

/** Messages of the session a side answer may draw on, the latest ones. */
const RECENT = 16;
const ASK_SYSTEM = [
  "You answer the user's side question about a figure task that another agent is working on right now.",
  "You cannot act or change anything. Answer from the material below, briefly, in the user's language.",
  "If the user wants something changed, tell them to write it in the chat, where the working agent reads it.",
].join(" ");
const IMAGES = { ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp" };

/** `provider/id`, or a bare id in the selected provider. */
export function parseModel(spec) {
  const split = spec.indexOf("/");
  return split < 0 ? { id: spec } : { provider: spec.slice(0, split), id: spec.slice(split + 1) };
}

/** One request to a model through DSH's LLM service. Returns the text and the model that answered. */
async function complete(ctx, agent, content, options = {}) {
  const current = agent.model.current();
  if (!current) throw new Error("no model is selected");
  const wanted = options.model?.trim();
  const parsed = wanted ? parseModel(wanted) : undefined;
  const provider = parsed?.provider ?? current.provider;
  const model = parsed?.id ?? current.model;
  const stream = ctx.llm.stream({
    provider,
    model,
    system: options.system,
    messages: [{ role: "user", content }],
  });
  let text = "";
  for await (const chunk of stream) {
    if (chunk.type === "text-delta") text += chunk.text ?? "";
    else if (chunk.type === "block-end" && chunk.block?.type === "text" && !text) text = chunk.block.text ?? "";
    else if (chunk.type === "finish") {
      const reason = chunk.reason;
      if (reason?.kind === "error") throw new Error(reason.failure?.message ?? "model request failed");
      if (reason?.kind === "aborted") throw new Error("model request aborted");
    }
  }
  return {
    text: text.trim(),
    cost: 0,
    model: `${provider}/${model}`,
    fallback: Boolean(wanted && parsed && (parsed.provider ? parsed.provider : current.provider) !== current.provider),
  };
}

/** A consult: figo's prompt, then each file under its name (pictures as images). */
export async function consult(ctx, agent, prompt, files) {
  const content = [{ type: "text", text: prompt }];
  for (const file of files) {
    const mime = IMAGES[extname(file.name).toLowerCase()];
    if (mime) {
      const data = Buffer.from(file.data, "base64");
      const ref = await ctx.attachments.saveImage({ data: new Uint8Array(data), mediaType: mime, name: file.name });
      content.push({ type: "text", text: `${file.name}:` }, { type: "image", attachment: ref });
    } else {
      content.push({
        type: "text",
        text: `${file.name}:\n\n${Buffer.from(file.data, "base64").toString("utf-8")}`,
      });
    }
  }
  return complete(ctx, agent, content);
}

/** /figo-ask: a quick model answers from the task state, the brief, and the latest messages. */
export function answer(ctx, agent, question, state, brief) {
  const material = [state, `# The brief\n${read(brief) || "(not written yet)"}`, `# The session's latest messages\n${recent(agent)}`];
  return complete(ctx, agent, [{ type: "text", text: question }], {
    system: [ASK_SYSTEM, ...material].join("\n\n"),
    model: process.env.FIGO_SIDE_MODEL?.trim() || undefined,
  });
}

function read(path) {
  try {
    return path ? readFileSync(path, "utf-8").trim() : "";
  } catch {
    return "";
  }
}

/** The latest messages as short lines: what was said, which tools ran, what they returned. */
function recent(agent) {
  const clip = (text, limit) => (text.length > limit ? `${text.slice(0, limit)}…` : text);
  let messages = [];
  try {
    messages = agent.session.deriveMessages?.() ?? [];
  } catch {}
  const lines = messages
    .slice(-RECENT)
    .map((message) => {
      const parts =
        typeof message.content === "string" ? [{ type: "text", text: message.content }] : (message.content ?? []);
      const said = parts
        .map((part) =>
          part.type === "text" ? part.text : part.type === "tool-call" ? `[calls ${part.name ?? part.toolName ?? "tool"}]` : "",
        )
        .join(" ");
      const who = message.role === "tool" ? "tool returned" : message.role;
      return `${who}: ${clip(said.replace(/\s+/g, " ").trim(), 300)}`;
    });
  return lines.join("\n") || "(none)";
}
