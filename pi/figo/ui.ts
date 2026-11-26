// What the user sees of a figure task: questions, pictures, and notes.

import { readFileSync } from "node:fs";
import { extname } from "node:path";
import { type ExtensionAPI, type ExtensionContext, getMarkdownTheme } from "@earendil-works/pi-coding-agent";
import { Box, Image, Markdown, Text } from "@earendil-works/pi-tui";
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

/** A transcript entry the model never sees: a title, then lines, Markdown, or pictures. */
export interface Note {
	title: string;
	lines?: string[];
	markdown?: string;
	images?: string[];
}

export const NOTE = "figo-note";
/** Terminal rows a picture may take. */
const IMAGE_ROWS = 16;
const MIME: Record<string, string> = { ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp" };

export function registerRenderers(pi: ExtensionAPI): void {
	pi.registerEntryRenderer<Note>(NOTE, (entry, _options, theme) => {
		const note = entry.data;
		if (!note) return undefined;
		const box = new Box(1, 1, (text) => theme.bg("customMessageBg", text));
		box.addChild(new Text(theme.bold(theme.fg("accent", note.title))));
		for (const line of note.lines ?? []) box.addChild(new Text(line));
		if (note.markdown) box.addChild(new Markdown(note.markdown, 0, 0, getMarkdownTheme()));
		for (const path of note.images ?? []) {
			// The full path: where a terminal shows no picture, it still opens the file.
			box.addChild(new Text(theme.fg("dim", path)));
			try {
				const data = readFileSync(path).toString("base64");
				const mime = MIME[extname(path).toLowerCase()] ?? "image/png";
				box.addChild(new Image(data, mime, { fallbackColor: (s) => theme.fg("dim", s) }, { maxHeightCells: IMAGE_ROWS, filename: path }));
			} catch {
				box.addChild(new Text(theme.fg("error", `cannot read ${path}`)));
			}
		}
		return box;
	});
}

/** Where a resumed pack stands (figo.figure.pipeline.progress). */
export interface Progress {
	status: string;
	next: string;
	brief?: string;
	blueprint?: string;
	render?: string;
	sessions: { phase: string; elapsed_s?: number; gate_passed?: boolean | null; cost_usd?: number | null }[];
}

/** The recap a resumed pack opens with: the sessions so far, the brief, the blueprint, the latest render. */
export function progressNote(progress: Progress): Note {
	const sessions = progress.sessions.map((s) => {
		const gate = s.gate_passed == null ? "" : s.gate_passed ? ", gate passed" : ", gate failed";
		const cost = s.cost_usd ? `, $${s.cost_usd.toFixed(2)}` : "";
		return `${s.phase}: ${Math.round(s.elapsed_s ?? 0)} s${gate}${cost}`;
	});
	let brief = "";
	try {
		brief = progress.brief ? readFileSync(progress.brief, "utf-8").trim() : "";
	} catch {}
	return {
		title: "Where this task stands",
		lines: [`status: ${progress.status}`, ...sessions, `next: ${progress.next}`],
		markdown: brief || undefined,
		images: [progress.blueprint, progress.render].filter((path): path is string => Boolean(path)),
	};
}

export function note(pi: ExtensionAPI, value: Note): void {
	pi.appendEntry<Note>(NOTE, value);
}

const TYPE = "Type an answer…";
const DONE = "Done: take the recommendations for the rest";

/** Put one question to the user. Escape returns `{cancel}`; the caller decides
 * whether that cancels the run, and may reopen the question without showing
 * the same transcript notes again.
 *
 * The dialog holds only the question's first paragraph: one taller than the
 * screen can be neither scrolled nor answered. What follows it (the brief to
 * confirm, say) goes into the transcript, which scrolls, and an answer to such
 * a question is typed in the multi-line editor. */
export async function ask(
	pi: ExtensionAPI,
	ctx: ExtensionContext,
	q: Question,
	options: { notes?: boolean } = {},
): Promise<Reply> {
	const [head, ...rest] = q.question.split(/\n\s*\n/);
	const body = rest.join("\n\n").trim();
	const reply = q.reply ?? "any";
	// The picture picker shows the candidates itself; a transcript image strip
	// would duplicate them. RPC and picture-less questions keep the old flow.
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

/** The candidates while the image models draw them (blueprints, or edits): one line each, live above the editor. */
export class Drawing {
	private readonly lines = new Map<string, string>();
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
			this.lines.set(event.name, `✓ ${event.name} drawn`);
		} else {
			// The endpoint's message can run long; its first line says enough.
			const reason = (event.error ?? "").split("\n")[0].slice(0, 100);
			this.lines.set(event.name, `✗ ${event.name} attempt ${event.attempt} failed: ${reason}`);
		}
	}

	get progress(): string {
		return `${this.what} ${this.drawn}/${this.total}`;
	}

	render(): string[] {
		return [`Drawing ${this.total} ${this.what} candidates with ${this.models.join(", ")}…`, ...this.lines.values()];
	}
}
