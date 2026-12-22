// Dialogs on DSH's user-questions service: a picker, an input box, a confirmation.
//
// DSH forwards questions to the browser as lossless JSON: a field whose value
// is undefined is rejected by the gateway, so absent fields are omitted.

let counter = 0;

async function askOne(ctx, agent, item, signal) {
  const id = `figo-${++counter}`;
  const question = { ...item, id };
  for (const key of Object.keys(question)) {
    if (question[key] === undefined) delete question[key];
  }
  const request = { questions: [question], agent };
  if (signal !== undefined) request.signal = signal;
  const answer = await ctx.userQuestions.ask(request);
  return answer.answers?.find((a) => a.id === id) ?? answer.answers?.[0];
}

/** Pick one of `labels`; undefined when the user dismisses the question. */
export async function select(ctx, agent, title, labels, signal) {
  try {
    const answer = await askOne(ctx, agent, { question: title, options: labels.map((label) => ({ label })) }, signal);
    const selected = answer?.selected?.[0];
    if (selected !== undefined && labels.includes(selected)) return selected;
    if (answer?.custom?.trim()) return answer.custom.trim();
    return undefined;
  } catch {
    return undefined;
  }
}

/** Ask for a line of text; undefined when left empty or dismissed. */
export async function input(ctx, agent, title, detail, signal) {
  try {
    const answer = await askOne(ctx, agent, { question: title, detail }, signal);
    const text = answer?.custom?.trim() || answer?.selected?.[0]?.trim();
    return text || undefined;
  } catch {
    return undefined;
  }
}

/** Ask a yes/no question. */
export async function confirm(ctx, agent, title, detail, signal) {
  const picked = await select(ctx, agent, title, ["Yes", "No"], signal);
  return picked === "Yes";
}

/** A question with figo's options and a free-text answer. */
export async function ask(ctx, agent, { question, detail, options }, signal) {
  return askOne(ctx, agent, { question, detail, options }, signal);
}
