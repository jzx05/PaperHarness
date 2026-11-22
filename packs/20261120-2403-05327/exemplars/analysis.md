# Exemplars

## Direction 1: `figurebench-dev/2403.19417`

![figurebench-dev/2403.19417](exemplar-1.png)

Wide two-band figure: top band (~35% height) is an unrolled diffusion sampling chain in a heavy grey frame, noise circle → repeated network blocks → output; bottom band holds a large zoomed panel of the network, joined by thin diagonal magnifier lines from the block's corners. Flat rectangles with dark outlines, pastel role colours (blue network, lavender diffuse, salmon transformer, mint tags, peach encoders), coloured title tab on the inset frame, token strips as data, serif italic math beside arrows, orthogonal black elbow arrows and one dashed arrow for skipped steps.

Borrowed:

- Draw the reverse-process chain V_T → … → V_t → V_{t-1} → … → V_0 as a calm top band with a dashed elbow arrow for the omitted steps
- Highlight the one f_θ block at step t and drop two thin diagonal magnifier lines from its corners to the large Denoising Block inset below
- Give the inset frame a thick coloured border with a filled title tab 'Denoising Block f_θ' in its top-left corner
- Use flat pastel role colours: one hue per Feature Extraction pair, salmon for the Local-Global-Cross Transformer, mint for Global Correlation, light grey pills for inputs
- Set symbols (V_t, V̂_init, V̂_pred) in serif italic beside the arrows they label

## Direction 2: `figurebench-dev/2403.04765`

![figurebench-dev/2403.04765](exemplar-2.png)

About 2.3:1, rounded thin-grey panels with large numbered titles, the key stage panel widest and split into dashed sub-frames 'First-Stage' / 'Second-Stage'. Rich 3D vocabulary: tilted tiled feature sheets in blue/pink for the two inputs, slanted slabs for CNNs, 3D bricks for tokens, green score-matrix grid, single red accent on the chosen match. Grey solid arrows inside panels, long dashed grey elbow connectors between panels, little text with serif math labels.

Borrowed:

- Frame each part (reverse process, initial estimation stage, refinement stage) as a rounded thin-grey panel with a short title at the top, the two denoising stages widest
- Keep source and target colour identity throughout: source point cloud and its features soft blue, target point cloud and its features soft orange
- Draw Feature Extraction outputs as tilted tiled feature sheets, a blue sheet layered with an orange one, and Global Correlation as a small green similarity-grid card
- Draw the Local-Global-Cross Transformer as columns of small 3D bricks with thin attention curves between them
- Use a single saturated accent only for the outputs V̂_init and V̂_pred; grey arrows inside panels, dashed grey connectors between panels

## Direction 3: `figurebench-dev/2407.11502`

![figurebench-dev/2407.11502](exemplar-3.png)

Landscape split by a thick dashed rule: upper detailed network region on borderless tinted zones (cool blue-grey vs warm grey) with bold stage titles, lower secondary filmstrip of denoising steps where images go from static noise to clean output with italic math captions and '…' gaps, small bar-icons for the network between frames. Flat pastels, thin black orthogonal arrows, few words.

Borrowed:

- Put the denoising block f_θ in the upper, larger band on two borderless tinted zones: a cool blue-grey zone for the initial estimation stage and a warm grey zone for the refinement stage, each titled in its corner
- Put the reverse process in the lower band as a filmstrip: random arrow fields V_T, V_t, V_{t-1} … V_0 progressively turning into a coherent flow field on the point cloud, with a small f_θ icon between frames and '…' for skipped steps
- Separate the bands with a thick dashed horizontal rule, and mark the expanded step with a vertical arrow up into the upper band
- Use thin black orthogonal arrows with small filled heads and italic math captions under each frame

## Direction 4: `figurebench-dev/2403.19474`

![figurebench-dev/2403.19474](exemplar-4.png)

Wide two-band figure with large saturated point-cloud renders as inputs and output, pastel rounded cards with thick long-dashed borders (sky blue, butter yellow, sage), feature embeddings as bars of 3D cubes, a small heatmap matrix, fat amber block arrows with dark outline placed in gaps, Z-shaped reading path, bold 1–3 word labels, no shadows.

Borrowed:

- Draw P_source and P_target as large dense point-cloud renders without frames, source in blue and target in orange
- Mirror the two branches: source branch above, target branch below, each Feature Extraction pair drawn as two identical cards facing each other, with the merging modules (Global Correlation, Local-Global-Cross Transformer) on the centre line
- Draw modules as pastel rounded cards with thick long-dashed borders; features as bars of small 3D cubes
- Use short fat amber block arrows with a thin dark outline for the main flow, placed in the gaps between elements
- Draw the final scene flow V̂_pred as the source point cloud with small coloured arrows pointing toward the target
