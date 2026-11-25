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
