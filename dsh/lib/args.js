// Command arguments as the user types or pastes them.

/** Drop one pair of matching quotes around `text`, as a shell would. */
export function unquote(text) {
  return text.replace(/^(["'])(.*)\1$/s, "$2");
}

/** Split command arguments, keeping quoted parts (paths with spaces) whole. */
export function split(args) {
  return (args.match(/"[^"]*"|'[^']*'|\S+/g) ?? []).map(unquote);
}

/** What the user typed into a command's own input box, as one argument. */
export function typedInput(text, command) {
  const typed = (text ?? "").trim();
  const prefix = `/${command}`;
  const rest = typed.startsWith(`${prefix} `) ? typed.slice(prefix.length).trim() : typed;
  return unquote(rest).trim();
}
