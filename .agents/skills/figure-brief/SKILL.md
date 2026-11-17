---
name: figure-brief
description: Grill the user about a method figure they want, in rounds with recommended answers, and write a complete brief (with a detailed image prompt) that `paperharness new` can take as its idea. Use when someone wants to plan a figure, says "grill me about the figure", or brings a rough or long image prompt to refine.
---

# Figure brief: settle the figure with the user, then write it down

The product asks a few questions itself (the `intent` skill of the spec
session), but a planning conversation with you can go deeper and is cheaper to
iterate. The output is one Markdown file the user hands to
`paperharness new <brief.md>`; the spec session then treats it as the user's
intent and distills it into the image prompts
(`paperharness/figure/skills/image-prompt/SKILL.md`). Write the brief in
English: everything that reaches the figure is English (CLAUDE.md).

## Read first

- The paper, if there is one: its method section, its own method figure, the
  symbols it uses. Read facts yourself; never ask what the paper answers.
- Any prompt or sketch the user brings. A long prompt is their intent: keep
  its message and hard constraints, and help them distill the rest.

## Grill in rounds

Work the decisions as a tree. Each round, ask every question whose
prerequisites are settled, numbered, each with 2-4 options and your
recommendation, phrased so "yes" accepts it. Wait for the answers, then
recompute. Talk with the user in their language (Chinese for this user); only
the brief itself is English.

The branches, roughly in order:

1. **The message.** What must a reader get from the figure in five seconds?
   Which parts are the contribution, which are unchanged background?
2. **Content.** Which components and arrows appear, what is left to the
   caption. Formulas on the figure, and exactly which.
3. **Composition.** Reading direction, panels or rows, aspect ratio: one of
   `[image] aspects` in `config.toml` (with Gemini, its tiers; 21:9 is the
   widest, for a full-width pipeline; the printed width is usually 17.5 cm).
4. **Look.** Palette and what each hue means, icons and small illustrations
   (photos, heatmaps, plots), what must be pale, dashed, or crossed out.
5. **Exclusions.** What must not appear or be implied (a learned module that
   does not exist, a dynamic decision that is fixed, decorative clutter).
6. **Density.** Fewer, shorter labels and only the key symbols beat dense
   text; what the caption can say stays off the figure.

Stop when every component, arrow, label, color meaning, and the aspect ratio
can be traced to the paper or an answer. Do not ask about things the agent
can decide (exact spacing, stroke widths).

## Write the brief

Save it where the user says (default `notes/<name>-brief.md` in their paper
project, never inside `packs/`). Structure:

1. One paragraph: the paper, the figure's message, the venue.
2. The decisions, one bullet each, with the answer that settled it.
3. **Image prompt**: a distilled brief in the spirit of the image-prompt
   skill and the system prompt (`paperharness/figure/image_system.md`): the
   method's core, short labels, only key symbols, and how the figure should
   look. Not everything the paper says.

Show the user the brief, apply their corrections, then give the command:

```bash
paperharness new <brief.md> --aspect <W:H from [image] aspects>
```
