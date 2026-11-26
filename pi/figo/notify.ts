// A native notification when a long figo run needs the user, fails, or ends.
// The terminal is not always in front, so the title alone is not enough.
//
// The protocols follow pi's notify example: Windows Terminal on WSL gets a
// toast, Kitty OSC 99, most other terminals OSC 777, and terminals known not
// to show those get a bell. Nothing is written from RPC mode: stdout there is
// the JSON protocol.

import { execFile } from "node:child_process";

export type Channel = "windows" | "kitty" | "osc777" | "bell";

/** Which protocol this terminal understands. */
export function channel(env: NodeJS.ProcessEnv = process.env): Channel {
	if (env.WT_SESSION) return "windows";
	if (env.KITTY_WINDOW_ID) return "kitty";
	// VS Code's terminal and Apple's do not display OSC 777 reliably; a bell is
	// the honest fallback. Other terminals get OSC 777 and ignore it if unknown.
	if (env.TERM_PROGRAM === "vscode" || env.TERM_PROGRAM === "Apple_Terminal") {
		return "bell";
	}
	return "osc777";
}

/** One line, no control characters, short enough for a toast. */
export function clean(text: string, limit = 160): string {
	return text
		.replace(/[\r\n\t]+/g, " ")
		.replace(/[\x00-\x1f\x7f]/g, " ")
		.replace(/[\s;]+/g, " ")
		.trim()
		.slice(0, limit);
}

/** The PowerShell toast; the title and body are data, escaped into single-quoted strings. */
export function toastScript(title: string, body: string): string {
	const quote = (text: string) => `'${text.replace(/'/g, "''")}'`;
	const type = "Windows.UI.Notifications";
	const manager = `[${type}.ToastNotificationManager, ${type}, ContentType = WindowsRuntime]`;
	const template = `[${type}.ToastTemplateType]::ToastText02`;
	return [
		`${manager} > $null`,
		`$xml = [${type}.ToastNotificationManager]::GetTemplateContent(${template})`,
		`$texts = $xml.GetElementsByTagName('text')`,
		`$texts[0].AppendChild($xml.CreateTextNode(${quote(title)})) > $null`,
		`$texts[1].AppendChild($xml.CreateTextNode(${quote(body)})) > $null`,
		`[${type}.ToastNotificationManager]::CreateToastNotifier('figo').Show([${type}.ToastNotification]::new($xml))`,
	].join("; ");
}

/** Notify, and return the channel used (the tests read it). */
export function notify(
	title: string,
	body: string,
	env: NodeJS.ProcessEnv = process.env,
	write: (text: string) => void = (text) => process.stdout.write(text),
): Channel {
	const used = channel(env);
	const safeTitle = clean(title, 80);
	const safeBody = clean(body, 200);
	if (used === "windows") {
		execFile(
			"powershell.exe",
			["-NoProfile", "-Command", toastScript(safeTitle, safeBody)],
			() => {},
		);
	} else if (used === "kitty") {
		write(`\x1b]99;i=figo:d=0;${safeTitle}\x1b\\`);
		write(`\x1b]99;i=figo:p=body;${safeBody}\x1b\\`);
	} else if (used === "osc777") {
		write(`\x1b]777;notify;${safeTitle};${safeBody}\x07`);
	} else {
		write("\x07");
	}
	return used;
}
