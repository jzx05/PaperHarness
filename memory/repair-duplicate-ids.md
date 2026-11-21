---
id: repair-duplicate-ids
kind: repair
check: duplicate_ids
status: published
title: Fixing duplicate_ids
evidence: 20261120-2403-05327-r016-r017-duplicate_ids
---

## Applies when

The gate reports `duplicate_ids` errors, such as:

- IDs must be unique.

## Does not apply

- The duplicate is a real second object: rename one id instead of deleting.

## Recipe

1. Duplicate `ph-*` ids inside formula `<svg>` blocks mean a formula was placed twice for one owner.
2. Find the `<svg ph-formula=... ph-owner=...>` blocks with the same owner and keep only the newest (the one the latest `place_formulas` wrote).
3. Delete the older blocks whole, from `<svg` to `</svg>`; never edit inside them.

## Evidence

- `20261120-2403-05327-r016-r017-duplicate_ids`: 20261120-2403-05327 r16 → r17 by `edit`
