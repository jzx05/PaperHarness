// A scripted model for tests/e2e_tests/test_pi_extension.py.
//
// Loaded next to the figo extension with `pi -e`, it registers the provider
// `faux` whose model `script` plays a short spec phase without a network: it
// lists the pack, reads a skill through figo, writes a note and has figo
// confirm it in the same response, tries to write outside the pack, then only
// answers in text, so the gate decides the end. With FIGO_FAUX_CALL set (a
// JSON {name, arguments}), it instead makes that one tool call, then answers.

import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { createFauxCore, fauxAssistantMessage, fauxToolCall } from "@earendil-works/pi-ai";

export default function (pi: ExtensionAPI): void {
	const faux = createFauxCore({ provider: "faux", models: [{ id: "script", input: ["text", "image"] }] });
	const call = process.env.FIGO_FAUX_CALL && JSON.parse(process.env.FIGO_FAUX_CALL);
	const steps = call
		? [fauxAssistantMessage(fauxToolCall(call.name, call.arguments), { stopReason: "toolUse" })]
		: [
		fauxAssistantMessage(fauxToolCall("ls", {}), { stopReason: "toolUse" }),
		fauxAssistantMessage(fauxToolCall("read_skill", { name: "intent" }), { stopReason: "toolUse" }),
		// One response that writes a file and has figo read it: the call order must hold.
		fauxAssistantMessage(
			[fauxToolCall("write", { path: "notes/brief.md", content: "# Brief\n" }), fauxToolCall("confirm_brief", {})],
			{ stopReason: "toolUse" },
		),
		fauxAssistantMessage(fauxToolCall("write", { path: "../outside.txt", content: "no" }), { stopReason: "toolUse" }),
			];
	// Once the script runs out, every reply ends the turn, so the gate decides.
	faux.setResponses([...steps, ...Array.from({ length: 20 }, () => fauxAssistantMessage("Done."))]);
	pi.registerProvider("faux", {
		api: faux.api,
		baseUrl: "http://faux.invalid",
		apiKey: "faux",
		streamSimple: faux.streamSimple,
		models: faux.models.map((model) => ({ ...model, cost: { input: 1, output: 1, cacheRead: 0, cacheWrite: 0 } })),
	} as any);
}
