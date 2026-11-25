"""Gradients and shadows read off a frame's pixels."""

from __future__ import annotations

import numpy as np

from figo.canvas.fills import gradient, shadow


def test_depth_is_read_as_a_gradient_and_a_shadow() -> None:
    interior = np.zeros((60, 120, 3))
    interior[:] = np.linspace(200, 250, 120)[None, :, None]
    found = gradient(interior, np.array([225.0, 225, 225]))
    assert found and found.direction == (1, 0) and found.start < found.end
    assert gradient(np.full((60, 120, 3), 230.0), np.array([230.0, 230, 230])) is None

    reach = 14
    around = np.full((100 + 2 * reach, 150 + 2 * reach, 3), 255.0)
    around[reach + 5 : reach + 105, reach + 5 : reach + 155] = 200  # offset dark copy
    around[reach : reach + 100, reach : reach + 150] = 240  # the card
    cast = shadow(around, np.array([255.0, 255, 255]))
    assert cast and cast.dx >= 3 and cast.dy >= 3

