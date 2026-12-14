// The footer: pi's own three lines, minus the git branch, plus one figo line.
// The figo line holds the mode; a running task shows itself in the run strip
// above the editor (strip.ts), so the footer does not repeat it.
//
// pi exports FooterComponent but not the AgentSession it reads, and the
// extension only has ExtensionContext. The adapter below supplies the six
// session-manager reads and four session fields the footer uses, so pi's
// token, context, model and thinking layout stay exact instead of being
// reimplemented. pi is pinned to 1.10.0 (figo doctor checks it).

import { FooterComponent, type ExtensionContext } from "@earendil-works/pi-coding-agent";
import { visibleWidth } from "@earendil-works/pi-tui";

/** What the figo line shows. */
export interface FooterLineState {
	mode: "manual" | "auto";
}

export interface FooterOptions {
	job?: string;
	others?: string[];
	/** The terminal width; the job tail and other statuses are dropped before the mode. */
	width?: number;
	/** Theme colors; the default is plain text, which the tests use. */
	paint?: (style: "warning" | "dim", text: string) => string;
}

/** The key that switches the mode, and the indicator that says what it does.
 * F2 is free in pi, survives SSH, and is not composed into text on macOS.
 * Shift+Tab belongs to pi's thinking level; Alt+M types a character on macOS
 * unless Option is configured as Meta; Ctrl combos arrive as control codes. */
export const MODE_KEY = "f2";

export function modeLabel(mode: "manual" | "auto"): string {
	return mode === "auto" ? `⏵⏵ auto mode · ${MODE_KEY} to switch` : `⏸ manual mode · ${MODE_KEY} to switch`;
}

/** Control characters become spaces; the footer is one line. */
function clean(text: string): string {
	return text
		.replace(/[\r\n\t]+/g, " ")
		.replace(/\s+/g, " ")
		.trim();
}

/** The figo line: the mode, then a background command's job, then other statuses. */
export function figoLine(state: FooterLineState, options: FooterOptions = {}): string {
	const { job, others = [], width = 100, paint = (_style, text) => text } = options;
	let line = paint(state.mode === "auto" ? "warning" : "dim", modeLabel(state.mode));
	const add = (text: string) => {
		if (visibleWidth(line + text) <= width) line += text;
	};
	const tail = job && clean(job);
	if (tail) add(paint("dim", `   ${tail}`));
	// Other extensions' statuses are trusted and may carry their own colors.
	for (const text of others) add(`   ${text}`);
	return line;
}

function safe<T>(read: () => T, fallback: T): T {
	try {
		return read();
	} catch {
		// /reload and /new invalidate ctx; the old footer can still be asked to
		// draw one frame before pi replaces it. A stale frame is better than an
		// exception in the TUI.
		return fallback;
	}
}

/** The few session fields FooterComponent reads; ReadonlySessionManager lacks getEntryCount. */
function sessionFor(ctx: ExtensionContext): any {
	const manager = ctx.sessionManager;
	return {
		sessionManager: {
			getCwd: () => safe(() => manager.getCwd(), ""),
			getSessionId: () => safe(() => manager.getSessionId(), ""),
			getLeafId: () => safe(() => manager.getLeafId(), null),
			getEntries: () => safe(() => manager.getEntries(), []),
			getSessionName: () => safe(() => manager.getSessionName(), undefined),
			getEntryCount: () => safe(() => manager.getEntries().length, 0),
		},
		// ExtensionContext reads model and thinking level through live getters;
		// keep them live here so /model changes show up without a reload.
		get state() {
			return {
				model: safe(() => ctx.model, undefined),
				thinkingLevel: safe(() => ctx.thinkingLevel, undefined),
			};
		},
		get model() {
			return safe(() => ctx.model, undefined);
		},
		routedModel: undefined,
		modelRuntime: { isUsingSubscription: () => false },
		getContextUsage: () => safe(() => ctx.getContextUsage(), undefined),
	};
}

/** Replace pi's footer with one that keeps its layout and drops the branch. */
export function installFooter(
	ctx: ExtensionContext,
	state: () => FooterLineState,
): void {
	if (ctx.mode !== "tui") return;
	ctx.ui.setFooter((view, theme, footerData) => {
		const session = sessionFor(ctx);
		// The wrapped provider hides the branch and folds every figo status into
		// one line; other extensions' statuses keep their place after it.
		const data = {
			getGitBranch: () => null,
			getExtensionStatuses: () => {
				const statuses = safe(() => footerData.getExtensionStatuses(), new Map());
				const others = [...statuses.entries()]
					.filter(([key]) => !key.startsWith("figo-"))
					.map(([, text]) => text);
				const line = figoLine(state(), {
					job: statuses.get("figo-job"),
					others,
					width: view.terminal.columns,
					paint: (style, text) => theme.fg(style, text),
				});
				return new Map([["figo", line]]);
			},
			getAvailableProviderCount: () => safe(() => footerData.getAvailableProviderCount(), 0),
		};
		return new FooterComponent(session, data as any);
	});
}
