// A picture question in the TUI: options, number keys, and a preview of the
// selected candidate. The plain select stays for RPC and for questions without
// pictures; this is the interactive surface for the blueprint candidates.

import { readFileSync } from "node:fs";
import { basename, extname } from "node:path";
import type { Theme } from "@earendil-works/pi-coding-agent";
import {
	Image,
	matchesKey,
	truncateToWidth,
	wrapTextWithAnsi,
	type Component,
} from "@earendil-works/pi-tui";

export type PickerReply = "any" | "options_or_text" | "options" | "text";

/** The part of figo.ask.Question the picker needs (ui.ts's Question fits). */
export interface PickerQuestion {
	question: string;
	why: string;
	options: string[];
	recommended: number;
	images: string[];
	reply?: PickerReply;
}

export type PickerResult =
	| { kind: "option"; index: number }
	| { kind: "type" }
	| { kind: "done" }
	| { kind: "cancel" };

export interface PickerState {
	row: number;
	options: number;
	reply: PickerReply;
}

export type PickerAction =
	| { kind: "move"; row: number }
	| { kind: "choose"; row: number }
	| { kind: "cancel" };

const MIME: Record<string, string> = {
	".png": "image/png",
	".jpg": "image/jpeg",
	".jpeg": "image/jpeg",
	".webp": "image/webp",
};

/** The extra rows after the options, in display order. */
export function pickerExtras(reply: PickerReply): ("type" | "done")[] {
	const extra: ("type" | "done")[] = [];
	if (reply === "any" || reply === "options_or_text") extra.push("type");
	if (reply === "any") extra.push("done");
	return extra;
}

/** The action a key takes, or undefined for a key the picker ignores. */
export function pickerAction(
	data: string,
	state: PickerState,
): PickerAction | undefined {
	const extras = pickerExtras(state.reply);
	const rows = state.options + extras.length;
	if (!rows) return undefined;
	const row = Math.min(Math.max(state.row, 0), rows - 1);
	if (matchesKey(data, "escape")) return { kind: "cancel" };
	if (matchesKey(data, "up")) return { kind: "move", row: (row - 1 + rows) % rows };
	if (matchesKey(data, "down")) return { kind: "move", row: (row + 1) % rows };
	if (matchesKey(data, "enter")) return { kind: "choose", row };
	if (/^[1-9]$/.test(data)) {
		const index = Number(data) - 1;
		if (index < state.options) return { kind: "choose", row: index };
	}
	const key = data.toLowerCase();
	const typeRow = extras.indexOf("type");
	if (key === "t" && typeRow >= 0) {
		return { kind: "choose", row: state.options + typeRow };
	}
	const doneRow = extras.indexOf("done");
	if (key === "d" && doneRow >= 0) {
		return { kind: "choose", row: state.options + doneRow };
	}
	return undefined;
}

interface Picture {
	path: string;
	image?: Image;
	error?: string;
}

export class PicturePicker implements Component {
	private cursor: number;
	private readonly extras: ("type" | "done")[];
	private readonly pictures: Picture[];
	private readonly maxHeight: number;
	private readonly q: PickerQuestion;
	private readonly theme: Theme;
	private readonly done: (result: PickerResult) => void;
	private readonly terminalRows: number;

	constructor(
		q: PickerQuestion,
		theme: Theme,
		done: (result: PickerResult) => void,
		terminalRows: number,
	) {
		this.q = q;
		this.theme = theme;
		this.done = done;
		this.terminalRows = terminalRows;
		this.cursor =
			q.recommended >= 0 && q.recommended < q.options.length ? q.recommended : 0;
		this.extras = pickerExtras(q.reply ?? "any");
		this.maxHeight = Math.max(4, Math.min(12, terminalRows - 10));
		this.pictures = q.images.map((path) => {
			try {
				const data = readFileSync(path).toString("base64");
				const mime = MIME[extname(path).toLowerCase()] ?? "image/png";
				return {
					path,
					image: new Image(
						data,
						mime,
						{ fallbackColor: (text) => theme.fg("dim", text) },
						{ maxHeightCells: this.maxHeight, filename: path },
					),
				};
			} catch {
				return { path, error: `cannot read ${path}` };
			}
		});
	}

	handleInput(data: string): void {
		const action = pickerAction(data, {
			row: this.cursor,
			options: this.q.options.length,
			reply: this.q.reply ?? "any",
		});
		if (!action) return;
		if (action.kind === "move") {
			this.cursor = action.row;
			return;
		}
		if (action.kind === "cancel") {
			this.done({ kind: "cancel" });
			return;
		}
		if (action.row < this.q.options.length) {
			this.done({ kind: "option", index: action.row });
		} else {
			const extra = this.extras[action.row - this.q.options.length];
			this.done(extra === "type" ? { kind: "type" } : { kind: "done" });
		}
	}

	render(width: number): readonly string[] {
		const lines: string[] = [];
		const head = wrapTextWithAnsi(this.q.question.split(/\n\s*\n/)[0].trim(), width);
		for (const line of head.slice(0, 3)) {
			lines.push(this.theme.bold(this.theme.fg("accent", line)));
		}
		if (this.q.why) {
			lines.push(truncateToWidth(this.theme.fg("dim", this.q.why), width));
		}
		lines.push(truncateToWidth(this.theme.fg("dim", "─".repeat(width)), width));
		for (let index = 0; index < this.q.options.length; index++) {
			const selected = index === this.cursor;
			const recommended = index === this.q.recommended ? "  (recommended)" : "";
			const label = `${index + 1}. ${this.q.options[index]}${recommended}`;
			lines.push(
				truncateToWidth(
					`${selected ? this.theme.fg("accent", "▶ ") : "  "}${
						selected ? this.theme.bold(label) : label
					}`,
					width,
				),
			);
		}
		for (let index = 0; index < this.extras.length; index++) {
			const selected = this.q.options.length + index === this.cursor;
			const label =
				this.extras[index] === "type"
					? "t. Type an answer…"
					: "d. Done: take the recommendations for the rest";
			lines.push(
				truncateToWidth(
					`${selected ? this.theme.fg("accent", "▶ ") : "  "}${
						selected ? this.theme.bold(label) : label
					}`,
					width,
				),
			);
		}
		lines.push(truncateToWidth(this.theme.fg("dim", "─".repeat(width)), width));

		const selected =
			this.cursor < this.q.options.length ? this.cursor : this.q.recommended;
		const picture = this.pictures[selected] ?? this.pictures[0];
		if (picture) {
			lines.push(truncateToWidth(this.theme.fg("dim", basename(picture.path)), width));
			if (picture.image) {
				const room = Math.max(3, this.terminalRows - lines.length - 2);
				lines.push(...picture.image.render(width).slice(0, room));
			} else if (picture.error) {
				lines.push(truncateToWidth(this.theme.fg("error", picture.error), width));
			}
		}
		lines.push(
			truncateToWidth(
				this.theme.fg("dim", "↑↓ move · 1-9 jump · Enter choose · Esc cancel"),
				width,
			),
		);
		return lines.slice(0, Math.max(1, this.terminalRows - 1));
	}

	invalidate(): void {
		for (const picture of this.pictures) picture.image?.invalidate();
	}
}
