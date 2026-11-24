## Applies when

A spec relation runs to or from a part drawn inside an inset (a zoomed group), but the blueprint's arrow goes to or from the small module box that the inset opens up. The same applies when the spec component is drawn several times (a badge repeated in several panels) and only one copy can be the node. Also covers the related case of a component the blueprint draws nested inside another component.

## Does not apply

The arrow really reaches the part inside the inset; draw it directly. It also does not apply when the inset group is not declared to zoom that module in the layout.

## Recipe

- Keep the edge's id, but set `ph-from` / `ph-to` to the module's id (the node or extra that the inset zooms), not the part's id, and start or end the path on the module's frame. The checker accepts the module as standing for the part. If you keep the part's id there, it reports "ends N units away".
- Ending the path on the inset group's frame does not count.
- Several relations can share one drawn arrow: write one edge group per relation with the identical path.
- A component the blueprint draws inside another node (one layer inside a backbone) overlaps 100%. Instead, draw it as a small key/legend box beside the parent (inside the same panel), and let the callouts to its inset start there.
