# With a spec

A draw session's spec decides the content; the blueprint, the structure.

- Crop what is hard to redraw faithfully from an image model's drawing:
  photos, plots, scatter diagrams, waveforms, noise, 3D objects, small
  schematics with their own annotations. Grids, feature-map and layer
  stacks, and databases are parts.
- Match each spec component to the thing the blueprint draws for it: its
  `node`; a frame around components is a spec `group`; a box the spec has no
  component for is an `extra`.
- An arrow the spec has no relation for is `extra`: keep it. Give
  `label_box` only where the blueprint shows the relation's label; a label the
  blueprint lacks is not drawn. A relation the blueprint shows without an
  arrow (a part inside its stage, a card beside the next, an inset and its
  module) is `implied`, not a new arrow.
- In a crop, text the spec does not name stays in the picture; spec labels in
  it are painted out and written as SVG text.
- A spec component the blueprint omits goes in an empty spot near its
  neighbors, never on a drawn box. A misspelled label keeps its box; the
  compiler writes the spec's label.
