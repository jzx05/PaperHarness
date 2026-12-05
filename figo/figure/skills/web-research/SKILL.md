---
name: web-research
description: "Search the web for related papers and how their figures draw the method: baselines, the same task, the same data. Use whenever the paper leaves open how something looks or what a baseline contains, before guessing or asking the user."
metadata:
  phases: spec, style
---

# Web research: look at how others drew it

The paper says what the method is; it rarely says how to draw it. Related
papers, especially the baselines it compares with, show how their authors
drew the same robots, data, and modules, and that is the best guide to a rich,
recognizable figure.

## When to search

- The paper names a baseline or an earlier method the figure shows (a
  comparison panel, "the original X"): find that paper and look at its
  method figure.
- You are unsure how a part looks: the robot, the scene, the sensor, the
  data (a point cloud, a trajectory, an equivariant feature map).
- You want a picture idea for the key mechanism and the paper has no figure
  of it.

Do not search for what the paper already states. Search before you ask the
user a question the web can answer; ask what only the user knows.

## How

1. **Find papers** with `web_search(query, kind="papers")`: OpenAlex returns
   titles, years, venues, landing pages, and open PDFs. Search for a
   baseline's name or the method's terms.
2. **Find pages** with `web_search(query, kind="pages")` when you need a
   project page or a paper's HTML page; it answers from Bing.
3. **Open a result** with `web_fetch`: the page is saved under `notes/web/`
   and its text comes back. An image URL is saved and shown to you, so you can
   look at the figure itself.
4. **Read text** of a page when you need a fact; keep it short.

When the run also has MCP search tools (`mcp__*`), use them first for pages:
they answer in one call. figo's own tools above are always there.

## What to take, and what to write down

- **Drawing ideas** (how a robot, a scene, a feature map, a comparison is
  drawn; what makes a figure rich) go straight into the summary's `Drawing`
  and the image prompts. Describe them in your own words; never copy another
  figure's layout whole, its labels, or its text.
- **Content** the paper does not state (a module of a baseline, how a
  baseline is wired) may enter the figure only through the summary: write it
  there with its source and list it under `## Assumptions`, so the user
  confirms it. In the spec, its `ref` is `web:<n>`.
- Keep `notes/sources.md`: one line per source used, `<n>. <title> — <url> —
  what you took`.

## In the style session

The spec is frozen; the web cannot change which components the figure has.
Look up how other papers draw this layout when the library is thin, but the
style contract still cites only the library figures in the set.

## Done

Every baseline the figure draws has been looked up, every part you were
unsure how to draw has a picture idea from a real figure or the paper, and
every web fact the figure uses is in `notes/sources.md` and, if it is
content, confirmed in the summary.
