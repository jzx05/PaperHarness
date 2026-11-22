# Exemplars

## Direction 1: `paperbanana-ref/ref_181`

![paperbanana-ref/ref_181](exemplar-1.png)

Composition: a wide two-band figure. A narrow input panel of coloured node dots sits at the left of a pale-blue main stage that reads left to right. A pale-green zoom-in inset below shows the key transformer module and is joined to its top-band card by two thin callout lines forming a funnel. A pale-yellow output panel sits at the bottom right. Visual vocabulary: graph nodes are flat filled circles in saturated blue, green and red; all-pair correlations are thin grey and dashed lines between many nodes; modules are offset card stacks with dotted perspective corners; MLP is a bold-outlined white box. Palette: pale zone fills (#EAF3FC blue, #E8F2E4 green, #FDF6E3 cream), saturated node colours, red as the single accent. Depth: flat tinted panels with thin navy outlines, depth only from offset card stacks. Text: sparse bold titles at the panel tops, short labels. Arrows: thin black orthogonal arrows; dashed callout lines to the inset.

Borrowed:

- Draw the input instances as a narrow left panel of flat filled circles, a few in saturated class colours and most in grey
- Draw the K diffusion layers as an offset stack of pale-blue cards with dotted perspective corners in the main band
- Open one diffusion layer in a large pale-green inset below the band, joined by two thin dashed callout lines forming a funnel
- Inside the inset, draw all-pair propagation as many thin grey lines between every pair of dots, with line thickness varying by weight
- Use very pale zone fills (blue, green, cream) with thin navy outlines and no shadows, plus one warm accent kept for the energy curve

## Direction 2: `figurebench-dev/2403.05026`

![figurebench-dev/2403.05026](exemplar-2.png)

Composition: a wide figure with a narrow input strip at the left and three equal panel columns, each topped by a large bold title and holding stacked sub-panels; the reading path runs left to right through the panels. Visual vocabulary: graph nodes are filled ellipses with no outline, each keeping its colour across every panel so instances can be followed; message passing is a stack of three thick-bordered planes; data are drawn as plots (bar charts, waveforms) under each node glyph; translucent mask overlays. Palette: very pale grey panel backgrounds (#F2F2F2) with no borders; node colours purple #7030A0, light blue, pale yellow, grey; data in blue #2E75B6; rose and teal for two semantic roles. Depth: almost flat; depth only from offset planes. Text: bold two-line panel titles, 2–3 word captions centred at the panel bottoms. Arrows: fat hollow block arrows between stages, thin light-grey curved arrows inside.

Borrowed:

- Draw three side-by-side panels on very pale grey with no borders, each with a large bold title on top: input instances, energy-constrained diffusion (widest), prediction
- Keep each instance dot the same colour in every panel so the reader can follow it from input to prediction
- Connect the panels with fat hollow block arrows
- Inside the diffusion panel, show the layer stack as three offset thick-bordered planes with dots and all-pair links on them
- Put a short 2–3 word caption centred under each drawn element

## Direction 3: `paperbanana-ref/ref_21`

![paperbanana-ref/ref_21](exemplar-3.png)

Composition: a 16:9 figure with a large dotted rounded frame showing one iteration's pipeline, columns read left to right, and two thick curved blue ribbon arrows outside the frame that close a loop from one iteration to the next. Visual vocabulary: tall grey pillars for models with small icons at their bases; light-cyan rounded chips with soft shadows for items; slim steel-blue horizontal bar charts for weights; dashed rounded rectangles as operation gates; small white score boxes, with a green check on the chosen one. Palette: medium blue #4a90d9 for the loop arrows and tabs, pale periwinkle card bodies, light cyan chips, navy outlines, red and green as accents. Depth: thick outlines, folder-tab headers, chip drop shadows, ribbon arrows with slight 3D shading. Text: bold titles in tabs, rotated labels on pillars. Arrows: none inside the pipeline (adjacency implies flow); only the two big curved loop arrows outside.

Borrowed:

- Draw one diffusion layer as a large dotted rounded frame whose parts read left to right without inner arrows: diffusivity inference, then state conservation and state propagation
- Close the layer-to-layer loop with one thick curved medium-blue ribbon arrow running from the updated states back to diffusivity inference, labelled 'next layer'
- Draw the weights as a slim steel-blue bar chart or heatmap, and instance states as small rounded chips or dots with soft drop shadows
- Put a bold title tab on the frame, and let the input enter the loop and the predictions leave it outside the frame

## Direction 4: `paperbanana-ref/ref_13`

![paperbanana-ref/ref_13](exemplar-4.png)

Composition: two full-width rounded bands stacked, about 2:1. The top band is a beige module pipeline read left to right; the bottom periwinkle band is the main data flow with image stacks at both ends and a hourglass network in the middle; thin lines cross between the bands to inject information, and a feedback line runs along the right edge. Visual vocabulary: tan rounded module boxes, strips of cells as vectors, offset tilted photo cards with soft shadows, slate-blue gradient trapezoids, flame icons on trainable parts. Palette: warm beige #F3E9E1 top band, pale periwinkle #EEF2FB bottom band, slate blues #A9BFDA, pastel cell fills, rust #C0573B as the single accent. Depth: rounded tinted bands without outlines, soft gradients on the network shapes, drop shadows on the card stacks. Text: sparse serif labels, band titles at top centre. Arrows: thin black orthogonal arrows plus wide short grey-blue block arrows for the main flow; vertical drops from the top band into the bottom band's slots.

Borrowed:

- Make two full-width rounded bands with no outlines: a pale periwinkle top band with the diffusion layers carrying the dataset from left to right, and a warm beige bottom band with the regularized energy curve falling under each layer
- Draw the input dataset and final states as offset point-cloud cards with soft drop shadows at the band's two ends
- Use wide short grey-blue block arrows between the layers in the top band
- Drop thin vertical lines from each layer to its point on the energy curve so the reader sees energy falling layer by layer
- Keep rust/orange as the single strong accent, used on the energy curve
