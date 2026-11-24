## Applies when
A stacked-rows blueprint (a concept band above a method band) whose spec has relations the blueprint draws without an arrow (e.g. a "vs." between two side-by-side drawings, or a module whose arrow is intercepted by a shared operator before reaching its loss).

## Does not apply
When the two ends really touch (cards abutting): there `implied` with `by: adjacent` is accepted.

## Recipe
1. `implied` with `adjacent` is rejected by preview_layout once the frames are more than a small gap apart; use a real edge instead.
2. For a comparison relation ("vs."), draw a thin, dashed, gray, headless edge between the two drawings, with its label box on the blueprint's "vs." text: it reads like the blueprint.
3. For a module→loss relation whose blueprint arrow is intercepted by an operator, route a thinner extra arrow over the operator's title (up, across, down into the loss's top). Keep the blueprint's arrow into the operator as an `extra` edge.
4. After compiling: shrink the oversized arrowhead markers (~16 units), set big rx on group frames back to ~11, and add the grey title tab rects after each group frame.
5. When the compiler paints spec-like words out of a crop (e.g. "1 vs 2" grids), re-place the crop with place_crop so the words stay in the picture.
