// What the user sees of a figure task: questions, pictures, and notes.

import { readFileSync } from "node:fs";
import { extname } from "node:path";
import { type ExtensionAPI, type ExtensionContext, getMarkdownTheme, type Theme } from "@earendil-works/pi-coding-agent";
import { type Component, Image, Markdown, visibleWidth, wrapTextWithAnsi } from "@earendil-works/pi-tui";
import { PicturePicker, type PickerResult } from "./picker.ts";

/** A question figo asks (figo.ask.Question). */
export interface Question {
	id: string;
	question: string;
	why: string;
	options: string[];
	recommended: number;
	images: string[];
	/** What answers it takes (figo/ask.py): `any` adds typing and done to the
	 * options, `options_or_text` typing only; `text` opens an input box at once,
	 * empty taking the recommended option. */
	reply?: "any" | "options_or_text" | "options" | "text";
}

/** The answer figo reads (BridgeAsker in figo/planner/pi.py). */
export type Reply =
	| { option: number; default?: boolean }
	| { text: string }
	| { cancel: true };

/** How a note reads at a glance: its rule and title take the tone's color.
 * `quiet` is one dim line without a rule (an answer, a minor fact). */
export type Tone = "info" | "success" | "warning" | "error" | "quiet";

/** A transcript entry the model never sees: a title, then facts, lines, Markdown, or pictures. */
export interface Note {
	title: string;
	tone?: Tone;
	/** What the note records, for readers of the session file: `summary` is a run's outcome. */
	kind?: "summary";
	/** Label and value pairs, shown as two aligned columns. */
	facts?: [string, string][];
	lines?: string[];
	markdown?: string;
	images?: string[];
}

export const NOTE = "figo-note";
/** Terminal rows a picture may take. */
const IMAGE_ROWS = 16;
/** Fact labels line up in a column at most this wide. */
const LABEL_MAX = 14;
const MIME: Record<string, string> = { ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp" };
const COLOR = { info: "accent", success: "success", warning: "warning", error: "error", quiet: "dim" } as const;

/** A note as a left rule in its tone's color, then its title, facts, text, and pictures. */
export class NoteView implements Component {
	private readonly note: Note;
	private readonly theme: Theme;
	private readonly markdown?: Markdown;
	private readonly images: (Image | string)[];

	constructor(note: Note, theme: Theme) {
		this.note = note;
		this.theme = theme;
		if (note.markdown) this.markdown = new Markdown(note.markdown, 0, 0, getMarkdownTheme());
		this.images = (note.images ?? []).map((path) => {
			try {
				const data = readFileSync(path).toString("base64");
				const mime = MIME[extname(path).toLowerCase()] ?? "image/png";
				return new Image(data, mime, { fallbackColor: (s) => theme.fg("dim", s) }, { maxHeightCells: IMAGE_ROWS, filename: path });
			} catch {
				return `cannot read ${path}`;
			}
		});
	}

	render(width: number): string[] {
		const { note, theme } = this;
		const tone = note.tone ?? "info";
		if (tone === "quiet") return ["", ...wrapTextWithAnsi(` ${theme.fg("dim", note.title)}`, width)];
		const inner = Math.max(10, width - 3);
		const body: string[] = [theme.bold(theme.fg(COLOR[tone], note.title))];
		const facts = note.facts ?? [];
		const column = Math.min(LABEL_MAX, Math.max(0, ...facts.map(([label]) => visibleWidth(label))));
		for (const [label, value] of facts) {
			const pad = " ".repeat(Math.max(1, column - visibleWidth(label) + 2));
			const wrapped = wrapTextWithAnsi(value, Math.max(10, inner - column - 2));
			body.push(theme.fg("dim", label) + pad + (wrapped[0] ?? ""));
			for (const more of wrapped.slice(1)) body.push(" ".repeat(column + 2) + more);
		}
		for (const line of note.lines ?? []) body.push(...wrapTextWithAnsi(line, inner));
		if (this.markdown) body.push("", ...this.markdown.render(inner));
		(note.images ?? []).forEach((path, index) => {
			// The full path: where a terminal shows no picture, it still opens the file.
			body.push(theme.fg("dim", path));
			const image = this.images[index];
			body.push(...(typeof image === "string" ? [theme.fg("error", image)] : image.render(inner)));
		});
		const rule = theme.fg(COLOR[tone], "│");
		return ["", ...body.map((line) => ` ${rule} ${line}`)];
	}

	invalidate(): void {
		this.markdown?.invalidate();
		for (const image of this.images) if (typeof image !== "string") image.invalidate();
	}
}

export function registerRenderers(pi: ExtensionAPI): void {
	pi.registerEntryRenderer<Note>(NOTE, (entry, _options, theme) =>
		entry.data ? new NoteView(entry.data, theme) : undefined,
	);
}

/** Where a resumed pack stands (figo.figure.pipeline.progress). */
export interface Progress {
	status: string;
	next: string;
	brief?: string;
	blueprint?: string;
	render?: string;
	/** An edit pack's kept choice: ``edit``, ``svg``, or ``both``. */
	mode?: string | null;
	/** Agent sessions; an edit's rounds carry their ``request`` instead of time and cost. */
	sessions: {
		phase: string;
		elapsed_s?: number;
		gate_passed?: boolean | null;
		cost_usd?: number | null;
		request?: string | null;
	}[];
}

/** An edit pack's kept choice, as the recap shows it. */
const MODES: Record<string, string> = {
	edit: "edit the image",
	svg: "reconstruct as SVG",
	both: "edit, then reconstruct as SVG",
};

/** The recap a resumed pack opens with: the sessions so far, the brief, the blueprint, the latest render. */
export function progressNote(progress: Progress): Note {
	const sessions = progress.sessions.map((s): [string, string] => {
		if (s.request != null) return [s.phase, `${s.request} (${s.gate_passed ? "kept" : "not kept"})`];
		const gate = s.gate_passed == null ? "" : s.gate_passed ? ", gate passed" : ", gate failed";
		const cost = s.cost_usd ? `, $${s.cost_usd.toFixed(2)}` : "";
		return [s.phase, `${Math.round(s.elapsed_s ?? 0)} s${gate}${cost}`];
	});
	let brief = "";
	try {
		brief = progress.brief ? readFileSync(progress.brief, "utf-8").trim() : "";
	} catch {}
	return {
		title: "Where this task stands",
		facts: [
			["status", progress.status.replace(/_/g, " ")],
			...(progress.mode ? [["mode", MODES[progress.mode] ?? progress.mode] as [string, string]] : []),
			...sessions,
			["next", progress.next],
		],
		markdown: brief || undefined,
		images: [progress.blueprint, progress.render].filter((path): path is string => Boolean(path)),
	};
}

export function note(pi: ExtensionAPI, value: Note): void {
	pi.appendEntry<Note>(NOTE, value);
}

const TYPE = "Type an answer…";
const DONE = "Done: take the recommendations for the rest";

/** The answer as one transcript line, so the record shows what was decided. */
function answered(pi: ExtensionAPI, q: Question, reply: Reply): Reply {
	let text: string | undefined;
	if ("option" in reply) text = q.options[reply.option];
	else if ("text" in reply) text = reply.text === "done" ? DONE : reply.text.split("\n")[0].slice(0, 120);
	if (text) note(pi, { title: `↳ ${text}`, tone: "quiet" });
	return reply;
}

/** Put one question to the user. Escape returns `{cancel}`; the caller decides
 * whether that cancels the run, and may reopen the question without showing
 * the same transcript notes again.
 *
 * The dialog holds only the question's first paragraph: one taller than the
 * screen can be neither scrolled nor answered. What follows it (the brief to
 * confirm, say) goes into the transcript, which scrolls, and an answer to such
 * a question is typed in the multi-line editor. Each answer is recorded as one
 * quiet line under the question. */
export async function ask(
	pi: ExtensionAPI,
	ctx: ExtensionContext,
	q: Question,
	options: { notes?: boolean } = {},
): Promise<Reply> {
	return answered(pi, q, await dialog(pi, ctx, q, options));
}

async function dialog(
	pi: ExtensionAPI,
	ctx: ExtensionContext,
	q: Question,
	options: { notes?: boolean },
): Promise<Reply> {
	const [head, ...rest] = q.question.split(/\n\s*\n/);
	const body = rest.join("\n\n").trim();
	const reply = q.reply ?? "any";
	// The picture picker shows the candidates itself; a transcript image strip
	// would duplicate them. RPC and picture-less questions use the transcript strip.
	const usePicker = ctx.mode === "tui" && q.images.length > 0 && q.options.length > 0 && reply !== "text";
	if (options.notes !== false) {
		if (body) note(pi, { title: head, markdown: body });
		if (q.images.length && !usePicker) note(pi, { title: q.images.length > 1 ? "Candidates" : "Picture", images: q.images });
	}
	const title = q.why ? `${head}\n${q.why}` : head;
	if (reply === "text") {
		const text = (await ctx.ui.input(title))?.trim();
		return text ? { text } : { cancel: true };
	}
	if (usePicker) {
		const picked = await ctx.ui.custom<PickerResult>((tui, theme, _keybindings, done) =>
			new PicturePicker(q, theme, done, tui.terminal.rows),
		);
		if (!picked || picked.kind === "cancel") return { cancel: true };
		if (picked.kind === "done") return { text: "done" };
		if (picked.kind === "type") {
			const typed = body ? await ctx.ui.editor(head) : await ctx.ui.input(head);
			const text = typed?.trim();
			return text ? { text } : { cancel: true };
		}
		return { option: picked.index };
	}
	const labels = q.options.map((option, i) => (i === q.recommended ? `${option}  (recommended)` : option));
	const extra = reply === "any" ? [TYPE, DONE] : reply === "options_or_text" ? [TYPE] : [];
	const choice = await ctx.ui.select(title, [...labels, ...extra]);
	if (choice === undefined) return { cancel: true };
	if (choice === DONE) return { text: "done" };
	if (choice === TYPE) {
		const typed = body ? await ctx.ui.editor(head) : await ctx.ui.input(head);
		const text = typed?.trim();
		return text ? { text } : { cancel: true };
	}
	return { option: labels.indexOf(choice) };
}

/** The candidates while the image models draw them (blueprints, or edits): one line each. */
export class Drawing {
	private readonly lines = new Map<string, { ok: boolean; text: string }>();
	private drawn = 0;
	private readonly total: number;
	private readonly models: string[];
	private readonly what: string;

	constructor(total: number, models: string[], what = "blueprint") {
		this.total = total;
		this.models = models;
		this.what = what;
	}

	/** A `candidate` event: a failed attempt, or a finished drawing. */
	update(event: { name: string; image?: string; attempt?: number; error?: string }): void {
		if (event.image) {
			this.drawn += 1;
			this.lines.set(event.name, { ok: true, text: `${event.name} drawn` });
		} else {
			// The endpoint's message can run long; its first line says enough.
			const reason = (event.error ?? "").split("\n")[0].slice(0, 100);
			this.lines.set(event.name, { ok: false, text: `${event.name} attempt ${event.attempt} failed: ${reason}` });
		}
	}

	get progress(): string {
		return `${this.what} ${this.drawn}/${this.total}`;
	}

	/** The heading, then one line per candidate; `paint` colors the marks. */
	render(paint: (tone: "success" | "error" | "dim", text: string) => string = (_tone, text) => text): string[] {
		const head = `Drawing ${this.total} ${this.what} candidates with ${this.models.join(", ")}…`;
		const lines = [...this.lines.values()].map(({ ok, text }) =>
			ok ? `${paint("success", "✓")} ${text}` : `${paint("error", "✗")} ${paint("dim", text)}`,
		);
		return [head, ...lines];
	}
}
