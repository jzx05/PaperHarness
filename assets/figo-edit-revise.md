# Figo Edit: revise an image region by region

> Edit an existing image with a plan the user confirms; only the planned
> regions change.

## Abstract

The user asks for a change to an image. An agent reads the image and its OCR
text, plans exactly which regions change and what they should become, and asks
the user to confirm the plan. An image model repaints the image; only the
planned regions are pasted back, so every pixel outside them stays the
original's. A gate checks the move and the text, then a fresh model judges
whether each change was done. On failure the edit is replanned once; the user
keeps, discards, replans, or undoes. Every kept edit is a new version.

## Method

### Request

The input is a PNG or JPEG (or an existing edit pack). The user writes what
should change, naming the element by its text, for example: make the Encoder
box light blue.

### Plan session

The agent reads the current image, its OCR text and positions, and the
summaries of the edits kept so far. It writes `rounds/N/plan.json`: the
regions, the changes in each region, and the labels of the elements involved.
It asks the user when a word is ambiguous, previews the numbered regions, and
has the user confirm the plan with `confirm_plan`. The plan is frozen for the
round.

### Repaint and paste back

The image model (gpt-image) redraws the whole image from the plan's prompt. No
mask is sent, so the model still sees the surrounding pixels. Only the planned
regions are taken from its answer; every pixel outside them is the original's
by construction. The answer is aligned by the measured shift, feathered at the
region edges, and pasted back. Each attempt's raw answer, pasted image, model,
time, and findings are kept in the round's folder.

### Gate and user round

The gate checks the shift (a move past 2% of the image's long side fails) and,
for each change, the text it keeps and the text it writes. If the rules pass,
a fresh model session sees the before and after images with the regions marked
and judges each change. A failed drawing is replanned once from the failed
image; then the user chooses: keep it, keep it anyway, discard it, plan it
again with what went wrong, or undo the last kept edit. The next request starts
from the kept version.

## Figure brief

### Message

Only the planned regions change; everything outside them is the original.

### Shows

A left-to-right round: Request, Plan, Confirm, Repaint, Paste back, Gate,
Keep/Discard. A loop goes from Gate back to Plan when the edit fails. A
before/after pair with numbered regions shows that the outside pixels are
unchanged. A small inset shows the plan file: regions and their changes.

### Composition

Wide, 21:9. The round is the main row; the before/after pair sits below it,
aligned on the changed regions; the failure loop returns from Gate to Plan.
Keep the user confirmation as a small dialog between Plan and Repaint.

### Drawing

Draw the image as a framed picture with colored region outlines and numbers;
the plan as a small checklist; gpt-image as a paint roller or a model chip;
paste back as a patch being laid into the picture with the rest untouched; the
gate as a checklist; keep/discard as two buttons. Use red only for a failed
check.

### Constraints

Do not draw a mask: the design sends no mask. Show the unchanged outside
pixels explicitly. Do not invent a new model or a cloud; the image model is
gpt-image. Keep labels short: Request, Plan, Confirm, Repaint, Paste back,
Gate, Keep, Replan.
