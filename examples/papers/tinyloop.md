# TinyLoop: A Toy Planner–Critic Pipeline

> Synthetic example paper for PaperHarness demos and tests. The method, names,
> and numbers are invented and describe no real system.

## Abstract

TinyLoop turns an observation into an action through three learned modules: an
Encoder, a Planner, and a Critic. The Critic scores candidate plans and feeds a
correction signal back to the Planner until the score passes a threshold.

## Introduction

Closed-loop planners revise their outputs using an internal critic. TinyLoop is
a minimal instance of this pattern, used here only to illustrate figure
generation.

## Method

TinyLoop has three modules connected in a loop.

### Encoder

The Encoder maps the raw observation to a latent state.

### Planner

The Planner reads the latent state and proposes a candidate plan.

### Critic

The Critic scores the candidate plan. If the score is below the threshold, it
sends a correction signal back to the Planner; otherwise the plan is emitted as
the action.

## Experiments

We do not report experiments; this paper exists to exercise the harness.
