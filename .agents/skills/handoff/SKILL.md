---
name: handoff
description: Compact the current pi conversation into a handoff document so a fresh session, or Claude Code for development and tests, can continue the work. Use when the user says "handoff", is about to switch sessions, or wants to continue later or elsewhere.
disable-model-invocation: true
license: MIT (adapted from Matt Pocock's handoff; see LICENSE)
---

# Handoff

Write a document that lets a fresh agent continue without this
conversation. Text after `/skill:handoff` names what the next session will
focus on; tailor the document to it.

## Where it goes

- Work on one figure: `packs/<pack>/notes/handoff-<YYYYMMDD-HHMM>.md`.
  Packs are git-ignored, and that is where the next session looks.
- Work for the development side (a code fix, its tests, a refactor):
  `/tmp/figo-handoff-<YYYYMMDD-HHMM>.md`, written for Claude Code.

Print the path at the end.

## Contents

1. **Goal**: one or two sentences.
2. **Done**: what changed, with paths.
3. **Left**: open items, the next concrete step first.
4. **Decisions**: what was decided and why; what was tried and ruled out.
5. **Hidden state**: what the next agent can't see: uncommitted changes
   (`git status`), a run still going, the pack's stage, questions waiting
   for the user.
6. **Evidence**: commands and results that matter, quoted briefly.
7. **Suggested skills**: which ones the next session should read (pi:
   `/skill:diagnose-run`, `/skill:run-figure`; Claude Code: `verify-change`,
   `pi-extension`, `add-task`).

Reference what other files already hold (docs, `pack.json`, `report.md`,
commits, diffs) by path instead of copying it. Redact API keys, relay
tokens, and personal details.
