// The figure task beside the session: figo as a child process (bridge.js),
// what it shows (step, notes), the questions it asks, and the agent phases it
// runs in the open DSH session.
//
// One task runs at a time. Its handlers answer figo's requests (`pack`,
// `session`, `ask`, `consult`) and notices (`summary`, `event`); the run rules
// on DSH's agent and tool events are installed per agent in attach().

import { randomUUID } from "node:crypto";
import { basename, dirname, isAbsolute, join, resolve } from "node:path";
import { Bridge } from "./bridge.js";
import { figoCommand } from "./cli.js";
import { describeTool, summaryNote } from "./events.js";
import { formatElapsed } from "./format.js";
import { Phase } from "./phase.js";
import { continueCommand, inPack } from "./packs.js";
import { prependPath } from "./python-path.js";
import { consult } from "./side.js";

/** DSH's own file tools a phase may use; every path passes figo's guard. */
export const READ_TOOLS = ["read", "read_image", "glob", "grep"];
export const WRITE_TOOLS = ["write", "edit", "apply_patch"];
/** Appended to a phase's prompt: the user may write while the agent works. */
const INTERJECTIONS =
  "The user can write to you while you work. When a message from the user arrives, " +
  "answer it in a sentence or two first, then go on with the task.";
/** Message sources of the plugin's own messages (DSH only requires a kind). */
const KICKOFF = "figo-phase";
const GATE = "figo-gate";

/** A user-role message as DSH's Agent.followup/steer take it. */
function userMessage(text, source) {
  return { id: randomUUID(), role: "user", content: [{ type: "text", text }], source };
}

/** A consult's answer as Markdown: a JSON array of points becomes a list. */
function bullets(text) {
  try {
    const points = JSON.parse(text);
    if (Array.isArray(points)) {
      const line = (point) =>
        typeof point === "object" && point !== null && "point" in point
          ? `- **${point.severity ?? "major"}**: ${point.point}`
          : `- ${point}`;
      return points.map(line).join("\n") || "No points.";
    }
  } catch {}
  return text;
}

/** For the model in a session whose task stopped with the plugin. */
function pausedState(root) {
  return [
    "# Figure task paused",
    `This session ran a figure task on ${root}; it stopped before the task finished.`,
    "figo is not running: its tools (preview_layout, render, submit_layout, ...) are unavailable and the pack is read-only.",
    `Do not continue the task yourself. If the user wants it continued, tell them to type: ${continueCommand(root)} ${root}`,
  ].join("\n");
}

/** Paths a DSH file tool call touches, as written in its arguments. */
function pathsOf(exec) {
  const args = exec.arguments ?? {};
  const paths = [];
  if (typeof args.file_path === "string") paths.push(args.file_path);
  if (typeof args.path === "string") paths.push(args.path);
  if (exec.name === "apply_patch" && typeof args.input === "string") {
    for (const line of args.input.split("\n")) {
      const match = /^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$/.exec(line.trim());
      if (match) paths.push((match[1] ?? match[2]).trim());
    }
  }
  return paths;
}

/** figo content blocks -> DSH content blocks (images through the attachment service). */
async function toDshBlocks(ctx, content) {
  const blocks = [];
  for (const part of content ?? []) {
    if (part.type === "text" && part.text) {
      blocks.push({ type: "text", text: part.text });
    } else if (part.type === "image" && part.data) {
      const data = Buffer.from(part.data, "base64");
      const ref = await ctx.attachments.saveImage({
        data: new Uint8Array(data),
        mediaType: part.mimeType || "image/png",
        name: part.name,
      });
      blocks.push({ type: "image", attachment: ref });
    }
  }
  return blocks;
}

export class FigureTask {
  constructor(ctx, config, notes) {
    this.ctx = ctx;
    this.figo = figoCommand(config);
    this.notes = notes;
    /** The running figo child; undefined when no task runs. */
    this.bridge = undefined;
    /** The agent phase in progress, if any. */
    this.phase = undefined;
    /** The agent the task runs beside, and its installed listeners. */
    this.agent = undefined;
    this.hooks = new Map();
    /** The pack's folder, and its name for the step. */
    this.packRoot = "";
    this.pack = "";
    /** Cost of the model calls outside the current phase. DSH reports tokens, not cost. */
    this.spent = 0;
    this.stopping = false;
    /** A resumed pack opened outside the session it ran in: show where it stands. */
    this.recap = false;
    /** What figo is doing, and the question waiting for the user. */
    this.step = "";
    this.asking = undefined;
    /** Aborts the question waiting for the user when the task stops. */
    this.askingAbort = undefined;
    /** Auto mode takes figo's recommendation instead of asking. */
    this.auto = false;
    /** A pack whose task stopped earlier; /figo-paper, /figo-edit or /figo-poster continues it. */
    this.paused = undefined;
    /** The pack of a run that ended with a crash. */
    this.failedPack = "";
    this.notifyOn = true;
    this.notifiedFailure = false;

    this.runStartedAt = 0;
    this.stopReason = undefined;
    /** The run's stages, for /figo-status: figo's plan, moved along by its stage events. */
    this.trail = { stages: [], done: [] };
    this.drawing = undefined;
    this.lastTool = "";
    this.lastToolAt = 0;
    this.lastGatePassed = false;
    this.lastGate = undefined;
    this.recentEvents = [];
    this.summarized = false;
    this.notifiedWaiting = "";
    this.notifiedDone = false;
  }

  /** Install the per-agent listeners once; a later task on the agent reuses them. */
  attach(agent) {
    if (this.hooks.has(agent.id)) return;
    const disposers = [];
    this.hooks.set(agent.id, disposers);
    const of = (a) => (a?.id === agent.id ? this : undefined);

    // figo's guard for DSH's own file tools; relative paths resolve against the
    // phase's working directory (the pack).
    disposers.push(
      agent.ctx.on("tools/pre-execute", async (exec, next) => {
        const task = of(exec.agent);
        if (!task) return next();
        const write = WRITE_TOOLS.includes(exec.name);
        if (!task.phase && write) {
          const cwd = this.ctx.workingDirectory.get(agent.session);
          for (const path of pathsOf(exec)) {
            if (inPack(resolve(cwd, path))) {
              const resume = task.paused ? ` ${continueCommand(task.paused)} ${task.paused} continues the task.` : "";
              return { kind: "deny", reason: `No figure task is running, so its pack is read-only.${resume}` };
            }
          }
          return next();
        }
        if (!task.phase || !task.bridge || !(write || READ_TOOLS.includes(exec.name))) return next();
        for (const path of pathsOf(exec)) {
          const resolved = isAbsolute(path) ? path : resolve(task.phase.request.cwd, path);
          const { reason } = await task.bridge.request("guard", { path: resolved, write });
          if (reason) return { kind: "deny", reason };
        }
        return next();
      }),
    );

    // Each edit is recorded: figo answers with what changed in its view.
    disposers.push(
      agent.ctx.on("tools/post-execute", async (exec, result, next) => {
        const decision = await next();
        const task = of(exec.agent);
        if (!task?.phase || !task.bridge || result.isError || !WRITE_TOOLS.includes(exec.name)) return decision;
        if (decision.kind !== "accept" || decision.value !== undefined) return decision;
        const paths = pathsOf(exec);
        const path = paths[0] ? task.phase.resolve(paths[0]) : task.phase.request.cwd;
        const { text } = await task.bridge.request("after_edit", { path });
        if (!text) return decision;
        return { kind: "accept", content: [...(decision.content ?? result.content ?? []), { type: "text", text }] };
      }),
    );

    // The gate decides when a phase may end: figo's before_stop; a refusal steers
    // the agent back to work in the same turn.
    disposers.push(
      agent.ctx.on("agent/turn-stopping", async ({ agent: a }) => {
        const task = of(a);
        if (!task?.phase || !task.bridge) return;
        let reason;
        try {
          ({ reason } = await task.bridge.request("before_stop", {}));
        } catch {
          return;
        }
        if (!reason) {
          task.phase.mayEnd = true;
          return;
        }
        a.steer(userMessage(reason, { kind: GATE }));
      }),
    );

    // The phase ends when the gate let the agent stop and the agent is idle.
    disposers.push(
      agent.ctx.on("agent/status", ({ agent: a, status }) => {
        const task = of(a);
        if (!task?.phase?.mayEnd || status !== "idle") return;
        task.endPhase(a);
      }),
    );

    // A failed model request is not the agent asking to stop: the phase stays open.
    disposers.push(
      agent.ctx.on("agent/error", ({ agent: a }) => {
        const task = of(a);
        if (!task?.phase) return;
        task.phase.mayEnd = false;
        task.notes.note(a, {
          title: "Model request failed",
          tone: "error",
          lines: ["The phase is still open. Send `continue` to resume it."],
        });
      }),
    );

    // Count each assistant response's tokens against the phase.
    disposers.push(
      agent.ctx.on("session/event", (session, event) => {
        if (session !== agent.session) return;
        const task = of(agent);
        if (!task?.phase || event.type !== "assistant/message" || !event.data?.usage) return;
        const usage = event.data.usage;
        task.phase.count({
          input: usage.inputTokens,
          output: usage.outputTokens,
          cacheRead: usage.cacheReadTokens,
          cacheWrite: usage.cacheWriteTokens,
        });
        task.step = `${task.phase.request.phase} phase`;
      }),
    );

    // Between phases the chat is plain DSH, told where the task stands.
    disposers.push(
      agent.ctx.systemPrompt.section({
        name: "figo-task-state",
        order: 900,
        interpolate: false,
        text: () => {
          if (this.phase) return "";
          if (this.bridge) return this.taskState();
          if (this.paused) return pausedState(this.paused);
          return "";
        },
      }),
    );
  }

  endPhase(agent) {
    const phase = this.phase;
    if (!phase || phase.finished) return;
    const current = agent.model.current();
    const model = current ? `${current.provider}/${current.model}` : undefined;
    phase.end({ model, session_file: agent.session.id });
  }

  /** For the model between phases: a task runs beside the chat, and this is where it stands. */
  taskState() {
    const lines = [
      "# Figure task in progress",
      "figo is running a figure task beside this conversation; you are not working on it now, but the user may ask about it.",
      `- Pack: ${this.packRoot || "being created"}`,
      `- Step: ${this.step || "starting"}`,
      ...(this.drawing?.render().map((line) => `  ${line}`) ?? []),
    ];
    if (this.asking) lines.push(`- Waiting for the user to answer: ${this.asking.split("\n")[0]}`);
    return lines.join("\n");
  }

  /** Where the run in this session stands, from memory (fresher than disk). */
  runningStatus() {
    const elapsed = this.runStartedAt ? Date.now() - this.runStartedAt : 0;
    const facts = [
      ["status", "running"],
      ["step", this.step || "starting"],
      ["time", formatElapsed(elapsed)],
      ["agent cost", `$${this.totalCost().toFixed(2)}`],
    ];
    if (this.lastGate !== undefined) facts.push(["gate", this.lastGate ? "passed" : "failed"]);
    if (this.asking) facts.push(["waiting", this.asking.split("\n")[0]]);
    if (this.recentEvents.length) facts.push(["recent", this.recentEvents.join(", ")]);
    facts.push(["pack", this.packRoot || "being created"]);
    if (this.packRoot) facts.push(["log", join(this.packRoot, ".figo", "figo.log")]);
    if (this.agent) facts.push(["session", this.agent.session.id]);
    return { title: `Status of ${this.pack || "the figure task"}`, facts };
  }

  totalCost() {
    return this.spent + (this.phase?.stats.total_cost_usd ?? 0);
  }

  status(text) {
    this.step = text ?? "";
  }

  /** Run figo as the task beside this session; `command` (figo-paper, figo-edit) continues it. */
  start(argv, cwd, agent, command = "figo-paper", first = "preparing the paper") {
    this.attach(agent);
    this.agent = agent;
    this.stopping = false;
    this.stopReason = undefined;
    this.packRoot = this.pack = "";
    this.spent = 0;
    this.runStartedAt = Date.now();
    this.lastGatePassed = false;
    this.lastGate = undefined;
    this.recentEvents.length = 0;
    this.lastTool = "";
    this.summarized = false;
    this.failedPack = "";
    this.notifiedWaiting = "";
    this.notifiedDone = false;
    this.notifiedFailure = false;
    this.trail = { stages: [], done: [] };
    this.step = first;
    const bridge = new Bridge(
      this.figo,
      [...argv, "--agent", "pi"],
      cwd,
      {
        pack: (params) => this.opened(params, agent),
        session: (request) => this.session(request, agent),
        ask: (question) => this.asked(question, agent),
        consult: (request) => this.consulted(request, agent),
      },
      (method, params) => this.notified(method, params, agent),
    );
    this.bridge = bridge;
    void bridge.exited.then((code) => this.exited(bridge, code, command, agent));
  }

  /** Stop the figure task: ack first, then SIGINT, then SIGKILL if it lingers. */
  stop(reason, agent) {
    const task = this.bridge;
    if (!task) return;
    this.stopping = true;
    this.stopReason = reason;
    this.step = "stopping";
    this.askingAbort?.abort();
    task.stop();
    this.phase?.end({ error: "figo exited" });
    const a = agent ?? this.agent;
    if (a && a.status === "running") {
      try {
        a.cancel({ kind: "user" });
      } catch {}
    }
  }

  /** The plugin shuts down: stop the child. */
  shutdown() {
    this.stopping = true;
    this.askingAbort?.abort();
    this.bridge?.stop();
  }

  exited(task, code, command, agent) {
    if (this.bridge === task) this.bridge = undefined;
    const midPhase = this.phase !== undefined;
    this.askingAbort?.abort();
    this.phase?.end({ error: "figo exited" });
    const { packRoot } = this;
    if (midPhase && agent && agent.status === "running") {
      try {
        agent.cancel({ kind: "user" });
      } catch {}
    }
    this.endDrawing(agent);
    if (this.stopping) {
      const title = this.stopReason === "cancelled" ? "Cancelled" : task.forced ? "Stopped (forced)" : "Stopped";
      this.notes.note(agent, {
        title,
        tone: "warning",
        lines: packRoot ? [`/${command} ${packRoot} continues from here`] : [],
      });
      this.status(undefined);
    } else if (code !== 0 && !this.summarized) {
      const tail = task.tail(3);
      const missing = code === null && tail.some((line) => /ENOENT|EACCES/.test(line));
      const cause = (tail.at(-1) ?? "no output").slice(0, 200);
      const log = join(packRoot || ".", ".figo", "figo.log");
      this.notes.note(agent, {
        title: missing ? "figo not found" : `figo failed (exit ${code})`,
        tone: "error",
        lines: missing
          ? [`Could not run \`${this.figo}\`. Install figo, or set figoBin in the plugin config or FIGO_BIN.`]
          : [cause],
        facts: missing ? undefined : [["log", log]],
      });
      this.failedPack = packRoot;
      this.step = "error";
    } else {
      this.status(undefined);
    }
  }

  /** figo's first word on a run: which pack, and where it stands. The session takes
   * the pack's name, and figo records the session id in the pack, so a later
   * `/figo-paper <pack>` can come back here. */
  opened({ pack: root, progress }, agent) {
    this.packRoot = root;
    this.pack = basename(root);
    this.paused = undefined;
    try {
      const titles = this.ctx.get?.("sessionTitle");
      titles?.rename?.(agent.session, `figo · ${this.pack}`);
    } catch {}
    this.status(progress?.status);
    if (this.recap) this.notes.note(agent, progressNote(progress));
    return { session_file: agent.session.id };
  }

  /** Run one agent phase in the open session: its tools, prompt, and first message. */
  async session(request, agent) {
    this.attach(agent);
    const phase = (this.phase = new Phase(request));
    const disposers = [];
    let restorePath = () => {};
    let previousCwd;
    try {
      // restrict() only names inherited tools; figo's own tools are registered
      // on the agent scope and stay visible without being listed.
      let inherited = [];
      try {
        inherited = this.ctx.tools.getAll().map((tool) => tool.name);
      } catch {}
      const inheritedSet = new Set(inherited);
      for (const tool of request.tools) {
        disposers.push(agent.ctx.tools.register(this.makeTool(tool)));
      }
      // The phase gets its own tools and DSH's file tools; web phases also get
      // the session's MCP search tools. DSH's shell tool is `pwsh` on Windows
      // and `bash` elsewhere; restrict() ignores names the session lacks.
      const candidates = [...READ_TOOLS, ...WRITE_TOOLS, ...(request.allow_bash ? ["bash", "pwsh"] : [])];
      if (request.allow_web) {
        candidates.push(...inherited.filter((name) => name.startsWith("mcp__") || name.startsWith("web_")));
      }
      const allow = candidates.filter((name) => inheritedSet.has(name));
      if (allow.length) disposers.push(agent.ctx.tools.restrict({ allow }));
      disposers.push(
        agent.ctx.systemPrompt.section({
          name: "figo-phase",
          order: 1000,
          interpolate: false,
          complete: true,
          text: `${request.system_prompt}\n\n${INTERJECTIONS}`,
        }),
      );
      // Relative paths of the agent's file tools mean the pack while the phase runs.
      previousCwd = this.ctx.workingDirectory.get(agent.session);
      try {
        await this.ctx.workingDirectory.set(agent, request.cwd);
      } catch {}
      restorePath = prependPath(request.python_bin);
      this.step = `${request.phase} phase`;
      agent.followup(userMessage(request.user_message, { kind: KICKOFF, phase: request.phase }));
      return await phase.ended;
    } finally {
      restorePath();
      this.spent += phase.stats.total_cost_usd;
      if (this.phase === phase) this.phase = undefined;
      if (previousCwd && previousCwd !== request.cwd) {
        try {
          await this.ctx.workingDirectory.set(agent, previousCwd);
        } catch {}
      }
      for (const dispose of disposers) {
        try {
          dispose();
        } catch {}
      }
    }
  }

  /** One of figo's tools, answered through the bridge. */
  makeTool(spec) {
    return {
      name: spec.name,
      description: spec.description,
      parameters: spec.input_schema,
      output: {
        schema: {},
        render: (_args, value) => value?.blocks ?? [],
      },
      execute: async (args) => {
        if (!this.bridge) throw new Error("no figure task is running");
        const result = await this.bridge.request("call_tool", { name: spec.name, arguments: args ?? {} });
        if (result.is_error) {
          const text = (result.content ?? [])
            .filter((part) => part.type === "text")
            .map((part) => part.text)
            .join("\n");
          throw new Error(text || `${spec.name} failed`);
        }
        return { blocks: await toDshBlocks(this.ctx, result.content) };
      },
    };
  }

  notified(method, params, agent) {
    if (method === "summary") {
      this.summarized = true;
      if (params.error) this.failedPack = this.packRoot;
      const elapsed = this.runStartedAt ? (Date.now() - this.runStartedAt) / 1000 : 0;
      this.notes.note(
        agent,
        summaryNote({
          ...params,
          elapsed_s: params.elapsed_s ?? elapsed,
          cost_usd: params.cost_usd ?? this.totalCost(),
        }),
      );
    } else if (method === "event") {
      const data = params.data && typeof params.data === "object" ? params.data : {};
      this.shown(params.type, { ...data, revision: params.revision }, agent);
    }
  }

  remember(text) {
    const one = text.replace(/\s+/g, " ").trim();
    if (!one) return;
    this.recentEvents.push(one);
    if (this.recentEvents.length > 3) this.recentEvents.shift();
  }

  showTool(text) {
    const now = Date.now();
    if (text === this.lastTool && now - this.lastToolAt < 400) return;
    this.lastTool = text;
    this.lastToolAt = now;
    this.status(text);
  }

  /** The pipeline's events worth a note; tool calls show themselves. */
  shown(type, data, agent) {
    const packRoot = this.packRoot;
    if (type === "plan") {
      this.trail = { stages: data.stages ?? [], done: data.done ?? [] };
    } else if (type === "stage") {
      if (!data.done) {
        this.status(data.stage);
        this.remember(`stage ${data.stage}`);
      }
      if (this.trail.stages.includes(data.stage)) {
        this.trail.done = this.trail.done.filter((stage) => stage !== data.stage);
        if (data.done) this.trail.done.push(data.stage);
      }
    } else if (type === "tool") {
      const action = describeTool(data);
      this.showTool(action);
      this.remember(action);
    } else if (type === "revision") {
      const text = `revision ${data.revision ?? "?"} ${data.passed ? "passed" : "failed"}`;
      this.status(text);
      this.remember(text);
    } else if (type === "gate") {
      const passed = Boolean(data.passed);
      const text = passed ? "gate passed" : `gate ${data.counts?.error ?? 0} errors`;
      this.status(text);
      this.remember(text);
      if (passed && !this.lastGatePassed) this.notes.note(agent, { title: "Gate passed", tone: "success" });
      this.lastGatePassed = passed;
      this.lastGate = passed;
    } else if (type === "reference") {
      this.status("reference chosen");
      this.remember("reference chosen");
      if (data.image) this.notes.note(agent, { title: "Reference chosen", facts: [["image", data.image]] });
    } else if (type === "drawing") {
      this.drawing = new Drawing(data.total, data.models, data.what);
      this.remember(`drawing ${data.total} ${data.what}`);
      this.status(this.drawing.progress);
    } else if (type === "candidate" && this.drawing) {
      this.drawing.update(data);
      this.status(this.drawing.progress);
    } else if (type === "candidates") this.endDrawing(agent);
    else if (type === "blueprint") {
      this.remember(`blueprint ${data.chosen}`);
      this.notes.note(agent, {
        title: `Blueprint: ${data.chosen}`,
        facts: data.image ? [["image", join(packRoot, data.image)]] : undefined,
      });
    } else if (type === "session") {
      const gate = data.gate_passed === null ? "none" : data.gate_passed ? "passed" : "failed";
      this.remember(`${data.phase} session ended`);
      this.notes.note(agent, {
        title: `${data.phase} session ended`,
        tone: data.gate_passed === false ? "warning" : "info",
        facts: [
          ["gate", gate],
          ["agent", data.agent ?? "did not finish"],
        ],
      });
    } else if (type === "result") {
      const exports = data.exports ?? [];
      const pngs = exports.filter((name) => name.endsWith(".png"));
      this.remember(`figure ${data.status}`);
      this.notes.note(agent, {
        title: `Figure ${String(data.status).replace(/_/g, " ")}`,
        tone: data.status === "passed" ? "success" : "warning",
        facts: exports.map((name) => ["file", join(packRoot, name)]),
        images: pngs.map((name) => join(packRoot, name)),
      });
    }
  }

  endDrawing(agent) {
    if (!this.drawing) return;
    this.notes.note(agent, { title: "Candidates", lines: this.drawing.render().slice(1) });
    this.drawing = undefined;
  }

  /** figo's question: auto mode takes its recommendation; otherwise the user answers. */
  async asked(question, agent) {
    if (this.auto) {
      const answer = question.options[question.recommended] ?? question.options[0];
      this.notes.note(agent, {
        title: `↳ auto: ${answer} (${question.question.split("\n")[0]})`,
        tone: "quiet",
      });
      return { option: question.recommended, default: true };
    }
    this.asking = question.question;
    this.notifiedWaiting = question.id;
    const takeText = question.reply === "any" || question.reply === "options_or_text" || question.reply === "text";
    // DSH forwards the question to the browser as lossless JSON: omit absent
    // fields rather than passing undefined, which the gateway rejects.
    const detail = [question.why, ...(question.images ?? []).map((path) => `Image: ${path}`)]
      .filter(Boolean)
      .join("\n\n");
    const item = { id: question.id, question: question.question };
    if (detail) item.detail = detail;
    if (question.reply !== "text") {
      item.options = question.options.map((option, index) => {
        const choice = { label: option };
        if (index === question.recommended) choice.description = "Recommended";
        return choice;
      });
    }
    const abort = new AbortController();
    this.askingAbort = abort;
    try {
      const answer = await this.ctx.userQuestions.ask({ questions: [item], agent, signal: abort.signal });
      const reply = answer.answers?.find((a) => a.id === question.id) ?? answer.answers?.[0];
      if (reply?.custom?.trim() && (takeText || reply.selected?.length === 0)) return { text: reply.custom.trim() };
      const label = reply?.selected?.[0];
      if (label !== undefined) {
        const index = question.options.indexOf(label);
        if (index >= 0) return { option: index };
        return { text: label };
      }
      if (takeText) return { text: "" };
      return { option: question.recommended };
    } catch (error) {
      // A dismissed question (pi's Escape) stops the whole run; a provider
      // failure is reported back to figo, which decides what to do.
      const code = error && typeof error === "object" ? error.code : undefined;
      if (code === "PROVIDER_ERROR" || code === "NO_PROVIDER") throw error;
      if (!this.stopping) this.stop("cancelled", agent);
      throw error;
    } finally {
      this.asking = undefined;
      if (this.askingAbort === abort) this.askingAbort = undefined;
    }
  }

  /** figo asks the session's model about some images; the answer goes back to figo and into a note. */
  async consulted({ prompt, files, title }, agent) {
    const before = this.step;
    this.status(title ?? "visual check");
    try {
      const reply = await consult(this.ctx, agent, prompt, files);
      this.notes.note(agent, {
        title: title ?? "Visual check",
        facts: [["model", reply.model]],
        markdown: bullets(reply.text),
      });
      return reply.text;
    } finally {
      this.status(before || undefined);
    }
  }
}

/** The candidates being drawn, until the user is asked to pick one. */
class Drawing {
  constructor(total, models, what) {
    this.total = total;
    this.models = models ?? [];
    this.what = what ?? "candidates";
    this.done = new Map();
  }

  update(data) {
    const key = data.model ?? data.index ?? this.done.size;
    this.done.set(key, data);
  }

  render() {
    const lines = [`${this.what}: ${this.done.size}/${this.total}`];
    for (const [key, data] of this.done) {
      const status = data.error ? "failed" : data.done ? "done" : "drawing";
      lines.push(`  ${data.model ?? key}: ${status}`);
    }
    return lines;
  }

  get progress() {
    return `drawing ${this.done.size}/${this.total} ${this.what}`;
  }
}

/** Where a resumed pack stands (figo.figure.pipeline.progress). */
function progressNote(progress) {
  const facts = [];
  if (progress?.status) facts.push(["status", String(progress.status).replace(/_/g, " ")]);
  if (progress?.next) facts.push(["next", progress.next]);
  for (const [label, value] of [
    ["brief", progress?.brief],
    ["blueprint", progress?.blueprint],
    ["render", progress?.render],
  ]) {
    if (value) facts.push([label, value]);
  }
  return { title: "Resumed pack", facts };
}
