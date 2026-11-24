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
