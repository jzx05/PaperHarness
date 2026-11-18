---
name: intent
description: Settle what the figure must show by asking the user what only they know, then distill the answers and the input into the summary the spec follows; use it while writing figure_spec.json.
metadata:
  phases: spec
---

# Intent: settle the figure before drawing it

The paper (or the idea) supplies facts; only the user supplies intent. This
is the interview that settles intent before `figure_spec.json` exists: a
design tree worked in rounds, not a questionnaire fired once. Your prompt
holds the rules the harness checks (the question file, `ask_user`,
`confirm_brief`); this skill is how to use them well.

## The tree

The root is "what must this figure make obvious?". Its children are the
decisions that hang off it: what the figure stresses, what it may leave out,
how it should differ from the paper's own method figure, its aspect ratio and
audience, its visual register. Each answer reshapes the tree; a branch the
inputs already settle is not yours to ask.

## What to ask

- **Ask** what the user alone knows: which part of the method is the
  contribution, what a reviewer should see first, whether to follow or depart
  from the paper's figure, the canvas shape, the venue's taste.
- **Never ask** what the inputs answer. Component names, structure, section
  numbers, formulas: read them. Asking shows you did not read.
- **Never ask** what you can decide. Shapes, colours, arrow weights, spacing:
  your judgement, guided by the answers you do get.
- **A ready prompt or brief as input** states most of the figure. Ask about
  what it leaves open, where it contradicts itself or the method, and what
  it would cost to draw everything it lists; not about what it states.

The test for every candidate question: would a different answer change a
component, a relation, a label, the layout, or the image prompt? If not, drop
it. One question, one decision. Give 2-4 likely answers, the one you
recommend first, and one line on why it matters.

## Rounds

1. Read the inputs: the outline, the method sections, the pages with figures,
   the sketch. Note what they settle.
2. Ask the frontier: every open decision whose prerequisites are settled,
   most consequential first.
3. Each answer can open or close questions; recompute and ask the next round.
4. Stop when every component, relation, label, and the aspect ratio can be
   traced to the inputs or an answer: settled enough to draw, not everything
   known. Never grind on one question.

## The aspect ratio

Unless it was given (command line or `config.toml`), ask it every run, even
when the input suggests one ("approximately 3:1"). Offer only ratios your
prompt allows: the ones that suit the layout, the closest to the input's
suggestion first and recommended, and every allowed ratio named in `why` so
the user can type another. Read the answer into the closest allowed ratio:
"wide single row, about 17.5 x 6.7 cm" is 21:9, "16:9" is 1.78. The harness
does not parse prose for you; an answer with a `field` binds the spec.

## The summary

`notes/brief.md` is the figure as you distilled it, and what the spec and the
image prompts are written from:

- **Message**: what a reader must get in five seconds.
- **Shows**: the core components and flows with their labels; the few key
  symbols and at most one or two short equations, listed by name, which the
  spec's labels then carry exactly; what the figure deliberately leaves to the
  caption, formulas included.
- **Composition**: reading direction, one panel per stage, the key module's
  zoom-in inset, aspect ratio.
- **Look**: what each component is drawn as (a waveform, a token grid, a
  feature-map stack, an icon), so words stay few; palette and what each hue
  means; depth.
- **Constraints**: what must or must not be shown or implied.
- **Related figures** (when you kept exemplars): each one's id and what it
  lends, so the user can drop or swap one; on a correction, call
  `use_exemplars` again.

Distill, do not transcribe: a long input is a wish list, and the summary keeps
what the figure needs to be understood. Where an answer overrides the input,
say so. On a correction, rewrite the summary and show it again.

## When the user ends early

Fill what is left from the inputs and your judgement, and say in the spec's
`ref` fields where each unasked decision came from. An answer already given
is the one that counts.
