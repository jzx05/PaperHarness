---
id: family-stacked-rows
kind: family
key: stacked_rows
status: verified
title: Drawing stacked_rows
evidence: run-20261120-134523, run-20261121-091220, run-20261123-105000, run-20261124-121502, run-20261124-155953, run-20261126-114730, run-20261126-123135
---

## Applies when

A stacked-rows blueprint where small components (token squares, slim bars, token strips) carry their names outside their drawn shape, and a module is drawn as several replicated cards (one per session/lane).

## Does not apply

Blueprints where every component's name sits inside its own box.

## Recipe

- In layout.json keep each small node's box tight on its shape and put its name in a `labels` entry; the compiler still writes the spec label inside the node, so in the SVG delete that inner text and give the outer label group `ph-owner` = the node (a node-owned label need not fit the frame).
- `implied` with `by: callout` needs ONE extra edge joining the two ends; a chain through an extra box does not count. Fold the in-between drawing (e.g. a feature-map stack, per-lane small outputs) into the source node's box and crop it, so the spec edge is a real arrow.
- `implied` by `adjacent` only works left-to-right in reading direction; for a part drawn below its predecessor, draw a short arrow instead.
- A replicated module: make the node one rect spanning all cards (light dashed outline), draw the cards as plain rects inside, one owned text per card; lane panels behind are plain decorative rects right after the group frame.
- Blueprint background bands that are not spec groups: draw them as plain rects (no ph-role), never as extras, or they overlap their nodes.

## Evidence

- `run-20261120-134523`
- `run-20261121-091220`
- `run-20261123-105000`
- `run-20261124-121502`
- `run-20261124-155953`
- `run-20261126-114730`
- `run-20261126-123135`
