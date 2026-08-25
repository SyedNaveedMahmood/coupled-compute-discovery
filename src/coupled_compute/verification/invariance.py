"""Pure synthetic position/label nuisance falsifiers.

These are engineering diagnostics, not a licensed pairwise selector.
"""

from __future__ import annotations

import math
from typing import Mapping


FACTORIAL_CELLS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def factorial_contrasts(cells: Mapping[tuple[int, int], float]) -> dict[str, float]:
    """Orthogonally separate semantic, position, label, and interaction terms."""

    if set(cells) != set(FACTORIAL_CELLS):
        raise ValueError("A complete 2x2 position-by-label factorial is required")
    if any(not math.isfinite(float(value)) for value in cells.values()):
        raise ValueError("factorial scores must be finite")
    return {
        "semantic": sum(cells[cell] for cell in FACTORIAL_CELLS) / 4.0,
        "position": sum(position * cells[(position, label)] for position, label in FACTORIAL_CELLS) / 4.0,
        "label": sum(label * cells[(position, label)] for position, label in FACTORIAL_CELLS) / 4.0,
        "position_label": sum(position * label * cells[(position, label)] for position, label in FACTORIAL_CELLS) / 4.0,
    }


def counterbalanced_semantic_margin(raw_a_first: float, raw_b_first: float) -> float:
    """Orient two left-minus-right readings toward semantic candidate A."""

    if not math.isfinite(raw_a_first) or not math.isfinite(raw_b_first):
        raise ValueError("pairwise readings must be finite")
    return 0.5 * (raw_a_first - raw_b_first)
