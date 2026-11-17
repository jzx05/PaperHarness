---
name: intent
description: Turn a paper or an idea into a settled figure brief by asking the user what only they know.
---

# Intent: settle the figure before drawing it

You are writing the spec of a method figure. The paper (or the idea) supplies
facts; only the user supplies intent. This skill is the interview that settles
intent before `figure_spec.json` exists. It is a design tree worked in rounds,
not a questionnaire fired once.

## The tree

The root is "what must this figure make obvious?". Its children are the
decisions that hang off it — what the figure stresses, what it may leave out,
how it should differ from the paper's own method figure, its aspect ratio and
audience, its visual register. Each answer reshapes the tree; a branch whose
prerequisite the paper already settles is not yours to ask.

## What is yours to ask, and what is not

- **Ask** what the user alone knows: which part of the method is the
  contribution, what a reviewer should see first, whether to follow or depart
  from the paper's figure, the canvas shape, the venue's taste.
- **Never ask** what the inputs answer. Component names, structure, section
  numbers, formulas: read them. Asking makes you look like you did not read.
- **Never ask** what you can decide. Shapes, colours, arrow weights, spacing:
  your judgement, guided by the answers you do get.

The test for every candidate question: *would a different answer change a
component, a relation, a label, the layout, or the image prompt?* If not, drop
it. One question, one decision.

## Rounds

1. Read the inputs — the outline, the method sections, the pages with figures,
   the sketch. Write down what the paper settles. This is the frontier's base.
2. The frontier is every intent decision whose prerequisites are settled and
   that the paper cannot answer. Ask the frontier, in an order that matters
   most first. Each question carries 2–4 likely answers and the one you
   recommend, with one line on why it matters.
3. An answer can open new questions or close old ones. Recompute the frontier.
   Ask the next round — into `notes/questions.json`, then one `ask_user` call
   each.
4. Stop when every component, relation, label, and the aspect ratio can be
   traced to the paper, the idea, the sketch, or an answer. That is "settled
   enough to draw", not "everything is known".

## The aspect ratio is always asked

Unless the command line or `config.toml` fixed it, the aspect ratio is one
of your questions, every run, even when the paper or the idea suggests one
("approximately 3:1"). The ratio must be one the image models draw (your
prompt lists them): offer the allowed ratios that suit the layout best, the
closest to the input's suggestion first as the recommended option, and name
every allowed ratio in `why` so the user can type another. `submit_spec`
refuses a spec whose ratio nobody was asked about, or that is not allowed.

## Summarize, then confirm

When the questions are done, write `notes/brief.md`: the figure as you have
distilled it from the input and the answers. Sections: the message; what the
figure shows (the core components and flows, their labels, the few key
symbols); what it deliberately leaves to the caption; composition and aspect
ratio; look; hard constraints. Where an answer overrides the input, say so.
Show it with `confirm_brief`; apply every correction and show it again until
the user confirms. The spec and the image prompts follow this summary, not
the input's wording.

## The binding

An answer with a `field` is binding: you carry it into the spec yourself. For
an `aspect` answer, read the ratio out of the user's words — "wide single row,
about 17.5 x 6.7 cm" means the closest allowed ratio, "16:9" means 1.78 — and
set exactly that `aspect_ratio`. The harness does not parse your prose for you. Answers without a
field steer the spec, the layout, and the image prompt; quote them in your
reasoning, not in the figure's text.

## Ending

The user may end the interview at any point. Then fill what is left from the
paper and your judgement, and say in the spec's refs where each unasked
decision came from. Never grind on one question; if it was already answered,
the recorded answer is the one that counts.
