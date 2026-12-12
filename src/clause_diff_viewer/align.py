"""Monotone Needleman-Wunsch style alignment of two clause sequences."""

from __future__ import annotations

from dataclasses import dataclass

from .similarity import Similarity

DEFAULT_TAU = 0.35
SPLIT_MERGE_PENALTY = 0.05
GROUP_MIN_SIMILARITY = 0.6
PART_MIN_SIMILARITY = 0.15
_EPS = 1e-12

# Tie-breaking order when two moves reach the same score: earlier entries win.
_PRIORITY = ("match", "split", "merge", "delete", "insert")


@dataclass(frozen=True)
class AlignOp:
    """One step of the alignment: indices of the old and new clauses it consumes."""

    kind: str
    old: tuple[int, ...]
    new: tuple[int, ...]
    score: float


def align(sim: Similarity, tau: float = DEFAULT_TAU) -> list[AlignOp]:
    """Align old (rows) to new (columns) without crossing.

    Moves: match (score = similarity - tau, only when positive), 1->2 split and 2->1 merge
    (concatenated similarity - tau - penalty, only when the group clears ``GROUP_MIN_SIMILARITY``
    and each part has some similarity to the single clause), delete and insert (score 0). The
    best total is found by DP; ties resolve by ``_PRIORITY``, so the result is deterministic.
    Every old and new clause is consumed by exactly one op.
    """
    n, m = sim.pair.shape
    best = [[0.0] * (m + 1) for _ in range(n + 1)]
    back: list[list[str]] = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        back[i][0] = "delete"
    for j in range(1, m + 1):
        back[0][j] = "insert"

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            candidates: list[tuple[str, float]] = []
            s = float(sim.pair[i - 1, j - 1]) - tau
            if s > 0:
                candidates.append(("match", best[i - 1][j - 1] + s))
            if j >= 2:
                g = float(sim.split[i - 1, j - 2])
                if (
                    g >= GROUP_MIN_SIMILARITY
                    and sim.pair[i - 1, j - 2] >= PART_MIN_SIMILARITY
                    and sim.pair[i - 1, j - 1] >= PART_MIN_SIMILARITY
                ):
                    candidates.append(("split", best[i - 1][j - 2] + g - tau - SPLIT_MERGE_PENALTY))
            if i >= 2:
                g = float(sim.merge[i - 2, j - 1])
                if (
                    g >= GROUP_MIN_SIMILARITY
                    and sim.pair[i - 2, j - 1] >= PART_MIN_SIMILARITY
                    and sim.pair[i - 1, j - 1] >= PART_MIN_SIMILARITY
                ):
                    candidates.append(("merge", best[i - 2][j - 1] + g - tau - SPLIT_MERGE_PENALTY))
            candidates.append(("delete", best[i - 1][j]))
            candidates.append(("insert", best[i][j - 1]))
            candidates.sort(key=lambda c: _PRIORITY.index(c[0]))
            kind, score = candidates[0]
            for k, sc in candidates[1:]:
                if sc > score + _EPS:
                    kind, score = k, sc
            best[i][j] = score
            back[i][j] = kind

    ops: list[AlignOp] = []
    i, j = n, m
    while i > 0 or j > 0:
        kind = back[i][j]
        if kind == "match":
            ops.append(AlignOp("match", (i - 1,), (j - 1,), float(sim.pair[i - 1, j - 1])))
            i, j = i - 1, j - 1
        elif kind == "split":
            ops.append(AlignOp("split", (i - 1,), (j - 2, j - 1), float(sim.split[i - 1, j - 2])))
            i, j = i - 1, j - 2
        elif kind == "merge":
            ops.append(AlignOp("merge", (i - 2, i - 1), (j - 1,), float(sim.merge[i - 2, j - 1])))
            i, j = i - 2, j - 1
        elif kind == "delete":
            ops.append(AlignOp("delete", (i - 1,), (), 0.0))
            i -= 1
        else:
            ops.append(AlignOp("insert", (), (j - 1,), 0.0))
            j -= 1
    ops.reverse()
    return ops
