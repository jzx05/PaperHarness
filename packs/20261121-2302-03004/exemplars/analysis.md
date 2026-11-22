# Exemplars

## Direction 1: `paperbanana-ref/ref_104`

![paperbanana-ref/ref_104](exemplar-1.png)

Two stacked dashed-border bands, pre-training on top and downstream transfer below, each a left-to-right chain of small illustrated blocks (data thumbnails, backbone trapezoid, head, loss) joined by bold arrows, with a legend of learnable versus frozen icons in the corner. A red transfer arrow links the bands. Palette is soft pastels with orange highlights; text is short labels beside blocks. This maps well to base session band over incremental session band.

Borrowed:

- two full-width dashed-frame bands, base session above incremental session
- legend chip for trainable (flame) versus frozen (snowflake) modules
- a bold coloured arrow linking the bands to show what carries over
- trapezoid backbone blocks with small image thumbnails as input

## Direction 2: `figurebench-dev/2401.08977`

![figurebench-dev/2401.08977](exemplar-2.png)

A method-shaped figure built around a central block with several branches radiating to the right, each branch with small bar-chart illustrations and arrows in both directions, plus a legend row at the bottom. The geometry follows the method's own structure rather than a linear chain. Pale fills with a few saturated accents, little text. Useful for a hub design with the ETF classifier at the centre and the two sessions feeding it from left and right.

Borrowed:

- central hub block (ETF classifier) with spokes from both sessions
- small bar-chart/vector glyphs for features
- legend row at the bottom for arrow types
- pale fills with few saturated accents

## Direction 3: `figurebench-dev/2408.17052`

![figurebench-dev/2408.17052](exemplar-3.png)

Three side-by-side panels left to right, each a rounded frame holding a small illustration: input thumbnails, a scatter of coloured feature points, and a classifier. Thin arrows join panels; titles sit above panels in small italic text. Clean white background with light colour coding by panel. Fits panels for ETF classifier, base session, incremental session, evaluation.

Borrowed:

- equal-height rounded panels with small italic titles
- scatter-of-points illustrations showing feature clusters aligned to prototypes
- thin arrows between panels
- white background with light panel tinting

## Direction 4: `paperbanana-ref/ref_248`

![paperbanana-ref/ref_248](exemplar-4.png)

A main blue-box pipeline of Feature Extractor, Classifier and data thumbnails along the bottom, with a large light-blue rounded inset at the right enlarging the loss computation, connected by a dashed outline. Boxes are solid blue with white text, inset has a tinted background and a vertical Loss bar. Suits the main pipeline with a zoom inset of the ETF simplex and dot-regression loss.

Borrowed:

- main pipeline of solid rounded boxes with a large tinted inset at the right
- vertical loss bar inside the inset
- dashed connector from pipeline to inset
- image thumbnails strip for input sessions
