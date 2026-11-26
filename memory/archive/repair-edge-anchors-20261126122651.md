## Applies when

A relation group contains an intermediate-state glyph with its own path, and redrawing the arrow unexpectedly causes endpoint-distance errors.

## Does not apply

A simple relation group containing only its arrow path.

## Recipe

Keep the actual relation path first in the edge group. The arrow tool may append the new path after an existing decorative glyph, causing the glyph's path to be measured as the relation. Reorder the generated arrow path before the glyph without modifying the generated marker. The glyph can then cover the middle of the line while the relation retains the correct source and target anchors.
