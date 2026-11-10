"""Fixtures shared by every test suite.

Measurement needs a browser, as it does in the product. Tests use the same
browser the tool would (Edge first; see ``paperharness.canvas.render``), and
one instance serves the whole test session.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest


@pytest.fixture(scope="session")
def renderer() -> Iterator[object]:
    """The browser renderer, started once per test session."""
    pytest.importorskip("playwright")
    from paperharness.canvas.render import open_renderer

    with open_renderer() as instance:
        yield instance
