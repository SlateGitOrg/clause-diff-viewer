"""Pair unmatched old and new clauses that are really the same clause in a new place."""

from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment

from .similarity import Similarity

MIN_MOVE_SIMILARITY = 0.5


def match_moves(
    sim: Similarity,
    old_free: list[int],
    new_free: list[int],
    min_similarity: float = MIN_MOVE_SIMILARITY,
) -> list[tuple[int, int, float]]:
    """Maximum-weight bipartite matching between the leftover old and new clauses.

    Edges below ``min_similarity`` do not exist. Returns ``(old_index, new_index, similarity)``
    sorted by new index.
    """
    if not old_free or not new_free:
        return []
    weights = sim.pair[np.ix_(old_free, new_free)]
    allowed = weights >= min_similarity
    if not allowed.any():
        return []
    rows, cols = linear_sum_assignment(np.where(allowed, weights, 0.0), maximize=True)
    pairs = [
        (old_free[r], new_free[c], float(weights[r, c]))
        for r, c in zip(rows, cols, strict=True)
        if allowed[r, c]
    ]
    pairs.sort(key=lambda p: (p[1], p[0]))
    return pairs
