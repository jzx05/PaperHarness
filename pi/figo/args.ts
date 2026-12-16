// Command arguments as the user types or pastes them.

/** Drop one pair of matching quotes around `text`, as a shell would: a path
 * copied from a file manager or terminal often comes quoted. */
export function unquote(text: string): string {
	return text.replace(/^(["'])(.*)\1$/s, "$2");
}

/** Split command arguments, keeping quoted parts (paths with spaces) whole. */
export function split(args: string): string[] {
	return (args.match(/"[^"]*"|'[^']*'|\S+/g) ?? []).map(unquote);
}

/** What the user typed into a command's own input box, as one argument. A
 * whole command line pasted there (`/figo-edit "a b.png"`) loses the command,
 * which would otherwise reach figo as part of the path. */
export function typedInput(text: string | undefined, command: string): string {
	const typed = (text ?? "").trim();
	const prefix = `/${command}`;
	const rest = typed.startsWith(`${prefix} `) ? typed.slice(prefix.length).trim() : typed;
	return unquote(rest).trim();
}
