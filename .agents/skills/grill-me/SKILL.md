---
name: grill-me
description: Stress-test a plan or design with a relentless, decision-by-decision interview.
disable-model-invocation: true
---

# Grill a design

Interview the user until the design is settled. The unit is a **decision**,
not a topic: each question must be one the user owns, and each answer must
change what the next step does.

For a method-figure brief, use the project's `figure-brief` and `intent`
patterns; this skill is the general design version.

## 1. Read before asking

Read the code, docs, tests, and the request first. Facts are your job: never
ask the user what the repo can answer.

Name the decision in one sentence before branching, and settle ambiguous
terms first. "Length" can mean a head's length, a route's length, or a
parameter; a question built on the wrong reading wastes a round.

Done reading when you can state the goal, the constraints already fixed, the
current behavior, and the decisions that remain.

## 2. Build the tree

The root is the goal. Its children are the decisions that hang off it. Ask
only what depends on decisions already settled; a branch whose prerequisite
is still open belongs to a later round.

Do not ask what the agent should decide: naming, spacing, file layout,
implementation details, and anything the user has already delegated. Those
are your recommendation, not a question.

## 3. Ask in rounds

Each round, ask the **3 to 5 highest-impact** open questions, numbered, with
2–4 concrete options each. Put your recommendation first and say why it
matters. For a yes/no question, "yes" accepts the recommendation; for a
multiple-choice question, name the recommended option explicitly.

Then wait. Before the next round, restate the decisions settled so far and
flag any answer that contradicts an earlier one or an explicit goal. Resolve
the contradiction before opening new branches.

If an answer makes the remaining branches low-impact, stop instead of
grinding. If the user says "enough" or accepts the current assumptions, stop
and record them.

## 4. Close

Stop when every remaining branch either is settled or cannot change the next
action. Do not implement before the user confirms this shared understanding.

Write a short decision record in the reply:

- **Goal**: one sentence.
- **Settled**: the decisions that now bind the work.
- **Rejected**: options ruled out and why.
- **Open**: assumptions or low-impact branches still unsettled.
- **Next**: the first concrete action.

Ask the user to confirm the record. Only then act.
