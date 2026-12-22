#!/usr/bin/env node
// A fake `figo` for tests: answers the read-only CLI commands and, when run
// as a task, speaks the JSON-lines bridge of figo/planner/pi.py.
//
// FAKE_MODE=task (default): the phase scenario. FAKE_MODE=ask: only a pack
// request and a question, then a summary (no session phase).

import { createInterface } from "node:readline";

const argv = process.argv.slice(2);

if (argv[0] === "commands") {
  console.log(
    JSON.stringify([
      {
        name: "demo",
        help: "Demo group",
        actions: [
          {
            group: "demo",
            name: "",
            argv: ["demo"],
            help: "do the demo",
            args: [],
            level: "read",
            effect: "",
            background: false,
          },
        ],
      },
      {
        name: "changes",
        help: "Changing group",
        actions: [
          {
            group: "changes",
            name: "apply",
            argv: ["changes", "apply"],
            help: "change something",
            args: [],
            level: "confirm",
            effect: "Changes the thing.",
            background: false,
          },
        ],
      },
    ]),
  );
  process.exit(0);
}
if (argv[0] === "choices") {
  const source = argv[1];
  if (source === "pack") {
    console.log(JSON.stringify([{ value: "/tmp/figo-pack-demo", label: "demo-pack", description: "started" }]));
  } else {
    console.log("[]");
  }
  process.exit(0);
}
if (argv[0] === "--json") {
  const command = argv[1];
  if (command === "status") {
    console.log(
      JSON.stringify({
        markdown: "",
        data: { pack: "/tmp/figo-pack-demo", status: "blueprint_ready", next: "pick a blueprint", gate: true, exports: [] },
        images: [],
      }),
    );
  } else if (command === "view") {
    console.log(JSON.stringify({ markdown: "", data: { view: "/tmp/figo-view.png" }, images: [] }));
  } else if (command === "export") {
    console.log(JSON.stringify({ markdown: "", data: { exports: ["figure.pdf"], drawio_warnings: [] }, images: [] }));
  } else {
    console.log(JSON.stringify({ markdown: "demo ok", data: {}, images: [] }));
  }
  process.exit(0);
}

const send = (message) => process.stdout.write(`${JSON.stringify(message)}\n`);
const pending = new Map();
let nextId = 1;
const request = (method, params) =>
  new Promise((resolve) => {
    const id = nextId++;
    pending.set(id, resolve);
    send({ id, method, params });
  });

const pack = process.env.FAKE_PACK;
const mode = process.env.FAKE_MODE ?? "task";
let stopCalls = 0;
let askAnswer;

const input = createInterface({ input: process.stdin });
input.on("close", () => process.exit(0));
input.on("line", (line) => {
  if (!line.trim()) return;
  const message = JSON.parse(line);
  if (message.method !== undefined) {
    // A request from the host extension.
    let result;
    if (message.method === "call_tool") {
      result = {
        content: [{ type: "text", text: `called ${message.params.name} ${JSON.stringify(message.params.arguments)}` }],
        is_error: false,
      };
    } else if (message.method === "guard") {
      result = { reason: String(message.params.path).includes("blocked") ? "blocked by figo" : "" };
    } else if (message.method === "after_edit") {
      result = { text: "edit recorded" };
    } else if (message.method === "before_stop") {
      stopCalls += 1;
      result = {
        reason: stopCalls === 1 ? `not yet (answer ${JSON.stringify(askAnswer)})` : "",
      };
    } else {
      result = {};
    }
    send({ id: message.id, result });
    return;
  }
  const resolve = pending.get(message.id);
  pending.delete(message.id);
  resolve?.(message.result ?? message.error);
});

const packReply = await request("pack", {
  pack,
  progress: { status: "running", next: "do the thing" },
});

const askPromise = request("ask", {
  id: "q1",
  question: "Pick one",
  why: "because",
  options: ["A", "B"],
  recommended: 1,
  images: [],
  reply: "options_or_text",
});

if (mode === "ask") {
  askAnswer = await askPromise;
  send({ method: "summary", params: { status: "spec_ready", elapsed_s: 1, cost_usd: 0 } });
  process.exit(0);
}

const sessionPromise = request("session", {
  phase: "spec",
  cwd: pack,
  system_prompt: "PHASE PROMPT",
  user_message: "USER MSG",
  allow_bash: false,
  allow_web: false,
  python_bin: process.env.FAKE_PYTHON_BIN ?? "",
  tools: [
    {
      name: "fake_tool",
      description: "a fake tool",
      input_schema: { type: "object", properties: { x: { type: "string" } } },
    },
  ],
});

send({ method: "event", params: { type: "stage", data: { stage: "spec", done: false } } });
askAnswer = await askPromise;
const stats = await sessionPromise;
send({
  method: "summary",
  params: { status: "spec_ready", elapsed_s: 1, cost_usd: 0, session_file: stats?.session_file, pack: packReply?.session_file },
});
process.exit(0);
