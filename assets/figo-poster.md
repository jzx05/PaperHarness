# Figo Poster: from a paper to a filled poster

> A paper becomes a conference poster in a fixed template. M11 prototype: the
> fill loop is implemented; creation and template selection are still in
> progress.

## Abstract

A paper becomes a poster without letting a model freely redesign the page. The
user settles what the poster must say and which figures it shows; the harness
picks a fixed template and measures every card in the browser; the agent only
writes the card content and pulls a small set of layout levers within limits.
A hard gate demands that every card is FULL and every claim and required
figure appears; a faithfulness review checks each statement against the
paper's text. The deliverables are PDF, PNG, and PPTX.

## Method

### Paper and claims

The input is a paper: arXiv ID, LaTeX project, or PDF. The spec agent reads the
paper and asks only what the paper cannot answer: the canvas and venue size,
the one message and headline result, which figures are allowed or required,
logos and QR codes, and whether authors are rewritten. The user confirms the
outline; the claims, their required numbers, and the figures assigned to each
section are frozen.

### Template and capacity

The harness renders previews of a few template and style combinations and the
user picks one. Each template marks the capacity of every card: a word range,
a bullet limit, and a minimum figure area. The capacity contract is frozen
into the spec with the chosen template.

### Fill loop

The agent writes one HTML fragment per card, `cards/<id>.html`, using only the
template's classes; it cannot change the template, the card count, or the
figure assignment. The harness composes the poster and measures it in the
browser: how much blank space sits under each card's ink, whether ink spills
or is hidden, and whether text is too small. The agent may move three levers
within fixed ranges: the figure scale and paragraph gap of a card, and one
poster-wide font scale. Small gaps are closed by the harness itself.

### Gate and faithfulness

The hard gate checks every card is FULL, nothing overflows or is hidden, text
is at least the minimum size, every claim and required figure is present, no
LaTeX or placeholder text is left, the CSS does not hide problems, and the PDF
is one page at the declared size. After the gate passes, a fresh model session
reads the paper's text and every card, and lists statements the paper does not
support; the agent rewrites them and passes the gate again. The review runs at
most twice.

### Delivery

The passed poster is exported as PDF, PNG, and PPTX, with a report. A run that
cannot pass stops as needs-decision and delivers the best measured version,
naming the cards that did not reach FULL.

## Figure brief

### Message

The template is fixed; the agent fills cards; the browser measures; the gate
decides.

### Shows

A left-to-right pipeline: Paper, Claims and spec (with a user confirmation),
Template pick, Fill loop, Export. The fill loop contains Cards, Levers, Measure
in the browser, Gate, and Faithfulness, with a failure loop back to Cards. A
poster thumbnail shows the fixed card grid and several FULL/empty cards.

### Composition

Wide, 21:9. The pipeline is the main row; the fill loop is a larger inset in
the middle, because it is the core; the poster thumbnail sits below it with
three or four cards marked FULL, one SPARSE. Delivery as PDF, PNG, and PPTX
file cards at the right.

### Drawing

Draw the paper as a sheet; claims as a short checklist with numbers; the
template as a poster grid; cards as small rectangles being filled with text;
the browser measure as a ruler against a card's bottom; the gate as a checklist
with red and green marks; faithfulness as a quote being checked against the
paper; exports as three file cards.

### Constraints

The prototype status is not part of the figure; do not draw it. The template
is fixed and the agent cannot redesign it; do not draw a free-form design
editor. The browser measures; the gate, not the agent, decides. Keep labels
short: Paper, Claims, Template, Cards, Measure, Gate, Faithful, Export.
