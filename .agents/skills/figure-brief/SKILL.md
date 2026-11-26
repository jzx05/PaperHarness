---
name: figure-brief
description: Interview the user about a method figure they want, in rounds of numbered questions with recommended answers, and write a complete English brief (with a distilled image prompt) that `/figo-paper <brief.md>` takes as its idea. Use when the user wants to plan a figure, says "grill me about the figure", or brings a rough or long image prompt to refine.
---

# Figure brief

figo asks a few questions itself (the spec session's `intent` skill). A
planning conversation here goes deeper and costs far less to iterate. The
result is one Markdown file the user runs with `/figo-paper <brief.md>`; the spec
session treats it as the user's intent and distills it into the image
prompts (`figo/figure/skills/image-prompt/SKILL.md`).

Talk with the user in the language they write in. Write the brief in English:
everything that reaches the figure is English.

## 1. Read before asking

- The paper, if there is one: the method section, its own method figure,
  the symbols it uses. Look facts up yourself; never ask what the paper
  answers.
- Any prompt or sketch the user brings. A long prompt is their intent: keep
  its message and hard constraints, and help distill the rest.

Done reading when you can name the method, its own figure, the symbols it
uses, and every hard constraint in the prompt before the first question.

## 2. Ask in rounds

Treat the decisions as a tree. Each round, ask every question whose
prerequisites are settled: numbered, 2–4 options each, your recommendation
first and phrased so "yes" accepts it. Wait for the answers, then work out
the next round.

The branches, roughly in order:

1. **Message**: what a reader must get in five seconds; which parts are the
   contribution and which are unchanged background.
2. **Content**: which components and arrows appear, what is left to the
   caption; which formulas, exactly.
3. **Composition**: reading direction, panels or rows, and the aspect ratio,
   one of `[image] aspects` in `config.toml` (21:9 is the widest, for a
   full-width pipeline; printed width is usually 17.5 cm).
4. **Look**: palette and what each hue means; icons and small illustrations
   (photos, heatmaps, plots); what must be pale, dashed, or crossed out.
5. **Exclusions**: what must not appear or be implied (a learned module that
   does not exist, a dynamic decision that is fixed, decorative clutter).
6. **Density**: fewer, shorter labels and only the key symbols; what the
   caption can say stays off the figure.

Stop when every component, arrow, label, color meaning, and the ratio traces
to the paper or an answer. Don't ask about what the agent decides (spacing,
stroke widths).

## 3. Write the brief

If the user names no path, save `notes/<name>-brief.md` in their paper
project, never inside `packs/`. Sections:

1. **Context**: one paragraph with the paper, the figure's message, the
   venue.
2. **Decisions**: one bullet each, with the answer that settled it.
3. **Image prompt**: distilled in the spirit of the `image-prompt` skill and
   `figo/figure/guides/image_system.md`: the method's core, short labels, only key
   symbols, what each part is drawn as (not palette or depth: the style
   layer owns the look). Not everything the paper says.

Show the brief, apply the user's corrections, then give the command:

```text
/figo-paper <brief.md> --aspect <W:H>
```
