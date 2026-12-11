"""The poster page's static lint."""

from __future__ import annotations

from pathlib import Path

from figo.poster.gate import lint_poster


def test_lint_names_markup_text_and_image_problems(tmp_path: Path) -> None:
    (tmp_path / "fig.png").write_bytes(b"")
    path = tmp_path / "poster.html"
    path.write_text(
        """<div data-measure-role="poster">
<div data-measure-role="card" data-section="method">
<p>We follow \\cite{vaswani} and set \\(x \\le 1\\).</p>
<img src="fig.png"><img src="figures/missing.png">
</div>
<div data-measure-role="card" data-section="method"><p>TODO results</p></div>
<script>const s = "\\\\cite{x}";</script>
</div>""",
        encoding="utf-8",
    )

    findings = lint_poster(path)

    assert (
        'no element has data-measure-role="column"; nothing can be measured' in findings
    )
    assert "line 6: card id 'method' repeats line 2" in findings
    assert any(f.startswith("line 3: leftover text '\\cite'") for f in findings)
    assert any(f.startswith("line 6: leftover text 'TODO'") for f in findings)
    assert "line 4: image 'figures/missing.png' does not exist" in findings
    assert len(findings) == 5


def test_lint_names_text_left_loose_in_the_page_frame(tmp_path: Path) -> None:
    """Words sitting directly in the poster or a column belong to no box: the
    tail of a comment whose opening was cut, for one. A header's or a figure
    caption's words are in their own elements and pass."""
    path = tmp_path / "poster.html"
    path.write_text(
        """<body><div data-measure-role="poster">
<header><h1>Title</h1></header>
<div data-measure-role="column">
<figure><figcaption>The method.</figcaption></figure>
<div data-measure-role="card" data-section="method"><p>Body.</p></div>
</div>Ablation is optional. -->
<div data-measure-role="column">
DATASET (paste here)
<div data-measure-role="card" data-section="takeaway"><p>End.</p></div>
</div>
</div></body>""",
        encoding="utf-8",
    )

    assert lint_poster(path) == [
        'line 6: text outside every card and header: "Ablation is optional. -->"',
        'line 7: text outside every card and header: "DATASET (paste here)"',
    ]
