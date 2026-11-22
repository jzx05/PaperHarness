# Exemplars

## Direction 1: `paperbanana-ref/ref_232`

![paperbanana-ref/ref_232](exemplar-1.png)

Composition: wide canvas split into flat light-grey panels with white gutters; small panels on the left, one tall dominant panel on the right reading top-down around a big central model bar; legend chip top-right. Visual vocabulary: photo cards with thick frames and drop shadows as inputs, flat pastel chips for data, one wide saturated rounded bar for the model with a huge label, a fanned stack of overlapping response cards alternating pink (wrong) and blue (correct) with a text snippet on the front card, a peach reward box. Palette: panel grey #E6E6E6, sky-blue accent #45AEE0 on the model, mint #DDF2D5, peach #FADCCB, pale blue #DCE8F5, salmon #F7AEB1 vs light blue #A9C8EA for wrong/correct, steel-blue arrows #1F5F86. Depth: flat panels, soft lower-right drop shadows on every chip, small radii, overlap of cards for depth. Text: bold top-left panel titles, 1-4 word chip labels. Arrows: thin straight steel-blue arrows, one dashed rectilinear feedback loop.

Borrowed:

- Draw Step 1 and Step 2 as two flat, borderless pale panels with bold titles at top left; Step 2 panel wider
- Draw the LLM in each panel as one wide saturated sky-blue rounded bar with a large bold 'LLM' label and a small robot icon
- Show candidate answers as a fanned stack of overlapping rounded cards, A1 '18' tinted salmon and A2 '2' tinted light blue, front card showing a short reasoning snippet
- Give every chip and card a soft lower-right drop shadow and small corner radius
- Use thin straight dark steel-blue arrows with small filled heads

## Direction 2: `paperbanana-ref/ref_218`

![paperbanana-ref/ref_218](exemplar-2.png)

Composition: top band holds the pipeline in two black-framed stages joined by a big orange chevron; a dash-dot leader drops from the key module to a cream dashed bottom zone that holds detail cards in columns — the zoom-in. Visual vocabulary: dashed rounded pastel modules with bold labels, corner clip-art icons (robot with speech bubble for the policy model), input card stacking a document icon and image icon, detail cards with white fill and solid dark rounded borders whose titles break the top border. Palette: warm yellow #FDDC6A, peach #F7C6A6, soft blue #A9C8E8, cream #FFF6D8 zone, burnt orange #D2691E accent for titles and chevrons, green #2DB84B for answers. Depth: mostly flat, hierarchy by frames; thick black rounded stage frames, dashed gold zone. Text: short bold serif labels, stage titles in orange on the frame border; bottom band denser. Arrows: huge chevron between stages, chunky block arrows within, thin lines for exchanges, dash-dot leader to inset.

Borrowed:

- Run the main band left to right: Question card, LLM block with robot icon, Candidate answers, an emphasized Backward Verification block, Final answer
- Open Backward Verification as a large cream dashed inset below the band, joined by a dash-dot leader, holding Rewritten conclusion, Condition Mask Verification, LLM re-prediction and Verification score as white cards with titles breaking their top border
- Put stage titles in burnt orange on the top edge of thick rounded frames, with a small doodle icon at the frame corner
- Use a big orange chevron between Step 1 and Step 2 and short chunky block arrows inside stages
- Use green text for the correct value matches and the winning answer

## Direction 3: `paperbanana-ref/ref_69`

![paperbanana-ref/ref_69](exemplar-3.png)

Composition: wide landscape split into horizontal bands by thin grey dashed rules, each band read left to right with a rounded stage badge at its left end; tables and small graphs carry weight. Visual vocabulary: text data as flat zebra-striped tables with ellipsis-trailing text, lilac Sankey-like ribbons for one-to-many expansion, purple-gradient 3D logo for the models, funnel icon for filtering, framed pool with check marks and crosses, blue Pass / salmon Fail outcome boxes, cartoon user with a thick-outlined speech bubble. Palette: white and greys, lilac #D8C4EC ribbons, sky blue #8FCFEA positive, salmon #F2A09A negative, pale cyan #E8F6FA badges, green True / red False text, indigo model logo. Depth: flat; only the model logo has gradient; moderate radii, no shadows. Text: large regular sans titles above elements, short labels. Arrows: thick short light-grey block arrows between steps, curved coloured arrows for pass/fail.

Borrowed:

- Stack two full-width bands separated by a thin grey dashed rule: 'Step 1: Forward Reasoning' on top, 'Step 2: Backward Verification' below, each with a pale cyan rounded badge at its left end
- Draw the LLM as the same gradient 3D model icon in the same column in both bands to show it is the same model
- Show the CoT prompts and masked conditions as small zebra-striped grey tables with short trailing text
- Use a lilac ribbon fanning from the LLM to the two candidate answers, and blue/salmon boxes for matched/unmatched predictions
- Use thick short light-grey block arrows between steps

## Direction 4: `paperbanana-ref/ref_21`

![paperbanana-ref/ref_21](exemplar-4.png)

Composition: wide ~16:9; top band holds two chat-style cards with folder-tab headers; the lower band is a large dotted rounded frame holding a left-to-right pipeline of narrow columns; two big curved blue ribbon arrows outside the frame close the loop from top cards into the pipeline and back. Visual vocabulary: models as tall grey pillars with rotated labels and a small robot icon at the base, tokens as light-cyan chips with bold words, candidate texts as wider cyan chips with red prefixes, scores as white blue-outlined boxes with a green check for the winner, operations as tall dashed gates with rotated text. Palette: medium blue #4a90d9 tabs and loop arrows, periwinkle #a9c8ec card bodies, cyan #8fd8f5 chips, grey pillars #a6a6a6, navy outlines #1f3a5f, red and green text accents. Depth: thick navy outlines, large radii, chip drop shadows, 3D-ish ribbon arrows. Text: moderate, bold tab titles, rotated labels. Arrows: no arrows inside the pipeline; only the two thick curved ribbon arrows.

Borrowed:

- Arrange the method as a closed loop: the forward path on top, a thick curved blue ribbon arrow on the right carrying the candidates down into the verification row, which runs back right-to-left and returns to the same LLM
- Draw the LLM as a tall grey pillar with a robot icon at its base, the single hub both paths pass through
- Show text snippets (question, rewritten conclusion, masked question) as periwinkle cards with dark-blue folder-tab headers and thick navy outlines
- Show predictions as small cyan chips and scores as white blue-outlined boxes, the winning score with a green check
- Mark the candidate value in red text inside the rewritten conclusion, and the masked 'X' in bright blue
