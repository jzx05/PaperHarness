// figo in DSH: /figo-paper <input> draws a method figure in this session,
// and /figo-<group> runs figo's other commands (lib/commands.js).
//
// figo (Python) runs the pipeline as a child process; this plugin is its front
// end (lib/task.js). It answers figo's questions in dialogs, shows the
// blueprint candidates and the result, and runs each agent phase in the open
// session with that phase's prompt and tools. DSH's own file tools are held to
// figo's path policy (guard), each edit is recorded (after_edit), and the
// agent may stop only when figo's gate lets it (before_stop), each on a DSH
// agent or tool event (lib/task.js).

import { join, resolve } from "node:path";
import { split, typedInput } from "./lib/args.js";
import { Catalog } from "./lib/catalog.js";
import { figoCommand, runFigo } from "./lib/cli.js";
import { FigoCommands } from "./lib/commands.js";
import { Notes } from "./lib/notes.js";
import { packKind, packState } from "./lib/packs.js";
import { registerPackCommands } from "./lib/pack-commands.js";
import { answer } from "./lib/side.js";
import { FigureTask } from "./lib/task.js";
import { input as askInput, select } from "./lib/ui.js";

export const name = "figo";
export const inject = [
  "commands",
  "tools",
  "userQuestions",
  "llm",
  "attachments",
  "systemPrompt",
  "workingDirectory",
];

const USAGE = "/figo-paper <arXiv ID | PDF | LaTeX project | idea.md | project folder> [--figure NAME] [figo new options]";
const BUSY = "A figure task is running; /figo-stop ends it, then run this again.";

export function apply(ctx, config) {
  const options = config ?? {};
  const figo = figoCommand(options);
  const cwd = process.cwd();
  const catalog = new Catalog(figo, cwd);
  const notes = new Notes(ctx);
  const task = new FigureTask(ctx, options, notes);
  const commands = new FigoCommands(ctx, catalog, figo, cwd, notes);
  commands.register();
  const disposePack = registerPackCommands({ ctx, task, catalog, figo, notes });
  const disposers = [];

  ctx.effect(() => () => {
    for (const dispose of disposers) {
      try {
        dispose();
      } catch {}
    }
    commands.dispose();
    disposePack();
    task.shutdown();
  });

  /** Register a slash command; its notes become the command's returned text. */
  function register(name, description, hint, handler) {
    disposers.push(
      ctx.commands.register({
        name,
        description,
        ...(hint ? { input: { hint } } : {}),
        handler: async (call) => {
          const buffer = notes.begin(call.agent);
          try {
            const result = await handler(call, buffer);
            return result ?? { kind: "success", text: buffer.text() || undefined };
          } catch (error) {
            return {
              kind: "error",
              text: `${name.startsWith("figo-") ? `/${name}` : name}: ${error instanceof Error ? error.message : String(error)}`,
            };
          } finally {
            buffer.end();
          }
        },
      }),
    );
  }

  /** What a command runs on when nothing was typed: one of its unfinished packs
   * (from `figo choices <source>`), or a new input typed in. */
  async function pickInput(agent, source, title, type, prompt, command, signal) {
    const packs = (await catalog.choices(source)).filter((p) => p.description !== "passed");
    const label = (p) => `Go on with ${p.label}  ·  ${p.description}`;
    const labels = [type, ...packs.map(label)];
    const picked = await select(ctx, agent, title, labels, signal);
    if (picked === undefined) return undefined;
    if (picked === type) return typedInput(await askInput(ctx, agent, prompt, undefined, signal), command) || undefined;
    const found = packs.find((p) => label(p) === picked);
    return found?.value ?? picked;
  }

  /** Hide a pack from the picker; its files stay where they are. */
  async function archivePack(agent, path) {
    try {
      await runFigo(figo, ["archive", path]);
      notes.note(agent, { title: `Archived ${path}`, tone: "quiet" });
    } catch (error) {
      notes.note(agent, {
        title: `Could not archive ${path}: ${error instanceof Error ? error.message : String(error)}`,
        tone: "error",
      });
    }
  }

  /** Going on with an existing pack: Resume, Start new, or Archive. "resume" to go
   * on here, "new" when the user wants a fresh start, undefined when there is
   * nothing more to do here. */
  async function carryOn(agent, path, resumePicked, signal) {
    if (!resumePicked) {
      const state = packState(path);
      if (state === "passed") {
        notes.note(agent, { title: "This pack is already delivered.", tone: "quiet" });
        return undefined;
      }
      const labels = state === "archived" ? ["Resume", "Start new"] : ["Resume", "Start new", "Archive"];
      const choice = await select(ctx, agent, "Continue this pack?", labels, signal);
      if (choice === undefined) return undefined;
      if (choice === "Archive") {
        await archivePack(agent, path);
        return undefined;
      }
      if (choice === "Start new") return "new";
    }
    task.recap = false;
    return "resume";
  }

  const RESUME = "--figo-resume";
  const cwdOf = (agent) => {
    try {
      return ctx.workingDirectory.get(agent.session);
    } catch {
      return cwd;
    }
  };

  register(
    "figo-paper",
    `Draw a method figure, or go on with a pack: ${USAGE}`,
    "<arXiv ID | PDF | LaTeX project | idea.md | project folder> [options]",
    async ({ agent, rawInput, signal }) => {
      if (task.bridge) {
        notes.note(agent, { title: BUSY, tone: "warning" });
        return;
      }
      const typed = split(rawInput ?? "");
      const resumePicked = typed.includes(RESUME);
      const words = typed.filter((word) => word !== RESUME);
      const input =
        words[0] ??
        (await pickInput(
          agent,
          "pack",
          "Draw a method figure",
          "A paper or idea… (arXiv ID, PDF, LaTeX project, idea.md)",
          "Paper or idea",
          "figo-paper",
          signal,
        ));
      if (!input) return;
      const figoOptions = words.slice(1);
      const path = resolve(cwdOf(agent), input);
      const kind = packKind(path);
      if (kind === "poster") {
        notes.note(agent, { title: "This is a poster pack; /figo-poster goes on with it.", tone: "quiet" });
        return;
      }
      if (kind === "edit") {
        notes.note(agent, { title: "This is an edit pack; /figo-edit goes on with it.", tone: "quiet" });
        return;
      }
      if (kind === "figure") {
        const next = await carryOn(agent, path, resumePicked, signal);
        if (next === undefined) return;
        if (next === "resume") {
          task.recap = false;
          task.start(["resume", path, ...figoOptions], cwdOf(agent), agent);
          return;
        }
        const fresh = typedInput(await askInput(ctx, agent, "Paper or idea", undefined, signal), "figo-paper");
        if (!fresh) return;
        task.recap = false;
        task.start(["new", fresh, ...figoOptions], cwdOf(agent), agent);
        return;
      }
      task.recap = false;
      task.start(["new", input, ...figoOptions], cwdOf(agent), agent);
    },
  );

  register(
    "figo-edit",
    "Edit an image with an image model, or go on with an edit pack: /figo-edit <image | edit pack>",
    "<image | edit pack> [options]",
    async ({ agent, rawInput, signal }) => {
      if (task.bridge) {
        notes.note(agent, { title: BUSY, tone: "warning" });
        return;
      }
      const typed = split(rawInput ?? "");
      const resumePicked = typed.includes(RESUME);
      const words = typed.filter((word) => word !== RESUME);
      const input =
        words[0] ??
        (await pickInput(
          agent,
          "edit-pack",
          "Edit an image",
          "An image… (PNG or JPEG, or a paper project)",
          "Image to edit (PNG or JPEG)",
          "figo-edit",
          signal,
        ));
      if (!input) return;
      const options = words.slice(1);
      const path = resolve(cwdOf(agent), input);
      if (packKind(path) === "edit") {
        const next = await carryOn(agent, path, resumePicked, signal);
        if (next === undefined) return;
        if (next === "new") {
          const fresh = typedInput(await askInput(ctx, agent, "Image to edit (PNG or JPEG)", undefined, signal), "figo-edit");
          if (!fresh) return;
          task.recap = false;
          task.start(["edit", fresh, ...options], cwdOf(agent), agent, "figo-edit", "opening the image");
          return;
        }
        task.start(["edit", path, ...options], cwdOf(agent), agent, "figo-edit", "opening the image");
        return;
      }
      task.recap = false;
      task.start(["edit", input, ...options], cwdOf(agent), agent, "figo-edit", "opening the image");
    },
  );

  register(
    "figo-poster",
    "Make a poster of a paper, or go on with a poster pack: /figo-poster <PDF | arXiv ID | LaTeX project | project folder | poster pack> [--no-ask]",
    "<PDF | arXiv ID | LaTeX project | project folder | poster pack> [options]",
    async ({ agent, rawInput, signal }) => {
      if (task.bridge) {
        notes.note(agent, { title: BUSY, tone: "warning" });
        return;
      }
      const typed = split(rawInput ?? "");
      const resumePicked = typed.includes(RESUME);
      const words = typed.filter((word) => word !== RESUME);
      const input =
        words[0] ??
        (await pickInput(
          agent,
          "poster-pack",
          "Make a poster",
          "A paper… (PDF, arXiv ID, LaTeX project, project folder)",
          "Paper (PDF, arXiv ID, LaTeX project)",
          "figo-poster",
          signal,
        ));
      if (!input) return;
      const options = words.slice(1);
      const path = resolve(cwdOf(agent), input);
      const fresh = (paper) => {
        task.recap = false;
        task.start(["poster", "new", paper, ...options], cwdOf(agent), agent, "figo-poster", "preparing the paper");
      };
      if (packKind(path) !== "poster") return fresh(input);
      const next = await carryOn(agent, path, resumePicked, signal);
      if (next === undefined) return;
      if (next === "new") {
        const paper = typedInput(
          await askInput(ctx, agent, "Paper (PDF, arXiv ID, LaTeX project)", undefined, signal),
          "figo-poster",
        );
        return paper ? fresh(paper) : undefined;
      }
      task.start(["poster", "resume", path, ...options], cwdOf(agent), agent, "figo-poster", "opening the poster");
    },
  );

  register("figo-mode", "Answer figo's questions automatically (auto) or wait for you (manual)", "[auto|manual]", async ({ agent, rawInput }) => {
    const word = (rawInput ?? "").trim().toLowerCase();
    if (word && word !== "auto" && word !== "manual") {
      notes.note(agent, { title: "Usage: /figo-mode [auto|manual]", tone: "quiet" });
      return;
    }
    task.auto = word ? word === "auto" : !task.auto;
    notes.note(agent, {
      title: task.auto
        ? "Auto mode: figo takes its recommendations; decide, archive, and stop still ask."
        : "Manual mode: figo waits for your answers.",
      tone: "quiet",
    });
  });

  register("figo-notify", "Turn figo's notifications on or off", "[on|off]", async ({ agent, rawInput }) => {
    const word = (rawInput ?? "").trim().toLowerCase();
    if (word && word !== "on" && word !== "off") {
      notes.note(agent, { title: "Usage: /figo-notify [on|off]", tone: "quiet" });
      return;
    }
    task.notifyOn = word ? word === "on" : !task.notifyOn;
    notes.note(agent, { title: `figo notifications ${task.notifyOn ? "on" : "off"}`, tone: "quiet" });
  });

  register(
    "figo-ask",
    "Ask about the figure task; a quick model answers without interrupting the agent",
    "<question>",
    async ({ agent, rawInput, signal }) => {
      const question = (rawInput ?? "").trim();
      if (!question) {
        notes.note(agent, { title: "Usage: /figo-ask <question>", tone: "quiet" });
        return;
      }
      const state = task.bridge ? task.taskState() : "No figure task is running.";
      const before = task.step;
      if (task.bridge) task.status("answering your question");
      try {
        const brief = task.packRoot && join(task.packRoot, "notes", "brief.md");
        const reply = await answer(ctx, agent, question, state, brief);
        notes.note(agent, {
          title: `/figo-ask ${question}`,
          facts: [["model", `${reply.model}${reply.fallback ? " (fallback; check FIGO_SIDE_MODEL)" : ""}`]],
          markdown: reply.text,
        });
      } catch (error) {
        notes.note(agent, {
          title: `/figo-ask failed: ${error instanceof Error ? error.message : String(error)}`,
          tone: "error",
        });
      } finally {
        if (task.bridge) task.status(before || undefined);
      }
      void signal;
    },
  );

  register("figo-stop", "Stop the figure task or a background command; each goes on when run again", undefined, async ({ agent, signal }) => {
    const running = [
      ...(task.bridge
        ? [{ label: `the figure task${task.pack ? ` on ${task.pack}` : ""}`, stop: () => task.stop("stopped", agent) }]
        : []),
      ...commands.stoppables(),
    ];
    if (!running.length) {
      notes.note(agent, { title: "Nothing of figo's is running.", tone: "quiet" });
      return;
    }
    const labels = running.map((r) => r.label);
    const picked = running.length === 1 ? labels[0] : await select(ctx, agent, "Stop which?", labels, signal);
    if (picked !== undefined) await running[labels.indexOf(picked)]?.stop();
  });
}
