// Commands about one pack: where it stands (/figo-status), its figure
// (/figo-view), its exports (/figo-export), editing its spec (/figo-revise),
// and the list of packs (/figo-history). They read packs through figo's
// read-only CLI; only /figo-revise starts the task again.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { unquote } from "./args.js";
import { figoShown } from "./cli.js";
import { formatElapsed } from "./format.js";
import { packState } from "./packs.js";
import { confirm, select } from "./ui.js";

/** A paused or completed pack, formatted from `figo status --json`. */
function idleStatus(info, fallback) {
  const sessions = info.sessions ?? [];
  const elapsed = sessions.reduce((sum, s) => sum + (s.elapsed_s ?? 0), 0);
  const cost = sessions.reduce((sum, s) => sum + (s.cost_usd ?? 0), 0);
  const facts = [
    ["status", String(info.status).replace(/_/g, " ")],
    ["next", info.next],
  ];
  if (elapsed) facts.push(["time", formatElapsed(elapsed * 1000)]);
  if (cost) facts.push(["agent cost", `$${cost.toFixed(2)}`]);
  for (const s of sessions) {
    const gate = s.gate_passed == null ? "" : s.gate_passed ? ", gate passed" : ", gate failed";
    const spent = s.cost_usd ? `, $${s.cost_usd.toFixed(2)}` : "";
    facts.push([s.phase, `${Math.round(s.elapsed_s ?? 0)}s${gate}${spent}`]);
  }
  if (info.gate !== null && info.gate !== undefined) facts.push(["gate", info.gate ? "passed" : "failed"]);
  for (const finding of info.findings ?? []) facts.push(["finding", finding]);
  if (info.archived) facts.push(["archived", "yes"]);
  for (const [label, value] of [
    ["brief", info.brief],
    ["blueprint", info.blueprint],
    ["render", info.render],
    ["spec", info.spec],
    ["report", info.report],
    ["figure", info.figure],
    ["log", info.log],
    ["session", info.pi_session],
  ]) {
    if (value) facts.push([label, value]);
  }
  for (const path of info.exports ?? []) facts.push(["export", path]);
  const image = info.render ?? info.blueprint;
  return {
    title: `Status of ${basename(info.pack || fallback || "")}`,
    tone: info.gate === false ? "warning" : "info",
    facts,
    images: image ? [image] : undefined,
  };
}

export function registerPackCommands({ ctx, task, catalog, figo, notes }) {
  const disposers = [];

  const cwdOf = (agent) => {
    try {
      return ctx.workingDirectory.get(agent.session);
    } catch {
      return process.cwd();
    }
  };

  /** The pack a command works on: its argument, the running/paused one, or a picker. */
  async function choosePack(agent, args, signal) {
    const cwd = cwdOf(agent);
    let input = unquote((args ?? "").trim());
    if (!input) {
      if (task.bridge && task.packRoot) input = task.packRoot;
      else if (task.paused) input = task.paused;
      else {
        const packs = await catalog.choices("pack");
        if (!packs.length) {
          notes.note(agent, { title: "No figure packs yet.", tone: "quiet" });
          return undefined;
        }
        const labels = packs.map((p) => `${p.label}  ·  ${p.description}`);
        const picked = await select(ctx, agent, "Which pack?", labels, signal);
        if (picked === undefined) return undefined;
        const found = packs.find((p) => `${p.label}  ·  ${p.description}` === picked);
        input = found?.value ?? picked;
      }
    }
    const path = resolve(cwd, input);
    if (!existsSync(join(path, "pack.json")) && !existsSync(join(path, "project.json"))) {
      notes.note(agent, { title: `No pack or project at ${path}`, tone: "warning" });
      return undefined;
    }
    return path;
  }

  const register = (name, description, handler) => {
    disposers.push(
      ctx.commands.register({
        name,
        description,
        input: { hint: "[pack]" },
        handler: async (call) => {
          const buffer = notes.begin(call.agent);
          try {
            const outcome = await handler(call, buffer);
            return outcome ?? { kind: "success", text: buffer.text() || undefined };
          } catch (error) {
            return {
              kind: "error",
              text: `/${name} failed: ${error instanceof Error ? error.message : String(error)}`,
            };
          } finally {
            buffer.end();
          }
        },
      }),
    );
  };

  register("figo-status", "Show where a figure task stands: /figo-status [pack]", async ({ agent, rawInput, signal }) => {
    const path = await choosePack(agent, rawInput, signal);
    if (!path) return;
    if (task.bridge && task.packRoot && resolve(task.packRoot) === path) {
      notes.note(agent, task.runningStatus());
      return;
    }
    const shown = await figoShown(figo, ["status", path], cwdOf(agent));
    notes.note(agent, idleStatus(shown.data ?? {}, task.packRoot));
  });

  register(
    "figo-view",
    "Render the current figure.svg and show it: /figo-view [pack]",
    async ({ agent, rawInput, signal }) => {
      const path = await choosePack(agent, rawInput, signal);
      if (!path) return;
      const shown = await figoShown(figo, ["view", path], cwdOf(agent));
      const view = shown.data?.view ?? shown.images?.[0];
      if (!view) throw new Error("figo did not return a view");
      notes.note(agent, { title: `Current figure: ${basename(path)}`, images: [view] });
    },
  );

  register(
    "figo-export",
    "Write the delivered figure's PDF, PNG, and draw.io again: /figo-export [pack]",
    async ({ agent, rawInput, signal }) => {
      const path = await choosePack(agent, rawInput, signal);
      if (!path) return;
      const data = (await figoShown(figo, ["export", path], cwdOf(agent))).data ?? {};
      const facts = (data.exports ?? []).map((item) => [
        "export",
        item.startsWith("/") ? item : join(path, item),
      ]);
      for (const warning of data.drawio_warnings ?? []) facts.push(["draw.io", warning]);
      notes.note(
        agent,
        facts.length
          ? { title: `Exported ${basename(path)}`, tone: "success", facts }
          : { title: `Nothing was written for ${basename(path)}`, tone: "warning" },
      );
    },
  );

  register(
    "figo-revise",
    "Edit a pack's figure_spec.json and resume from it: /figo-revise [pack]",
    async ({ agent, rawInput, signal }) => {
      if (task.bridge) {
        notes.note(agent, {
          title: "A figure task is running; /figo-stop ends it, then revise.",
          tone: "warning",
        });
        return;
      }
      const path = await choosePack(agent, rawInput, signal);
      if (!path) return;
      if (packState(path) === "passed") {
        notes.note(agent, {
          title: "This pack is already delivered; start a new pack to change the figure.",
          tone: "quiet",
        });
        return;
      }
      const spec = join(path, "figure_spec.json");
      if (!existsSync(spec)) {
        notes.note(agent, { title: "This pack has no frozen spec yet; run /figo-paper first.", tone: "quiet" });
        return;
      }
      const before = readFileSync(spec, "utf-8");
      // Keep the previous frozen spec beside the pack; a revision discards the
      // blueprint, so the old text is worth one file.
      const backup = join(path, ".figo", "figure_spec.before-revise.json");
      mkdirSync(dirname(backup), { recursive: true });
      writeFileSync(backup, before, "utf-8");
      notes.note(agent, {
        title: "Edit the spec, then confirm",
        lines: [`Edit ${spec} in your editor. The previous spec is kept at ${backup}.`],
      });
      const run = await confirm(
        ctx,
        agent,
        "Run the revised spec?",
        "Confirm once you have edited figure_spec.json: figo will validate it, discard the old blueprint, and start the run again.",
        signal,
      );
      const edited = readFileSync(spec, "utf-8");
      if (edited === before) {
        notes.note(agent, {
          title: run ? "Spec unchanged; nothing ran" : "Spec saved",
          facts: [
            ["spec", spec],
            ["previous", backup],
            ["next", `/figo-paper "${path}" runs it`],
          ],
        });
        return;
      }
      if (!run) {
        notes.note(agent, {
          title: "Spec saved",
          facts: [
            ["spec", spec],
            ["previous", backup],
            ["next", `/figo-paper "${path}" runs it`],
          ],
        });
        return;
      }
      task.recap = false;
      task.start(["resume", path], cwdOf(agent), agent, "figo-paper", "adopting the revised spec");
    },
  );

  register("figo-history", "List figure packs and where they stand", async ({ agent }) => {
    const packs = await catalog.choices("pack");
    if (!packs.length) {
      notes.note(agent, { title: "No figure packs yet.", tone: "quiet" });
      return;
    }
    notes.note(agent, {
      title: "Figure packs",
      facts: packs.map((item) => [item.label, `${item.description || "no status"}, ${item.value}`]),
    });
  });

  return () => {
    for (const dispose of disposers) {
      try {
        dispose();
      } catch {}
    }
  };
}
