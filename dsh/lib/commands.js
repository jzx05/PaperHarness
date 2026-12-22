// figo's commands in DSH: /figo-<group> [action] [args], and the figo_command tool.
//
// Each group of figo's catalog becomes one DSH command. Typed arguments go to
// `figo` as they would on a terminal; a required one left out is asked for,
// with a picker when figo can list the choices. An action whose level is
// "confirm" asks first, naming its effect and the command it runs. Read
// actions run at once; background ones run behind the chat, one at a time.
// The chat model reaches the same actions through `figo_command`.

import { readFileSync } from "node:fs";
import { split, unquote } from "./args.js";
import { Job } from "./jobs.js";
import { confirm, input, select } from "./ui.js";

const TOOL = "figo_command";
const DONE = "✓ Done";
const TYPE = "Type them…";

function isOption(arg) {
  return arg.name.startsWith("--");
}

function title(action) {
  return `/figo-${action.group}${action.name ? ` ${action.name}` : ""}`;
}

/** What was typed after an action, read the way figo's argparse reads it. */
function read(action, tokens) {
  const known = new Map(action.args.filter(isOption).map((arg) => [arg.name, arg]));
  const typed = { positionals: [], options: new Map(), rest: [] };
  for (let i = 0; i < tokens.length; i++) {
    const token = tokens[i];
    if (!token.startsWith("--")) {
      typed.positionals.push(token);
      continue;
    }
    const arg = known.get(token);
    if (arg?.flag) {
      typed.options.set(token, true);
      continue;
    }
    const value = i + 1 < tokens.length && !tokens[i + 1].startsWith("--") ? tokens[++i] : undefined;
    if (arg) typed.options.set(token, value ?? true);
    else typed.rest.push(token, ...(value === undefined ? [] : [value]));
  }
  return typed;
}

export class FigoCommands {
  constructor(ctx, catalog, figo, cwd, notes) {
    this.ctx = ctx;
    this.catalog = catalog;
    this.figo = figo;
    this.cwd = cwd;
    this.notes = notes;
    /** The background job running, if any: heavy work runs one at a time. */
    this.job = undefined;
    this.disposers = [];
  }

  register() {
    for (const group of this.catalog.groups) {
      this.disposers.push(
        this.ctx.commands.register({
          // DSH command names are lowercase only; the group's name in figo may not be.
          name: `figo-${group.name.toLowerCase()}`,
          description: group.help,
          input: { hint: `[action] [arguments]` },
          handler: (call) => this.handle(group, call),
        }),
      );
    }
    if (this.catalog.groups.length) this.registerTool();
  }

  dispose() {
    for (const dispose of this.disposers) {
      try {
        dispose();
      } catch {}
    }
    this.disposers = [];
  }

  /** What /figo-stop may stop besides the figure task: the background job. */
  stoppables() {
    const job = this.job;
    return job ? [{ label: `${job.title} (${job.progress || "running"})`, stop: () => job.stop() }] : [];
  }

  async handle(group, { agent, rawInput, signal }) {
    const notes = this.notes.begin(agent);
    const tokens = split(rawInput ?? "");
    let action;
    try {
      action = await this.pickAction(group, tokens, agent, signal);
      if (!action) return this.result(notes, false);
      const argv = await this.argv(action, read(action, tokens), agent, signal, true);
      const outcome = argv && (await this.run(action, argv, agent, signal, false));
      if (outcome) this.show(agent, action, outcome);
      return this.result(notes, outcome ? outcome.code !== 0 && outcome.code !== null : false);
    } catch (error) {
      notes.end();
      return { kind: "error", text: `${title(action ?? { group: group.name })}: ${error instanceof Error ? error.message : String(error)}` };
    }
  }

  result(notes, failed) {
    const text = notes.text();
    notes.end();
    return { kind: failed ? "error" : "success", text: text || undefined };
  }

  /** The action named by the first word (taken off `tokens`), or picked; a group with one action has it. */
  async pickAction(group, tokens, agent, signal) {
    if (group.actions.length === 1) return group.actions[0];
    const named = group.actions.find((action) => action.name === tokens[0]);
    if (named) {
      tokens.shift();
      return named;
    }
    const labels = group.actions.map((action) => `${action.name}  ·  ${action.help}`);
    const picked = await select(this.ctx, agent, group.help, labels, signal);
    return picked === undefined ? undefined : group.actions[labels.indexOf(picked)];
  }

  /** The command line for `action`: what was typed, plus what is asked for (`ask`) or else missing. */
  async argv(action, typed, agent, signal, ask) {
    const argv = [...action.argv];
    const given = {};
    let next = 0;
    for (const arg of action.args.filter((a) => !isOption(a))) {
      let values = typed.positionals.slice(next, arg.many ? undefined : next + 1);
      next += values.length;
      if (!values.length && arg.required) {
        if (!ask) throw new Error(`${arg.name} is required (${arg.prompt})`);
        const asked = await this.ask(arg, agent, signal, given.pack?.[0]);
        if (!asked) return undefined;
        values = asked;
      }
      given[arg.name] = values;
      argv.push(...values);
    }
    argv.push(...typed.positionals.slice(next));
    for (const arg of action.args.filter(isOption)) {
      const value = typed.options.get(arg.name);
      if (arg.flag) {
        if (value || arg.required) argv.push(arg.name);
        continue;
      }
      let text = typeof value === "string" ? value : undefined;
      if (text === undefined && arg.source === "pi-model") {
        const current = agent.model.current();
        if (current) text = `${current.provider}/${current.model}`;
      }
      if (text === undefined && arg.required) {
        if (!ask) throw new Error(`${arg.name} is required (${arg.prompt})`);
        const asked = await this.ask(arg, agent, signal);
        if (!asked) return undefined;
        text = asked[0];
      }
      if (text !== undefined) argv.push(arg.name, text);
    }
    return [...argv, ...typed.rest];
  }

  /** Ask the user for an argument: from its options or choices, else typed. Undefined if they cancel. */
  async ask(arg, agent, signal, pack) {
    const choices = arg.options.length
      ? arg.options.map((value) => ({ value, label: value, description: "" }))
      : arg.source && arg.source !== "pi-model"
        ? await this.catalog.choices(arg.source, pack)
        : [];
    if (!choices.length) {
      const text = await input(this.ctx, agent, arg.prompt, undefined, signal);
      return text ? (arg.many ? split(text) : [unquote(text)]) : undefined;
    }
    const label = (c) => (c.description ? `${c.label}  ·  ${c.description}` : c.label);
    if (!arg.many) {
      const picked = await select(this.ctx, agent, arg.prompt, choices.map(label), signal);
      return picked === undefined ? undefined : [choices[choices.map(label).indexOf(picked)]?.value ?? picked];
    }
    // Several values: pick one at a time, then done; or type them all.
    const picked = [];
    for (;;) {
      const left = choices.filter((c) => !picked.includes(c.value));
      const options = [`${DONE} (${picked.length} chosen)`, TYPE, ...left.map(label)];
      const answer = await select(this.ctx, agent, arg.prompt, options, signal);
      if (answer === undefined) return undefined;
      if (answer === options[0]) return picked.length ? picked : undefined;
      if (answer === TYPE) {
        const text = await input(this.ctx, agent, arg.prompt, undefined, signal);
        return text ? [...picked, ...split(text)] : picked.length ? picked : undefined;
      }
      const found = left[options.indexOf(answer) - 2] ?? left.find((c) => label(c) === answer);
      if (found) picked.push(found.value);
    }
  }

  /** Run `figo argv` as the action says: asked first if it must be, then at once or behind the chat. */
  async run(action, argv, agent, signal, wait) {
    if (action.level === "confirm") {
      const yes = await confirm(this.ctx, agent, title(action), `${action.effect}\n\nfigo ${argv.join(" ")}`, signal);
      if (!yes) return { code: null, error: "The user declined." };
    }
    if (!action.background) return new Job(title(action), this.figo, argv, this.cwd).done;
    if (this.job) {
      return { code: null, error: `${this.job.title} is running; one heavy command at a time (/figo-stop stops it).` };
    }
    const job = new Job(title(action), this.figo, argv, this.cwd);
    this.job = job;
    const done = job.done.finally(() => {
      if (this.job === job) this.job = undefined;
    });
    if (wait) return done;
    void done.then((outcome) => this.show(agent, action, outcome));
    return undefined;
  }

  /** An outcome as a note: Markdown and picture paths, or the error. */
  show(agent, action, outcome) {
    const { shown, error } = outcome;
    const failed = Boolean(error && outcome.code !== 0);
    this.notes.note(agent, {
      title: failed ? `${title(action)} failed` : title(action),
      tone: failed ? "error" : "info",
      markdown: shown?.markdown || undefined,
      lines: error ? [error] : undefined,
      images: shown?.images,
    });
  }

  /** The chat model's way to the same actions, outside figure phases. */
  registerTool() {
    const usage = this.catalog.all().map(({ address, action }) => {
      const args = action.args.map((a) => (a.required && !a.flag ? `<${a.name}>` : `[${a.name}]`)).join(" ");
      const asks = action.level === "confirm" ? " (asks the user first)" : "";
      return `- ${address}${args ? ` ${args}` : ""}: ${action.help}${asks}`;
    });
    this.disposers.push(
      this.ctx.tools.register({
        name: TOOL,
        description: [
          "Run one of figo's commands and get its result: check packs, icons, the exemplar library, the environment.",
          "Commands that cost money or change data ask the user first; a declined one returns so.",
          "Commands:",
          ...usage,
        ].join("\n"),
        parameters: {
          type: "object",
          properties: {
            command: { type: "string", description: "A command from the list, e.g. 'library list' or 'doctor'." },
            args: { type: "array", items: { type: "string" }, description: "Its arguments, as on the command line." },
          },
          required: ["command"],
        },
        output: {
          schema: {},
          render: (_args, value) => value?.blocks ?? [],
        },
        execute: async (params, exec) => {
          const found = this.catalog.all().find(({ address }) => address === String(params.command ?? "").trim());
          if (!found) {
            throw new Error(`no figo command ${JSON.stringify(params.command)}; see the list in the tool's description`);
          }
          const argv = await this.argv(found.action, read(found.action, params.args ?? []), exec.agent, exec.signal, false);
          const outcome = await this.run(found.action, argv, exec.agent, exec.signal, true);
          const text = outcome?.shown?.markdown || outcome?.error || "done";
          const blocks = [{ type: "text", text }];
          for (const path of outcome?.shown?.images ?? []) {
            try {
              const data = readFileSync(path);
              const ref = await this.ctx.attachments.saveImage({
                data: new Uint8Array(data),
                mediaType: "image/png",
                name: path,
              });
              blocks.push({ type: "image", attachment: ref });
            } catch {}
          }
          if (outcome && outcome.code !== 0 && outcome.code !== null) throw new Error(text);
          return { blocks };
        },
      }),
    );
  }
}
