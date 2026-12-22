// Offline tests of the plugin against a fake DSH host and a fake figo.

import assert from "node:assert/strict";
import { chmodSync, existsSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { figoCommand, spawnCommand } from "../lib/cli.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const FAKE_FIGO = join(HERE, "fake-figo.js");
chmodSync(FAKE_FIGO, 0o755);

/** DSH forwards user questions as lossless JSON: no undefined values. */
function assertLossless(value, path = "request") {
  if (value === undefined) assert.fail(`${path} is undefined`);
  if (typeof value === "function" || typeof value === "symbol" || typeof value === "bigint") {
    assert.fail(`${path} is not JSON data`);
  }
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertLossless(item, `${path}[${index}]`));
  } else if (value && typeof value === "object") {
    for (const [key, item] of Object.entries(value)) {
      if (key === "agent" || key === "signal") continue;
      assertLossless(item, `${path}.${key}`);
    }
  }
}

const BUILTIN_TOOLS = ["read", "read_image", "glob", "grep", "write", "edit", "apply_patch", "bash", "web_search", "web_fetch"];

function makeTools() {
  const map = new Map();
  let restricted;
  return {
    register(definition) {
      map.set(definition.name, definition);
      return () => map.delete(definition.name);
    },
    restrict(filter) {
      restricted = filter;
      return () => {
        restricted = undefined;
      };
    },
    getAll() {
      return [...BUILTIN_TOOLS.map((name) => ({ name })), ...map.values()];
    },
    get map() {
      return map;
    },
    get restricted() {
      return restricted;
    },
  };
}

function makeHost() {
  const listeners = new Map();
  const commands = new Map();
  const rootTools = makeTools();
  const agentTools = makeTools();
  const sections = [];
  const sessionLog = [];
  const savedImages = [];
  const questions = [];
  const followups = [];
  const steers = [];
  const cancelled = [];
  const answers = [];
  let cwd = "/tmp";

  const ctx = {
    logger: { info() {}, warn() {}, error() {} },
    effect(fn) {
      fn();
      return () => {};
    },
    on(event, fn) {
      const list = listeners.get(event) ?? [];
      list.push(fn);
      listeners.set(event, list);
      return () => {
        const index = list.indexOf(fn);
        if (index >= 0) list.splice(index, 1);
      };
    },
    commands: {
      register(definition) {
        commands.set(definition.name, definition);
        return () => commands.delete(definition.name);
      },
    },
    tools: rootTools,
    userQuestions: {
      async ask(request) {
        const item = request.questions[0];
        assertLossless(item, "question");
        if (request.signal !== undefined) assert.ok(request.signal instanceof AbortSignal);
        questions.push(item);
        const next = answers.shift();
        if (next === "pending") {
          await new Promise((_, reject) => {
            request.signal?.addEventListener("abort", () =>
              reject(Object.assign(new Error("aborted"), { code: "ASK_ABORTED" })),
            );
          });
        }
        const answer = typeof next === "function" ? next(item) : next;
        if (answer === undefined) return { answers: [{ id: item.id, selected: [] }] };
        return {
          answers: [
            {
              id: item.id,
              selected: answer.selected ?? [],
              ...(answer.custom !== undefined ? { custom: answer.custom } : {}),
            },
          ],
        };
      },
    },
    llm: {
      async *stream() {
        yield { type: "text-delta", text: "side answer" };
        yield { type: "finish", reason: { kind: "stop" } };
      },
    },
    attachments: {
      async saveImage({ data, mediaType, name }) {
        savedImages.push({ data, mediaType, name });
        return { attachmentId: `att-${savedImages.length}`, mediaType, bytes: data.length, width: 1, height: 1, name };
      },
    },
    systemPrompt: {
      section(definition) {
        sections.push(definition);
        return () => {
          const index = sections.indexOf(definition);
          if (index >= 0) sections.splice(index, 1);
        };
      },
    },
    workingDirectory: {
      get: () => cwd,
      async set(_agent, path) {
        cwd = path;
        return path;
      },
    },
    sessionTitle: { rename() {} },
  };

  const agent = {
    id: "agent-1",
    status: "idle",
    session: {
      id: "session-1",
      deriveMessages: () => [],
      append(type, data) {
        sessionLog.push({ type, data });
      },
    },
    model: { current: () => ({ provider: "p", model: "m" }) },
    followup(message) {
      followups.push(message);
    },
    steer(message) {
      steers.push(message);
    },
    cancel(cause) {
      cancelled.push(cause);
      this.status = "idle";
      for (const fn of listeners.get("agent/status") ?? []) fn({ agent, status: "idle" });
    },
  };
  agent.ctx = {
    ...ctx,
    on: ctx.on,
    tools: agentTools,
    systemPrompt: ctx.systemPrompt,
  };

  return {
    ctx,
    agent,
    listeners,
    commands,
    rootTools,
    tools: agentTools,
    sections,
    sessionLog,
    savedImages,
    questions,
    followups,
    steers,
    cancelled,
    get restricted() {
      return agentTools.restricted;
    },
    get cwd() {
      return cwd;
    },
    answer(...items) {
      answers.push(...items);
    },
    emit(event, ...args) {
      for (const fn of listeners.get(event) ?? []) fn(...args);
    },
    async waterfall(event, args, base = async () => ({ kind: "allow" })) {
      const list = (listeners.get(event) ?? []).slice();
      let index = 0;
      const next = async () => (index < list.length ? list[index++](...args, next) : base());
      return next();
    },
  };
}

async function until(condition, timeout = 5000) {
  const started = Date.now();
  while (!condition()) {
    if (Date.now() - started > timeout) throw new Error("timed out waiting");
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
}

function makePack() {
  const pack = mkdtempSync(join(tmpdir(), "figo-pack-"));
  writeFileSync(join(pack, "pack.json"), "{}");
  return pack;
}

function call(host, name, rawInput = "") {
  const definition = host.commands.get(name);
  assert.ok(definition, `command ${name} is registered`);
  return definition.handler({ agent: host.agent, rawInput, signal: new AbortController().signal });
}

test("a figure task runs a phase through the bridge", async (t) => {
  const host = makeHost();
  t.after(() => call(host, "figo-stop").catch(() => {}));
  const pack = makePack();
  process.env.FAKE_PACK = pack;
  process.env.FAKE_PYTHON_BIN = "/opt/python/bin";
  process.env.FAKE_MODE = "task";
  const { apply } = await import("../index.js");
  apply(host.ctx, { figoBin: FAKE_FIGO });

  assert.ok(host.commands.has("figo-paper"));
  assert.ok(host.commands.has("figo-demo"));
  assert.ok(host.rootTools.map.has("figo_command"));

  host.answer({ selected: ["B"] });
  const result = await call(host, "figo-paper", "paper.pdf");
  assert.equal(result.kind, "success");

  // The phase starts: tools, prompt, working directory, kickoff message.
  await until(() => host.followups.length === 1);
  assert.ok(host.sections.some((section) => section.name === "figo-task-state"));
  assert.equal(host.followups[0].role, "user");
  assert.equal(host.followups[0].content[0].text, "USER MSG");
  assert.equal(host.followups[0].source.kind, "figo-phase");
  assert.ok(host.tools.map.has("fake_tool"));
  const phaseSection = host.sections.find((section) => section.name === "figo-phase");
  assert.ok(phaseSection);
  assert.equal(phaseSection.complete, true);
  assert.match(phaseSection.text, /^PHASE PROMPT\n\n/);
  assert.equal(host.cwd, pack);
  assert.deepEqual([...host.restricted.allow].sort(), ["apply_patch", "edit", "glob", "grep", "read", "read_image", "write"]);

  // figo's tool answers through the bridge.
  const toolResult = await host.tools.map.get("fake_tool").execute({ x: "1" }, { agent: host.agent });
  assert.equal(toolResult.blocks[0].text, 'called fake_tool {"x":"1"}');

  // DSH's file tools pass figo's guard; relative paths mean the pack.
  const allowed = await host.waterfall("tools/pre-execute", [
    { agent: host.agent, name: "write", arguments: { file_path: "inside.txt" } },
  ]);
  assert.equal(allowed.kind, "allow");
  const denied = await host.waterfall("tools/pre-execute", [
    { agent: host.agent, name: "write", arguments: { file_path: "blocked.txt" } },
  ]);
  assert.equal(denied.kind, "deny");
  assert.equal(denied.reason, "blocked by figo");

  // apply_patch paths are read from the patch text.
  const patched = await host.waterfall("tools/pre-execute", [
    { agent: host.agent, name: "apply_patch", arguments: { input: "*** Begin Patch\n*** Update File: blocked.txt\n" } },
  ]);
  assert.equal(patched.kind, "deny");

  // Each edit is recorded.
  const edited = await host.waterfall(
    "tools/post-execute",
    [
      { agent: host.agent, name: "write", arguments: { file_path: "inside.txt" } },
      { isError: false, content: [{ type: "text", text: "written" }] },
    ],
    async () => ({ kind: "accept" }),
  );
  assert.deepEqual(edited.content.at(-1), { type: "text", text: "edit recorded" });

  // figo's question reaches the user as lossless JSON; the answer goes back to figo.
  await until(() => host.questions.length === 1);
  assert.equal(host.questions[0].question, "Pick one");
  assert.equal(host.questions[0].detail, "because");
  assert.deepEqual(host.questions[0].options, [
    { label: "A" },
    { label: "B", description: "Recommended" },
  ]);

  // The gate refuses once, then lets the agent stop; the phase ends when idle.
  host.emit("agent/turn-stopping", { agent: host.agent, turn: 1, signal: new AbortController().signal });
  await until(() => host.steers.length === 1);
  assert.equal(host.steers[0].source.kind, "figo-gate");
  assert.match(host.steers[0].content[0].text, /^not yet \(answer \{"option":1\}\)$/);

  host.emit("agent/turn-stopping", { agent: host.agent, turn: 1, signal: new AbortController().signal });
  await new Promise((resolve) => setTimeout(resolve, 100));
  host.agent.status = "idle";
  host.emit("agent/status", { agent: host.agent, status: "idle" });

  // figo's summary arrives as a note and the phase's tools go away.
  await until(() => host.sessionLog.some((entry) => entry.type === "command/done"));
  const done = host.sessionLog.find((entry) => entry.type === "command/done");
  assert.match(done.data.text, /Spec ready/);
  assert.equal(host.cwd, "/tmp");
  assert.equal(host.tools.map.has("fake_tool"), false);
  assert.equal(host.sections.some((section) => section.name === "figo-phase"), false);

  // Outside a phase a pack is read-only.
  const readOnly = await host.waterfall("tools/pre-execute", [
    { agent: host.agent, name: "write", arguments: { file_path: join(pack, "x.json") } },
  ]);
  assert.equal(readOnly.kind, "deny");
  assert.match(readOnly.reason, /read-only/);
});

test("a question in auto mode takes figo's recommendation", async (t) => {
  const host = makeHost();
  t.after(() => call(host, "figo-stop").catch(() => {}));
  const pack = makePack();
  process.env.FAKE_PACK = pack;
  process.env.FAKE_MODE = "task";
  const { apply } = await import("../index.js");
  apply(host.ctx, { figoBin: FAKE_FIGO });

  await call(host, "figo-mode", "auto");
  await call(host, "figo-paper", "paper.pdf");
  await until(() => host.followups.length === 1);
  assert.equal(host.questions.length, 0);
  host.agent.cancel({ kind: "user" });
  await call(host, "figo-stop");
});

test("the picker asks for a paper or an idea", async (t) => {
  const host = makeHost();
  t.after(() => call(host, "figo-stop").catch(() => {}));
  const pack = makePack();
  process.env.FAKE_PACK = pack;
  process.env.FAKE_MODE = "task";
  const { apply } = await import("../index.js");
  apply(host.ctx, { figoBin: FAKE_FIGO });

  host.answer(
    (question) => ({ selected: [question.options[0].label] }),
    () => ({ custom: "idea.md" }),
  );
  const result = await call(host, "figo-paper", "");
  assert.equal(result.kind, "success");
  await until(() => host.followups.length === 1);
  assert.ok(host.questions[0].options.length >= 1);
  host.agent.cancel({ kind: "user" });
  await call(host, "figo-stop");
});

test("figo_command runs a catalog action and asks before a confirm one", async () => {
  const host = makeHost();
  const { apply } = await import("../index.js");
  apply(host.ctx, { figoBin: FAKE_FIGO });
  const tool = host.rootTools.map.get("figo_command");
  assert.ok(tool);
  assert.match(tool.description, /- demo: do the demo/);
  assert.match(tool.description, /- changes apply.*asks the user first/);
  const value = await tool.execute({ command: "demo", args: [] }, { agent: host.agent, signal: new AbortController().signal });
  assert.equal(value.blocks[0].text, "demo ok");

  host.answer({ selected: ["No"] });
  const declined = await tool.execute(
    { command: "changes apply", args: [] },
    { agent: host.agent, signal: new AbortController().signal },
  );
  assert.match(declined.blocks[0].text, /declined/);
  assert.equal(host.questions.at(-1).question, "/figo-changes apply");
});

test("pack commands read packs through figo's JSON commands", async () => {
  const host = makeHost();
  const pack = makePack();
  process.env.FAKE_MODE = "task";
  const { apply } = await import("../index.js");
  apply(host.ctx, { figoBin: FAKE_FIGO });

  const status = await call(host, "figo-status", pack);
  assert.equal(status.kind, "success");
  assert.match(status.text, /blueprint ready/);
  assert.match(status.text, /pick a blueprint/);

  const history = await call(host, "figo-history");
  assert.match(history.text, /demo-pack/);

  const view = await call(host, "figo-view", pack);
  assert.match(view.text, /figo-view\.png/);

  const exported = await call(host, "figo-export", pack);
  assert.match(exported.text, /figure\.pdf/);
});

test("a missing figo is reported clearly", async () => {
  const host = makeHost();
  const { apply } = await import("../index.js");
  apply(host.ctx, { figoBin: "/nonexistent/figo-binary" });
  await call(host, "figo-paper", "paper.pdf");
  await until(() => host.sessionLog.some((entry) => entry.type === "command/done"));
  const done = host.sessionLog.find((entry) => entry.type === "command/done");
  assert.match(done.data.text, /figo not found/);
  assert.match(done.data.text, /figoBin/);
});

test("stopping aborts a pending question", async (t) => {
  const host = makeHost();
  t.after(() => call(host, "figo-stop").catch(() => {}));
  const pack = makePack();
  process.env.FAKE_PACK = pack;
  process.env.FAKE_MODE = "ask";
  const { apply } = await import("../index.js");
  apply(host.ctx, { figoBin: FAKE_FIGO });

  host.answer("pending");
  await call(host, "figo-paper", "paper.pdf");
  await until(() => host.questions.length === 1);
  await call(host, "figo-stop");
  await until(() => host.sessionLog.some((entry) => entry.type === "command/done"));
  const done = host.sessionLog.find((entry) => entry.type === "command/done");
  assert.match(done.data.text, /Stopped/);
  assert.equal(host.steers.length, 0);
});

test("figoCommand prefers config, then FIGO_BIN, then the checkout venv", () => {
  const saved = process.env.FIGO_BIN;
  try {
    delete process.env.FIGO_BIN;
    const automatic = figoCommand({});
    assert.ok(automatic === "figo" || existsSync(automatic));
    process.env.FIGO_BIN = "/from/env";
    assert.equal(figoCommand({}), "/from/env");
    assert.equal(figoCommand({ figoBin: "/from/config" }), "/from/config");
  } finally {
    if (saved === undefined) delete process.env.FIGO_BIN;
    else process.env.FIGO_BIN = saved;
  }
});

test("spawnCommand wraps Windows .cmd launchers in cmd.exe", () => {
  assert.deepEqual(spawnCommand("figo.exe", ["new", "a.pdf"], "win32"), ["figo.exe", ["new", "a.pdf"]]);
  assert.deepEqual(spawnCommand("/usr/bin/figo", ["new"], "linux"), ["/usr/bin/figo", ["new"]]);
  const [file, args] = spawnCommand("C:\\Program Files\\figo\\figo.cmd", ["new", "my idea.md"], "win32");
  assert.match(file, /cmd\.exe$/i);
  assert.deepEqual(args.slice(0, 3), ["/d", "/s", "/c"]);
  assert.match(args[3], /^"C:\\Program Files\\figo\\figo\.cmd" new "my idea\.md"$/);
});
